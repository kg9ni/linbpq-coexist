#!/usr/bin/env python3
"""Apply 0005: show VARA PENDING on Driver Window + station summary (CRLF-safe).

Stock only updates WEB_TNCSTATE on CONNECTED / attach. During PENDING the port
looks Free and the node page says "No modem is in a contact" even while the
radio is answering. Field note 2026-12-07: K7EK calling Mercury — PTT/PENDING
for ~2 min before CONNECTED; Ernie saw nothing on the station UI.
"""
from __future__ import annotations

import sys
from pathlib import Path

MARKER = b"coexist 0005: pending visible"

OLD_PENDING = (
    b'if (VARAFirstWord((char *)Buffer, "PENDING"))\t// Save Pending state for scan control\r\n'
    b"\t{\r\n"
    b"\t\tTNC->ConnectPending = 6;\t\t\t\t// Time out after 6 Scanintervals\r\n"
    b"\t\tTNC->SeenCancelPending = 0;\t\t\t// A new heard call may be cancelled once\r\n"
    b'\t\tDebugprintfModem(TNC, "%s", Buffer);\r\n'
)

NEW_PENDING = (
    b'if (VARAFirstWord((char *)Buffer, "PENDING"))\t// Save Pending state for scan control\r\n'
    b"\t{\r\n"
    b"\t\tTNC->ConnectPending = 6;\t\t\t\t// Time out after 6 Scanintervals\r\n"
    b"\t\tTNC->SeenCancelPending = 0;\t\t\t// A new heard call may be cancelled once\r\n"
    b"\t\t/* coexist 0005: pending visible - show inbound before CONNECTED */\r\n"
    b"\t\tif (STREAM->Connected == 0 && STREAM->Connecting == 0 && STREAM->Disconnecting == 0)\r\n"
    b"\t\t{\r\n"
    b'\t\t\tstrcpy(TNC->WEB_TNCSTATE, "Incoming call (PENDING)");\r\n'
    b"\t\t\tMySetWindowText(TNC, TNC->xIDC_TNCSTATE, TNC->WEB_TNCSTATE);\r\n"
    b"\t\t}\r\n"
    b'\t\tDebugprintfModem(TNC, "%s", Buffer);\r\n'
)

OLD_CANCEL = (
    b'if (VARAFirstWord((char *)Buffer, "CANCELPENDING"))\r\n'
    b"\t{\r\n"
    b"\t\t/* Still means the modem dropped a heard call. A line with no callsign is\r\n"
    b"\t\t   one that was not for this station, so it stays off the monitor.\r\n"
    b"\t\t   A named station, or a cancel while we are on the link, is shown once. */\r\n"
    b"\t\tint named = (Buffer[13] == ' ');\r\n"
    b"\t\tint real = named || STREAM->Connected || STREAM->Connecting || STREAM->Disconnecting;\r\n"
    b"\r\n"
    b"\t\tTNC->ConnectPending = FALSE;\r\n"
)

NEW_CANCEL = (
    b'if (VARAFirstWord((char *)Buffer, "CANCELPENDING"))\r\n'
    b"\t{\r\n"
    b"\t\t/* Still means the modem dropped a heard call. A line with no callsign is\r\n"
    b"\t\t   one that was not for this station, so it stays off the monitor.\r\n"
    b"\t\t   A named station, or a cancel while we are on the link, is shown once. */\r\n"
    b"\t\tint named = (Buffer[13] == ' ');\r\n"
    b"\t\tint real = named || STREAM->Connected || STREAM->Connecting || STREAM->Disconnecting;\r\n"
    b"\r\n"
    b"\t\tTNC->ConnectPending = FALSE;\r\n"
    b"\t\t/* coexist 0005: pending visible - clear Incoming label if call dropped */\r\n"
    b"\t\tif (STREAM->Connected == 0 && STREAM->Connecting == 0 && STREAM->Attached == 0\r\n"
    b'\t\t\t&& TNC->WEB_TNCSTATE && strstr(TNC->WEB_TNCSTATE, "PENDING"))\r\n'
    b"\t\t{\r\n"
    b'\t\t\tstrcpy(TNC->WEB_TNCSTATE, "Free");\r\n'
    b"\t\t\tMySetWindowText(TNC, TNC->xIDC_TNCSTATE, TNC->WEB_TNCSTATE);\r\n"
    b"\t\t}\r\n"
)

OLD_HTTP = (
    b'\t\tif (strstr(TNC->WEB_TNCSTATE, "Connected") == NULL)\r\n'
    b"\t\t\tcontinue;\r\n"
)

NEW_HTTP = (
    b"\t\t/* coexist 0005: pending visible - also surface Incoming call (PENDING) */\r\n"
    b'\t\tif (strstr(TNC->WEB_TNCSTATE, "Connected") == NULL\r\n'
    b'\t\t\t&& strstr(TNC->WEB_TNCSTATE, "Incoming") == NULL\r\n'
    b'\t\t\t&& strstr(TNC->WEB_TNCSTATE, "PENDING") == NULL)\r\n'
    b"\t\t\tcontinue;\r\n"
)


def main() -> int:
    if len(sys.argv) != 3:
        print(
            f"usage: {sys.argv[0]} /path/to/build/VARA.c /path/to/build/HTTPcode.c",
            file=sys.stderr,
        )
        return 2
    vara_path = Path(sys.argv[1])
    http_path = Path(sys.argv[2])
    vara = vara_path.read_bytes()
    http = http_path.read_bytes()
    if MARKER in vara and MARKER in http:
        print(f"already applied: {vara_path} and {http_path}")
        return 0
    if OLD_PENDING not in vara:
        print(f"PENDING block not found in {vara_path}", file=sys.stderr)
        return 1
    if OLD_CANCEL not in vara:
        print(f"CANCELPENDING block not found in {vara_path}", file=sys.stderr)
        return 1
    if OLD_HTTP not in http:
        print(f"Connected check not found in {http_path}", file=sys.stderr)
        return 1
    vara = vara.replace(OLD_PENDING, NEW_PENDING, 1).replace(OLD_CANCEL, NEW_CANCEL, 1)
    http = http.replace(OLD_HTTP, NEW_HTTP, 1)
    vara_path.write_bytes(vara)
    http_path.write_bytes(http)
    print(f"applied 0005 pending visible: {vara_path}")
    print(f"applied 0005 pending visible: {http_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
