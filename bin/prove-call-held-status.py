#!/usr/bin/env python3
"""Prove: after CONNECT with delayed PTT, BPQ face sees CALL HELD then CALL RESUMED.

Uses a tiny fake modem + clerk faces on ephemeral ports (does not touch live Mercury).
"""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "clerk"))
import vara_second_door as v  # noqa: E402


async def fake_modem(cmd_r, cmd_w, data_r, data_w, delay_s: float = 4.0):
    buf = v.LineBuffer()
    got_connect = asyncio.Event()

    async def read_cmds():
        while True:
            chunk = await cmd_r.read(4096)
            if not chunk:
                break
            for line in buf.feed(chunk):
                upper = line.upper()
                if upper.startswith("CONNECT"):
                    got_connect.set()
                # ACK-ish
                cmd_w.write(b"OK\r")
                await cmd_w.drain()

    reader = asyncio.create_task(read_cmds())
    await got_connect.wait()
    await asyncio.sleep(delay_s)
    cmd_w.write(b"PTT ON\r")
    await cmd_w.drain()
    await asyncio.sleep(0.3)
    cmd_w.write(b"PTT OFF\r")
    await cmd_w.drain()
    await asyncio.sleep(0.2)
    cmd_w.write(b"DISCONNECTED\r")
    await cmd_w.drain()
    await asyncio.sleep(0.5)
    reader.cancel()


async def main() -> int:
    # Bind fake modem
    m_cmd = await asyncio.start_server(lambda r, w: None, "127.0.0.1", 0)
    # We'll replace — use open_connection pattern with servers that hand off

    modem_cmd_q: asyncio.Queue = asyncio.Queue()
    modem_data_q: asyncio.Queue = asyncio.Queue()

    async def accept_cmd(r, w):
        await modem_cmd_q.put((r, w))

    async def accept_data(r, w):
        await modem_data_q.put((r, w))

    s_cmd = await asyncio.start_server(accept_cmd, "127.0.0.1", 0)
    s_data = await asyncio.start_server(accept_data, "127.0.0.1", 0)
    cmd_port = s_cmd.sockets[0].getsockname()[1]
    data_port = s_data.sockets[0].getsockname()[1]

    bpq_cmd_port = 18400
    bpq_data_port = 18401
    rp_cmd_port = 28400
    rp_data_port = 28401

    profile = v.Profile(
        name="test",
        label="test",
        modem_cmd=f"127.0.0.1:{cmd_port}",
        modem_data=f"127.0.0.1:{data_port}",
        bpq_cmd=f"127.0.0.1:{bpq_cmd_port}",
        bpq_data=f"127.0.0.1:{bpq_data_port}",
        rp_cmd=f"127.0.0.1:{rp_cmd_port}",
        rp_data=f"127.0.0.1:{rp_data_port}",
        rp_scheme="mercury",
        bpq_callsigns=["KG9NI-1"],
        rp_callsigns=["KG9NI-2"],
    )

    clerk = v.Clerk(profile)
    # Lower grace for prove
    v.PTT_HELD_GRACE_S = 1.5

    start_task = asyncio.create_task(clerk.start())
    await asyncio.sleep(0.3)

    m_cmd_r, m_cmd_w = await modem_cmd_q.get()
    m_data_r, m_data_w = await modem_data_q.get()
    modem_task = asyncio.create_task(
        fake_modem(m_cmd_r, m_cmd_w, m_data_r, m_data_w, delay_s=3.5)
    )

    # Attach BPQ face
    bpq = await asyncio.open_connection("127.0.0.1", bpq_cmd_port)
    bpq_r, bpq_w = bpq
    await asyncio.open_connection("127.0.0.1", bpq_data_port)

    seen: list[str] = []

    async def collect():
        buf = v.LineBuffer()
        while True:
            chunk = await bpq_r.read(4096)
            if not chunk:
                break
            for line in buf.feed(chunk):
                seen.append(line)
                print(f"bpq ← {line}")

    coll = asyncio.create_task(collect())
    await asyncio.sleep(0.2)
    bpq_w.write(b"CONNECT KG9NI K7EK\r")
    await bpq_w.drain()

    await asyncio.sleep(6.0)
    await modem_task
    await asyncio.sleep(0.5)

    await clerk.stop()
    coll.cancel()
    s_cmd.close()
    s_data.close()
    m_cmd.close()

    held = any(x.upper().startswith("CALL HELD") for x in seen)
    resumed = any(x.upper().startswith("CALL RESUMED") for x in seen)
    print(f"CALL HELD seen={held} CALL RESUMED seen={resumed}")
    if held and resumed:
        print("PASS: call-held status surfaced to BPQ face")
        return 0
    print("FAIL: expected CALL HELD then CALL RESUMED on BPQ face")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
