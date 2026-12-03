"""Unit tests for the 8-Puzzle Python DLS Solver, input handler, and micro-stepper."""

from __future__ import annotations

import unittest

from puzzle import (
    GOAL_STATE,
    build_micro_steps,
    count_inversions,
    generate_solvable_board,
    is_goal_state,
    is_solvable,
    parse_board_input,
    parse_depth_limit,
    solve_dls,
)


class TestPuzzleStateAndInput(unittest.TestCase):
    def test_inversions_and_solvability(self) -> None:
        self.assertEqual(count_inversions(GOAL_STATE), 0)
        self.assertTrue(is_solvable(GOAL_STATE))
        self.assertTrue(is_goal_state(GOAL_STATE))

        # Swapping 1 and 2 creates 1 inversion (odd -> unsolvable)
        unsolvable = [2, 1, 3, 4, 5, 6, 7, 8, 0]
        self.assertEqual(count_inversions(unsolvable), 1)
        self.assertFalse(is_solvable(unsolvable))

    def test_parse_board_input(self) -> None:
        ok, board, _ = parse_board_input("1 2 3 4 0 6 7 5 8")
        self.assertTrue(ok)
        self.assertEqual(board, [1, 2, 3, 4, 0, 6, 7, 5, 8])

        ok_bad_len, _, _ = parse_board_input("1 2 3")
        self.assertFalse(ok_bad_len)

        ok_unsolvable, _, _ = parse_board_input("2 1 3 4 5 6 7 8 0")
        self.assertFalse(ok_unsolvable)

    def test_parse_depth_limit(self) -> None:
        ok, lim, _ = parse_depth_limit("15")
        self.assertTrue(ok)
        self.assertEqual(lim, 15)

        ok_bad, _, _ = parse_depth_limit("0")
        self.assertFalse(ok_bad)

    def test_generate_solvable_board(self) -> None:
        for _ in range(10):
            board = generate_solvable_board()
            self.assertTrue(is_solvable(board))
            self.assertFalse(is_goal_state(board))


class TestDLSSolverAndStepper(unittest.TestCase):
    def test_solve_already_goal(self) -> None:
        res = solve_dls(GOAL_STATE, limit=10)
        self.assertEqual(res.status, "SOLVED")
        self.assertEqual(res.path, [])

    def test_solve_simple_two_step_board(self) -> None:
        # [1, 2, 3, 4, 0, 6, 7, 5, 8] -> swap(4,7) -> [1,2,3,4,5,6,7,0,8] -> swap(7,8) -> GOAL
        start = [1, 2, 3, 4, 0, 6, 7, 5, 8]
        res = solve_dls(start, limit=5)
        self.assertEqual(res.status, "SOLVED")
        self.assertIsNotNone(res.path)
        assert res.path is not None
        self.assertEqual(len(res.path), 2)
        self.assertEqual(res.path[-1].next_board, list(GOAL_STATE))

        micro_steps = build_micro_steps(start, res)
        self.assertTrue(any(ms.phase == "SWAP" for ms in micro_steps))
        self.assertTrue(micro_steps[-1].is_final_solved)
        self.assertEqual(micro_steps[-1].board, list(GOAL_STATE))

    def test_cutoff_when_limit_too_small(self) -> None:
        # Needs at least 2 moves, so limit=1 must CUTOFF
        start = [1, 2, 3, 4, 0, 6, 7, 5, 8]
        res = solve_dls(start, limit=1)
        self.assertEqual(res.status, "CUTOFF")
        self.assertIsNone(res.path)
        self.assertGreater(res.cutoff_count, 0)

        micro_steps = build_micro_steps(start, res)
        self.assertTrue(micro_steps[-1].is_final_cutoff)

    def test_unsolvable_board_returns_unsolvable(self) -> None:
        res = solve_dls([2, 1, 3, 4, 5, 6, 7, 8, 0], limit=10)
        self.assertEqual(res.status, "UNSOLVABLE")
        self.assertIsNone(res.path)


if __name__ == "__main__":
    unittest.main()
