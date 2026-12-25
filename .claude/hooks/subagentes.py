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
NPM_MANAGERS = ("npm", "pnpm", "yarn", "bun")
NPM_VALIDATION = {"test", "t", "lint", "typecheck", "docs:check", "check", "doctor", "code:report"}
SCRIPT_VALIDATION = {"check_docs.py", "check-docs.mjs"}
# Opções que só informam ou corrigem: o comando não valida nada.
INFO_OPTS = {"--help", "--version", "--collect-only", "--co"}
FIX_OPTS = {"--fix", "--write"}
FIX_BODY_RE = re.compile(r"(?<![\w-])--(?:fix|write|apply)(?![\w-])")
# Opções do pytest cujo valor é um caminho e não um alvo.
PYTEST_VALUE_OPTS = {"--tb", "-n", "--maxfail", "-W", "-c", "-o", "-p", "--junitxml", "--cov", "--rootdir", "--basetemp", "--confcutdir"}
# Comandos declarados pelo projeto, na seção Comandos do AGENTS.md (ou do CLAUDE.md).
SECTION_RE = re.compile(r"^(#{2,6})\s+(?:comandos|commands)\b", re.I)
LABEL_RE = re.compile(r"\b(?:lint|tipos|types?|typecheck|test(?:e|es|s)?|docs|arquitetura|check|valida\w*)\b", re.I)
ONE_WORD_COMMANDS = {"pytest", "pyright", "basedpyright", "mypy", "tox", "nox", "phpunit"}
PLACEHOLDER_RE = re.compile(r"<([^<>]+)>")  # <pacote>, <arquivo>
PLACEHOLDER = "@@"
# Opções que rodam só parte dos testes (ou só mostram ajuda).
NARROW_RE = re.compile(
    r"^(?:-h$|--lf$|--last-failed|--sw$|--stepwise|--ignore|--deselect|-run(?:=|$)|--run=|--filter|--tests$"
    r"|--changed|--onlyChanged|--findRelatedTests|--shard|--testNamePattern|--testPathPattern|-Dtest=)")
# Por programa: rodam só parte dos testes ou enfraquecem o lint.
NARROW_BY_PROGRAM = {"pytest": r"^-[km]", "py.test": r"^-[km]", "jest": r"^-t", "vitest": r"^-t",
                     "ruff": r"^(?:-e$|--(?:exit-zero|select|extend-ignore|exclude|extend-exclude"
                             r"|per-file-ignores|extend-per-file-ignores)(?:=|$))",
                     "eslint": r"^--(?:rule|suppress-all|suppress-rule)(?:=|$)",
                     "biome": r"^--(?:only|skip)(?:=|$)",
                     "golangci-lint": r"^(?:-n$|-D|--(?:issues-exit-code|new(?:-[\w-]+)?|disable(?:-all)?|default|enable-only)(?:=|$))",
                     "cargo": r"^(?:-A|--(?:allow|cap-lints|no-run|exclude|skip|lib|bins|doc)(?:=|$))",
                     "go": r"^--?(?:short|skip)(?:=|$)",
                     **{m: r"^-D(?:skipTests|maven\.test\.skip)(?!=false)" for m in ("mvn", "mvnw")},
                     **{g: r"^(?:-x$|--exclude-task(?:=|$))" for g in ("gradle", "gradlew")},
                     **{m: r"^(?:-t$|--(?:exit-zero|select|extend-ignore|rule|suppress-all|suppress-rule|only|skip|short)(?:=|$))"
                        for m in ("npm", "pnpm", "yarn", "bun")}}
# Declarações que não validam: formatam, sobem servidor ou ficam observando.
ARGUMENT_HINT_RE = re.compile(r"\[[^\]]*\]|(?<=\s)\.\.\.(?=\s|$)")  # [arquivo], ...
MUTATING_SCRIPT_RE = re.compile(r"(?:^|[:_-])(?:fix|format|fmt|write|dev|watch|serve|start)(?:$|[:_-])")
QUIET_OPTS = {"-q", "-v", "-vv", "--quiet", "--verbose", "--"}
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
    tools: list[str] = field(default_factory=list)

    def rules(self, kind: str) -> bool:
        return any(r["regra"] == kind for r in self.exclusivo)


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
    if "tambem" in rule:
        names = rule["tambem"]
        if kind != "padrao" or part != "exclusivo":
            raise GarantiaError("'tambem' só vale em regra 'padrao' de 'exclusivo'")
        if not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names):
            raise GarantiaError("'tambem' precisa de uma lista de nomes de agentes")


