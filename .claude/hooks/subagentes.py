#!/usr/bin/env python3
# Cópia sincronizada em cada projeto: o lint e o formatador do projeto não se aplicam a ela.
# ruff: noqa
# fmt: off
"""Garante que as funções de cada subagente do projeto vão para ele.

Cada agente em ``.claude/agents/*.md`` declara no frontmatter o campo
``garantia`` (ignorado pelo Claude Code), com JSON entre aspas simples:

    garantia: '{"exclusivo":[{"regra":"validacao"}],"antes_de":[{"regra":"commit"}]}'

- ``exclusivo``: o que só esse agente pode fazer. Feito pela conversa principal
  ou por outro subagente, a chamada é negada com a ordem de chamar o agente.
- ``antes_de``: o que exige que esse agente tenha rodado depois da última
  mudança no repositório (ex.: commit só depois do verificador).

Regras nomeadas: ``validacao``, ``commit``, ``captura-local``, ``dominios`` e
``padrao`` (genérica). Veja ``agents/README.md`` na pasta de regras.

Modos (primeiro argumento), ligados em ``.claude/settings.json``:
  prompt     UserPromptSubmit: ``#direto`` na mensagem do dono libera a conversa
             principal até a próxima mensagem dele.
  pre        PreToolUse: decide se a chamada passa.
  post       PostToolUse: guarda a URL das abas e as execuções dos agentes.
  subagente  SubagentStart/SubagentStop: registra a validação que libera o commit.
  validar    ``validar <pasta de agentes>``: confere o campo de cada agente.
  matcher    ``matcher <pasta de agentes>``: matchers para o settings.json.

Segurança: qualquer erro libera a chamada (e vai para o log); ``SUBAGENTES=0``
no ambiente desliga tudo. O estado fica num arquivo por sessão, no diretório
temporário do usuário. Só usa a biblioteca padrão.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

try:  # fcntl não existe no Windows; lá o estado fica sem trava.
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

DIRETO = "#direto"
KNOWN_RULES = {"validacao", "commit", "captura-local", "dominios", "padrao"}
GATE_RULES = {"commit", "padrao"}

# Ferramentas de navegador: servidor interno do app, o mesmo via um computador
# ligado (remote-devices) e o Claude in Chrome.
BROWSER_RE = re.compile(r"^(mcp__(?:[\w-]+__)?(?:Claude_Browser|claude-in-chrome)__)(\w+)$")
VISUAL_TOOLS = {"read_console_messages", "read_network_requests", "resize_window", "javascript_tool"}
VISUAL_ACTIONS = {"screenshot", "zoom"}
LOCAL_URL_RE = re.compile(
    r"^(?:file:|data:|https?://(?:localhost|127(?:\.\d{1,3}){3}|\[::1\]|0\.0\.0\.0|[^/:]+\.localhost)(?::\d+)?(?:[/?#]|$))",
    re.I,
)
URL_RE = re.compile(r"(?:https?|file)://[^\s\"'<>)]+")
TAB_LINE_RE = re.compile(r"tabId\s+([\w-]+):.*\(\"([^\"]*)\"\)\s*$")

SEPARATORS = set(";&|()")
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Prefixos que só repassam o comando seguinte.
PASSTHROUGH = {"env", "command", "exec", "time", "nohup", "stdbuf", "xargs"}
UV_VALUE_OPTS = {
    "--project", "--directory", "--with", "--with-requirements", "--python", "-p",
    "--extra", "--group", "--package", "--env-file", "--index", "--from",
}
TEST_FILE_RE = re.compile(r"\.(?:py|pyi|ts|tsx|js|jsx|mjs|cjs)$")
NPM_VALIDATION = {"test", "t", "lint", "typecheck", "docs:check", "check", "doctor", "code:report"}
SCRIPT_VALIDATION = {"check_docs.py", "check-docs.mjs", "check_architecture.py"}
# Checks só de documentação: uma execução só com eles libera só mudanças em DOC_FILE_RE.
DOCS_SCRIPTS = {"check_docs.py", "check-docs.mjs"}
DOCS_NPM = {"docs:check"}
DOC_FILE_RE = re.compile(r"\.(md|mdx)$", re.IGNORECASE)
GIT_COMMIT_CMDS = {"commit", "merge", "cherry-pick", "revert", "am"}
# O que pode vir antes de um commit no mesmo comando sem mudar arquivos. O hook confere a
# árvore antes de o comando rodar; qualquer outra coisa antes do commit escaparia da conferência.
GIT_SAFE_BEFORE_COMMIT = {"add", "stage", "status", "diff", "log", "show", "rev-parse", "branch",
                          "config", "ls-files", "fetch"}
READ_ONLY_BEFORE_COMMIT = {"echo", "printf", "true", "pwd", "ls", "cat", "head", "tail", "wc", "grep",
                           "test", "[", "export", "set", "sleep"}


# --------------------------------------------------------------------------
# Agentes e o campo garantia
# --------------------------------------------------------------------------


class GarantiaError(ValueError):
    """O campo garantia de um agente é inválido."""


@dataclass
class Agent:
    name: str
    description: str
    exclusivo: list[dict] = field(default_factory=list)
    antes_de: list[dict] = field(default_factory=list)


def read_frontmatter(text: str) -> dict[str, str]:
    """Lê as chaves de primeiro nível do frontmatter YAML (subconjunto simples)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    data: dict[str, str] = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", line)
        if match:
            key = match.group(1)
            data[key] = match.group(2).strip()
        elif key and line.startswith((" ", "\t")):
            data[key] += " " + line.strip()  # continuação de valor longo
    for k, value in data.items():
        if len(value) >= 2 and value[0] == value[-1] == "'":
            data[k] = value[1:-1].replace("''", "'")
        elif len(value) >= 2 and value[0] == value[-1] == '"':
            try:
                data[k] = json.loads(value)
            except ValueError:
                data[k] = value[1:-1]
    return data


