"""Wait until a URL answers 200. Usage: wait_http.py <url> [timeout_s]. Exit 1 on timeout."""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request


def wait_for(url: str, timeout_s: float = 60, interval_s: float = 0.5) -> bool:
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval_s)


if __name__ == "__main__":
    target, timeout = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 60
    ok = wait_for(target, timeout)
    print(f"{target}: {'up' if ok else f'not up after {timeout:.0f}s'}")
    sys.exit(0 if ok else 1)
