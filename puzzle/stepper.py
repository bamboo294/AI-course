"""Step-by-step micro-step generator for synchronizing Python DLS with the visualizer."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence

from .dls_solver import DLSResult

# Syntax-highlighted Python DLS lines displayed in the Code Execution Visualizer.
# Line numbers are 1-indexed (index 0 -> line 1).
PYTHON_DLS_CODE_LINES: List[str] = [
    '<span class="tok-kw">def</span> <span class="tok-fn">depth_limited_search</span>(<span class="tok-var">board</span>, <span class="tok-var">depth</span>, <span class="tok-var">limit</span>, <span class="tok-var">visited</span>):',
    '    <span class="tok-kw">if</span> <span class="tok-fn">is_goal_state</span>(<span class="tok-var">board</span>): <span class="tok-kw">return</span> <span class="tok-str">"SOLVED"</span>',
    '    <span class="tok-kw">if</span> <span class="tok-var">depth</span> == <span class="tok-var">limit</span>: <span class="tok-kw">return</span> <span class="tok-str">"CUTOFF"</span>  <span class="tok-cm"># Chạm giới hạn độ sâu</span>',
    '    <span class="tok-var">empty_idx</span> = <span class="tok-var">board</span>.<span class="tok-fn">index</span>(<span class="tok-num">0</span>)',
    '    <span class="tok-var">neighbors</span> = <span class="tok-fn">get_adjacent_indices</span>(<span class="tok-var">empty_idx</span>)',
    '    <span class="tok-kw">for</span> <span class="tok-var">target_idx</span> <span class="tok-kw">in</span> <span class="tok-var">neighbors</span>:',
    '        <span class="tok-cm"># Hoán đổi ô trống và mảnh ghép anime kề trên mảng</span>',
    '        <span class="tok-var">board</span>[<span class="tok-var">empty_idx</span>], <span class="tok-var">board</span>[<span class="tok-var">target_idx</span>] = <span class="tok-var">board</span>[<span class="tok-var">target_idx</span>], <span class="tok-var">board</span>[<span class="tok-var">empty_idx</span>]',
    '        <span class="tok-kw">if</span> <span class="tok-fn">tuple</span>(<span class="tok-var">board</span>) <span class="tok-kw">not in</span> <span class="tok-var">visited</span>:',
    '            <span class="tok-var">visited</span>.<span class="tok-fn">add</span>(<span class="tok-fn">tuple</span>(<span class="tok-var">board</span>))',
    '            <span class="tok-var">res</span> = <span class="tok-fn">depth_limited_search</span>(<span class="tok-var">board</span>, <span class="tok-var">depth</span> + <span class="tok-num">1</span>, <span class="tok-var">limit</span>, <span class="tok-var">visited</span>)',
    '            <span class="tok-kw">if</span> <span class="tok-var">res</span> == <span class="tok-str">"SOLVED"</span>: <span class="tok-kw">return</span> <span class="tok-str">"SOLVED"</span>',
    '            <span class="tok-var">visited</span>.<span class="tok-fn">remove</span>(<span class="tok-fn">tuple</span>(<span class="tok-var">board</span>))  <span class="tok-cm"># Quay lui (Backtrack)</span>',
    '        <span class="tok-var">board</span>[<span class="tok-var">target_idx</span>], <span class="tok-var">board</span>[<span class="tok-var">empty_idx</span>] = <span class="tok-var">board</span>[<span class="tok-var">empty_idx</span>], <span class="tok-var">board</span>[<span class="tok-var">target_idx</span>]',
    '    <span class="tok-kw">return</span> <span class="tok-str">"CUTOFF"</span> <span class="tok-kw">if</span> <span class="tok-var">cutoff_occurred</span> <span class="tok-kw">else</span> <span class="tok-str">"FAILURE"</span>',
]


@dataclass
class MicroStep:
    """One atomic visualization step produced by the Python backend."""

    line: int
    phase: str
    explanation: str
    board: List[int]
    step_num: int
    current_depth: int
    limit: int
    var_empty: str
    var_target: str
    var_tile: str
    var_level: str
    candidate_tiles: List[int]
    selected_tile: Optional[int]
    swapped_indices: List[int]
    placed_correctly: bool = False
    is_final_solved: bool = False
    is_final_cutoff: bool = False

    def to_dict(self) -> Dict:
        return asdict(self)


def _fmt_int(value: int) -> str:
    """Format integer with dot thousands separator (Vietnamese style)."""
    return f"{value:,}".replace(",", ".")


def build_micro_steps(
    start_board: Sequence[int],
    result: DLSResult,
    base_step_count: int = 0,
) -> List[MicroStep]:
    """Convert a DLSResult into line-by-line MicroSteps for live playback."""
    queue: List[MicroStep] = []
    board_snapshot = list(start_board)

    if result.status != "SOLVED" or result.path is None:
        empty_idx = board_snapshot.index(0)
        queue.append(
            MicroStep(
                line=3,
                phase="CUTOFF",
                explanation=(
                    f"Chạm giới hạn depth == limit ({result.limit}) sau khi Python DLS duyệt "
                    f"{_fmt_int(result.nodes_explored)} trạng thái "
                    f"({_fmt_int(result.cutoff_count)} nhánh bị cắt)."
                ),
                board=list(board_snapshot),
                step_num=base_step_count,
                current_depth=result.limit,
                limit=result.limit,
                var_empty=str(empty_idx),
                var_target="—",
                var_tile="—",
                var_level=f"{result.limit} / {result.limit}",
                candidate_tiles=[],
                selected_tile=None,
                swapped_indices=[],
            )
        )
        queue.append(
            MicroStep(
                line=15,
                phase="CUTOFF",
                explanation=(
                    f'Python DLS trả về "{result.status}" — Chưa tìm thấy đường về đích '
                    f"trong giới hạn L = {result.limit}. Hãy tăng thanh Limit rồi bấm Chạy AI lại!"
                ),
                board=list(board_snapshot),
                step_num=base_step_count,
                current_depth=result.limit,
                limit=result.limit,
                var_empty=str(empty_idx),
                var_target="—",
                var_tile="—",
                var_level=f"{result.limit} / {result.limit}",
                candidate_tiles=[],
                selected_tile=None,
                swapped_indices=[],
                is_final_cutoff=True,
            )
        )
        return queue

    path = result.path
    total_moves = len(path)
    current_board = list(board_snapshot)

    for idx, move in enumerate(path):
        step_num = base_step_count + idx + 1
        is_last = idx == total_moves - 1
        neighbor_tiles = [move.prev_board[n_idx] for n_idx in move.neighbors]
        neighbor_tiles_str = ", ".join(f"#{t}" for t in neighbor_tiles)

        # Line 3: Check depth limit
        queue.append(
            MicroStep(
                line=3,
                phase="CHECK_DEPTH",
                explanation=(
                    f"Kiểm tra giới hạn DLS: depth ({move.depth - 1}) < limit ({move.limit}) "
                    "→ Tiếp tục đi sâu xuống nhánh con."
                ),
                board=list(current_board),
                step_num=step_num - 1,
                current_depth=move.depth - 1,
                limit=move.limit,
                var_empty="—",
                var_target="—",
                var_tile="—",
                var_level=f"{move.depth - 1} / {move.limit}",
                candidate_tiles=[],
                selected_tile=None,
                swapped_indices=[],
            )
        )

        # Line 4: Find empty slot index
        queue.append(
            MicroStep(
                line=4,
                phase="FIND_ZERO",
                explanation=f"Tìm vị trí ô trống (0) trong mảng board[]: empty_idx = {move.empty_index}.",
                board=list(current_board),
                step_num=step_num - 1,
                current_depth=move.depth - 1,
                limit=move.limit,
                var_empty=str(move.empty_index),
                var_target="—",
                var_tile="—",
                var_level=f"{move.depth - 1} / {move.limit}",
                candidate_tiles=[],
                selected_tile=None,
                swapped_indices=[move.empty_index],
            )
        )

        # Line 5: Get adjacent indices
        queue.append(
            MicroStep(
                line=5,
                phase="EXPAND",
                explanation=(
                    f"Lấy danh sách các chỉ số kề ô trống {move.neighbors} "
                    f"(mảnh anime {neighbor_tiles_str}) để duyệt nhánh chiều sâu."
                ),
                board=list(current_board),
                step_num=step_num - 1,
                current_depth=move.depth - 1,
                limit=move.limit,
                var_empty=str(move.empty_index),
                var_target="—",
                var_tile="—",
                var_level=f"{move.depth - 1} / {move.limit}",
                candidate_tiles=neighbor_tiles,
                selected_tile=None,
                swapped_indices=[move.empty_index],
            )
        )

        # Line 8: Perform swap
        current_board = list(move.next_board)
        placed_correctly = (move.moved_tile - 1) == move.empty_index
        queue.append(
            MicroStep(
                line=8,
                phase="SWAP",
                explanation=(
                    f"Thực thi hoán đổi board[{move.empty_index}] ↔ board[{move.target_index}]: "
                    f"Mảnh anime #{move.moved_tile} trượt {move.direction} vào ô trống!"
                ),
                board=list(current_board),
                step_num=step_num,
                current_depth=move.depth,
                limit=move.limit,
                var_empty=str(move.empty_index),
                var_target=str(move.target_index),
                var_tile=f"#{move.moved_tile}",
                var_level=f"{move.depth} / {move.limit}",
                candidate_tiles=[],
                selected_tile=move.moved_tile,
                swapped_indices=[move.empty_index, move.target_index],
                placed_correctly=placed_correctly,
            )
        )

        # Line 11: Recursive call
        queue.append(
            MicroStep(
                line=11,
                phase="RECURSE",
                explanation=(
                    f"Gọi đệ quy depth_limited_search(board, depth={move.depth}, "
                    f"limit={move.limit}, visited) để tiến sâu hơn một tầng."
                ),
                board=list(current_board),
                step_num=step_num,
                current_depth=move.depth,
                limit=move.limit,
                var_empty=str(move.empty_index),
                var_target=str(move.target_index),
                var_tile=f"#{move.moved_tile}",
                var_level=f"{move.depth} / {move.limit}",
                candidate_tiles=[],
                selected_tile=None,
                swapped_indices=[],
            )
        )

        # Line 2: Goal check on final step
        if is_last:
            queue.append(
                MicroStep(
                    line=2,
                    phase="SOLVED",
                    explanation=(
                        f"is_goal_state(board) == True! Python DLS đã tìm thấy nghiệm tại "
                        f"độ sâu {total_moves} (≤ limit {move.limit})."
                    ),
                    board=list(current_board),
                    step_num=step_num,
                    current_depth=move.depth,
                    limit=move.limit,
                    var_empty=str(move.empty_index),
                    var_target=str(move.target_index),
                    var_tile=f"#{move.moved_tile}",
                    var_level=f"{move.depth} / {move.limit}",
                    candidate_tiles=[],
                    selected_tile=None,
                    swapped_indices=[],
                    is_final_solved=True,
                )
            )

    return queue
