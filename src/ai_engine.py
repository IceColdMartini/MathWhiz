"""Adversarial search engine (Minimax with Alpha-Beta Pruning) for PlusMinus."""

import math
from typing import List, Optional, Tuple


def compute_search_depth(difficulty: str, array_size: int) -> int:
    """Return integer minimax search depth based on difficulty and board size."""
    if array_size <= 1 or difficulty == "Easy":
        return 0
    full_depth = max(1, math.ceil(math.log2(array_size)))
    if difficulty == "Medium":
        return max(1, math.ceil(full_depth / 2))
    return full_depth


def generate_moves(selected: List[bool]) -> List[int]:
    """Return indices of all unselected tiles."""
    return [i for i, is_used in enumerate(selected) if not is_used]


def evaluate(ai_score: int, p1_score: int, p2_score: int) -> int:
    """Heuristic measuring AI's lead against combined human scores."""
    return ai_score - (p1_score + p2_score)


def is_game_over(selected: List[bool]) -> bool:
    """Return True when all tiles in an array have been consumed."""
    return all(selected)


def _apply_delta(
    player_idx: int,
    value: int,
    mode: str,
    ai_score: int,
    p1_score: int,
    p2_score: int,
) -> Tuple[int, int, int]:
    """Apply either an addition or subtraction move for a given player index."""
    if mode == "add":
        if player_idx == 0:
            return ai_score + value, p1_score, p2_score
        if player_idx == 1:
            return ai_score, p1_score + value, p2_score
        return ai_score, p1_score, p2_score + value

    # Subtraction mode: subtract chosen value from both opponents
    if player_idx == 0:
        return ai_score, p1_score - value, p2_score - value
    if player_idx == 1:
        return ai_score - value, p1_score, p2_score - value
    return ai_score - value, p1_score - value, p2_score


def minimax(
    depth: int,
    alpha: float,
    beta: float,
    player_idx: int,
    values: List[int],
    selected: List[bool],
    ai_score: int,
    p1_score: int,
    p2_score: int,
    mode: str = "add",
) -> float:
    """
    3-player depth-limited Minimax with Alpha-Beta Pruning.

    player_idx:
        0 -> AI (Maximizing player)
        1 -> Player 1 (Minimizing player)
        2 -> Player 2 (Minimizing player)
    """
    if depth <= 0 or is_game_over(selected):
        return evaluate(ai_score, p1_score, p2_score)

    available = generate_moves(selected)
    next_player = (player_idx + 1) % 3

    if player_idx == 0:
        max_eval = float("-inf")
        for move in available:
            selected[move] = True
            next_ai, next_p1, next_p2 = _apply_delta(
                player_idx, values[move], mode, ai_score, p1_score, p2_score
            )
            score = minimax(
                depth - 1,
                alpha,
                beta,
                next_player,
                values,
                selected,
                next_ai,
                next_p1,
                next_p2,
                mode,
            )
            selected[move] = False
            max_eval = max(max_eval, score)
            alpha = max(alpha, score)
            if beta <= alpha:
                break
        return max_eval

    min_eval = float("inf")
    for move in available:
        selected[move] = True
        next_ai, next_p1, next_p2 = _apply_delta(
            player_idx, values[move], mode, ai_score, p1_score, p2_score
        )
        score = minimax(
            depth - 1,
            alpha,
            beta,
            next_player,
            values,
            selected,
            next_ai,
            next_p1,
            next_p2,
            mode,
        )
        selected[move] = False
        min_eval = min(min_eval, score)
        beta = min(beta, score)
        if beta <= alpha:
            break
    return min_eval


def find_best_move(
    depth: int,
    player_idx: int,
    values: List[int],
    selected: List[bool],
    ai_score: int,
    p1_score: int,
    p2_score: int,
    mode: str = "add",
) -> Optional[int]:
    """
    Find the best available index for the given player.
    AI (0) maximizes the heuristic; human hints (1 or 2) minimize AI's heuristic.
    """
    available = generate_moves(selected)
    if not available:
        return None

    maximizing = player_idx == 0
    best_eval = float("-inf") if maximizing else float("inf")
    best_move = available[0]
    next_player = (player_idx + 1) % 3

    for move in available:
        selected[move] = True
        next_ai, next_p1, next_p2 = _apply_delta(
            player_idx, values[move], mode, ai_score, p1_score, p2_score
        )
        eval_score = minimax(
            depth,
            float("-inf"),
            float("inf"),
            next_player,
            values,
            selected,
            next_ai,
            next_p1,
            next_p2,
            mode,
        )
        selected[move] = False

        if (maximizing and eval_score > best_eval) or (
            not maximizing and eval_score < best_eval
        ):
            best_eval = eval_score
            best_move = move

    return best_move