def parse_garantia(raw: str) -> tuple[list[dict], list[dict]]:
    """Valida o JSON do campo garantia e devolve (exclusivo, antes_de)."""
    try:
        spec = json.loads(raw) if raw.strip() else {}
    except ValueError as exc:
        raise GarantiaError(f"JSON inválido: {exc}") from exc
    if not isinstance(spec, dict):
        raise GarantiaError("o valor precisa ser um objeto JSON")
    extra = set(spec) - {"exclusivo", "antes_de"}
    if extra:
        raise GarantiaError(f"chaves desconhecidas: {sorted(extra)}")
    lists = []
    for part in ("exclusivo", "antes_de"):
        rules = spec.get(part, [])
        if not isinstance(rules, list):
            raise GarantiaError(f"'{part}' precisa ser uma lista")
        for rule in rules:
            check_rule(rule, part)
        lists.append(rules)
    return lists[0], lists[1]


def check_rule(rule: dict, part: str) -> None:
    if not isinstance(rule, dict) or rule.get("regra") not in KNOWN_RULES:
        raise GarantiaError(f"regra desconhecida em '{part}': {rule!r}")
    kind = rule["regra"]
    if part == "antes_de" and kind not in GATE_RULES:
        raise GarantiaError(f"'{kind}' não vale em 'antes_de' (use commit ou padrao)")
    if part == "exclusivo" and kind == "commit":
        raise GarantiaError("'commit' só vale em 'antes_de'")
    if kind == "dominios":
        doms = rule.get("dominios")
        if not doms or not all(isinstance(d, str) and d for d in doms):
            raise GarantiaError("'dominios' precisa de uma lista de domínios")
    if kind == "padrao":
        for key in ("ferramenta", "padrao"):
            if not isinstance(rule.get(key), str):
                raise GarantiaError(f"'padrao' precisa de '{key}'")
        for key in ("ferramenta", "padrao", "exceto"):
            if key in rule:
                try:
                    re.compile(rule[key])
                except re.error as exc:
                    raise GarantiaError(f"regex inválida em '{key}': {exc}") from exc


def load_agent(path: Path) -> Agent:
    """Lê um agente; levanta GarantiaError se o campo estiver ausente ou inválido."""
    meta = read_frontmatter(path.read_text(encoding="utf-8"))
    name = meta.get("name") or ""
    if not name or "description" not in meta:
        raise GarantiaError("sem name ou description")
    if "garantia" not in meta:
        raise GarantiaError("sem o campo garantia (use garantia: '{}' se não houver)")
    exclusivo, antes_de = parse_garantia(meta["garantia"])
    return Agent(name, meta["description"], exclusivo, antes_de)