def load_agent(path: Path) -> Agent:
    """Lê um agente; levanta GarantiaError se o campo estiver ausente ou inválido."""
    meta = read_frontmatter(path.read_text(encoding="utf-8"))
    name = meta.get("name") or ""
    if not name or "description" not in meta:
        raise GarantiaError("sem name ou description")
    if "garantia" not in meta:
        raise GarantiaError("sem o campo garantia (use garantia: '{}' se não houver)")
    exclusivo, antes_de = parse_garantia(meta["garantia"])
    tools = [t for t in re.split(r"[\s,\[\]\"']+", str(meta.get("tools") or "")) if t]
    return Agent(name, meta["description"], exclusivo, antes_de, tools)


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


def narrows(name: str, arg: str) -> bool:
    """A opção restringe o que o programa roda."""
    extra = NARROW_BY_PROGRAM.get(name)
    return bool(NARROW_RE.match(arg) or extra and re.match(extra, arg))


def mutates(prog: Program) -> bool:
    """O comando formata, sobe servidor ou observa: não é para o verificador rodar."""
    args = set(prog.args)
    sub = prog.args[0] if prog.args else ""
    if prog.name == "cargo" and sub == "fmt":
        return "--check" not in args
    if prog.name == "ruff" and sub == "format":
        return not {"--check", "--diff"} & args
    if prog.name == "gofmt":
        return "-l" not in args and "-d" not in args
    if prog.name == "prettier":
        return not {"--check", "-c", "-l", "--list-different"} & args
    if prog.name == "dotnet" and sub == "format":
        return "--verify-no-changes" not in args
    if prog.name in NPM_MANAGERS:
        script = npm_script(prog.name, prog.args) or ""
        return "check" not in script and bool(MUTATING_SCRIPT_RE.search(script))
    return False


def classify_validation(prog: Program) -> str | None:
    """Lista de reserva: a descrição do validador, ou None se não for (ou se for direcionado)."""
    name, args = prog.name, prog.args
    if (INFO_OPTS | FIX_OPTS) & set(args) or any(narrows(name, a) for a in args):
        return None
    positional = [a for a in args if not a.startswith("-")]
    if name in ("pytest", "py.test"):
        targeted = any("::" in a for a in args) or "-k" in args or "--lf" in args or "--last-failed" in args
        targets = [a.rstrip("/") for i, a in enumerate(args)
                   if not a.startswith("-") and (i == 0 or args[i - 1] not in PYTEST_VALUE_OPTS)]
        targeted = targeted or any(TEST_FILE_RE.search(a) or ("/" in a and a not in (".", "./")) for a in targets)
        return None if targeted else "a bateria de testes (pytest)"
    if name == "unittest":
        if not positional or positional[0] == "discover":
            return "a bateria de testes (unittest)"
        return None
    if name in ("jest", "vitest"):
        targeted = "-t" in args or any(a.startswith("--testNamePattern") for a in args)
        targeted = targeted or any(TEST_FILE_RE.search(a) or "/" in a for a in positional if a != "run")
        return None if targeted else f"a bateria de testes ({name})"
    if name == "ruff" and args[:1] == ["check"]:
        return None if file_targets(args[1:]) else "o lint (ruff check)"
    if name == "ruff" and args[:1] == ["format"] and "--check" in args:
        return None if file_targets(args[1:]) else "a checagem de formato (ruff format --check)"
    if name == "biome" and args[:1] and args[0] in ("check", "ci", "lint"):
        if "--apply" in args or file_targets(args[1:]):
            return None
        return f"o lint (biome {args[0]})"
    if name == "eslint":
        return None if file_targets(args) else "o lint (eslint)"
    if name in ("tsc", "vue-tsc"):
        return None if {"--init", "-v"} & set(args) else "o typecheck (tsc)"
    if name in ("mypy", "pyright", "basedpyright"):
        return None if file_targets(args) else f"o typecheck ({name})"
    if name in NPM_MANAGERS:
        script = npm_script(name, args)
        if script in NPM_VALIDATION:
            extra = args[args.index("--") + 1 :] if "--" in args else []
            if script in ("test", "t") and file_targets(extra):
                return None
            return f"o script de validação ({name} {script})"
        return None
    if name in SCRIPT_VALIDATION:
        return f"o check do projeto ({name})"
    if name == "make" and args[:1] and args[0] in ("test", "check", "lint"):
        return f"o alvo de validação (make {args[0]})"
    return classify_other_stacks(name, args, positional)


