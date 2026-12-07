#!/usr/bin/env python3
"""Apply 0006: do not let energy BUSY (CDBusy) freeze RIGCONTROL scan (CRLF-safe).

Stock case-6 scan permission holds the dial while CDBusy *or* PTTState *or*
ConnectPending. On HF, OpenNMS/Data2G flap BUSY ON/OFF from band energy, so the
shared INTERLOCK group parks the dial on noise that is not for us.

Hold only for our own key-down (PTTState, via 0002) and protocol hold
(ConnectPending from PENDING / PTT bridge). Channel State Busy UI is unchanged.
"""
from __future__ import annotations

import sys
from pathlib import Path

MARKER = b"coexist 0006: scan ignores CDBusy"

OLD = (
    b"\t\t\tint hold = 0;\r\n"
    b"\r\n"
    b"\t\t\t/* Still hearing someone, or we are transmitting: stay on this frequency. */\r\n"
    b"\t\t\tif ((TNC->BusyFlags & CDBusy) || TNC->PTTState)\r\n"
    b"\t\t\t\thold = 1;\r\n"
)

NEW = (
    b"\t\t\tint hold = 0;\r\n"
    b"\r\n"
    b"\t\t\t/* coexist 0006: scan ignores CDBusy - energy BUSY is not for-us.\r\n"
    b"\t\t\t   Stay parked only while we are keying (PTTState) or ConnectPending\r\n"
    b"\t\t\t   (PENDING / PTT bridge from 0002). Channel State Busy UI unchanged. */\r\n"
    b"\t\t\tif (TNC->PTTState)\r\n"
    b"\t\t\t\thold = 1;\r\n"
)


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "VARA.c")
    data = path.read_bytes()
    if MARKER in data:
        print(f"{path}: 0006 already applied")
        return 0
    if OLD not in data:
        print(f"{path}: expected case-6 hold block not found", file=sys.stderr)
        return 1
    path.write_bytes(data.replace(OLD, NEW, 1))
    print(f"{path}: applied 0006 (scan ignores CDBusy)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
