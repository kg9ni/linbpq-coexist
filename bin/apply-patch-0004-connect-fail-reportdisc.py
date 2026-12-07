#!/usr/bin/env python3
"""Apply 0004: ReportDISC on VARA connect-fail (CRLF-safe).

Stock DISCONNECTED-while-Connecting leaves the port Attached with
WEB_TNCSTATE "In Use by …" and never tells the node to drop the session.
Field note 2026-12-07: Mercury Port 4 forward to K7EK failed after ~5 min;
modem DISCONNECTED; clerk cleared owner; BBS never detached; BusyHold stuck
until linbpq restart.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Exact stock blocks (CRLF source). Insert ReportDISC after Connecting = FALSE
# in the DISCONNECTED handler, and after the busy-timeout Failure path.

OLD_DISC = (
    b"\tif (TNC->Streams[0].Connecting)\r\n"
    b"\t\t{\r\n"
    b"\t\t\t// Report Connect Failed, and drop back to command mode\r\n"
    b"\r\n"
    b"\t\t\tTNC->Streams[0].Connecting = FALSE;\r\n"
    b"\r\n"
    b"\t\t\tbuffptr = GetBuff();\r\n"
)

NEW_DISC = (
    b"\tif (TNC->Streams[0].Connecting)\r\n"
    b"\t\t{\r\n"
    b"\t\t\t// Report Connect Failed, and drop back to command mode\r\n"
    b"\r\n"
    b"\t\t\tTNC->Streams[0].Connecting = FALSE;\r\n"
    b"\t\t\tTNC->Streams[0].ReportDISC = TRUE; /* coexist 0004: detach attach */\r\n"
    b"\r\n"
    b"\t\t\tbuffptr = GetBuff();\r\n"
)

OLD_BUSY = (
    b"\t\t\t\t\tTNC->Streams[0].Connecting = FALSE;\r\n"
    b"\t\t\t\t\tTNC->Streams[0].ConnectTime = NOW; \r\n"
    b"\r\n"
    b"\t\t\t\t\tif (buffptr == 0) return (0);\t\t\t// No buffers, so ignore\r\n"
    b"\r\n"
    b'\t\t\t\t\tbuffptr->Len = 39;\r\n'
    b'\t\t\t\t\tmemcpy(buffptr->Data,"Sorry, Can\'t Connect - Channel is busy\\r", 39);\r\n'
)

NEW_BUSY = (
    b"\t\t\t\t\tTNC->Streams[0].Connecting = FALSE;\r\n"
    b"\t\t\t\t\tTNC->Streams[0].ReportDISC = TRUE; /* coexist 0004: detach attach */\r\n"
    b"\t\t\t\t\tTNC->Streams[0].ConnectTime = NOW; \r\n"
    b"\r\n"
    b"\t\t\t\t\tif (buffptr == 0) return (0);\t\t\t// No buffers, so ignore\r\n"
    b"\r\n"
    b'\t\t\t\t\tbuffptr->Len = 39;\r\n'
    b'\t\t\t\t\tmemcpy(buffptr->Data,"Sorry, Can\'t Connect - Channel is busy\\r", 39);\r\n'
)

MARKER = b"coexist 0004: detach attach"


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} /path/to/build/VARA.c", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    data = path.read_bytes()
    if MARKER in data:
        print(f"already applied: {path}")
        return 0
    if OLD_DISC not in data:
        print(f"DISCONNECTED Connecting block not found in {path}", file=sys.stderr)
        return 1
    if OLD_BUSY not in data:
        print(f"BusyDelay timeout block not found in {path}", file=sys.stderr)
        return 1
    data = data.replace(OLD_DISC, NEW_DISC, 1).replace(OLD_BUSY, NEW_BUSY, 1)
    path.write_bytes(data)
    print(f"applied 0004 connect-fail ReportDISC: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
