import argparse
import uvicorn


def main():
    parser = argparse.ArgumentParser(description="MergeMinD Backend Server")
    parser.add_argument(
        "--port",
        type=int,
        default=7878,
        help="Port to run the server on (default: 7878)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)"
    )
    args = parser.parse_args()

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    main()
