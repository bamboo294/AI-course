"""Interactive terminal (CLI) runner for the Python 8-Puzzle DLS Solver."""

from __future__ import annotations

import time
from typing import Optional, Sequence

from puzzle import (
    build_micro_steps,
    count_inversions,
    format_board_ascii,
    solve_dls,
)
from puzzle.input_handler import prompt_depth_limit, prompt_user_board


def run_cli(
    initial_board: Optional[Sequence[int]] = None,
    limit: Optional[int] = None,
    step_by_step: bool = True,
    auto_delay: float = 0.0,
) -> None:
    """Get user input, solve with Python DLS, and display each step in the console."""
    print("=" * 60)
    print("  ANIME 8-PUZZLE AI SOLVER — DEPTH-LIMITED SEARCH (CLI)")
    print("=" * 60)

    board = list(initial_board) if initial_board is not None else prompt_user_board()
    depth_limit = limit if limit is not None else prompt_depth_limit(default_limit=15)

    print("\nTrạng thái ban đầu:")
    print(format_board_ascii(board))
    print(f"Mảng: {board} | Số cặp nghịch thế: {count_inversions(board)}")
    print(f"\nĐang chạy Depth-Limited Search với giới hạn L = {depth_limit}...")

    t0 = time.perf_counter()
    result = solve_dls(board, limit=depth_limit)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    print("\n--- KẾT QUẢ DLS ---")
    print(f"  Trạng thái        : {result.status}")
    print(f"  Số nút đã duyệt   : {result.nodes_explored:,}")
    print(f"  Số lần Cutoff     : {result.cutoff_count:,}")
    print(f"  Thời gian chạy    : {elapsed_ms:.2f} ms")

    if result.status != "SOLVED" or result.path is None:
        print(
            f"\n⚠️  Không tìm thấy nghiệm trong giới hạn độ sâu L = {depth_limit}. "
            "Hãy thử tăng Limit lên cao hơn!"
        )
        return

    print(f"  Độ dài lời giải   : {len(result.path)} bước\n")

    micro_steps = build_micro_steps(board, result)
    swap_steps = [ms for ms in micro_steps if ms.phase == "SWAP"]

    for idx, ms in enumerate(swap_steps, start=1):
        print(f"Bước {idx}/{len(swap_steps)} (depth={ms.current_depth}/{ms.limit}): {ms.explanation}")
        print(format_board_ascii(ms.board))
        print(f"Mảng: {ms.board}\n")
        if step_by_step and idx < len(swap_steps):
            if auto_delay > 0:
                time.sleep(auto_delay)
            else:
                try:
                    input("Nhấn Enter để xem bước tiếp theo (Ctrl+C để thoát)...")
                except KeyboardInterrupt:
                    print("\nĐã dừng hiển thị từng bước.")
                    return

    print("✨ Hoàn thành trạng thái đích [1, 2, 3, 4, 5, 6, 7, 8, 0]!")


if __name__ == "__main__":
    run_cli()
