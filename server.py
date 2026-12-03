"""Zero-dependency Python HTTP server exposing the 8-Puzzle DLS API and frontend."""

from __future__ import annotations

import json
import mimetypes
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from puzzle import (
    PYTHON_DLS_CODE_LINES,
    build_micro_steps,
    count_inversions,
    generate_solvable_board,
    get_adjacent_indices,
    is_goal_state,
    is_solvable,
    parse_board_input,
    parse_depth_limit,
    solve_dls,
    swap_tiles,
    validate_board,
)

PROJECT_ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


class PuzzleRequestHandler(BaseHTTPRequestHandler):
    """Handles REST API requests for DLS calculation and serves frontend assets."""

    server_version = "Anime8PuzzleDLS/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep terminal logs concise and clean
        print(f"[HTTP] {self.address_string()} - {format % args}")

    def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length_header = self.headers.get("Content-Length", "0")
        try:
            length = int(length_header)
        except ValueError:
            return {}
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _serve_static(self, url_path: str) -> None:
        rel_path = "index.html" if url_path in ("", "/") else url_path.lstrip("/")
        target = (FRONTEND_DIR / rel_path).resolve()

        # Prevent directory traversal outside frontend/
        try:
            target.relative_to(FRONTEND_DIR.resolve())
        except ValueError:
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return

        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, f"Not found: {rel_path}")
            return

        mime_type, _ = mimetypes.guess_type(str(target))
        if not mime_type:
            mime_type = "application/octet-stream"
        if mime_type.startswith("text/") or mime_type in ("application/javascript", "application/json"):
            mime_type = f"{mime_type}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/code":
            self._send_json({"lines": PYTHON_DLS_CODE_LINES})
            return
        if parsed.path == "/api/health":
            self._send_json({"status": "ok"})
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            data = self._read_json_body()
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json({"ok": False, "error": f"JSON không hợp lệ: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/shuffle":
            self._handle_shuffle(data)
        elif parsed.path == "/api/validate":
            self._handle_validate(data)
        elif parsed.path == "/api/move":
            self._handle_move(data)
        elif parsed.path == "/api/solve":
            self._handle_solve(data)
        else:
            self._send_json({"ok": False, "error": "Endpoint không tồn tại."}, HTTPStatus.NOT_FOUND)

    def _handle_shuffle(self, data: Dict[str, Any]) -> None:
        min_steps = int(data.get("min_steps", 8))
        max_steps = int(data.get("max_steps", 12))
        board = generate_solvable_board(min_steps=min_steps, max_steps=max_steps)
        inv = count_inversions(board)
        self._send_json(
            {
                "ok": True,
                "board": board,
                "inversions": inv,
                "solvable": inv % 2 == 0,
                "is_goal": is_goal_state(board),
            }
        )

    def _handle_validate(self, data: Dict[str, Any]) -> None:
        raw = data.get("input") if "input" in data else data.get("board", "")
        ok, board, msg = parse_board_input(raw)
        inv = count_inversions(board) if len(board) == 9 else -1
        self._send_json(
            {
                "ok": ok,
                "board": board,
                "inversions": inv,
                "solvable": ok and is_solvable(board),
                "is_goal": ok and is_goal_state(board),
                "message": msg,
            },
            HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST,
        )

    def _handle_move(self, data: Dict[str, Any]) -> None:
        board = data.get("board")
        tile = data.get("tile")
        if not isinstance(board, list) or tile is None:
            self._send_json({"ok": False, "error": "Thiếu tham số board hoặc tile."}, HTTPStatus.BAD_REQUEST)
            return

        valid, msg = validate_board(board)
        if not valid:
            self._send_json({"ok": False, "error": msg}, HTTPStatus.BAD_REQUEST)
            return

        try:
            tile_num = int(tile)
            tile_idx = board.index(tile_num)
            empty_idx = board.index(0)
        except (TypeError, ValueError):
            self._send_json({"ok": False, "error": "Giá trị tile không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return

        if tile_idx not in get_adjacent_indices(empty_idx):
            self._send_json({"ok": False, "moved": False, "board": board})
            return

        new_board = swap_tiles(board, empty_idx, tile_idx)
        inv = count_inversions(new_board)
        self._send_json(
            {
                "ok": True,
                "moved": True,
                "board": new_board,
                "empty_index": empty_idx,
                "tile_index": tile_idx,
                "moved_tile": tile_num,
                "placed_correctly": (tile_num - 1) == empty_idx,
                "is_goal": is_goal_state(new_board),
                "inversions": inv,
                "solvable": inv % 2 == 0,
            }
        )

    def _handle_solve(self, data: Dict[str, Any]) -> None:
        board = data.get("board")
        raw_limit = data.get("limit", 15)
        base_step_count = int(data.get("base_step_count", 0))

        if not isinstance(board, list):
            self._send_json({"ok": False, "error": "Thiếu mảng board hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return

        valid, msg = validate_board(board)
        if not valid:
            self._send_json({"ok": False, "error": msg}, HTTPStatus.BAD_REQUEST)
            return

        limit_ok, limit, limit_msg = parse_depth_limit(raw_limit)
        if not limit_ok:
            self._send_json({"ok": False, "error": limit_msg}, HTTPStatus.BAD_REQUEST)
            return

        result = solve_dls(board, limit=limit)
        micro_steps = build_micro_steps(board, result, base_step_count=base_step_count)

        self._send_json(
            {
                "ok": True,
                "status": result.status,
                "limit": result.limit,
                "nodes_explored": result.nodes_explored,
                "cutoff_count": result.cutoff_count,
                "solution_length": len(result.path) if result.path is not None else None,
                "path": [step.to_dict() for step in result.path] if result.path is not None else None,
                "micro_steps": [ms.to_dict() for ms in micro_steps],
            }
        )


def run_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create and return a configured ThreadingHTTPServer instance."""
    return ThreadingHTTPServer((host, port), PuzzleRequestHandler)


def serve_forever(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the HTTP server and block until interrupted."""
    httpd = run_server(host=host, port=port)
    url = f"http://{host}:{port}"
    print("=" * 60)
    print("  Anime 8-Puzzle AI Solver — Python DLS Backend & Frontend")
    print("=" * 60)
    print(f"  Frontend URL : {url}")
    print(f"  Frontend Dir : {FRONTEND_DIR}")
    print("  Press Ctrl+C to stop the server.")
    print("=" * 60)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang dừng máy chủ...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    port_env = int(os.environ.get("PORT", "8000"))
    serve_forever(port=port_env)
