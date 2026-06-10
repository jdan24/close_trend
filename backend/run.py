"""Dev runner: `python run.py [--mock] [--port 8000]`."""

from __future__ import annotations

import argparse
import os


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Close-Trend backend.")
    parser.add_argument("--mock", action="store_true", help="Force synthetic data.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()

    if args.mock:
        os.environ["CLOSE_TREND_MOCK"] = "1"

    import uvicorn

    uvicorn.run(
        "app.main:app", host=args.host, port=args.port, reload=args.reload
    )


if __name__ == "__main__":
    main()
