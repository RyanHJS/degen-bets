#!/usr/bin/env python3
"""Serve the public board directory on this computer only."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent / "board"
    if not (root / "index.html").is_file():
        parser.error("board/index.html is missing")
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"Forecast lab: http://127.0.0.1:{args.port}/", flush=True)
        server.serve_forever()
