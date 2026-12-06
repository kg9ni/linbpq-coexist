#!/usr/bin/env python3
"""Prove: clerk RP face LISTEN stays up while linbpq keeps scanning (no Aether hold).

Attaches only to the RadioPost face (28300). Does not use RadioPost UI / companion.
Requires clerk + linbpq already on trial wiring.
"""
from __future__ import annotations

import json
import socket
import sys
import time
import xmlrpc.client

RP_CMD = ("127.0.0.1", 28300)
HOLD_STATUS = "python3 /home/kg9ni/AetherBench/radio-lease/hold_radio.py status --live"
FLRIG = "http://127.0.0.1:12345"
SOAK_S = 20


def recv_line(sock: socket.socket, buf: bytearray, timeout: float = 3.0) -> str | None:
    sock.settimeout(timeout)
    while True:
        if b"\n" in buf or b"\r" in buf:
            raw = bytes(buf)
            for sep in (b"\r\n", b"\n", b"\r"):
                if sep in raw:
                    line, _, rest = raw.partition(sep)
                    buf[:] = rest
                    return line.decode(errors="replace").strip()
        try:
            chunk = sock.recv(4096)
        except socket.timeout:
            return None
        if not chunk:
            return None
        buf.extend(chunk)


def send(sock: socket.socket, line: str) -> None:
    sock.sendall((line + "\r\n").encode())


def flrig_vfo() -> str:
    s = xmlrpc.client.ServerProxy(FLRIG)
    return str(s.rig.get_vfo())


def aether_held() -> bool:
    import subprocess

    out = subprocess.check_output(
        ["python3", "/home/kg9ni/AetherBench/radio-lease/hold_radio.py", "status", "--live"],
        text=True,
        timeout=10,
    )
    data = json.loads(out)
    return bool(data.get("held"))


def main() -> int:
    print(f"Connecting RP face {RP_CMD[0]}:{RP_CMD[1]} …")
    sock = socket.create_connection(RP_CMD, timeout=5)
    buf = bytearray()
    # drain banner
    time.sleep(0.3)
    try:
        sock.setblocking(False)
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buf.extend(chunk)
    except BlockingIOError:
        pass
    sock.setblocking(True)

    send(sock, "MYCALL KG9NI")
    line = recv_line(sock, buf, 3.0)
    print(f"MYCALL → {line!r}")
    send(sock, "LISTEN ON")
    # Face replies OK; modem may also fan out REGISTERED / OK shortly after.
    okish = False
    for _ in range(4):
        line = recv_line(sock, buf, 2.0)
        print(f"LISTEN ON → {line!r}")
        if line and any(t in line.upper() for t in ("OK", "REGISTERED", "LISTENING")):
            okish = True
            break
    if not okish:
        print("FAIL: LISTEN ON did not return OK/REGISTERED")
        return 1

    if aether_held():
        print("FAIL: Aether radio already held before soak")
        return 1

    freqs: list[str] = []
    t0 = time.time()
    print(f"Soaking {SOAK_S}s — watching dial + hold …")
    while time.time() - t0 < SOAK_S:
        freqs.append(flrig_vfo())
        if aether_held():
            print("FAIL: Aether became held during soak (scan would park)")
            send(sock, "LISTEN OFF")
            return 1
        # keep socket alive; drain modem chatter
        while True:
            got = recv_line(sock, buf, 0.2)
            if got is None:
                break
            if got:
                print(f"  face ← {got}")
        time.sleep(1.5)

    send(sock, "LISTEN OFF")
    _ = recv_line(sock, buf, 2.0)
    sock.close()

    unique = sorted(set(freqs))
    print(f"dial samples: {unique}")
    if len(unique) < 2:
        print("FAIL: dial did not step (scanning did not resume / continue)")
        return 1
    print("PASS: LISTEN on clerk RP face + dial kept scanning + no Aether hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
