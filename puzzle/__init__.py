"""Anime 8-Puzzle DLS Solver package."""

from .state import (
    GOAL_STATE,
    count_inversions,
    format_board_ascii,
    generate_solvable_board,
    get_adjacent_indices,
    get_move_direction,
    is_goal_state,
    is_solvable,
    swap_tiles,
    validate_board,
)
from .dls_solver import DLSResult, MoveStep, solve_dls
from .stepper import PYTHON_DLS_CODE_LINES, MicroStep, build_micro_steps
from .input_handler import parse_board_input, parse_depth_limit

__all__ = [
    "GOAL_STATE",
    "DLSResult",
    "MoveStep",
    "MicroStep",
    "PYTHON_DLS_CODE_LINES",
    "count_inversions",
    "format_board_ascii",
    "generate_solvable_board",
    "get_adjacent_indices",
    "get_move_direction",
    "is_goal_state",
    "is_solvable",
    "swap_tiles",
    "validate_board",
    "solve_dls",
    "build_micro_steps",
    "parse_board_input",
    "parse_depth_limit",
]