def classify_other_stacks(name: str, args: list[str], positional: list[str]) -> str | None:
    """Rust, Go, Java, C# e PHP."""
    sub = positional[0] if positional else ""
    label = f"a validação do projeto ({name} {sub})".replace(" )", ")")
    if name == "cargo":
        if sub in ("test", "nextest"):
            rest = [a for a in positional[1:] if a != "run"]
            directed = rest or {"-p", "--package", "--test", "--bin", "--example"} & set(args)
            return None if directed else label
        if sub == "fmt":
            return label if "--check" in args else None
        return label if sub in ("clippy", "check") else None
    if name == "go":
        if sub not in ("test", "vet") or "-run" in args:
            return None
        return label if all(a == "./..." for a in positional[1:]) else None
    if name == "golangci-lint":
        return label if sub == "run" else None
    if name in ("mvn", "mvnw"):
        directed = any(a.startswith("-Dtest=") for a in args)
        return label if {"test", "verify"} & set(positional) and not directed else None
    if name in ("gradle", "gradlew"):
        return label if {"test", "check"} & set(positional) and "--tests" not in args else None
    if name == "dotnet":
        if sub == "test":
            return None if "--filter" in args or len(positional) > 2 else label
        return label if sub == "format" and "--verify-no-changes" in args else None
    if name == "composer":
        script = positional[1] if sub in ("run", "run-script") and len(positional) > 1 else sub
        return f"a validação do projeto (composer {script})" if script in ("test", "lint", "check") else None
    if name == "phpunit":
        directed = "--filter" in args or any(a.endswith(".php") for a in positional)
        return None if directed else "a bateria de testes (phpunit)"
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


def script_fixes(prog: Program, cwd: str) -> bool:
    """O script do package.json ou o alvo do Makefile corrige arquivos."""
    try:
        if prog.name in NPM_MANAGERS:
            script = npm_script(prog.name, prog.args)
            package = json.loads(Path(cwd, "package.json").read_text(encoding="utf-8"))
            return bool(FIX_BODY_RE.search(str((package.get("scripts") or {}).get(script) or "")))
        if prog.name == "make" and prog.args:
            text = Path(cwd, "Makefile").read_text(encoding="utf-8")
            recipe = re.search(rf"^{re.escape(prog.args[0])}\s*:.*\n((?:\t.*\n?)*)", text, re.M)
            return bool(recipe and FIX_BODY_RE.search(recipe.group(1)))
    except (OSError, ValueError, AttributeError):
        pass
    return False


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


def without_redirects(words: list[str]) -> list[str]:
    out, skip = [], False
    for word in words:
        if skip:
            skip = False
        elif re.fullmatch(r"&?[<>]{1,3}[&|]?", word):
            if out and out[-1].isdigit():
                out.pop()  # o "2" de 2>&1
            skip = True
        else:
            out.append(word)
    return out


def signature(prog: Program) -> tuple[list[str], set[str]]:
    """(alvos, opções) de um comando, para comparar com o declarado."""
    args = prog.args
    if prog.name in NPM_MANAGERS and args[:1] in (["run"], ["run-script"]):
        args = args[1:]
    elif prog.name in NPM_MANAGERS and args[:1] == ["t"]:
        args = ["test", *args[1:]]
    if prog.name in ("pytest", "py.test"):  # o valor da opção não é alvo
        args = [a for i, a in enumerate(args)
                if a.startswith("-") or i == 0 or args[i - 1] not in PYTEST_VALUE_OPTS]
    targets = sorted(a.rstrip("/") or "/" for a in args if not a.startswith("-"))
    return targets, {a for a in args if a.startswith("-") and a not in QUIET_OPTS}


def relative_dir(cwd: str, root: str) -> str:
    return os.path.relpath(os.path.realpath(cwd), os.path.realpath(root))