def load_agents(agents_dir: Path) -> list[Agent]:
    """Agentes válidos da pasta; os inválidos ficam de fora (e vão para o log)."""
    agents = []
    for path in sorted(agents_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        try:
            agents.append(load_agent(path))
        except (GarantiaError, OSError) as exc:
            log("erros", f"agente ignorado {path.name}: {exc}")
    return agents


# --------------------------------------------------------------------------
# Comandos de shell
# --------------------------------------------------------------------------


def strip_heredocs(command: str) -> str:
    """Remove o corpo dos heredocs, mantendo a linha que abre e o que vem depois."""
    out, pending = [], []
    for line in command.split("\n"):
        if pending:
            delim, dash = pending[0]
            if (line.lstrip("\t") if dash else line) == delim:
                pending.pop(0)
            continue
        out.append(line)
        for m in re.finditer(r"(?<!<)<<(?!<)(-?)\s*(['\"]?)([A-Za-z_][\w-]*)\2", line):
            pending.append((m.group(3), m.group(1) == "-"))
    return "\n".join(out)


def split_segments(command: str) -> list[list[str]]:
    """Separa o comando em comandos simples (listas de palavras)."""
    text = strip_heredocs(command).replace("\\\n", " ").replace("\n", " ; ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        # Aspas sem fechar: separa sem respeitar aspas.
        return [p.split() for p in re.split(r"[;&|()]+", text) if p.strip()]
    segments, current = [], []
    for token in tokens:
        if token and set(token) <= SEPARATORS:
            if current:
                segments.append(current)
            current = []
        else:
            current.append(token)
    if current:
        segments.append(current)
    return segments


def unwrap(words: list[str]) -> list[str]:
    """Tira atribuições de variável e prefixos que só repassam o comando."""
    i = 0
    while i < len(words):
        w = words[i]
        if ENV_ASSIGN_RE.match(w) or w in PASSTHROUGH:
            i += 1
        elif w in ("timeout", "sudo", "nice"):
            i += 1
            while i < len(words) and (words[i].startswith("-") or re.fullmatch(r"[\d.]+[smhd]?", words[i])):
                i += 1
        else:
            break
    return words[i:]


@dataclass
class Program:
    """O programa efetivo de um comando simples (depois de uv run, npx, python -m)."""

    name: str
    args: list[str]


def program_of(words: list[str]) -> Program | None:
    words = unwrap(words)
    if not words:
        return None
    head, rest = os.path.basename(words[0]), words[1:]
    if head in ("uv", "poetry", "pipenv", "pdm", "rye", "hatch") and rest[:1] == ["run"]:
        return skip_runner_opts(rest[1:])
    if head in ("uvx", "npx", "pnpx", "bunx"):
        return skip_runner_opts(rest)
    if head in ("pnpm", "yarn", "bun") and rest[:1] in (["exec"], ["dlx"]):
        return skip_runner_opts(rest[1:])
    if re.fullmatch(r"python(?:\d(?:\.\d+)?)?", head):
        return python_program(rest)
    if head in ("node", "deno", "bun", "tsx", "ts-node") and rest and not rest[0].startswith("-"):
        return Program(os.path.basename(rest[0]), rest[1:])
    return Program(head, rest)


def skip_runner_opts(words: list[str]) -> Program | None:
    i = 0
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in UV_VALUE_OPTS else 1
    return program_of(words[i:]) if i < len(words) else None


def python_program(args: list[str]) -> Program | None:
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-m" and i + 1 < len(args):
            return Program(args[i + 1], args[i + 2 :])
        if a in ("-c", "-"):
            return None  # código inline ou stdin: não é um validador
        if a.startswith("-"):
            i += 1
            continue
        return Program(os.path.basename(a), args[i + 1 :])
    return None


def file_targets(args: list[str]) -> bool:
    """Há alvos explícitos e todos são arquivos (não pastas)."""
    targets = [a for a in args if not a.startswith("-")]
    return bool(targets) and all(TEST_FILE_RE.search(a.split("::")[0]) or "::" in a for a in targets)


def classify_validation(prog: Program) -> str | None:
    """Devolve a descrição do validador, ou None se não for (ou se for direcionado)."""
    name, args = prog.name, prog.args
    if name in ("pytest", "py.test"):
        targeted = any("::" in a for a in args) or "-k" in args or "--lf" in args or "--last-failed" in args
        targeted = targeted or any(TEST_FILE_RE.search(a) for a in args if not a.startswith("-"))
        return None if targeted else "a bateria de testes (pytest)"
    if name == "unittest":
        targets = [a for a in args if not a.startswith("-")]
        if not targets or targets[0] == "discover":
            return "a bateria de testes (unittest)"
        return None
    if name in ("jest", "vitest"):
        targeted = "-t" in args or any(a.startswith("--testNamePattern") for a in args)
        targeted = targeted or any(TEST_FILE_RE.search(a) or "/" in a for a in args if not a.startswith("-") and a != "run")
        return None if targeted else f"a bateria de testes ({name})"
    if name == "ruff" and args[:1] == ["check"]:
        return None if file_targets(args[1:]) or "--fix" in args else "o lint (ruff check)"
    if name == "ruff" and args[:1] == ["format"] and "--check" in args:
        return None if file_targets(args[1:]) else "a checagem de formato (ruff format --check)"
    if name == "biome" and args[:1] and args[0] in ("check", "ci", "lint"):
        if "--write" in args or "--apply" in args or file_targets(args[1:]):
            return None
        return f"o lint (biome {args[0]})"
    if name == "eslint":
        return None if "--fix" in args or file_targets(args) else "o lint (eslint)"
    if name in ("tsc", "vue-tsc"):
        return None if {"--init", "--version", "-v"} & set(args) else "o typecheck (tsc)"
    if name in ("mypy", "pyright", "basedpyright"):
        return None if file_targets(args) else f"o typecheck ({name})"
    if name in ("npm", "pnpm", "yarn", "bun"):
        script = npm_script(name, args)
        if script in NPM_VALIDATION:
            extra = args[args.index("--") + 1 :] if "--" in args else []
            if script in ("test", "t") and file_targets(extra):
                return None
            return f"o script de validação ({name} {script})"
        return None
    if name in SCRIPT_VALIDATION:
        return f"o check do projeto ({name})"
    if name == "xl-utils-plugin" and args[:1] == ["check"]:
        return "o check de plugin (xl-utils-plugin check)"
    if name == "make" and args[:1] and args[0] in ("test", "check", "lint"):
        return f"o alvo de validação (make {args[0]})"
    return None


def npm_script(manager: str, args: list[str]) -> str | None:
    if not args:
        return None
    if args[0] in ("run", "run-script"):
        return args[1] if len(args) > 1 else None
    if args[0] in ("test", "t"):
        return "test"
    if manager in ("pnpm", "yarn", "bun"):
        return args[0]  # pnpm lint, yarn lint
    return None


def walk_commands(command: str, cwd: str):
    """Percorre os comandos simples, entrando em bash -c e seguindo cd. Gera (palavras, cwd)."""
    for words in split_segments(command):
        words = unwrap(words)
        if not words:
            continue
        head = os.path.basename(words[0])
        if head == "cd":
            target = next((w for w in words[1:] if not w.startswith("-")), os.path.expanduser("~"))
            cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(target)))
            continue
        if head in ("bash", "sh", "zsh") and "-c" in words:
            idx = words.index("-c")
            if idx + 1 < len(words):
                yield from walk_commands(words[idx + 1], cwd)
            continue
        yield words, cwd


