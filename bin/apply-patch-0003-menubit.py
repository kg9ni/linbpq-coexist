#!/usr/bin/env python3
"""Apply 0003 Menubit unhide inside an isolated build tree (CRLF-safe)."""
from __future__ import annotations

import sys
from pathlib import Path

OLD_SPAN = b"<span hidden class='dropdown'"
NEW_SPAN = b"<span class='dropdown'"
OLD_BTN = b"<button hidden class='dropbtn'>"
NEW_BTN = b"<button class='dropbtn'>"


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} /path/to/build/VARA.c", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    data = path.read_bytes()
    if NEW_SPAN in data and OLD_SPAN not in data and NEW_BTN in data and OLD_BTN not in data:
        print(f"already applied: {path}")
        return 0
    if OLD_SPAN not in data or OLD_BTN not in data:
        print(f"Menubit markers not found in {path}", file=sys.stderr)
        return 1
    data = data.replace(OLD_SPAN, NEW_SPAN, 1).replace(OLD_BTN, NEW_BTN, 1)
    path.write_bytes(data)
    print(f"applied 0003 Menubit unhide: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
