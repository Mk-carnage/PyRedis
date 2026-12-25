"""Interactive command-line client."""

import argparse
import json
import socket


def run_client(host="127.0.0.1", port=5000):
    print(f"Connected to PyRedis at {host}:{port}")
    print("Enter commands (PING, SET, GET, DELETE, EXISTS, KEYS, EXPIRE, TTL).")
    print("Use quotes for values containing spaces. Type EXIT to quit.")

    try:
        with socket.create_connection((host, port), timeout=5) as connection:
            reader = connection.makefile("r", encoding="utf-8")
            writer = connection.makefile("w", encoding="utf-8")
            while True:
                try:
                    command = input("pyredis> ").strip()
                except EOFError:
                    break
                if not command:
                    continue
                if command.upper() in {"EXIT", "QUIT"}:
                    break
                writer.write(command + "\n")
                writer.flush()
                response_line = reader.readline()
                if not response_line:
                    print("Server disconnected.")
                    break
                response = json.loads(response_line)
                if response["ok"]:
                    print(response["result"])
                else:
                    print(f"ERROR: {response['error']}")
    except (ConnectionRefusedError, TimeoutError, OSError) as exc:
        print(f"Could not connect to PyRedis: {exc}")


def main():
    parser = argparse.ArgumentParser(description="PyRedis command-line client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    run_client(args.host, args.port)


if __name__ == "__main__":
    main()