def is_docs_check(prog: Program) -> bool:
    if prog.name in DOCS_SCRIPTS:
        return True
    return prog.name in ("npm", "pnpm", "yarn", "bun") and npm_script(prog.name, prog.args) in DOCS_NPM


def validations_in(command: str, cwd: str) -> list[tuple[str, bool]]:
    """Validadores do comando: (descrição, se é só check de docs)."""
    found = []
    for words, _ in walk_commands(command, cwd):
        prog = program_of(words)
        what = classify_validation(prog) if prog else None
        if what:
            found.append((what, is_docs_check(prog)))
    return found


def validation_in(command: str, cwd: str) -> str | None:
    found = validations_in(command, cwd)
    return found[0][0] if found else None


def git_parts(words: list[str], here: str) -> tuple[str | None, str]:
    """(subcomando, pasta do repositório) de um comando git; subcomando None se não for git."""
    if os.path.basename(words[0]) != "git":
        return None, here
    i, repo = 1, here
    while i < len(words) and words[i].startswith("-"):
        opt = words[i]
        if opt == "-C" and i + 1 < len(words):
            repo = os.path.normpath(os.path.join(repo, os.path.expanduser(words[i + 1])))
            i += 2
        elif opt in ("-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(words):
            i += 2
        else:
            i += 1
    return (words[i] if i < len(words) else ""), repo


def git_commit_in(command: str, cwd: str) -> str | None:
    """Pasta do repositório de um git commit/merge/... no comando, ou None."""
    for words, here in walk_commands(command, cwd):
        sub, repo = git_parts(words, here)
        if sub in GIT_COMMIT_CMDS:
            return repo
    return None


def writes_file(words: list[str]) -> bool:
    for i, w in enumerate(words):
        if re.fullmatch(r"&?>{1,2}\|?", w):
            target = words[i + 1] if i + 1 < len(words) else ""
            if target not in ("/dev/null", "&"):
                return True
    return False


def change_before_commit(command: str, cwd: str) -> str | None:
    """O comando que, no mesmo Bash, vem antes do commit e pode mudar arquivos; ou None."""
    for words, here in walk_commands(command, cwd):
        sub, _ = git_parts(words, here)
        if sub in GIT_COMMIT_CMDS:
            return None
        name = os.path.basename(words[0])
        safe = sub in GIT_SAFE_BEFORE_COMMIT or (sub is None and name in READ_ONLY_BEFORE_COMMIT)
        if writes_file(words) or not safe:
            shown = " ".join(words[:2]).replace("\n", " ")
            return shown if len(shown) <= 60 else shown[:57] + "..."
    return None


# --------------------------------------------------------------------------
# Git: impressão digital do conteúdo
# --------------------------------------------------------------------------


def git(repo: str, *args: str, env: dict | None = None) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", repo, *args], capture_output=True, text=True, timeout=15, env=env
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout.strip() if res.returncode == 0 else None


def repo_root(path: str) -> str | None:
    return git(path, "rev-parse", "--show-toplevel") if os.path.isdir(path) else None


def content_tree(repo: str) -> str | None:
    """Hash da árvore com tudo o que está no disco (respeitando o .gitignore).

    Usa uma cópia do índice, então não muda o stage do dono, e não muda com
    git add nem com commit: só com mudança de conteúdo.
    """
    index = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "index")
    if index is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        temp_index = os.path.join(tmp, "index")
        if os.path.exists(index):
            shutil.copyfile(index, temp_index)
        env = {**os.environ, "GIT_INDEX_FILE": temp_index}
        if git(repo, "add", "-A", env=env) is None:
            return None
        return git(repo, "write-tree", env=env)


def head_tree(repo: str) -> str | None:
    return git(repo, "rev-parse", "HEAD^{tree}")


def only_docs(files: list[str]) -> bool:
    return bool(files) and all(DOC_FILE_RE.search(f) for f in files)


def changed_files(repo: str, old: str | None, new: str) -> list[str]:
    base = old or head_tree(repo)
    if not base:
        return []
    out = git(repo, "diff-tree", "-r", "--name-only", base, new)
    return out.splitlines() if out else []


