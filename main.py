"""Main entry point for Anime 8-Puzzle DLS Solver (Web Visualizer or CLI)."""

from __future__ import annotations

import argparse
import threading
import time
import webbrowser

from cli import run_cli
from puzzle import parse_board_input
from server import serve_forever


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Anime 8-Puzzle AI Solver (Depth-Limited Search) — Python Backend + Web Visualizer / CLI"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Chạy chế độ dòng lệnh (CLI) thay vì mở Web Visualizer.",
    )
    parser.add_argument(
        "--board",
        type=str,
        default=None,
        help='Trạng thái bàn cờ đầu vào cho chế độ CLI (ví dụ: "1 2 3 4 0 6 7 5 8").',
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn độ sâu DLS cho chế độ CLI (mặc định: 15).",
    )
    parser.add_argument(
        "--auto",
        type=float,
        default=0.0,
        help="Tự động chạy từng bước trong CLI với độ trễ (giây), ví dụ: --auto 0.4",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Địa chỉ host cho Web Server (mặc định: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Cổng cho Web Server (mặc định: 8000).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Không tự động mở trình duyệt khi khởi chạy Web Server.",
    )

    args = parser.parse_args()

    if args.cli:
        initial_board = None
        if args.board:
            ok, parsed, msg = parse_board_input(args.board)
            if not ok:
                parser.error(msg)
            initial_board = parsed
        run_cli(
            initial_board=initial_board,
            limit=args.limit,
            step_by_step=True,
            auto_delay=args.auto,
        )
        return

    if not args.no_browser:
        url = f"http://{args.host}:{args.port}"

        def _open_browser() -> None:
            time.sleep(0.6)
            webbrowser.open(url)

        threading.Thread(target=_open_browser, daemon=True).start()

    serve_forever(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
