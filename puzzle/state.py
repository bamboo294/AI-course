"""Board state utilities, solvability checks, and board generation for 8-Puzzle."""

from __future__ import annotations

import random
from typing import List, Sequence, Tuple

GOAL_STATE: Tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 8, 0)


def validate_board(board: Sequence[int]) -> Tuple[bool, str]:
    """Validate that a board is a valid permutation of integers 0..8."""
    if len(board) != 9:
        return False, f"Board phải có đúng 9 phần tử (hiện tại: {len(board)})."
    try:
        nums = [int(x) for x in board]
    except (TypeError, ValueError):
        return False, "Board chỉ được chứa các số nguyên từ 0 đến 8."
    if set(nums) != set(range(9)):
        return False, "Board phải chứa đủ và duy nhất các số 0, 1, 2, 3, 4, 5, 6, 7, 8."
    return True, "Hợp lệ"


def count_inversions(board: Sequence[int]) -> int:
    """Count inversion pairs ignoring the blank tile (0).

    For a 3x3 (odd-width) 8-puzzle, a board is solvable if and only if
    its inversion count is even.
    """
    inversions = 0
    for i in range(len(board)):
        if board[i] == 0:
            continue
        for j in range(i + 1, len(board)):
            if board[j] != 0 and board[i] > board[j]:
                inversions += 1
    return inversions


def is_solvable(board: Sequence[int]) -> bool:
    """Return True if the 3x3 8-puzzle board is solvable."""
    return count_inversions(board) % 2 == 0


def is_goal_state(board: Sequence[int]) -> bool:
    """Return True if board matches [1, 2, 3, 4, 5, 6, 7, 8, 0]."""
    return tuple(board) == GOAL_STATE


def get_adjacent_indices(idx: int) -> List[int]:
    """Return orthogonal neighbor indices (Up, Down, Left, Right) for index 0..8."""
    row, col = divmod(idx, 3)
    neighbors: List[int] = []
    if row > 0:
        neighbors.append(idx - 3)  # Up
    if row < 2:
        neighbors.append(idx + 3)  # Down
    if col > 0:
        neighbors.append(idx - 1)  # Left
    if col < 2:
        neighbors.append(idx + 1)  # Right
    return neighbors


def get_move_direction(from_tile_idx: int, to_empty_idx: int) -> str:
    """Return Vietnamese direction label for sliding a tile into the empty slot."""
    diff = to_empty_idx - from_tile_idx
    if diff == -3:
        return "lên trên"
    if diff == 3:
        return "xuống dưới"
    if diff == -1:
        return "sang trái"
    return "sang phải"


def swap_tiles(board: Sequence[int], idx_a: int, idx_b: int) -> List[int]:
    """Return a new board list with positions idx_a and idx_b swapped."""
    new_board = list(board)
    new_board[idx_a], new_board[idx_b] = new_board[idx_b], new_board[idx_a]
    return new_board


def generate_solvable_board(min_steps: int = 8, max_steps: int = 12) -> List[int]:
    """Generate a guaranteed-solvable 8-puzzle board via a non-backtracking random walk.

    Default depth is 8-12 random steps so DLS solves smoothly at limit L = 15
    while allowing easy CUTOFF demonstrations when lowering the limit.
    """
    board = list(GOAL_STATE)
    empty_idx = 8
    prev_empty_idx = -1
    walk_steps = random.randint(min_steps, max_steps)

    for _ in range(walk_steps):
        candidates = [idx for idx in get_adjacent_indices(empty_idx) if idx != prev_empty_idx]
        pick = random.choice(candidates)
        board[empty_idx], board[pick] = board[pick], board[empty_idx]
        prev_empty_idx = empty_idx
        empty_idx = pick

    if is_solvable(board) and not is_goal_state(board):
        return board
    return [1, 2, 3, 4, 0, 6, 7, 5, 8]


def format_board_ascii(board: Sequence[int]) -> str:
    """Render a 3x3 board as a clean ASCII grid for CLI output."""
    lines = ["+---+---+---+"]
    for row in range(3):
        cells = []
        for col in range(3):
            val = board[row * 3 + col]
            cells.append("   " if val == 0 else f" {val} ")
        lines.append("|" + "|".join(cells) + "|")
        lines.append("+---+---+---+")
    return "\n".join(lines)