# --------------------------------------------------------------------------
# Estado por sessão
# --------------------------------------------------------------------------


def state_dir() -> Path:
    uid = os.getuid() if hasattr(os, "getuid") else "u"
    path = Path(tempfile.gettempdir()) / f"claude-subagentes-{uid}"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


def log(kind: str, message: str) -> None:
    try:
        with open(state_dir() / f"{kind}.log", "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n")
    except OSError:
        pass


class State:
    """Arquivo JSON da sessão, com trava e escrita atômica."""

    def __init__(self, session_id: str):
        safe = re.sub(r"[^\w-]", "_", session_id or "sem-sessao")[:80]
        self.path = state_dir() / f"{safe}.json"
        self.lock_path = state_dir() / f"{safe}.lock"
        self.data: dict = {}
        self._lock = None

    def __enter__(self):
        self._lock = open(self.lock_path, "a+")
        if fcntl:
            fcntl.flock(self._lock, fcntl.LOCK_EX)
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.data, dict):
                raise ValueError
        except (OSError, ValueError):
            self.data = {}
        return self

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data), encoding="utf-8")
        os.replace(tmp, self.path)

    def __exit__(self, *exc):
        if fcntl and self._lock:
            fcntl.flock(self._lock, fcntl.LOCK_UN)
        if self._lock:
            self._lock.close()


# --------------------------------------------------------------------------
# Navegador: abas e URLs
# --------------------------------------------------------------------------


def browser_parts(tool_name: str) -> tuple[str, str] | None:
    m = BROWSER_RE.match(tool_name)
    return (m.group(1), m.group(2)) if m else None


def expand_calls(tool_name: str, tool_input: dict) -> list[tuple[str, dict]]:
    """Abre browser_batch em chamadas separadas, com o nome completo de cada uma."""
    parts = browser_parts(tool_name)
    if parts and parts[1] == "browser_batch":
        calls = []
        for item in tool_input.get("actions") or []:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                calls.append((parts[0] + item["name"], item.get("input") or {}))
        return calls
    return [(tool_name, tool_input)]


def tabs_of(state: dict, server: str) -> dict:
    return state.setdefault("abas", {}).setdefault(server, {"ativa": None, "urls": {}})


def apply_tab_input(state: dict, tool_name: str, tool_input: dict) -> None:
    """Atualiza as abas com o que a própria chamada diz (antes da resposta)."""
    parts = browser_parts(tool_name)
    if not parts:
        return
    server, short = parts
    tabs = tabs_of(state, server)
    tab = str(tool_input["tabId"]) if tool_input.get("tabId") is not None else None
    if short in ("tabs_select",) and tab:
        tabs["ativa"] = tab
    elif short in ("navigate", "preview_start") and isinstance(tool_input.get("url"), str):
        url = tool_input["url"]
        if url not in ("back", "forward"):
            target = tab or tabs["ativa"] or "_ativa"
            if short == "navigate" and str(tabs["urls"].get(target, "")).startswith(("file:", "data:")):
                target = tabs["ativa"] = "_nova"  # aba de arquivo local não navega: o app abre outra
            tabs["urls"][target] = url
    elif short == "preview_start" and tool_input.get("name"):
        tabs["urls"][tab or tabs["ativa"] or "_ativa"] = "http://localhost/"  # servidor do launch.json


def response_text(response) -> str:
    if isinstance(response, str):
        return response
    if isinstance(response, list):
        return "\n".join(str(i.get("text", "")) for i in response if isinstance(i, dict))
    if isinstance(response, dict):
        return json.dumps(response)
    return ""


def apply_tab_response(state: dict, tool_name: str, response) -> None:
    """Aprende abas e URLs com o texto de resposta das ferramentas de navegador."""
    parts = browser_parts(tool_name)
    if not parts:
        return
    tabs = tabs_of(state, parts[0])
    text = response_text(response)
    start = text.find("{")
    if parts[1] == "tabs_context" and start >= 0:
        try:
            info, _ = json.JSONDecoder().raw_decode(text[start:])
            for tab in info.get("tabs", []):
                tabs["urls"][str(tab["tabId"])] = tab.get("origin") or ""
                if tab.get("isActive"):
                    tabs["ativa"] = str(tab["tabId"])
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
    for m in re.finditer(r"Executed on tabId:\s*([\w-]+)", text):
        tabs["ativa"] = m.group(1)
    for placeholder in ("_ativa", "_nova"):
        if placeholder in tabs["urls"] and tabs["ativa"] and not tabs["ativa"].startswith("_"):
            tabs["urls"][tabs["ativa"]] = tabs["urls"].pop(placeholder)
    for line in text.splitlines():  # as linhas da resposta mandam sobre o que a entrada supôs
        m = TAB_LINE_RE.search(line)
        if m:
            tabs["urls"][m.group(1)] = m.group(2)
    if parts[1] == "preview_start":
        url = URL_RE.search(text)
        if url and tabs["ativa"]:
            tabs["urls"][tabs["ativa"]] = url.group(0)


