import pytest

from xl_utils.core.plugins.groups import GroupsState, Segment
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


def many_screen(sizes: list[int]) -> GroupsScreen:
    groups = tuple(
        Group(tuple({"nome": f"Grupo {i} linha {j}"} for j in range(size)))
        for i, size in enumerate(sizes)
    )
    return GroupsScreen("Grupos", (Column("nome", "Nome"),), groups)


def test_group_larger_than_a_page_continues_on_the_next() -> None:
    state = GroupsState(many_screen([2, 120, 3]))

    pages = []
    for page in range(state.page_count):
        state.go_to(page)
        pages.append(state.page_segments)

    assert pages == [
        (Segment(0, 0, 2),),
        (Segment(1, 0, 50),),
        (Segment(1, 50, 100),),
        (Segment(1, 100, 120), Segment(2, 0, 3)),
    ]


def test_pages_keep_small_groups_whole() -> None:
    state = GroupsState(many_screen([2] * 2500))

    assert state.page_count == 100
    state.go_to(99)
    assert len(state.page_segments) == 25
    assert state.page_segments[-1] == Segment(2499, 0, 2)


def test_search_filter_and_bulk_act_on_the_shown_groups() -> None:
    state = GroupsState(make_screen())

    assert (state.count("all"), state.count("merge"), state.count("separate")) == (
        2,
        1,
        1,
    )
    state.search("BÍA")
    assert state.visible == (1,)
    state.set_merge_visible(True)
    assert state.merges(1)
    state.set_merge_visible(False)
    assert state.merges(0) and not state.merges(1)

    state.search("")
    state.set_filter("separate")
    assert state.visible == (1,)
    state.search("nada")
    assert state.visible == () and state.page_segments == ()


def test_search_uses_the_text_the_table_shows() -> None:
    screen = GroupsScreen(
        "Grupos",
        (Column("ativo", "Ativo", "bool"),),
        (Group(({"ativo": True}, {"ativo": True})),),
    )
    state = GroupsState(screen)

    state.search("sim")
    assert state.visible == (0,)
