import sys

import pytest

from xl_utils.shared import accounts


def _protect(data: bytes) -> bytes:
    return b"fake:" + data[::-1]


def _unprotect(blob: bytes) -> bytes:
    assert blob.startswith(b"fake:")
    return blob[5:][::-1]


@pytest.fixture
def store(tmp_path) -> accounts.AccountStore:
    return accounts.AccountStore(
        tmp_path,
        protector=_protect,
        unprotector=_unprotect,
    )


def _account(
    email: str = "ana@example.com",
    *,
    name: str = "Ana",
    token: str = "refresh-123",
) -> accounts.Account:
    return accounts.Account(
        email=email,
        name=name,
        refresh_token=token,
        scopes=("openid", "email"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id="client-id",
    )


def test_account_key_names_the_account_file(store: accounts.AccountStore) -> None:
    key = accounts.account_key(" Ana@Example.com ")

    assert key == accounts.account_key("ana@example.com")
    assert len(key) == 16
    assert store.path_for("ana@example.com").stem == key


def test_account_survives_a_round_trip(store: accounts.AccountStore) -> None:
    store.save(_account())

    loaded = store.get("ana@example.com")

    assert loaded == _account()


def test_list_returns_accounts_sorted_by_email(store: accounts.AccountStore) -> None:
    store.save(_account("zeca@example.com"))
    store.save(_account("ana@example.com"))

    assert [account.email for account in store.list()] == [
        "ana@example.com",
        "zeca@example.com",
    ]


def test_token_is_not_stored_in_plain_text(store: accounts.AccountStore) -> None:
    store.save(_account(token="segredo-do-refresh"))

    raw = store.path_for("ana@example.com").read_text(encoding="utf-8")

    assert "segredo-do-refresh" not in raw
    assert "token" in raw


def test_save_leaves_no_temporary_file(store: accounts.AccountStore) -> None:
    store.save(_account())

    assert list(store.accounts_dir.glob("*.tmp")) == []


def test_saving_the_same_email_replaces_the_file(
    store: accounts.AccountStore,
) -> None:
    store.save(_account(name="Antigo"))
    store.save(_account(name="Novo"))

    assert len(store.list()) == 1
    loaded = store.get("ana@example.com")
    assert loaded is not None
    assert loaded.name == "Novo"


def test_path_ignores_case_and_spaces(store: accounts.AccountStore) -> None:
    store.save(_account("Ana@Example.com"))

    assert store.get("ana@example.com") is not None
    assert store.get(" ana@example.com ") is not None


def test_active_account_round_trip(store: accounts.AccountStore) -> None:
    store.save(_account())

    store.set_active("ana@example.com")

    assert store.active() == "ana@example.com"


def test_active_is_none_without_a_file(store: accounts.AccountStore) -> None:
    assert store.active() is None


def test_active_rejects_an_unknown_account(store: accounts.AccountStore) -> None:
    with pytest.raises(accounts.AccountsError):
        store.set_active("ninguem@example.com")


def test_active_is_ignored_after_the_account_is_removed(
    store: accounts.AccountStore,
) -> None:
    store.save(_account())
    store.set_active("ana@example.com")

    store.remove("ana@example.com")

    assert store.active() is None


def test_remove_deletes_only_the_target_account(
    store: accounts.AccountStore,
) -> None:
    store.save(_account("ana@example.com"))
    store.save(_account("zeca@example.com"))

    store.remove("ana@example.com")

    assert [account.email for account in store.list()] == ["zeca@example.com"]


def test_clear_active_keeps_the_accounts(store: accounts.AccountStore) -> None:
    store.save(_account())
    store.set_active("ana@example.com")

    store.clear_active()

    assert store.active() is None
    assert len(store.list()) == 1


def test_corrupted_account_is_skipped(store: accounts.AccountStore) -> None:
    store.save(_account())
    broken = store.accounts_dir / "quebrado.json"
    broken.write_text("{", encoding="utf-8")

    assert [account.email for account in store.list()] == ["ana@example.com"]


def test_account_repr_hides_the_refresh_token() -> None:
    text = repr(_account(token="nao-pode-aparecer"))

    assert "nao-pode-aparecer" not in text
    assert "ana@example.com" in text


def test_account_without_email_is_rejected() -> None:
    with pytest.raises(accounts.AccountsError):
        accounts.Account(email="sem-arroba")


def test_default_root_follows_local_appdata(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert accounts.default_root() == tmp_path / "xl_utils" / "drive"


@pytest.mark.skipif(sys.platform != "win32", reason="DPAPI é exclusivo do Windows")
def test_dpapi_round_trip() -> None:
    blob = accounts.protect(b"refresh-token")

    assert blob != b"refresh-token"
    assert accounts.unprotect(blob) == b"refresh-token"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows tem DPAPI")
def test_dpapi_is_rejected_outside_windows() -> None:
    with pytest.raises(accounts.AccountsError):
        accounts.protect(b"x")


class _Vault:
    def __init__(self, *, fail_delete: bool = False) -> None:
        self.tokens: dict[str, str] = {}
        self.fail_delete = fail_delete
        self.locked = False

    def put(self, key: str, token: str) -> None:
        self.tokens[key] = token

    def get(self, key: str) -> str | None:
        if self.locked:
            raise accounts.VaultError("Chaveiro trancado: desbloqueie e tente de novo.")
        return self.tokens.get(key)

    def delete(self, key: str) -> None:
        if self.fail_delete:
            raise accounts.AccountsError("chaveiro trancado")
        self.tokens.pop(key, None)


def test_vault_keeps_the_token_out_of_the_file(tmp_path) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)

    store.save(_account(token="refresh-secreto"))

    raw = store.path_for("ana@example.com").read_text(encoding="utf-8")
    assert "refresh-secreto" not in raw
    assert '"vault": "keyring"' in raw
    assert '"token"' not in raw
    assert list(vault.tokens.values()) == ["refresh-secreto"]
    assert store.get("ana@example.com") == _account(token="refresh-secreto")


def test_vault_key_is_the_file_hash_not_the_email(tmp_path) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)

    store.save(_account())

    assert list(vault.tokens) == [store.path_for("ana@example.com").stem]