def tab_url(state: dict, tool_name: str, tool_input: dict) -> str | None:
    parts = browser_parts(tool_name)
    tabs = tabs_of(state, parts[0]) if parts else {"ativa": None, "urls": {}}
    tab = str(tool_input["tabId"]) if tool_input.get("tabId") is not None else tabs["ativa"]
    if tab in tabs["urls"]:
        return tabs["urls"][tab]
    return tabs["urls"].get("_ativa")


def is_local(url: str) -> bool:
    return bool(LOCAL_URL_RE.match(url or ""))


# --------------------------------------------------------------------------
# Regras
# --------------------------------------------------------------------------


@dataclass
class Hit:
    what: str  # o que a chamada faz, para a mensagem
    tip: str = ""  # como chamar o agente
    escopo: str = "tudo"  # "docs": a execução só valida arquivos de documentação


def match_exclusive(rule: dict, tool: str, tool_input: dict, cwd: str, state: dict) -> Hit | None:
    kind = rule["regra"]
    if kind == "validacao" and tool == "Bash":
        found = validations_in(str(tool_input.get("command", "")), cwd)
        if found:
            return Hit(found[0][0], "Rode antes o formatador e o lint com correção do projeto; depois passe os comandos ou peça 'os do AGENTS.md'. Um teste específico "
                                    "(arquivo, ::nome ou -k) pode rodar aqui.",
                       "docs" if all(docs for _, docs in found) else "tudo")
    if kind == "captura-local":
        parts = browser_parts(tool)
        if not parts:
            return None
        short = parts[1]
        visual = short in VISUAL_TOOLS or (short == "computer" and tool_input.get("action") in VISUAL_ACTIONS)
        if not visual:
            return None
        url = tab_url(state, tool, tool_input)
        if url is None:
            return Hit("olhar uma aba de URL desconhecida",
                       "Rode tabs_context antes; se a aba for local, passe a URL e o roteiro ao agente.")
        if is_local(url):
            return Hit(f"olhar a página local {url[:80]}",
                       "Passe a URL, o roteiro e o que conferir. Aqui você pode navegar, clicar e ler "
                       "o texto da página (get_page_text, read_page, find).")
    if kind == "dominios":
        url = None
        parts = browser_parts(tool)
        if tool == "WebFetch" or (parts and parts[1] in ("navigate", "preview_start")):
            url = tool_input.get("url")
        if isinstance(url, str) and url_in_domains(url, rule["dominios"]):
            return Hit(f"abrir {url[:80]}", "Passe o que procurar, o público e o que já foi decidido.")
    if kind == "padrao" and re.search(rule["ferramenta"], tool):
        target = tool_input.get(rule["campo"]) if rule.get("campo") else json.dumps(tool_input)
        target = str(target or "")
        if re.search(rule["padrao"], target) and not (rule.get("exceto") and re.search(rule["exceto"], target)):
            return Hit(rule.get("descricao") or f"esta chamada de {tool}", rule.get("dica", ""))
    return None


def url_in_domains(url: str, domains: list[str]) -> bool:
    parsed = urlparse(url if "://" in url else "https://" + url)
    host, path = (parsed.hostname or "").lower(), parsed.path or "/"
    for dom in domains:
        d_host, _, d_path = dom.lower().partition("/")
        if (host == d_host or host.endswith("." + d_host)) and path.lstrip("/").startswith(d_path):
            return True
    return False


def gate_target(rule: dict, tool: str, tool_input: dict, cwd: str) -> str | None:
    """Pasta do repositório que a chamada vai mudar, se a regra antes_de valer para ela."""
    if rule["regra"] == "commit" and tool == "Bash":
        return git_commit_in(str(tool_input.get("command", "")), cwd)
    if rule["regra"] == "padrao" and re.search(rule["ferramenta"], tool):
        target = tool_input.get(rule["campo"]) if rule.get("campo") else json.dumps(tool_input)
        if re.search(rule["padrao"], str(target or "")):
            return cwd
    return None


def agent_line(agent: Agent) -> str:
    first = re.split(r"(?<=[.!?])\s", agent.description.strip(), maxsplit=1)[0]
    return f"`{agent.name}` ({first.rstrip('.')})"