@dataclass
class Declared:
    """Um comando de validação declarado pelo projeto."""

    key: str
    name: str
    targets: list[str]
    options: set[str]
    rel: str
    optional: bool  # tem <...>: é exclusivo, mas não é obrigatório
    docs: bool

    def matches(self, prog: Program, rel: str) -> bool:
        if prog.name != self.name or rel != self.rel or (INFO_OPTS | FIX_OPTS) & set(prog.args):
            return False
        targets, options = signature(prog)
        if not self.options <= options:
            return False
        if any(narrows(prog.name, o) for o in options - self.options):
            return False  # opção a mais que roda só parte
        fixed = [t for t in self.targets if PLACEHOLDER not in t]
        if not self.optional:
            return targets == fixed
        extra = list(targets)
        for target in fixed:
            if target not in extra:
                return False
            extra.remove(target)
        return not any(TEST_FILE_RE.search(t) or "::" in t for t in extra)


def command_section(text: str) -> list[str]:
    lines, level, fenced = [], 0, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            heading = SECTION_RE.match(line)
            if heading:
                level = len(heading.group(1))
                continue
            if level and len(line) - len(line.lstrip("#")) <= level:
                break
        if level:
            lines.append(line)
    return lines


def command_entries(lines: list[str]):
    """Gera (rótulo, trecho de comando, veio de bloco de código)."""
    fenced, column = False, None
    for line in lines:
        text = line.strip()
        if text.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            if text and not text.startswith("#"):
                command, _, comment = text.removeprefix("$ ").partition(" #")
                yield comment, command, True
            continue
        if not text.startswith("|"):
            column = None
        if text.startswith("|"):
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", text.strip("|"))]
            if column is None:  # cabeçalho
                column = next((i for i, c in enumerate(cells) if re.search(r"comando|command", c, re.I)), 1)
            elif column < len(cells) and not re.fullmatch(r":?-+:?", cells[0]):
                label = " ".join(c for i, c in enumerate(cells) if i < column)
                for span in re.findall(r"`([^`]+)`", cells[column]):
                    yield label, span, False
        elif re.match(r"(?:[-*+]|\d+\.)\s", text):
            outside = re.split(r"`[^`]*`", text[2:])
            label = outside[0] if re.search(r"\w", outside[0]) else " ".join(outside)
            for span in re.findall(r"`([^`]+)`", text):
                yield label, span, False


