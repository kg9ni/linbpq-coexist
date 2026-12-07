#!/usr/bin/env python3
"""Prove multi-client RP face: two RP clients; only one TX owner at a time.

Works while linbpq holds the BPQ face (does not open a second BPQ client).
Command-plane only — no air TX required.
"""

from __future__ import annotations

import argparse
import socket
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
            while True:
                cr = buf.find(b"\r")
                lf = buf.find(b"\n")
                if cr < 0 and lf < 0:
                    break
                if cr < 0:
                    i, skip = lf, 1
                elif lf < 0:
                    i, skip = cr, 1
                elif lf == cr + 1:
                    i, skip = cr, 2
                elif cr < lf:
                    i, skip = cr, 1
                else:
                    i, skip = lf, 1
                raw, buf = buf[:i], buf[i + skip :]
                line = raw.decode("utf-8", "replace")
                if line:
                    lines.append(line)
        except socket.timeout:
            continue
        except ConnectionResetError:
            break
    return lines


def send(sock: socket.socket, label: str, line: str) -> None:
    sock.sendall((line + "\r").encode())
    print(f"{label} → {line}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rp", default="127.0.0.1:28300", help="clerk RP cmd face")
    args = ap.parse_args()
    h, _, p = args.rp.rpartition(":")
    port = int(p)

    gw = socket.create_connection((h, port), timeout=5)
    p2p = socket.create_connection((h, port), timeout=5)
    print(f"PASS: two RP clients attached on {args.rp}")

    send(gw, "gw", "MYCALL KG9NI-2")
    send(p2p, "p2p", "MYCALL KG9NI-3")
    time.sleep(0.3)
    print("gw  ←", recv_lines(gw, 0.4))
    print("p2p ←", recv_lines(p2p, 0.4))

    send(gw, "gw", "LISTEN ON")
    send(p2p, "p2p", "LISTEN ON")
    time.sleep(0.3)
    print("after LISTEN gw  ←", recv_lines(gw, 0.3))
    print("after LISTEN p2p ←", recv_lines(p2p, 0.3))

    send(gw, "gw", "CONNECT KG9NI-2 W1AW")
    time.sleep(0.9)
    gw_got = recv_lines(gw, 0.5)
    p2p_got = recv_lines(p2p, 1.0)
    print("gw  ←", gw_got)
    print("p2p ←", p2p_got)

    held = any("BUSY" in x.upper() or "PENDING" in x.upper() for x in p2p_got)

    send(p2p, "p2p", "CONNECT KG9NI K7YY")
    time.sleep(0.5)
    p2p_busy = recv_lines(p2p, 0.6)
    print("p2p CONNECT while gw owns ←", p2p_busy)
    blocked = any(x.strip().upper() == "BUSY" for x in p2p_busy)

    send(gw, "gw", "DISCONNECT")
    time.sleep(0.8)
    print("after DISCONNECT gw  ←", recv_lines(gw, 0.8))
    print("after DISCONNECT p2p ←", recv_lines(p2p, 0.8))

    gw.close()
    p2p.close()

    ok = blocked
    if not held:
        print("WARN: p2p did not see BUSY/PENDING during gw CONNECT (may still PASS if CONNECT blocked)")
    if not blocked:
        print("FAIL: p2p CONNECT not blocked with BUSY while gw owned (one-TX rule)")
    if ok:
        print("PASS: multi-RP attach + single TX owner")
        return 0
    print("FAIL: multi-RP prove")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
