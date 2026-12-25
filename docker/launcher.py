#!/usr/bin/env python3
"""Run the unchanged portal server behind Docker's published port.

The original server intentionally binds to 127.0.0.1 and accepts only its
http://127.0.0.1:<port> authority. Inside a container, a loopback listener is
not reachable through Docker's port publishing, so this launcher changes only
the listening interface. Origin, Host, cookies, access checks and the database
continue to be handled by server.py without changes.

On a clean clone there is no runtime database yet. A detached container waits
for the user to run `docker compose run --rm portal` and enter a training
password in a terminal. No password or default credential is stored here.
"""

import os
import sys
import time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import server  # noqa: E402


class ContainerPortalServer(server.PortalServer):
    """PortalServer that listens on all container interfaces on the same port."""

    def __init__(self, address, db, web):
        host, port = address
        if host == "127.0.0.1":
            host = "0.0.0.0"
        super().__init__((host, port), db, web)


server.PortalServer = ContainerPortalServer


def data_dir_from_args(arguments):
    """Return the --data-dir value without consuming the server's arguments."""
    for index, argument in enumerate(arguments):
        if argument == "--data-dir" and index + 1 < len(arguments):
            return Path(arguments[index + 1])
        if argument.startswith("--data-dir="):
            return Path(argument.split("=", 1)[1])
    return APP_DIR / "runtime"


def stdin_can_prompt():
    """True for an interactive terminal or a deliberately piped stdin."""
    if sys.stdin.isatty():
        return True
    try:
        # Docker detached containers get /dev/null. Interactive `compose run`
        # gets a TTY; `docker run -i` with piped input gets a pipe.
        return os.readlink("/proc/self/fd/0") != "/dev/null"
    except OSError:
        return False


def print_first_run_help():
    print("Первый запуск: база portal.sqlite3 ещё не создана.", flush=True)
    print("В соседнем терминале выполните: docker compose run --rm portal", flush=True)
    print("Дважды введите учебный пароль (ввод скрыт), затем остановите этот", flush=True)
    print("вспомогательный запуск клавишами Ctrl+C. Портал запустится автоматически.", flush=True)


INIT_MARKER = ".portal-initialized"


def wait_for_database(database):
    """Stay alive in a detached container until the user initializes the DB."""
    print_first_run_help()
    while not (database.parent / INIT_MARKER).exists():
        time.sleep(2)
    print("База создана. Запускаю портал.", flush=True)


if __name__ == "__main__":
    database = data_dir_from_args(sys.argv[1:]) / "portal.sqlite3"
    if not database.exists() and not stdin_can_prompt():
        wait_for_database(database)
    original_initialize = server.initialize

    def initialize_and_mark(db_path, password):
        original_initialize(db_path, password)
        # The detached container waits for this marker, not merely for the
        # SQLite file. Thus it cannot migrate a half-initialized database.
        Path(db_path).parent.joinpath(INIT_MARKER).write_text("ready\n", encoding="ascii")

    server.initialize = initialize_and_mark
    try:
        server.main()
    except EOFError:
        # `docker run -i` with empty stdin can reach getpass and get EOF.
        if database.exists():
            raise
        wait_for_database(database)
        server.main()
