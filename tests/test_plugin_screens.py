"""Telas de plugin: validação do que o plugin pede e do que o host devolve."""

from __future__ import annotations

import pandas as pd
import pytest

from xl_utils.core.plugins.errors import PluginError
from xl_utils.core.plugins.screens import (
    Column,
    FormAnswer,
    FormField,
    FormScreen,
    Group,
    GroupDecision,
    GroupsAnswer,
    GroupsScreen,
    ReviewAnswer,
    ReviewScreen,
    check_answer,
)

SECRET = "Fulana de Tal"

FORM = FormScreen(
    "Prioridade",
    (
        FormField("uma", "Coluna", "choice", choices=("Nome", "Data")),
        FormField(
            "varias", "Colunas", "choice", choices=("Nome", "Data"), multiple=True
        ),
        FormField("limite", "Limite", "int", default=3),
    ),
)
REVIEW = ReviewScreen(
    "Revisão",
    (
        Column("original", "Original"),
        Column("nome", "Sugerido", editable=True),
        Column("aceitar", "Aceitar", "bool", editable=True),
    ),
    (
        {"original": SECRET, "nome": "Fulana", "aceitar": False},
        {"original": pd.NA, "nome": "", "aceitar": False},
    ),
)
GROUPS = GroupsScreen(
    "Duplicatas",
    (Column("nome", "Nome"),),
    (Group(({"nome": SECRET}, {"nome": "b"}, {"nome": "c"})),),
)


def form_answer(**changes: object) -> FormAnswer:
    values = {"uma": "Nome", "varias": ["Nome", "Data"], "limite": 1} | changes
    return FormAnswer(values)


def review_answer(**changes: object) -> ReviewAnswer:
    rows = [dict(row) for row in REVIEW.rows]
    rows[0].update(changes)
    return ReviewAnswer(tuple(rows))


def test_valid_answers_pass() -> None:
    check_answer(FORM, form_answer())
    check_answer(REVIEW, review_answer(nome="Outra", aceitar=True))
    check_answer(GROUPS, GroupsAnswer((GroupDecision(True, (0, 2)),)))
    check_answer(GROUPS, GroupsAnswer((GroupDecision(False, ()),)))


@pytest.mark.parametrize(
    ("screen", "answer"),
    [
        (FORM, form_answer(uma="Outra")),
        (FORM, form_answer(uma=("Nome",))),
        (FORM, form_answer(varias=[])),
        (FORM, form_answer(varias=["Nome", "Nome"])),
        (FORM, form_answer(limite=True)),
        (FORM, FormAnswer({"uma": "Nome"})),
        (REVIEW, review_answer(original="trocado")),
        (REVIEW, review_answer(aceitar="sim")),
        (REVIEW, ReviewAnswer(REVIEW.rows[:1])),
        (GROUPS, GroupsAnswer((GroupDecision(True, (0,)),))),
        (GROUPS, GroupsAnswer((GroupDecision(False, (3,)),))),
        (GROUPS, GroupsAnswer(())),
        (GROUPS, form_answer()),
    ],
)
def test_bad_answers_fail_without_quoting_cells(screen, answer) -> None:
    with pytest.raises(PluginError) as error:
        check_answer(screen, answer)
    assert error.value.code == "answer_invalid"
    assert SECRET not in str(error.value)


@pytest.mark.parametrize(
    "build",
    [
        lambda: FormScreen("t", ()),
        lambda: FormScreen("t", (FormField("a", "A"), FormField("a", "B"))),
        lambda: FormField("a", "A", "choice"),
        lambda: FormField("a", "A", multiple=True),
        lambda: FormField("a", "A", "int", default="1"),
        lambda: ReviewScreen("t", (Column("a", "A"),), ({"b": SECRET},)),
        lambda: ReviewScreen("t", (Column("a", "A", "bool", True),), ({"a": SECRET},)),
        lambda: GroupsScreen("t", (Column("a", "A"),), (Group(({"a": SECRET},)),)),
    ],
)
def test_bad_screens_fail_without_quoting_cells(build) -> None:
    with pytest.raises(PluginError) as error:
        build()
    assert error.value.code == "screen_invalid"
    assert SECRET not in str(error.value)


def test_rows_are_copied_and_hidden_from_repr() -> None:
    source = {"a": SECRET}
    screen = ReviewScreen("t", (Column("a", "A"),), (source,))
    source["a"] = "outro"
    assert screen.rows[0]["a"] == SECRET
    for item in (screen, GROUPS, ReviewAnswer(screen.rows)):
        assert SECRET not in repr(item)


ACTION = Column("acao", "Ação", "choice", editable=True, choices=("Aceitar", "Rever"))


def test_review_accepts_pending_on_an_editable_choice() -> None:
    review = ReviewScreen(
        "R", (ACTION,), ({"acao": "Rever"},), pending=("acao", "Rever")
    )
    assert review.pending == ("acao", "Rever")


@pytest.mark.parametrize(
    "pending",
    [("outra", "Rever"), ("acao", SECRET), ("nome", "a"), ("lida", "a"), ("acao",)],
)
def test_review_rejects_bad_pending_without_quoting_it(pending: tuple) -> None:
    columns = (
        ACTION,
        Column("nome", "Nome", editable=True),
        Column("lida", "Lida", "choice", choices=("a",)),
    )
    with pytest.raises(PluginError) as caught:
        ReviewScreen("R", columns, (), pending=pending)
    assert caught.value.code == "screen_invalid"
    assert SECRET not in str(caught.value)