def test_remove_deletes_the_token_from_the_vault(tmp_path) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)
    store.save(_account("ana@example.com"))
    store.save(_account("zeca@example.com"))

    store.remove("ana@example.com")

    assert [account.email for account in store.list()] == ["zeca@example.com"]
    assert list(vault.tokens) == [store.path_for("zeca@example.com").stem]


def test_missing_vault_token_skips_the_account(tmp_path) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)
    store.save(_account())
    vault.tokens.clear()

    assert store.list() == []


def test_locked_vault_reaches_the_caller_instead_of_hiding_accounts(
    tmp_path,
) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)
    store.save(_account())
    vault.locked = True

    with pytest.raises(accounts.VaultError, match="Chaveiro trancado"):
        store.list()

    # Nada foi apagado: destrancado, a conta volta.
    vault.locked = False
    assert [account.email for account in store.list()] == ["ana@example.com"]


def test_corrupted_file_is_still_skipped_with_a_vault(tmp_path) -> None:
    vault = _Vault()
    store = accounts.AccountStore(tmp_path, vault=vault)
    store.save(_account())
    (store.accounts_dir / "quebrado.json").write_text("{", encoding="utf-8")

    assert [account.email for account in store.list()] == ["ana@example.com"]


def test_keyring_failure_is_a_vault_error(monkeypatch) -> None:
    keyring = pytest.importorskip("keyring")
    errors = pytest.importorskip("keyring.errors")
    monkeypatch.undo()

    def locked(*_args: str) -> None:
        raise errors.KeyringLocked("refresh-secreto")

    monkeypatch.setattr(keyring, "get_password", locked)

    with pytest.raises(accounts.VaultError):
        accounts.KeyringVault().get("chave")


def test_failed_vault_delete_still_removes_the_file(tmp_path) -> None:
    store = accounts.AccountStore(tmp_path, vault=_Vault(fail_delete=True))
    store.save(_account())

    with pytest.raises(accounts.AccountsError):
        store.remove("ana@example.com")

    assert store.list() == []


@pytest.mark.skipif(sys.platform == "win32", reason="Windows usa DPAPI")
def test_default_store_uses_the_keyring_outside_windows(tmp_path) -> None:
    store = accounts.AccountStore(tmp_path)

    store.save(_account())

    assert store.get("ana@example.com") == _account()


def test_keyring_errors_hide_the_backend_message(monkeypatch) -> None:
    keyring = pytest.importorskip("keyring")
    errors = pytest.importorskip("keyring.errors")

    # O conftest troca o chaveiro por um em memória; aqui vale a classe real.
    monkeypatch.undo()

    def boom(*_args: str) -> None:
        raise errors.KeyringLocked("refresh-secreto")

    monkeypatch.setattr(keyring, "set_password", boom)

    with pytest.raises(accounts.AccountsError) as caught:
        accounts.KeyringVault().put("chave", "refresh-secreto")

    assert "refresh-secreto" not in str(caught.value)
    assert "KeyringLocked" in str(caught.value)
