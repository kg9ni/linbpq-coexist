#!/usr/bin/env python3
"""Session ownership + PENDING-to-BPQ face prove against a running clerk (Mercury).

Assumes clerk already listening on 18300/28300 and owning the modem.
Does not TX on the air: only command-plane CONNECT ownership + PENDING fanout.
"""

from __future__ import annotations

import socket
import sys
import threading
import time


def recv_lines(sock: socket.socket, seconds: float = 1.0) -> list[str]:
    sock.settimeout(0.25)
    end = time.time() + seconds
    buf = b""
    lines: list[str] = []
    while time.time() < end:
        try:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line:
                    lines.append(line)
        except socket.timeout:
            continue
    return lines


def main() -> int:
    bpq = socket.create_connection(("127.0.0.1", 18300), timeout=5)
    rp = socket.create_connection(("127.0.0.1", 28300), timeout=5)

    def send(s: socket.socket, label: str, line: str) -> None:
        s.sendall((line + "\r\n").encode())
        print(f"{label} → {line}")

    send(bpq, "bpq", "LISTEN ON")
    send(rp, "rp", "LISTEN ON")
    time.sleep(0.5)
    print("bpq ←", recv_lines(bpq, 0.5))
    print("rp  ←", recv_lines(rp, 0.5))

    # RP takes outbound ownership
    send(rp, "rp", "CONNECT KG9NI W1AW")
    time.sleep(0.8)
    rp_got = recv_lines(rp, 1.0)
    bpq_got = recv_lines(bpq, 1.0)
    print("rp  ←", rp_got)
    print("bpq ←", bpq_got)

    pending = any("PENDING" in x.upper() for x in bpq_got)
    busy = any("BUSY" in x.upper() for x in bpq_got)
    # BPQ tries CONNECT while RP owns — expect BUSY from clerk
    send(bpq, "bpq", "CONNECT KG9NI K7XX")
    time.sleep(0.5)
    bpq_busy = recv_lines(bpq, 0.8)
    print("bpq ←", bpq_busy)
    blocked = any(x.strip().upper() == "BUSY" for x in bpq_busy)

    send(rp, "rp", "DISCONNECT")
    time.sleep(0.8)
    print("bpq ←", recv_lines(bpq, 1.0))
    print("rp  ←", recv_lines(rp, 1.0))

    bpq.close()
    rp.close()

    ok = True
    if not (pending or busy):
        print("WARN: no PENDING/BUSY seen on bpq during RP CONNECT (modem may have rejected CONNECT)")
    if not blocked:
        print("FAIL: bpq CONNECT was not blocked with BUSY while RP owned")
        ok = False
    else:
        print("PASS: bpq CONNECT blocked with BUSY while RP owned session")
    if pending:
        print("PASS: PENDING delivered to bpq face during RP ownership attempt")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
