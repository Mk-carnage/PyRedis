# PyRedis

**PyRedis** is a Redis-inspired in-memory key-value database built from scratch in Python. It provides a TCP server, a command-line client, TTL-based expiration, and append-only-file (AOF) persistence.

> PyRedis is an educational project. It is not a drop-in replacement for Redis and does not implement the Redis wire protocol.

## Features

- In-memory key-value storage using Python dictionaries.
- TCP server that can serve multiple client connections concurrently.
- Command-line client.
- Commands: `PING`, `SET`, `GET`, `DELETE`, `EXISTS`, `KEYS`, `EXPIRE`, `EXPIREAT`, and `TTL`.
- TTL and lazy expiration.
- AOF persistence and recovery after restart.
- Write-ahead command execution: persist a write before mutating in-memory state.
- AOF recovery statistics and handling of malformed/incomplete records.
- Automated unit and TCP integration tests.

## Requirements

- Python 3.10+
- No runtime third-party dependencies.

## Quick start

Clone the repository and enter its directory:

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd pyredis
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project and development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Run PyRedis

Start the server in terminal 1:

```bash
python -m pyredis --host 127.0.0.1 --port 5000
```

Start the client in terminal 2:

```bash
python -m pyredis.client
```

You can also use the installed commands:

```bash
pyredis-server --port 5000
pyredis-client
```

The server creates `appendonly.aof` in its current working directory by default. You can choose another path:

```bash
python -m pyredis --aof ./data/appendonly.aof
```

By default, PyRedis flushes and calls `fsync` after each AOF append. For faster, less durable local experiments, `--no-fsync` disables that behavior.

## Supported commands

| Command | Example | Description |
|---|---|---|
| `PING` | `PING` | Check server availability |
| `SET` | `SET name Alex` | Store a value |
| `SET` with spaces | `SET greeting "hello world"` | Store a value containing spaces |
| `GET` | `GET name` | Retrieve a value |
| `DELETE` | `DELETE name` | Delete a key |
| `EXISTS` | `EXISTS name` | Check whether a key exists |
| `KEYS` | `KEYS` | List live keys |
| `EXPIRE` | `EXPIRE name 60` | Expire a key after 60 seconds |
| `EXPIREAT` | `EXPIREAT name 1800000000` | Set an absolute Unix expiry timestamp |
| `TTL` | `TTL name` | Get remaining seconds |

TTL return values:
- `-2`: key does not exist or has expired.
- `-1`: key exists without an expiry.
- Non-negative integer: remaining lifetime in seconds.

## Persistence model

Every successful write command is appended to the AOF. On startup, PyRedis replays the AOF in order to reconstruct the in-memory database.

For expiration, the AOF stores an absolute `EXPIREAT` timestamp rather than the original relative duration. This prevents a key's lifetime from restarting after a server restart.

The command executor uses write-ahead ordering: it appends the operation before applying the in-memory mutation. If persistence fails, the mutation is not applied.

`fsync` improves durability by asking the operating system to synchronize the file's data to storage. Actual durability still depends on the operating system, filesystem, and storage hardware.

## Run tests

```bash
pytest -v
```

The test suite covers database behavior, TTL, AOF append/recovery, command execution, persistence failure handling, and TCP integration.

## Architecture

```text
CLI client
    |
    | newline-delimited commands over TCP
    v
Threaded TCP server
    |
    v
Command executor
    |                 |
    v                 v
In-memory Database   AOF persistence
    |                 |
    v                 v
records + expiry     appendonly.aof
```

## Current limitations

- Single-process server; do not run multiple server processes against the same AOF file.
- AOF is a simple text-based educational log, not Redis' production persistence format.
- No snapshots, replication, authentication, TLS, or Redis protocol compatibility.
- AOF compaction and automatic repair/truncation of an incomplete final record are not implemented.
- The server binds to localhost by default. Review network exposure and add authentication/TLS before exposing it to untrusted networks.

## Roadmap

- Snapshot persistence and AOF compaction.
- More complete protocol and configuration support.
- FastAPI management API.
- React monitoring dashboard.
- Docker deployment.
- Tauri desktop application.

## License

MIT. See [LICENSE](LICENSE).
