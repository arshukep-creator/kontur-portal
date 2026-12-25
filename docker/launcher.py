#!/usr/bin/env python3
"""Run the unchanged portal server behind Docker's published port.

The original server intentionally binds to 127.0.0.1 and accepts only its
http://127.0.0.1:<port> authority. Inside a container, a loopback listener is
not reachable through Docker's port publishing, so this launcher changes only
the listening interface. Origin, Host, cookies, access checks and the database
continue to be handled by server.py without changes.
"""

import sys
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

if __name__ == "__main__":
    server.main()
