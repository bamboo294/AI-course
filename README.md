# Anime 8-Puzzle AI Solver — Python DLS Project

A full multi-file Python + Web Frontend project built from `anime_8_puzzle_ai_solver_dls_depth_limited_search_visualizer.html`.
All 8-puzzle input validation, solvability checks, **Depth-Limited Search (DLS)** solving, and step-by-step micro-step generation run in Python, with zero external pip dependencies.

## Project Structure

```text
AI-course/
├── main.py                  # Unified entry point (Web Visualizer or CLI mode)
├── server.py                # Python HTTP server (REST JSON API + static frontend)
├── cli.py                   # Interactive terminal step-by-step runner
├── puzzle/
│   ├── __init__.py          # Package exports
│   ├── state.py             # Board state, inversion count, solvability, random shuffle
│   ├── dls_solver.py        # Depth-Limited Search (solve_dls) algorithm
│   ├── stepper.py           # Micro-step generator & Python code visualizer lines
│   └── input_handler.py     # Input parsing, validation, and interactive CLI prompts
├── frontend/
│   ├── index.html           # Anime glassmorphism 8-Puzzle visualizer UI
│   ├── css/styles.css       # Board animations, glow effects, and syntax highlighting
│   ├── js/app.js            # API client + step-by-step playback engine
│   └── assets/
│       └── default_anime.jpg # Extracted anime puzzle artwork
└── tests/
    └── test_dls.py          # Unit tests for state, input parsing, DLS, and stepper
```

## Quick Start

No `pip install` required (uses Python 3 standard library).

### 1. Run Web Visualizer (Frontend + Python Backend)

```bash
cd C:\TaiLieu\AI\Homework
python main.py
```

This starts the Python server at `http://127.0.0.1:8000` and opens the interactive Anime 8-Puzzle DLS Visualizer in your browser.

Optional flags:
- `python main.py --port 8080` — use a custom port
- `python main.py --no-browser` — start the server without auto-opening the browser

### 2. Run Interactive CLI Mode

```bash
python main.py --cli
```

Or pass a board and depth limit directly:

```bash
python main.py --cli --board "1 2 3 4 0 6 7 5 8" --limit 10 --auto 0.4
```

### 3. Run Unit Tests

```bash
python -m unittest discover -s tests -v
```

## Python Backend REST API

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/code` | Returns syntax-highlighted Python DLS source lines for the live code panel |
| `POST` | `/api/shuffle` | Generates a guaranteed-solvable 8-puzzle board |
| `POST` | `/api/validate` | Parses and validates custom user board input (`input_handler.py`) |
| `POST` | `/api/move` | Performs and validates a manual tile slide |
| `POST` | `/api/solve` | Runs `solve_dls()` and returns the solution path + line-by-line micro-steps |
