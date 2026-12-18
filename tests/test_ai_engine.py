"""Unit tests for the MathWhiz (PlusMinus) adversarial search engine."""

from typing import List, Tuple
import pytest

from src.ai_engine import (
    compute_search_depth,
    evaluate,
    find_best_move,
    generate_moves,
    is_game_over,
    minimax,
)


def _apply_move_ref(
    player_idx: int,
    value: int,
    mode: str,
    ai_score: int,
    p1_score: int,
    p2_score: int,
) -> Tuple[int, int, int]:
    """Independent reference transition used to verify alpha-beta equivalence."""
    if mode == "add":
        if player_idx == 0:
            return ai_score + value, p1_score, p2_score
        if player_idx == 1:
            return ai_score, p1_score + value, p2_score
        return ai_score, p1_score, p2_score + value

    if player_idx == 0:
        return ai_score, p1_score - value, p2_score - value
    if player_idx == 1:
        return ai_score - value, p1_score, p2_score - value
    return ai_score - value, p1_score - value, p2_score


def _unpruned_minimax(
    depth: int,
    player_idx: int,
    values: List[int],
    selected: List[bool],
    ai_score: int,
    p1_score: int,
    p2_score: int,
    mode: str,
) -> float:
    """Brute-force Minimax without pruning to serve as ground truth."""
    if depth <= 0 or is_game_over(selected):
        return evaluate(ai_score, p1_score, p2_score)

    moves = generate_moves(selected)
    next_player = (player_idx + 1) % 3
    scores = []

    for move in moves:
        selected[move] = True
        n_ai, n_p1, n_p2 = _apply_move_ref(
            player_idx, values[move], mode, ai_score, p1_score, p2_score
        )
        scores.append(
            _unpruned_minimax(
                depth - 1, next_player, values, selected, n_ai, n_p1, n_p2, mode
            )
        )
        selected[move] = False

    return max(scores) if player_idx == 0 else min(scores)


@pytest.mark.parametrize(
    ("difficulty", "size", "expected"),
    [
        ("Easy", 9, 0),
        ("Easy", 1, 0),
        ("Medium", 9, 2),
        ("Hard", 9, 4),
        ("Medium", 8, 2),
        ("Hard", 8, 3),
        ("Hard", 1, 0),
    ],
)
def test_compute_search_depth(difficulty: str, size: int, expected: int) -> None:
    assert compute_search_depth(difficulty, size) == expected


def test_generate_moves_and_game_over() -> None:
    assert generate_moves([False, True, False, True]) == [0, 2]
    assert generate_moves([True, True]) == []
    assert is_game_over([True, True]) is True
    assert is_game_over([True, False]) is False


def test_evaluate_heuristic() -> None:
    assert evaluate(10, 4, 3) == 3
    assert evaluate(5, 10, 2) == -7
    assert evaluate(0, -5, -5) == 10


def test_ai_selects_optimal_addition_move() -> None:
    values = [-10, 50, 5]
    selected = [False, False, False]
    move = find_best_move(
        depth=3,
        player_idx=0,
        values=values,
        selected=selected,
        ai_score=0,
        p1_score=0,
        p2_score=0,
        mode="add",
    )
    assert move == 1


def test_ai_selects_optimal_subtraction_move() -> None:
    # Positive subtraction values penalize both opponents, increasing AI's lead
    values = [-20, 15, 3]
    selected = [False, False, False]
    move = find_best_move(
        depth=0,
        player_idx=0,
        values=values,
        selected=selected,
        ai_score=0,
        p1_score=0,
        p2_score=0,
        mode="subtract",
    )
    assert move == 1


def test_human_hint_selects_highest_addition_value() -> None:
    values = [-5, 30, 10]
    selected = [False, False, False]
    move = find_best_move(
        depth=2,
        player_idx=1,
        values=values,
        selected=selected,
        ai_score=0,
        p1_score=0,
        p2_score=0,
        mode="add",
    )
    assert move == 1


def test_skips_already_selected_tiles() -> None:
    values = [5, 100, 20]
    selected = [False, True, False]
    move = find_best_move(
        depth=2,
        player_idx=0,
        values=values,
        selected=selected,
        ai_score=0,
        p1_score=0,
        p2_score=0,
        mode="add",
    )
    assert move == 2


def test_returns_none_when_board_is_exhausted() -> None:
    move = find_best_move(
        depth=2,
        player_idx=0,
        values=[1, 2, 3],
        selected=[True, True, True],
        ai_score=10,
        p1_score=5,
        p2_score=5,
        mode="add",
    )
    assert move is None


def test_selected_list_is_not_mutated_after_search() -> None:
    values = [12, -7, 25, -14, 8]
    selected = [False, True, False, False, False]
    snapshot = list(selected)

    _ = find_best_move(
        depth=3,
        player_idx=0,
        values=values,
        selected=selected,
        ai_score=4,
        p1_score=-2,
        p2_score=7,
        mode="add",
    )
    assert selected == snapshot


@pytest.mark.parametrize("mode", ["add", "subtract"])
@pytest.mark.parametrize("start_player", [0, 1, 2])
def test_alpha_beta_matches_unpruned_minimax(mode: str, start_player: int) -> None:
    values = [12, -17, 25, -8, 14]
    selected = [False] * len(values)

    pruned_val = minimax(
        depth=4,
        alpha=float("-inf"),
        beta=float("inf"),
        player_idx=start_player,
        values=values,
        selected=selected,
        ai_score=3,
        p1_score=-1,
        p2_score=5,
        mode=mode,
    )
    exact_val = _unpruned_minimax(
        depth=4,
        player_idx=start_player,
        values=values,
        selected=selected,
        ai_score=3,
        p1_score=-1,
        p2_score=5,
        mode=mode,
    )
    assert pruned_val == exact_val