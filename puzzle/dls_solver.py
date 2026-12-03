"""Depth-Limited Search (DLS) solver for the 8-Puzzle problem."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .state import (
    get_adjacent_indices,
    get_move_direction,
    is_goal_state,
    is_solvable,
    validate_board,
)


@dataclass
class MoveStep:
    """Represents one tile move along the DLS solution path."""

    empty_index: int
    target_index: int
    moved_tile: int
    direction: str
    depth: int
    limit: int
    neighbors: List[int]
    prev_board: List[int]
    next_board: List[int]

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DLSResult:
    """Result returned by solve_dls()."""

    status: str  # "SOLVED" | "CUTOFF" | "FAILURE" | "UNSOLVABLE"
    path: Optional[List[MoveStep]]
    nodes_explored: int
    cutoff_count: int
    limit: int

    def to_dict(self) -> Dict:
        return {
            "status": self.status,
            "path": [step.to_dict() for step in self.path] if self.path is not None else None,
            "nodes_explored": self.nodes_explored,
            "cutoff_count": self.cutoff_count,
            "limit": self.limit,
        }


def solve_dls(
    start_board: Sequence[int],
    limit: int = 15,
    max_nodes: int = 180_000,
) -> DLSResult:
    """Solve an 8-puzzle board using Depth-Limited Search (DLS).

    Uses a `best_depth` transposition table to prune revisiting states at an equal
    or greater depth, preserving exact DLS semantics (finding a solution within
    `limit` or returning `CUTOFF`) while keeping execution fast.
    """
    valid, msg = validate_board(start_board)
    if not valid:
        raise ValueError(msg)

    if not is_solvable(start_board):
        return DLSResult(
            status="UNSOLVABLE",
            path=None,
            nodes_explored=0,
            cutoff_count=0,
            limit=limit,
        )

    if is_goal_state(start_board):
        return DLSResult(
            status="SOLVED",
            path=[],
            nodes_explored=1,
            cutoff_count=0,
            limit=limit,
        )

    working_board: List[int] = list(start_board)
    best_depth: Dict[Tuple[int, ...], int] = {tuple(working_board): 0}
    move_stack: List[MoveStep] = []

    nodes_explored = 0
    cutoff_count = 0
    hit_node_cap = False

    def recurse(depth: int, prev_empty_idx: int) -> str:
        nonlocal nodes_explored, cutoff_count, hit_node_cap

        nodes_explored += 1
        if nodes_explored > max_nodes:
            hit_node_cap = True
            return "CUTOFF"

        if is_goal_state(working_board):
            return "SOLVED"

        if depth >= limit:
            cutoff_count += 1
            return "CUTOFF"

        empty_idx = working_board.index(0)
        neighbors = get_adjacent_indices(empty_idx)
        cutoff_occurred = False

        for target_idx in neighbors:
            # Avoid immediately reversing the previous move
            if target_idx == prev_empty_idx:
                continue

            prev_snapshot = list(working_board)
            moved_tile = working_board[target_idx]

            # Swap blank (0) and adjacent tile in-place
            working_board[empty_idx] = moved_tile
            working_board[target_idx] = 0

            next_key = tuple(working_board)
            next_depth = depth + 1

            seen_depth = best_depth.get(next_key)
            if seen_depth is None or next_depth < seen_depth:
                best_depth[next_key] = next_depth
                move_stack.append(
                    MoveStep(
                        empty_index=empty_idx,
                        target_index=target_idx,
                        moved_tile=moved_tile,
                        direction=get_move_direction(target_idx, empty_idx),
                        depth=next_depth,
                        limit=limit,
                        neighbors=list(neighbors),
                        prev_board=prev_snapshot,
                        next_board=list(working_board),
                    )
                )

                res = recurse(next_depth, empty_idx)
                if res == "SOLVED":
                    return "SOLVED"
                if res == "CUTOFF":
                    cutoff_occurred = True

                # Backtrack
                move_stack.pop()

            # Undo swap
            working_board[target_idx] = moved_tile
            working_board[empty_idx] = 0

            if hit_node_cap:
                break

        return "CUTOFF" if cutoff_occurred else "FAILURE"

    status = recurse(0, -1)
    return DLSResult(
        status=status,
        path=list(move_stack) if status == "SOLVED" else None,
        nodes_explored=nodes_explored,
        cutoff_count=cutoff_count,
        limit=limit,
    )
