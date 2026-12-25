"""Allow `python -m pyredis` to launch the server."""

import argparse

from .commands import CommandExecutor
from .database import Database
from .persistence import AOF
from .server import create_server


def main():
    parser = argparse.ArgumentParser(description="PyRedis server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--aof", default="appendonly.aof")
    parser.add_argument("--no-fsync", action="store_true",
                        help="Disable fsync (faster, less durable)")
    args = parser.parse_args()

    db = Database()
    aof = AOF(args.aof, fsync=not args.no_fsync)
    stats = aof.replay(db)
    print(f"AOF recovery: {stats}")

    executor = CommandExecutor(db, aof)
    server = create_server(executor, args.host, args.port)

    print(f"PyRedis listening on {args.host}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down PyRedis...")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