def declared_validations(root: str) -> list[Declared]:
    """Os comandos de validação que o projeto declara; lista vazia se não houver."""
    lines: list[str] = []
    for name in ("AGENTS.md", "CLAUDE.md"):
        try:
            lines = command_section(Path(root, name).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if lines:
            break
    found: dict[str, Declared] = {}
    for label, span, fenced in command_entries(lines):
        # Sem isto o < > seria lido como redirecionamento.
        marked = PLACEHOLDER_RE.sub(lambda m: PLACEHOLDER + m.group(1).replace(" ", "_"),
                                    ARGUMENT_HINT_RE.sub("", span))
        for words, here in walk_commands(marked, root):
            words = without_redirects(words)
            if not words or words[0].startswith("-") or words[0].endswith("/"):
                continue
            if len(words) < 2 and words[0] not in ONE_WORD_COMMANDS:
                continue
            prog = program_of(words)
            if not prog or (INFO_OPTS | FIX_OPTS) & set(prog.args) or mutates(prog):
                continue
            wanted = bool(LABEL_RE.search(label)) or "--check" in words
            if fenced:
                wanted = wanted or classify_validation(prog) is not None
            if not wanted:
                continue
            targets, options = signature(prog)
            rel = relative_dir(here, root)
            shown = re.sub(PLACEHOLDER + r"([^\s/]+)", r"<\1>", " ".join(words))
            key = shown if rel == "." else f"cd {rel} && {shown}"
            docs = is_docs_check(prog) or bool(re.search(r"\bdocs\b", label, re.I))
            optional = PLACEHOLDER in " ".join(words)
            found[key] = Declared(key, prog.name, targets, options, rel, optional, docs)
    return list(found.values())


def is_docs_check(prog: Program) -> bool:
    if prog.name in DOCS_SCRIPTS:
        return True
    return prog.name in NPM_MANAGERS and npm_script(prog.name, prog.args) in DOCS_NPM


@dataclass
class Found:
    what: str
    docs: bool  # só check de docs
    keys: list[str]  # comandos declarados que este cobre
    free: bool  # conta como validação, mas fica livre na conversa (o script corrige)


def validations_in(command: str, cwd: str, root: str | None = None,
                   declared: list[Declared] | None = None) -> list[Found]:
    """Validadores do comando."""
    found = []
    for words, here in walk_commands(command, cwd):
        prog = program_of(without_redirects(words))
        if not prog:
            continue
        rel = relative_dir(here, root) if root else "."
        matched = [d for d in declared or [] if d.matches(prog, rel)]
        what = classify_validation(prog)
        if what and rel != "." and not rel.startswith("..") and not matched:
            what = None  # rodado numa subpasta: é parcial
        if matched:
            what = what or f"um comando de validação do projeto ({matched[0].key})"
        if what:
            docs = is_docs_check(prog) or bool(matched) and all(d.docs for d in matched)
            found.append(Found(what, docs, [d.key for d in matched], script_fixes(prog, here)))
    return found


def validation_in(command: str, cwd: str, root: str | None = None,
                  declared: list[Declared] | None = None) -> str | None:
    """O validador exclusivo do comando, ou None."""
    found = validations_in(command, cwd, root, declared)
    return next((f.what for f in found if not f.free), None)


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
    chaves: list[str] = field(default_factory=list)  # comandos declarados cobertos
    livre: bool = False  # conta para o agente, mas não é negado fora dele


def match_exclusive(rule: dict, tool: str, tool_input: dict, cwd: str, state: dict,
                    root: str | None = None) -> Hit | None:
    kind = rule["regra"]
    if kind == "validacao" and tool == "Bash":
        declared = declared_validations(root) if root else []
        found = validations_in(str(tool_input.get("command", "")), cwd, root, declared)
        if found:
            what = next((f.what for f in found if not f.free), found[0].what)
            return Hit(what, "Rode antes o formatador e o lint com correção do projeto; depois passe os comandos ou peça 'os do AGENTS.md'. Um teste específico "
                                    "(arquivo, ::nome ou -k) pode rodar aqui.",
                       "docs" if all(f.docs for f in found) else "tudo",
                       [k for f in found for k in f.keys], all(f.free for f in found))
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


def cannot_capture(agent: Agent, rule: dict, tool: str) -> bool:
    """O dono da captura não tem ferramenta do navegador usado: negar não teria saída."""
    parts = browser_parts(tool)
    if rule["regra"] != "captura-local" or not parts or not agent.tools:
        return False
    server = parts[0]
    if "claude-in-chrome" not in server and "remote-devices" not in server:
        return False
    return not any(t.startswith(server.rstrip("_")) for t in agent.tools)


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
    root = repo_root(str(project)) or str(project)
    warning = None
    with State(data.get("session_id", "")) as st:
        state = st.data
        if caller is None and state.get("direto"):
            log("liberadas", f"#direto {tool}")
            return None
        sim = json.loads(json.dumps(state))  # cópia para simular o lote
        for name, item in expand_calls(tool, tool_input):
            for agent in agents:
                for rule in agent.exclusivo:
                    if cannot_capture(agent, rule, name):
                        continue
                    hit = match_exclusive(rule, name, item, cwd, sim, root)
                    if hit and not hit.livre and caller not in (agent.name, *rule.get("tambem", ())):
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
                        warning = warning or no_command_warning(agent, repo_dir, project, state)
            apply_tab_input(sim, name, item)
    return {"systemMessage": warning} if warning else None


def no_command_warning(agent: Agent, repo_dir: str, project: Path, state: dict) -> str | None:
    """Aviso quando a chamada passa só com o relatório, sem nenhum comando reconhecido."""
    root = repo_root(repo_dir)
    if not root or root != repo_root(str(project)):
        return None
    tree = content_tree(root)
    declared = required_of(agent, root)
    if declared and all(d.docs for d in declared):
        if tree and not only_docs(changed_files(root, None, tree)) and tree != head_tree(root):
            return ("O projeto só declara check de documentação: o código deste commit não foi validado. "
                    "Quando houver lint ou testes, declare-os na seção “Comandos” do AGENTS.md.")
        return None
    passed = state.get("sem_comando", {}).get(f"{agent.name}|{root}")
    if not passed or passed != tree:
        return None
    return (f"O `{agent.name}` deu verde sem nenhum comando de validação reconhecido. Declare os "
            "comandos do projeto na seção “Comandos” do AGENTS.md para o commit conferi-los.")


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
    declared = required_of(agent, root)
    if not declared and state.get("sem_comando", {}).get(key) == current:
        return None  # projeto sem comando declarado nem conhecido: passa, com aviso
    files = changed_files(root, done, current)
    docs_run = state.get("validado_docs", {}).get(key) == current
    if docs_run and (only_docs(files) or only_docs(changed_files(root, None, current))):
        return None  # só documentação mudou desde a última validação completa (ou o último commit)
    shown = ", ".join(files[:5]) + (f" e mais {len(files) - 5}" if len(files) > 5 else "")
    since = "desde a última execução dele" if done else "e ele ainda não rodou nesta sessão"
    if docs_run:
        since += " com a validação completa (a última só rodou o check de docs, e mudou mais que docs)"
        if not required_of(agent, root):
            since += "; declare os comandos do projeto na seção “Comandos” do AGENTS.md"
    coverage = state.get("cobertura", {}).get(key) or {}
    covered = set(coverage.get("chaves", [])) if coverage.get("arvore") == current else set()
    if covered:
        since = "e a execução dele não cobriu todos os comandos"
    docs_only = only_docs(changed_files(root, None, current))
    needed = [d.key for d in declared if d.docs or not docs_only] or [d.key for d in declared]
    missing = [k for k in needed if k not in covered]
    if missing:
        since += "; faltam: " + ", ".join(f"`{k}`" for k in missing)
    return (f"Negado: isto exige o subagente {agent_line(agent)} depois da última mudança no "
            f"repositório, {since}" + (f" (mudou: {shown})" if shown else "") +
            f". Chame-o com a ferramenta Agent, subagent_type \"{agent.name}\", e tente de novo."
            + UNAVAILABLE)


def required_of(agent: Agent, root: str) -> list[Declared]:
    """Comandos declarados que o agente de validação precisa rodar."""
    if not agent.rules("validacao"):
        return []
    return [d for d in declared_validations(root) if not d.optional]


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
    root = repo_root(str(project)) or str(project)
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
            hits = [h for r in owner.exclusivo for n, i in calls if (h := match_exclusive(r, n, i, cwd, st.data, root))]
            if hits:
                runs = st.data.setdefault("execucoes", {})
                run = runs.get(data["agent_id"])
                if not isinstance(run, dict):
                    run = runs[data["agent_id"]] = {}
                for hit in hits:
                    run[hit.escopo] = run.get(hit.escopo, 0) + 1
                    if hit.chaves:
                        run["chaves"] = sorted({*run.get("chaves", []), *hit.chaves})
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
            same = bool(start and start == end)
            ok = same and is_green(message) and record_green(st.data, owner, root, end, run)
            if same and is_report(message) and not is_green(message):
                forget_green(st.data, f"{agent_type}|{root}", end)
            if ok or start != end or (same and is_report(message)):
                starts.pop(agent_id, None)
                st.data["execucoes"].pop(agent_id, None)
            log("validacoes", f"{agent_type} {root} runs={run} igual={start == end} "
                              f"relatorio={is_report(message)} ok={ok}")
        st.save()
    return None


def record_green(state: dict, agent: Agent, root: str, tree: str, run: dict) -> bool:
    """Registra o que o relatório verde libera; devolve False se não liberar nada."""
    key = f"{agent.name}|{root}"
    declared = required_of(agent, root)
    if declared:
        coverage = state.get("cobertura", {}).get(key) or {}
        covered = set(coverage.get("chaves", [])) if coverage.get("arvore") == tree else set()
        covered |= set(run.get("chaves", []))
        state.setdefault("cobertura", {})[key] = {"arvore": tree, "chaves": sorted(covered)}
        docs = {d.key for d in declared if d.docs}
        if {d.key for d in declared} <= covered:
            state.setdefault("validado", {})[key] = tree
        elif docs and docs <= covered:
            state.setdefault("validado_docs", {})[key] = tree
        else:
            return False
    elif run.get("tudo") or run.get("docs"):
        state.setdefault("validado" if run.get("tudo") else "validado_docs", {})[key] = tree
    elif agent.rules("validacao"):
        state.setdefault("sem_comando", {})[key] = tree
    else:
        return False
    return True


def forget_green(state: dict, key: str, tree: str) -> None:
    """Relatório vermelho ou incompleto apaga o verde anterior da mesma árvore."""
    for slot in ("validado", "validado_docs", "sem_comando"):
        if state.get(slot, {}).get(key) == tree:
            del state[slot][key]
    if state.get("cobertura", {}).get(key, {}).get("arvore") == tree:
        del state["cobertura"][key]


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


def is_green(message: object) -> bool:
    return str(message or "").strip().split("\n")[0].rstrip() == "RESULTADO: verde"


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
