import pytest

from xl_utils.core.plugins.groups import GroupsState
from xl_utils.core.plugins.screens import (
    Column,
    Group,
    GroupDecision,
    GroupsScreen,
    check_answer,
)


def make_screen() -> GroupsScreen:
    def rows(*names: str) -> tuple[dict[str, str], ...]:
        return tuple({"nome": name} for name in names)

    return GroupsScreen(
        "Grupos",
        (Column("nome", "Nome"),),
        (
            Group(rows("Ana", "ana", "ANA")),
            Group(rows("Bia", "bia"), merge=False),
        ),
    )


def answered(state: GroupsState, screen: GroupsScreen) -> list[GroupDecision]:
    answer = state.answer()
    check_answer(screen, answer)
    return list(answer.decisions)


def test_starts_with_the_plugin_suggestion() -> None:
    screen = make_screen()
    state = GroupsState(screen)

    assert state.merge_count == 1
    assert not state.has_edits
    assert answered(state, screen) == [
        GroupDecision(True, (0, 1, 2)),
        GroupDecision(False, (0, 1)),
    ]


def test_removed_row_leaves_the_answer_in_order() -> None:
    screen = make_screen()
    state = GroupsState(screen)

    state.set_removed(0, 1, True)

    assert state.is_removed(0, 1)
    assert state.merges(0)
    assert state.has_edits
    assert answered(state, screen)[0] == GroupDecision(True, (0, 2))


def test_group_with_one_row_cannot_merge_and_is_not_rechecked() -> None:
    screen = make_screen()
    state = GroupsState(screen)

    state.set_removed(0, 0, True)
    state.set_removed(0, 2, True)
    state.set_merge(0, True)

    assert not state.can_merge(0)
    assert answered(state, screen)[0] == GroupDecision(False, (1,))

    state.set_removed(0, 2, False)
    assert state.can_merge(0)
    assert not state.merges(0)


def test_undoing_everything_clears_the_edits() -> None:
    state = GroupsState(make_screen())

    state.set_merge(1, True)
    state.set_removed(0, 0, True)
    assert state.has_edits

    state.set_merge(1, False)
    state.set_removed(0, 0, False)
    assert not state.has_edits


def test_row_outside_the_group_is_refused() -> None:
    state = GroupsState(make_screen())

    with pytest.raises(ValueError, match="fora do grupo"):
        state.set_removed(1, 2, True)
