"""Input parsing and interactive CLI input collection for the 8-Puzzle solver."""

from __future__ import annotations

import re
from typing import List, Sequence, Tuple, Union

from .state import (
    count_inversions,
    generate_solvable_board,
    is_solvable,
    validate_board,
)


def parse_board_input(raw: Union[str, Sequence[int]]) -> Tuple[bool, List[int], str]:
    """Parse a board from a string (e.g. '1 2 3 4 0 6 7 5 8') or sequence of ints.

    Returns:
        (is_valid, parsed_board, message)
    """
    if isinstance(raw, str):
        tokens = re.findall(r"-?\d+", raw)
        if not tokens:
            return False, [], "Vui lòng nhập 9 chữ số từ 0 đến 8 (ví dụ: 1 2 3 4 0 6 7 5 8)."
        try:
            nums = [int(t) for t in tokens]
        except ValueError:
            return False, [], "Không thể chuyển đổi dữ liệu thành số nguyên."
    else:
        try:
            nums = [int(x) for x in raw]
        except (TypeError, ValueError):
            return False, [], "Danh sách trạng thái phải chỉ gồm số nguyên từ 0 đến 8."

    valid, msg = validate_board(nums)
    if not valid:
        return False, [], msg

    inv = count_inversions(nums)
    if not is_solvable(nums):
        return (
            False,
            nums,
            f"Trạng thái có {inv} cặp nghịch thế (số lẻ) → Không thể giải được trên bảng 3x3!",
        )

    return True, nums, f"Hợp lệ — {inv} cặp nghịch thế (Giải được ✓)"


def parse_depth_limit(raw: Union[str, int], min_limit: int = 1, max_limit: int = 31) -> Tuple[bool, int, str]:
    """Parse and validate a DLS depth limit."""
    try:
        limit = int(raw)
    except (TypeError, ValueError):
        return False, 15, "Giới hạn độ sâu phải là số nguyên."

    if limit < min_limit or limit > max_limit:
        return False, 15, f"Giới hạn độ sâu phải nằm trong khoảng [{min_limit}, {max_limit}]."

    return True, limit, "Hợp lệ"


def prompt_user_board() -> List[int]:
    """Interactively ask the user for a starting 8-puzzle board in the terminal."""
    print("\n=== NHẬP TRẠNG THÁI BAN ĐẦU (8-PUZZLE) ===")
    print("  • Nhập 9 số từ 0 đến 8 (0 là ô trống), cách nhau bởi khoảng trắng hoặc dấu phẩy.")
    print("    Ví dụ: 1 2 3 4 0 6 7 5 8")
    print("  • Hoặc nhấn Enter để hệ thống tự trộn ngẫu nhiên một bàn cờ giải được.\n")

    while True:
        raw = input("Nhập trạng thái bàn cờ [Enter = Ngẫu nhiên]: ").strip()
        if not raw:
            board = generate_solvable_board()
            print(f"→ Đã tạo ngẫu nhiên: {board} (Nghịch thế: {count_inversions(board)})")
            return board

        ok, board, msg = parse_board_input(raw)
        if ok:
            print(f"→ {msg}")
            return board
        print(f"✗ Lỗi: {msg}\n")


def prompt_depth_limit(default_limit: int = 15) -> int:
    """Interactively ask the user for the DLS depth limit L."""
    while True:
        raw = input(f"Nhập giới hạn độ sâu DLS (Limit, mặc định {default_limit}): ").strip()
        if not raw:
            return default_limit
        ok, limit, msg = parse_depth_limit(raw)
        if ok:
            return limit
        print(f"✗ Lỗi: {msg}")
