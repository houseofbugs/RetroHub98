#!/usr/bin/env python3
"""Headless entry-point wrapper for RetroHub 98 (backwards compatible with `py server.py`)."""

import sys
from retrohub98 import main

if __name__ == "__main__":
    if "--headless" not in sys.argv and "--console" not in sys.argv:
        sys.argv.append("--headless")
    # Support positional port argument like `py server.py 1337`
    if len(sys.argv) >= 2 and sys.argv[1].isdigit():
        port = sys.argv.pop(1)
        sys.argv.extend(["--port", port])
    main()