def deny(reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


UNAVAILABLE = " Se esse agente não estiver disponível nesta sessão, avise o dono (ele pode liberar com #direto)."


# --------------------------------------------------------------------------
# Modos
# --------------------------------------------------------------------------


def user_text(prompt: str) -> str:
    """Texto que o dono digitou, sem blocos injetados (lembretes, relatórios de agentes)."""
    text = re.sub(r"<([\w-]+)(?:\s[^>]*)?>.*?</\1(?:\s[^>]*)?>", " ", prompt or "", flags=re.S)
    return text.strip()


def mode_prompt(data: dict, project: Path) -> dict | None:
    text = user_text(str(data.get("prompt", "")))
    if not text:
        return None  # só blocos automáticos: não muda a liberação
    with State(data.get("session_id", "")) as st:
        st.data["direto"] = DIRETO in text
        st.save()
    return None


def mode_pre(data: dict, project: Path) -> dict | None:
    agents = load_agents(project / ".claude" / "agents")
    if not agents:
        return None
    tool, tool_input = data.get("tool_name", ""), data.get("tool_input") or {}
    cwd = data.get("cwd") or str(project)
    caller = data.get("agent_type") if data.get("agent_id") else None
    with State(data.get("session_id", "")) as st:
        state = st.data
        if caller is None and state.get("direto"):
            log("liberadas", f"#direto {tool}")
            return None
        sim = json.loads(json.dumps(state))  # cópia para simular o lote
        for name, item in expand_calls(tool, tool_input):
            for agent in agents:
                for rule in agent.exclusivo:
                    hit = match_exclusive(rule, name, item, cwd, sim)
                    if hit and caller != agent.name:
                        return deny_exclusive(agent, hit, caller, name)
            for agent in agents:
                for rule in agent.antes_de:
                    repo_dir = gate_target(rule, name, item, cwd)
                    if repo_dir:
                        reason = check_gate(agent, repo_dir, project, state)
                        if not reason and rule["regra"] == "commit":
                            reason = check_chained(repo_dir, project, str(item.get("command", "")), cwd)
                        if reason:
                            log("negacoes", f"{caller or 'principal'} {name}: gate {agent.name}")
                            return deny(reason)
            apply_tab_input(sim, name, item)
    return None


def deny_exclusive(agent: Agent, hit: Hit, caller: str | None, tool: str) -> dict:
    log("negacoes", f"{caller or 'principal'} {tool}: {hit.what} -> {agent.name}")
    if caller:
        reason = (f"Negado dentro do subagente `{caller}`: {hit.what} é função do subagente "
                  f"{agent_line(agent)}. Pare e relate a quem chamou, recomendando chamar `{agent.name}`.")
    else:
        reason = (f"Negado: {hit.what} é função do subagente {agent_line(agent)}. Chame-o com a "
                  f"ferramenta Agent, subagent_type \"{agent.name}\". {hit.tip}{UNAVAILABLE}")
    return deny(reason)


def check_gate(agent: Agent, repo_dir: str, project: Path, state: dict) -> str | None:
    """Motivo para negar a chamada que exige o agente, ou None se pode seguir."""
    root = repo_root(repo_dir)
    project_root = repo_root(str(project))
    if not root or root != project_root:
        return None  # só vale para o repositório do projeto
    current = content_tree(root)
    if current is None:
        return None
    if current == head_tree(root):
        return None  # nada mudou desde o último commit
    key = f"{agent.name}|{root}"
    done = state.get("validado", {}).get(key)
    if done == current:
        return None
    files = changed_files(root, done, current)
    docs_run = state.get("validado_docs", {}).get(key) == current
    if docs_run and (only_docs(files) or only_docs(changed_files(root, None, current))):
        return None  # só documentação mudou desde a última validação completa (ou o último commit)
    shown = ", ".join(files[:5]) + (f" e mais {len(files) - 5}" if len(files) > 5 else "")
    since = "desde a última execução dele" if done else "e ele ainda não rodou nesta sessão"
    if docs_run:
        since += " com a validação completa (a última só rodou o check de docs, e mudou mais que docs)"
    return (f"Negado: isto exige o subagente {agent_line(agent)} depois da última mudança no "
            f"repositório, {since}" + (f" (mudou: {shown})" if shown else "") +
            f". Chame-o com a ferramenta Agent, subagent_type \"{agent.name}\", e tente de novo."
            + UNAVAILABLE)


def check_chained(repo_dir: str, project: Path, command: str, cwd: str) -> str | None:
    root = repo_root(repo_dir)
    if not root or root != repo_root(str(project)):
        return None
    before = change_before_commit(command, cwd)
    if not before:
        return None
    return (f"Negado: `{before}` vem antes do commit no mesmo comando e pode mudar arquivos depois "
            "da conferência do hook. Rode as mudanças antes, num comando separado, e o commit sozinho "
            "(git add, cd e comandos de leitura podem vir junto).")


def mode_post(data: dict, project: Path) -> dict | None:
    tool, tool_input = data.get("tool_name", ""), data.get("tool_input") or {}
    caller = data.get("agent_type") if data.get("agent_id") else None
    agents = {a.name: a for a in load_agents(project / ".claude" / "agents")} if caller else {}
    with State(data.get("session_id", "")) as st:
        calls = expand_calls(tool, tool_input)
        executed = "Executed on tabId:" in response_text(data.get("tool_response"))
        for name, item in calls:
            parts = browser_parts(name)
            if executed and name == tool and parts and parts[1] in ("navigate", "preview_start"):
                continue  # chamada única: a resposta diz em que aba rodou e com qual URL
            apply_tab_input(st.data, name, item)
        apply_tab_response(st.data, tool, data.get("tool_response"))
        owner = agents.get(caller or "")
        if owner and owner.antes_de:
            cwd = data.get("cwd") or str(project)
            hits = [h for r in owner.exclusivo for n, i in calls if (h := match_exclusive(r, n, i, cwd, st.data))]
            if hits:
                runs = st.data.setdefault("execucoes", {})
                run = runs.get(data["agent_id"])
                if not isinstance(run, dict):
                    run = runs[data["agent_id"]] = {}
                for hit in hits:
                    run[hit.escopo] = run.get(hit.escopo, 0) + 1
        st.save()
    return None


def mode_subagent(data: dict, project: Path) -> dict | None:
    agent_id, agent_type = data.get("agent_id"), data.get("agent_type")
    if not agent_id or not agent_type:
        return None
    agents = {a.name: a for a in load_agents(project / ".claude" / "agents")}
    owner = agents.get(agent_type)
    if not owner or not owner.antes_de:
        return None
    root = repo_root(data.get("cwd") or str(project))
    if not root:
        return None
    event = data.get("hook_event_name")
    with State(data.get("session_id", "")) as st:
        starts = st.data.setdefault("inicio", {})
        if event == "SubagentStart":
            starts[agent_id] = content_tree(root)
        elif event == "SubagentStop" and agent_id in starts:
            # Um subagente pode parar mais de uma vez (o app pede a entrega do relatório
            # depois da primeira parada); só uma parada válida consome o registro.
            start = starts[agent_id]
            run = st.data.setdefault("execucoes", {}).get(agent_id)
            run = run if isinstance(run, dict) else {}
            message = data.get("last_assistant_message")
            if not is_report(message):
                message = last_message(data.get("agent_transcript_path"))
            end = content_tree(root)
            ok = bool(any(run.values()) and start and start == end and is_report(message))
            if ok or start != end:
                starts.pop(agent_id, None)
                st.data["execucoes"].pop(agent_id, None)
            if ok:
                slot = "validado" if run.get("tudo") else "validado_docs"
                st.data.setdefault(slot, {})[f"{agent_type}|{root}"] = end
            log("validacoes", f"{agent_type} {root} runs={run} igual={start == end} "
                              f"relatorio={is_report(message)} ok={ok}")
        st.save()
    return None


def last_message(transcript: str | None) -> str | None:
    """Último relatório do subagente na transcrição: texto final ou a mensagem de uma
    ferramenta de entrega (o app desktop entrega o relatório por SubagentHandback)."""
    if not transcript or not os.path.exists(transcript):
        return None
    text = None
    with open(transcript, encoding="utf-8") as fh:
        for line in fh:
            try:
                msg = json.loads(line).get("message") or {}
            except ValueError:
                continue
            if msg.get("role") != "assistant" or not isinstance(msg.get("content"), list):
                continue
            for block in msg["content"]:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and block.get("text", "").strip():
                    text = block["text"]
                elif block.get("type") == "tool_use" and "Handback" in str(block.get("name")):
                    report = (block.get("input") or {}).get("message")
                    if isinstance(report, str):
                        text = report
    return text


def is_report(message: object) -> bool:
    return str(message or "").lstrip().startswith("RESULTADO:")


# --------------------------------------------------------------------------
# Comandos de apoio para a skill sincronizar-regras
# --------------------------------------------------------------------------


def mode_validate(agents_dir: Path) -> int:
    problems = 0
    for path in sorted(agents_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        try:
            load_agent(path)
            print(f"ok      {path.name}")
        except (GarantiaError, OSError) as exc:
            problems += 1
            print(f"ERRO    {path.name}: {exc}")
    return 1 if problems else 0


def matchers(agents_dir: Path) -> dict[str, str]:
    """Matchers do settings.json que cobrem todas as regras dos agentes."""
    browser = r"mcp__.*(Claude_Browser|claude-in-chrome)__.*"
    pre, post = set(), {browser}
    for agent in load_agents(agents_dir):
        for rule in agent.exclusivo + agent.antes_de:
            kind = rule["regra"]
            if kind in ("validacao", "commit"):
                pre.add("Bash")
                post.add("Bash")
            elif kind == "captura-local":
                pre.add(browser)
            elif kind == "dominios":
                pre.update({browser, "WebFetch"})
            elif kind == "padrao":
                pre.add(rule["ferramenta"].strip("^$"))
                post.add(rule["ferramenta"].strip("^$"))
    order = lambda items: "|".join(sorted(items))
    return {"pre": f"^({order(pre)})$" if pre else "", "post": f"^({order(post)})$"}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else ""
    if mode == "validar" and len(argv) > 2:
        return mode_validate(Path(argv[2]))
    if mode == "matcher" and len(argv) > 2:
        print(json.dumps(matchers(Path(argv[2]))))
        return 0
    if os.environ.get("SUBAGENTES") == "0":
        return 0
    handlers = {"prompt": mode_prompt, "pre": mode_pre, "post": mode_post, "subagente": mode_subagent}
    if mode not in handlers:
        return 0
    try:
        data = json.load(sys.stdin)
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")
        out = handlers[mode](data, project)
    except Exception as exc:  # qualquer erro libera a chamada
        log("erros", f"{mode}: {type(exc).__name__}: {exc}")
        return 0
    if out:
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
