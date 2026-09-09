import argparse

import uvicorn

from app.logging import logging_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the file exchange API")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    parser.add_argument(
        "--log-level", choices=("debug", "info", "warning", "error", "critical"), default="info"
    )
    args = parser.parse_args()
    uvicorn.run(
        "app.web.app:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_config=logging_config(service="api", level=args.log_level.upper()),
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()
