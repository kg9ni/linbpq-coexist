#!/usr/bin/env python3
"""VARA second-door clerk — local multi-face mux in front of one VARA-style modem.

linbpq attaches to the BPQ face (single client). RadioPost Gateway and P2P clients
attach to the RP face (multiple clients). The clerk owns the real modem TCP pair.

Only one session may TX at a time (owner + PENDING/BUSY to others). Shared HF radio /
INTERLOCK still mean only one path keys the air.

See ../SECOND-DOOR.md.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import re
import signal
import sys
import itertools
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

LOG = logging.getLogger("vara-second-door")

# UTC-day connection tallies. Sidecar under logs/clerk-day/ so a clerk restart
# mid-day keeps the count. Face JSON also carries the same fields.
DAY_TALLY_PROFILES = frozenset({"data2g-beta1", "mercury", "opennms", "ion"})


def utc_day_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")

CONNECTED_RE = re.compile(
    r"^CONNECTED\s+(\S+)\s+(\S+)", re.IGNORECASE
)
CONNECTED_ONE_RE = re.compile(r"^CONNECTED\s+(\S+)\s*$", re.IGNORECASE)
MERCURY_CALL_HELD_RE = re.compile(
    r"CALL held?:\s*(.+)$", re.IGNORECASE
)
# linbpq's VARA driver often ships session bytes as a quoted line on the *command*
# port (`"text"`). Real VARA accepts that; opennmsmodem answers WRONG and expects
# those bytes on the data port instead.
VARA_QUOTED_CMD_RE = re.compile(r'^"(.*)"$')
PTT_HELD_GRACE_S = 3.0
# Gateway + P2P (+ spare) on one RP face.
MAX_RP_CLIENTS = 3


def vara_quoted_payload(line: str) -> Optional[str]:
    """Return payload if `line` is a VARA-style quoted cmd, else None."""
    m = VARA_QUOTED_CMD_RE.match(line.strip())
    if not m:
        return None
    # VARA doubles a quote inside the payload as ""
    return m.group(1).replace('""', '"')


def parse_hostport(s: str) -> tuple[str, int]:
    host, _, port = s.rpartition(":")
    if not host or not port:
        raise ValueError(f"expected host:port, got {s!r}")
    return host, int(port)


@dataclass
class Profile:
    name: str
    label: str
    modem_cmd: str
    modem_data: str
    bpq_cmd: str
    bpq_data: str
    rp_cmd: str
    rp_data: str
    rp_scheme: str
    bpq_callsigns: list[str] = field(default_factory=list)
    rp_callsigns: list[str] = field(default_factory=list)
    status_log_dir: Optional[str] = None

    @classmethod
    def load(cls, name: str, path: Path) -> "Profile":
        data = json.loads(path.read_text())
        if name not in data:
            raise SystemExit(f"unknown profile {name!r}; have {sorted(data)}")
        raw = data[name]
        return cls(name=name, **{k: v for k, v in raw.items() if k != "notes"})


class LineBuffer:
    """Split VARA-style lines. Accepts CR, LF, or CRLF; never leaves a stray LF."""

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, data: bytes) -> list[str]:
        self._buf += data.decode("utf-8", "replace")
        lines: list[str] = []
        while self._buf:
            cr = self._buf.find("\r")
            lf = self._buf.find("\n")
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
            line = self._buf[:i]
            self._buf = self._buf[i + skip :]
            if line != "":
                lines.append(line)
        return lines


class Face:
    """One app-facing VARA command (+ optional data) connection (BPQ: single slot)."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.cmd_reader: Optional[asyncio.StreamReader] = None
        self.cmd_writer: Optional[asyncio.StreamWriter] = None
        self.data_reader: Optional[asyncio.StreamReader] = None
        self.data_writer: Optional[asyncio.StreamWriter] = None
        self.listen_wanted = False
        self.mycalls: list[str] = []

    @property
    def cmd_up(self) -> bool:
        return self.cmd_writer is not None and not self.cmd_writer.is_closing()

    async def send_cmd_line(self, line: str) -> None:
        if not self.cmd_up:
            return
        assert self.cmd_writer is not None
        self.cmd_writer.write((line + "\r").encode())
        await self.cmd_writer.drain()

    async def send_data(self, data: bytes) -> None:
        if self.data_writer is None or self.data_writer.is_closing():
            return
        self.data_writer.write(data)
        await self.data_writer.drain()

    def clear_cmd(self) -> None:
        self.cmd_reader = None
        self.cmd_writer = None
        self.listen_wanted = False

    def clear_data(self) -> None:
        self.data_reader = None
        self.data_writer = None


@dataclass
class RpClient:
    """One RadioPost-side client on the shared RP face (Gateway or P2P window)."""

    cid: int
    cmd_reader: Optional[asyncio.StreamReader] = None
    cmd_writer: Optional[asyncio.StreamWriter] = None
    data_reader: Optional[asyncio.StreamReader] = None
    data_writer: Optional[asyncio.StreamWriter] = None
    listen_wanted: bool = False
    mycalls: list[str] = field(default_factory=list)

    @property
    def cmd_up(self) -> bool:
        return self.cmd_writer is not None and not self.cmd_writer.is_closing()

    @property
    def label(self) -> str:
        return f"rp#{self.cid}"

    async def send_cmd_line(self, line: str) -> None:
        if not self.cmd_up:
            return
        assert self.cmd_writer is not None
        self.cmd_writer.write((line + "\r").encode())
        await self.cmd_writer.drain()

    async def send_data(self, data: bytes) -> None:
        if self.data_writer is None or self.data_writer.is_closing():
            return
        self.data_writer.write(data)
        await self.data_writer.drain()


class Clerk:
    def __init__(self, profile: Profile) -> None:
        self.profile = profile
        self.bpq = Face("bpq")
        self.rp_clients: list[RpClient] = []
        self._rp_id_seq = itertools.count(1)
        self.modem_cmd_r: Optional[asyncio.StreamReader] = None
        self.modem_cmd_w: Optional[asyncio.StreamWriter] = None
        self.modem_data_r: Optional[asyncio.StreamReader] = None
        self.modem_data_w: Optional[asyncio.StreamWriter] = None
        # Single TX owner: "bpq" | "rp:<cid>" | None
        self.owner: Optional[str] = None
        self._pending_to_bpq = False
        # Modem reported PENDING (inbound handshake) before CONNECTED.
        # Protect LISTEN OFF / scan steps until CONNECTED, CANCELPENDING, or drop.
        self._modem_pending = False
        self._lock = asyncio.Lock()
        self._servers: list[asyncio.AbstractServer] = []
        self._tasks: list[asyncio.Task] = []
        self._stop = asyncio.Event()
        self._awaiting_ptt_owner: Optional[str] = None
        self._call_held_announced = False
        self._ptt_watch_task: Optional[asyncio.Task] = None
        # Last inbound + live session summary for the modem-status lamp window.
        self.last_inbound: Optional[dict] = None
        self.session: Optional[dict] = None
        self._status_path = (
            Path(__file__).resolve().parent.parent / "logs" / "clerk-face"
            / f"{self.profile.name}.json"
        )
        self._day_path = (
            Path(__file__).resolve().parent.parent / "logs" / "clerk-day"
            / f"{self.profile.name}.json"
        )
        self.utc_day = utc_day_str()
        self.connections_today = 0
        if self.profile.name in DAY_TALLY_PROFILES:
            self._load_day_tally()

    def _rp_by_id(self, cid: int) -> Optional[RpClient]:
        for c in self.rp_clients:
            if c.cid == cid:
                return c
        return None

    def _parse_rp_owner(self) -> Optional[int]:
        if self.owner and self.owner.startswith("rp:"):
            try:
                return int(self.owner.split(":", 1)[1])
            except ValueError:
                return None
        return None

    def _any_rp_listen(self) -> bool:
        return any(c.listen_wanted for c in self.rp_clients if c.cmd_up)

    async def start(self) -> None:
        await self._connect_modem()
        self._tasks.append(asyncio.create_task(self._modem_cmd_loop(), name="modem-cmd"))
        self._tasks.append(asyncio.create_task(self._modem_data_loop(), name="modem-data"))
        self._tasks.append(asyncio.create_task(self._serve_faces(), name="serve-faces"))
        if self.profile.status_log_dir:
            self._tasks.append(
                asyncio.create_task(self._watch_status_log(), name="status-log")
            )
        self._tasks.append(
            asyncio.create_task(self._status_publish_loop(), name="status-publish")
        )
        self._publish_status()
        LOG.info(
            "clerk up profile=%s modem=%s bpq=%s rp=%s (%s://%s) max_rp=%s",
            self.profile.name,
            self.profile.modem_cmd,
            self.profile.bpq_cmd,
            self.profile.rp_cmd,
            self.profile.rp_scheme,
            self.profile.rp_cmd,
            MAX_RP_CLIENTS,
        )

    def _load_day_tally(self) -> None:
        """Restore UTC-day connection count from sidecar (survives clerk restart)."""
        self.utc_day = utc_day_str()
        self.connections_today = 0
        try:
            raw = json.loads(self._day_path.read_text())
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(raw, dict):
            return
        if str(raw.get("utc_day") or "") != self.utc_day:
            return
        try:
            self.connections_today = max(0, int(raw.get("connections_today") or 0))
        except (TypeError, ValueError):
            self.connections_today = 0

    def _roll_day_if_needed(self) -> None:
        today = utc_day_str()
        if today == self.utc_day:
            return
        self.utc_day = today
        self.connections_today = 0

    def _persist_day_tally(self) -> None:
        if self.profile.name not in DAY_TALLY_PROFILES:
            return
        try:
            self._day_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "profile": self.profile.name,
                "utc_day": self.utc_day,
                "connections_today": self.connections_today,
            }
            self._day_path.write_text(json.dumps(payload, indent=None) + "\n")
        except OSError as err:
            LOG.debug("day tally persist failed: %s", err)

    def _note_connection(self) -> None:
        """Count one radio CONNECTED for today's UTC day (Data2G prototype)."""
        if self.profile.name not in DAY_TALLY_PROFILES:
            return
        self._roll_day_if_needed()
        self.connections_today += 1
        self._persist_day_tally()
        LOG.info(
            "day tally %s utc_day=%s connections_today=%s",
            self.profile.name,
            self.utc_day,
            self.connections_today,
        )

    def _publish_status(self) -> None:
        """Write a tiny JSON snapshot for the KG9NI modem lamp window."""
        try:
            self._status_path.parent.mkdir(parents=True, exist_ok=True)
            if self.profile.name in DAY_TALLY_PROFILES:
                self._roll_day_if_needed()
            rp = []
            for c in self.rp_clients:
                if not c.cmd_up:
                    continue
                rp.append(
                    {
                        "cid": c.cid,
                        "listen": c.listen_wanted,
                        "mycalls": list(c.mycalls),
                    }
                )
            owner = self.owner or "-"
            if isinstance(owner, str) and owner.startswith("rp:"):
                cid = self._parse_rp_owner()
                client = self._rp_by_id(cid) if cid is not None else None
                calls = ",".join(client.mycalls) if client and client.mycalls else owner
                owner_disp = f"rp:{calls or owner}"
            else:
                owner_disp = owner
            payload = {
                "profile": self.profile.name,
                "label": self.profile.label,
                "ts": datetime.now().strftime("%H:%M:%S"),
                "owner": owner_disp,
                "bpq_up": self.bpq.cmd_up,
                "bpq_listen": self.bpq.listen_wanted,
                "rp": rp,
                "rp_listen": any(x.get("listen") for x in rp),
                "modem_up": self.modem_cmd_w is not None
                and not self.modem_cmd_w.is_closing(),
                "pending": self._modem_pending,
                "session": self.session,
                "last_inbound": self.last_inbound,
            }
            if self.profile.name in DAY_TALLY_PROFILES:
                payload["utc_day"] = self.utc_day
                payload["connections_today"] = self.connections_today
                self._persist_day_tally()
            self._status_path.write_text(json.dumps(payload, indent=None) + "\n")
        except OSError as err:
            LOG.debug("status publish failed: %s", err)

    async def _status_publish_loop(self) -> None:
        while not self._stop.is_set():
            self._publish_status()
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                pass

    async def _connect_modem(self) -> None:
        ch, cp = parse_hostport(self.profile.modem_cmd)
        dh, dp = parse_hostport(self.profile.modem_data)
        LOG.info("connecting modem cmd %s:%s …", ch, cp)
        self.modem_cmd_r, self.modem_cmd_w = await asyncio.open_connection(ch, cp)
        LOG.info("connecting modem data %s:%s …", dh, dp)
        self.modem_data_r, self.modem_data_w = await asyncio.open_connection(dh, dp)
        LOG.info("modem linked")

    async def _serve_faces(self) -> None:
        async def accept_bpq_cmd(
            reader: asyncio.StreamReader, writer: asyncio.StreamWriter
        ) -> None:
            peer = writer.get_extra_info("peername")
            if self.bpq.cmd_up:
                LOG.warning("bpq cmd: rejecting second client %s", peer)
                writer.close()
                await writer.wait_closed()
                return
            self.bpq.cmd_reader, self.bpq.cmd_writer = reader, writer
            LOG.info("bpq cmd connected from %s", peer)
            try:
                await self._bpq_cmd_loop()
            finally:
                LOG.info("bpq cmd disconnected")
                self.bpq.clear_cmd()
                if self.owner == "bpq":
                    await self._clear_owner("bpq-cmd-gone")
                await self._refresh_listen()
                await self._push_modem_mycall()

        async def accept_bpq_data(
            reader: asyncio.StreamReader, writer: asyncio.StreamWriter
        ) -> None:
            peer = writer.get_extra_info("peername")
            if self.bpq.data_writer is not None and not self.bpq.data_writer.is_closing():
                LOG.warning("bpq data: rejecting second client %s", peer)
                writer.close()
                await writer.wait_closed()
                return
            self.bpq.data_reader, self.bpq.data_writer = reader, writer
            LOG.info("bpq data connected from %s", peer)
            try:
                await self._bpq_data_loop()
            finally:
                LOG.info("bpq data disconnected")
                self.bpq.clear_data()

        async def accept_rp_cmd(
            reader: asyncio.StreamReader, writer: asyncio.StreamWriter
        ) -> None:
            peer = writer.get_extra_info("peername")
            live = [c for c in self.rp_clients if c.cmd_up]
            if len(live) >= MAX_RP_CLIENTS:
                LOG.warning("rp cmd: rejecting client %s (max %s)", peer, MAX_RP_CLIENTS)
                writer.close()
                await writer.wait_closed()
                return
            client = RpClient(cid=next(self._rp_id_seq), cmd_reader=reader, cmd_writer=writer)
            self.rp_clients.append(client)
            LOG.info("%s cmd connected from %s (rp clients=%s)", client.label, peer, len(live) + 1)
            try:
                await self._rp_cmd_loop(client)
            finally:
                LOG.info("%s cmd disconnected", client.label)
                was_owner = self.owner == f"rp:{client.cid}"
                client.cmd_reader = None
                client.cmd_writer = None
                client.listen_wanted = False
                client.mycalls = []
                self.rp_clients = [c for c in self.rp_clients if c.cmd_up or c.data_writer]
                if was_owner:
                    await self._clear_owner("rp-cmd-gone")
                await self._refresh_listen()
                await self._push_modem_mycall()

        async def accept_rp_data(
            reader: asyncio.StreamReader, writer: asyncio.StreamWriter
        ) -> None:
            peer = writer.get_extra_info("peername")
            # Pair with oldest RP client that has cmd but no data yet.
            target: Optional[RpClient] = None
            for c in self.rp_clients:
                if c.cmd_up and (c.data_writer is None or c.data_writer.is_closing()):
                    target = c
                    break
            if target is None:
                LOG.warning("rp data: no unpaired cmd client for %s — rejecting", peer)
                writer.close()
                await writer.wait_closed()
                return
            target.data_reader, target.data_writer = reader, writer
            LOG.info("%s data connected from %s", target.label, peer)
            try:
                await self._rp_data_loop(target)
            finally:
                LOG.info("%s data disconnected", target.label)
                target.data_reader = None
                target.data_writer = None
                if not target.cmd_up:
                    self.rp_clients = [c for c in self.rp_clients if c is not target]

        bch, bcp = parse_hostport(self.profile.bpq_cmd)
        bdh, bdp = parse_hostport(self.profile.bpq_data)
        rch, rcp = parse_hostport(self.profile.rp_cmd)
        rdh, rdp = parse_hostport(self.profile.rp_data)

        for handler, host, port, label in (
            (accept_bpq_cmd, bch, bcp, "bpq cmd"),
            (accept_bpq_data, bdh, bdp, "bpq data"),
            (accept_rp_cmd, rch, rcp, "rp cmd"),
            (accept_rp_data, rdh, rdp, "rp data"),
        ):
            srv = await asyncio.start_server(handler, host, port)
            self._servers.append(srv)
            LOG.info("listening %s %s:%s", label, host, port)

        await self._stop.wait()

    async def _bpq_cmd_loop(self) -> None:
        assert self.bpq.cmd_reader is not None
        buf = LineBuffer()
        while not self._stop.is_set():
            try:
                chunk = await self.bpq.cmd_reader.read(4096)
            except (ConnectionError, asyncio.IncompleteReadError):
                break
            if not chunk:
                break
            for line in buf.feed(chunk):
                await self._handle_bpq_command(line)

    async def _bpq_data_loop(self) -> None:
        assert self.bpq.data_reader is not None
        while not self._stop.is_set():
            try:
                chunk = await self.bpq.data_reader.read(8192)
            except (ConnectionError, asyncio.IncompleteReadError):
                break
            if not chunk:
                break
            if self.owner == "bpq" and self.modem_data_w is not None:
                self.modem_data_w.write(chunk)
                await self.modem_data_w.drain()

    async def _rp_cmd_loop(self, client: RpClient) -> None:
        assert client.cmd_reader is not None
        buf = LineBuffer()
        while not self._stop.is_set():
            try:
                chunk = await client.cmd_reader.read(4096)
            except (ConnectionError, asyncio.IncompleteReadError):
                break
            if not chunk:
                break
            for line in buf.feed(chunk):
                await self._handle_rp_command(client, line)

    async def _rp_data_loop(self, client: RpClient) -> None:
        assert client.data_reader is not None
        while not self._stop.is_set():
            try:
                chunk = await client.data_reader.read(8192)
            except (ConnectionError, asyncio.IncompleteReadError):
                break
            if not chunk:
                break
            owner_token = f"rp:{client.cid}"
            if self.owner != owner_token:
                # Silent drops here starve RadioPost HELLO (session hangs; modem tx 0 B).
                LOG.warning(
                    "drop %s data %s B (owner=%s) — not forwarded to modem",
                    client.label,
                    len(chunk),
                    self.owner or "-",
                )
                continue
            if self.modem_data_w is None or self.modem_data_w.is_closing():
                LOG.warning(
                    "drop %s data %s B (modem data port down)",
                    client.label,
                    len(chunk),
                )
                continue
            self.modem_data_w.write(chunk)
            await self.modem_data_w.drain()
            LOG.info("%s data → modem: %s B", client.label, len(chunk))

    async def _modem_cmd_loop(self) -> None:
        assert self.modem_cmd_r is not None
        buf = LineBuffer()
        while not self._stop.is_set():
            try:
                chunk = await self.modem_cmd_r.read(4096)
            except (ConnectionError, asyncio.IncompleteReadError):
                LOG.error("modem cmd closed")
                break
            if not chunk:
                LOG.error("modem cmd EOF")
                break
            for line in buf.feed(chunk):
                await self._handle_modem_line(line)

    async def _modem_data_loop(self) -> None:
        assert self.modem_data_r is not None
        while not self._stop.is_set():
            try:
                chunk = await self.modem_data_r.read(8192)
            except (ConnectionError, asyncio.IncompleteReadError):
                break
            if not chunk:
                break
            if self.owner == "bpq":
                await self.bpq.send_data(chunk)
            else:
                cid = self._parse_rp_owner()
                if cid is not None:
                    client = self._rp_by_id(cid)
                    if client is not None:
                        await client.send_data(chunk)

    async def _modem_send_line(self, line: str) -> None:
        if self.modem_cmd_w is None or self.modem_cmd_w.is_closing():
            return
        LOG.debug("→ modem: %s", line)
        self.modem_cmd_w.write((line + "\r").encode())
        await self.modem_cmd_w.drain()

    async def _push_modem_mycall(self) -> None:
        calls: list[str] = []
        for c in self.bpq.mycalls:
            u = c.upper()
            if u and u not in calls:
                calls.append(u)
        for client in self.rp_clients:
            if not client.cmd_up:
                continue
            for c in client.mycalls:
                u = c.upper()
                if u and u not in calls:
                    calls.append(u)
        if not calls:
            return
        await self._modem_send_line("MYCALL " + " ".join(calls))

    async def _handle_bpq_command(self, line: str) -> None:
        upper = line.strip().upper()
        LOG.info("bpq → %s", line)

        if upper.startswith("LISTEN"):
            parts = upper.split()
            if len(parts) >= 2:
                self.bpq.listen_wanted = parts[1] == "ON"
            else:
                self.bpq.listen_wanted = "ON" in parts[1:] or upper.endswith("ON")
            await self._refresh_listen()
            await self.bpq.send_cmd_line("OK")
            return

        if upper.startswith("MYCALL"):
            parts = line.split()
            self.bpq.mycalls = [p.upper() for p in parts[1:]]
            # Keep local union updated, but do not rewrite modem MYCALL while
            # another face owns the air (Gateway/client mux poke mid-session).
            if self.owner is None or self.owner == "bpq":
                await self._push_modem_mycall()
            else:
                LOG.debug(
                    "defer bpq MYCALL push while owner=%s", self.owner
                )
            await self.bpq.send_cmd_line("OK")
            return

        if upper.startswith("CONNECT"):
            async with self._lock:
                if self.owner is not None and self.owner != "bpq":
                    await self.bpq.send_cmd_line("BUSY")
                    return
                self.owner = "bpq"
            await self._modem_send_line(line)
            self._arm_ptt_watch("bpq")
            return

        if upper.startswith("DISCONNECT") or upper.startswith("ABORT"):
            if self.owner is not None and self.owner != "bpq":
                LOG.warning(
                    "ignore bpq %s (owner=%s)",
                    line.strip().split()[0],
                    self.owner,
                )
                return
            self._clear_ptt_watch()
            await self._modem_send_line(line)
            return

        if self.owner is not None and self.owner != "bpq":
            if upper.startswith(("CONNECT", "CQFRAME", "CQ ")):
                await self.bpq.send_cmd_line("BUSY")
                return
            LOG.debug("ignore bpq cmd while owner=%s: %s", self.owner, line[:80])
            return

        if await self._forward_quoted_cmd_as_data(line, owner_ok=(self.owner == "bpq")):
            return

        await self._modem_send_line(line)

    async def _handle_rp_command(self, client: RpClient, line: str) -> None:
        upper = line.strip().upper()
        LOG.info("%s → %s", client.label, line)
        owner_token = f"rp:{client.cid}"

        if upper.startswith("LISTEN"):
            parts = upper.split()
            if len(parts) >= 2:
                client.listen_wanted = parts[1] == "ON"
            else:
                client.listen_wanted = "ON" in parts[1:] or upper.endswith("ON")
            await self._refresh_listen()
            await client.send_cmd_line("OK")
            return

        if upper.startswith("MYCALL"):
            parts = line.split()
            client.mycalls = [p.upper() for p in parts[1:]]
            if self.owner is None or self.owner == owner_token:
                await self._push_modem_mycall()
            else:
                LOG.debug(
                    "defer %s MYCALL push while owner=%s",
                    client.label,
                    self.owner,
                )
            await client.send_cmd_line("OK")
            return

        if upper.startswith("CONNECT"):
            async with self._lock:
                if self.owner is not None and self.owner != owner_token:
                    await client.send_cmd_line("BUSY")
                    return
                self.owner = owner_token
            await self._set_pending_bpq(True)
            await self._busy_other_rp(client.cid, True)
            await self._modem_send_line(line)
            self._arm_ptt_watch(owner_token)
            return

        if upper.startswith("DISCONNECT") or upper.startswith("ABORT"):
            # Only the session owner (or no owner yet) may tear the modem down.
            # A listening Gateway on another RP face used to kill outbound calls
            # (~20 ms after CONNECTED) when clerk forwarded its DISCONNECT ungarded.
            if self.owner is not None and self.owner != owner_token:
                LOG.warning(
                    "ignore %s %s (owner=%s)",
                    client.label,
                    line.strip().split()[0],
                    self.owner,
                )
                return
            self._clear_ptt_watch()
            await self._modem_send_line(line)
            return

        if self.owner is not None and self.owner != owner_token:
            if upper.startswith(("CONNECT", "CQFRAME", "CQ ")):
                await client.send_cmd_line("BUSY")
                return
            # Non-owner must not poke the live modem (LISTEN/BW/MYCALL/SN chatter).
            LOG.debug(
                "ignore %s cmd while owner=%s: %s",
                client.label,
                self.owner,
                line[:80],
            )
            return

        if await self._forward_quoted_cmd_as_data(
            line, owner_ok=(self.owner == owner_token)
        ):
            return

        await self._modem_send_line(line)

    async def _forward_quoted_cmd_as_data(self, line: str, owner_ok: bool) -> bool:
        """If `line` is VARA quoted session text, write it to the modem data port.

        Returns True when handled (caller must not also send it as a command).
        """
        payload = vara_quoted_payload(line)
        if payload is None:
            return False
        if not owner_ok or self.modem_data_w is None or self.modem_data_w.is_closing():
            LOG.warning(
                "dropping quoted cmd (owner_ok=%s data_up=%s): %s",
                owner_ok,
                self.modem_data_w is not None
                and not self.modem_data_w.is_closing(),
                line[:80],
            )
            return True
        data = payload.encode("utf-8", "replace")
        if not data.endswith(b"\r") and not data.endswith(b"\n"):
            data += b"\r"
        LOG.info("quoted cmd → modem data (%d bytes)", len(data))
        self.modem_data_w.write(data)
        await self.modem_data_w.drain()
        return True

    async def _handle_modem_line(self, line: str) -> None:
        LOG.info("modem ← %s", line)
        upper = line.upper()

        m = CONNECTED_RE.match(line.strip()) or CONNECTED_ONE_RE.match(line.strip())
        if m:
            self._modem_pending = False
            self._clear_ptt_watch()
            await self._on_connected(line, m)
            return

        if upper.startswith("PENDING"):
            if not self._modem_pending:
                LOG.info("modem PENDING (inbound handshake; hold LISTEN ON)")
            self._modem_pending = True
            self._publish_status()
            await self._fanout_cmd(line)
            return

        if upper.startswith("CANCELPENDING"):
            self._modem_pending = False
            self._publish_status()
            await self._fanout_cmd(line)
            return

        if upper.startswith("PTT ON"):
            await self._note_first_ptt()
            await self._fanout_cmd(line)
            return

        if upper.startswith("DISCONNECTED"):
            self._modem_pending = False
            self._clear_ptt_watch()
            await self._fanout_cmd(line)
            if self.owner is not None:
                await self._clear_owner("modem-disconnected")
            return

        # WRONG is a rejected *command*, not a link drop. linbpq sometimes sends
        # session text as quoted cmd lines; opennmsmodem answers WRONG. Clearing
        # owner here made the session look dead while CONNECTED stayed up.
        if upper.startswith("WRONG"):
            await self._fanout_cmd(line)
            if self._awaiting_ptt_owner is not None:
                self._clear_ptt_watch()
                if self.owner is not None:
                    await self._clear_owner("modem-wrong-before-connect")
            return

        # REGISTERED is MYCALL housekeeping. After a failed BPQ outbound, stock
        # linbpq can leave the port Attached; fanout of REGISTERED then lands in
        # the BBS forward script and the session never drops (Mercury 2026-12-07).
        if upper.startswith("REGISTERED"):
            return

        await self._fanout_cmd(line)

    async def _on_connected(self, line: str, m: re.Match) -> None:
        groups = m.groups()
        if len(groups) >= 2:
            a, b = groups[0].upper(), groups[1].upper()
            called, peer = b, a
        else:
            peer = groups[0].upper()
            called = ""

        side, rp_client = self._route_called(called, peer)
        async with self._lock:
            if self.owner is None:
                if side == "bpq":
                    self.owner = "bpq"
                elif rp_client is not None:
                    self.owner = f"rp:{rp_client.cid}"
                else:
                    self.owner = "bpq"
            # Keep existing outbound owner if already set.
            if self.owner == "bpq":
                side = "bpq"
                rp_client = None
            elif self.owner.startswith("rp:"):
                side = "rp"
                cid = self._parse_rp_owner()
                rp_client = self._rp_by_id(cid) if cid is not None else rp_client

        LOG.info(
            "CONNECTED routed to %s (called=%s peer=%s owner=%s)",
            side if side == "bpq" else (rp_client.label if rp_client else "rp?"),
            called,
            peer,
            self.owner,
        )
        side_name = "bpq" if side == "bpq" or rp_client is None else "rp"
        now = datetime.now().strftime("%H:%M:%S")
        self.last_inbound = {
            "called": called or "?",
            "peer": peer or "?",
            "side": side_name,
            "ts": now,
        }
        self.session = {
            "called": called or "?",
            "peer": peer or "?",
            "side": side_name,
            "since": now,
        }
        self._note_connection()
        self._publish_status()

        if side == "bpq" or rp_client is None:
            await self.bpq.send_cmd_line(line)
            await self._fanout_rp_cmd("BUSY ON")
            await self._fanout_rp_cmd("PENDING")
        else:
            await rp_client.send_cmd_line(line)
            await self.bpq.send_cmd_line("BUSY ON")
            await self.bpq.send_cmd_line("PENDING")
            await self._set_pending_bpq(True)
            await self._busy_other_rp(rp_client.cid, True)

    @staticmethod
    def _call_matches(called: str, sign: str) -> bool:
        """Exact callsign match only.

        Bare ``KG9NI`` must not steal ``KG9NI-1`` (BBS) onto the RP face. The old
        ``startswith(sign + "-")`` rule did that: inbound KB9PVH→KG9NI-1 was routed
        to Gateway, BPQ never saw CONNECTED, and the modem got Abort ~1s later.
        """
        return called.upper() == sign.upper()

    def _route_called(
        self, called: str, peer: str
    ) -> tuple[str, Optional[RpClient]]:
        """Return ('bpq', None) or ('rp', client)."""
        c = called.upper()
        # Longer SSIDs first (KG9NI-2 / KG9NI-3 before any shorter forms).
        rp_signs = sorted(self.profile.rp_callsigns, key=lambda s: -len(s))
        bpq_signs = sorted(self.profile.bpq_callsigns, key=lambda s: -len(s))

        for sign in rp_signs:
            if not self._call_matches(c, sign):
                continue
            for client in self.rp_clients:
                if not client.cmd_up:
                    continue
                for mc in client.mycalls:
                    if self._call_matches(c, mc) or mc.upper() == sign.upper():
                        return "rp", client
            for client in self.rp_clients:
                if client.cmd_up and client.listen_wanted:
                    return "rp", client
            return "rp", next((x for x in self.rp_clients if x.cmd_up), None)

        for sign in bpq_signs:
            if self._call_matches(c, sign):
                return "bpq", None

        if self._any_rp_listen() and not self.bpq.listen_wanted:
            for client in self.rp_clients:
                if client.cmd_up and client.listen_wanted:
                    return "rp", client
        return "bpq", None

    async def _fanout_cmd(self, line: str) -> None:
        await self.bpq.send_cmd_line(line)
        await self._fanout_rp_cmd(line)

    async def _fanout_rp_cmd(self, line: str) -> None:
        for client in list(self.rp_clients):
            if client.cmd_up:
                await client.send_cmd_line(line)

    async def _busy_other_rp(self, except_cid: int, on: bool) -> None:
        msg_on = ("BUSY ON", "PENDING")
        msg_off = ("BUSY OFF", "CANCELPENDING")
        for client in list(self.rp_clients):
            if not client.cmd_up or client.cid == except_cid:
                continue
            for msg in msg_on if on else msg_off:
                await client.send_cmd_line(msg)

    async def _refresh_listen(self) -> None:
        # When BPQ is attached and has asked for LISTEN OFF (scan step or outbound
        # forward prep), do not keep the real modem listening just because Gateway
        # or P2P still want listen. That OR kept Data2G in LISTEN during a Port 9
        # BBS forward → BusyHold forever, never CONNECT (2026-12-07 KC9MTP).
        rp_listen = self._any_rp_listen()
        if self.bpq.cmd_up and not self.bpq.listen_wanted:
            want = False
            if rp_listen:
                LOG.info(
                    "BPQ LISTEN OFF vetoes RP listen (bpq_up=%s rp_listen=%s owner=%s)",
                    self.bpq.cmd_up,
                    rp_listen,
                    self.owner or "-",
                )
        else:
            want = self.bpq.listen_wanted or rp_listen
        # linbpq often toggles Listen around BW changes. Applying LISTEN OFF to the
        # real modem while a session is up makes opennmsmodem/VARA close the link
        # (seen as Listen(false) → Closing mid-CONNECTED).
        if not want and self.owner is not None:
            # Protects bare KG9NI / KG9NI-1 KEYS-BBS sessions: linbpq often toggles
            # Listen around BW/scan steps; applying OFF mid-session drops the link.
            LOG.info(
                "skip LISTEN OFF while session owner=%s (bpq_listen=%s rp_listen=%s)",
                self.owner,
                self.bpq.listen_wanted,
                rp_listen,
            )
            return
        # Same idea before CONNECTED: PENDING means the modem is answering a call.
        # Scan LISTEN OFF here aborts the handshake (Mercury/K7EK 2026-12-07).
        if not want and self._modem_pending:
            LOG.info(
                "skip LISTEN OFF while modem PENDING (bpq_listen=%s rp_listen=%s)",
                self.bpq.listen_wanted,
                rp_listen,
            )
            return
        await self._modem_send_line("LISTEN ON" if want else "LISTEN OFF")
        self._publish_status()

    async def _set_pending_bpq(self, on: bool) -> None:
        if on and not self._pending_to_bpq:
            await self.bpq.send_cmd_line("PENDING")
            await self.bpq.send_cmd_line("BUSY ON")
            self._pending_to_bpq = True
            LOG.info("PENDING/BUSY ON → bpq face (RP session; one TX at a time)")
        elif not on and self._pending_to_bpq:
            await self.bpq.send_cmd_line("CANCELPENDING")
            await self.bpq.send_cmd_line("BUSY OFF")
            self._pending_to_bpq = False
            LOG.info("CANCELPENDING/BUSY OFF → bpq face")

    async def _clear_owner(self, why: str) -> None:
        LOG.info("clear owner was=%s (%s)", self.owner, why)
        was = self.owner
        self.owner = None
        self._clear_ptt_watch()
        if was is not None and was.startswith("rp:"):
            await self._set_pending_bpq(False)
            cid = None
            try:
                cid = int(was.split(":", 1)[1])
            except ValueError:
                pass
            if cid is not None:
                await self._busy_other_rp(cid, False)
        await self.bpq.send_cmd_line("BUSY OFF")
        await self._fanout_rp_cmd("BUSY OFF")
        self.session = None
        # Apply Listen / MYCALL deferred while another face owned the air.
        await self._push_modem_mycall()
        await self._refresh_listen()
        self._publish_status()

    def _arm_ptt_watch(self, owner_token: str) -> None:
        self._clear_ptt_watch()
        self._awaiting_ptt_owner = owner_token
        self._call_held_announced = False
        self._ptt_watch_task = asyncio.create_task(
            self._ptt_watch_timeout(), name="ptt-watch"
        )

    def _clear_ptt_watch(self) -> None:
        self._awaiting_ptt_owner = None
        self._call_held_announced = False
        if self._ptt_watch_task is not None and not self._ptt_watch_task.done():
            self._ptt_watch_task.cancel()
        self._ptt_watch_task = None

    async def _ptt_watch_timeout(self) -> None:
        try:
            await asyncio.sleep(PTT_HELD_GRACE_S)
        except asyncio.CancelledError:
            return
        if self._awaiting_ptt_owner and not self._call_held_announced:
            await self._announce_call_held(
                "no TX yet — modem may be deferring the CALL"
            )

    async def _send_to_owner(self, line: str) -> None:
        if self._awaiting_ptt_owner == "bpq":
            await self.bpq.send_cmd_line(line)
            return
        if self._awaiting_ptt_owner and self._awaiting_ptt_owner.startswith("rp:"):
            cid = self._parse_owner_cid(self._awaiting_ptt_owner)
            client = self._rp_by_id(cid) if cid is not None else None
            if client is not None:
                await client.send_cmd_line(line)

    @staticmethod
    def _parse_owner_cid(token: str) -> Optional[int]:
        try:
            return int(token.split(":", 1)[1])
        except (IndexError, ValueError):
            return None

    async def _announce_call_held(self, detail: str) -> None:
        if self._awaiting_ptt_owner is None:
            return
        self._call_held_announced = True
        msg = f"CALL HELD {detail}"
        await self._send_to_owner(msg)
        LOG.info("%s → %s", msg, self._awaiting_ptt_owner)

    async def _note_first_ptt(self) -> None:
        if self._awaiting_ptt_owner is None:
            return
        if self._call_held_announced:
            await self._send_to_owner("CALL RESUMED")
            LOG.info("CALL RESUMED → %s", self._awaiting_ptt_owner)
        self._clear_ptt_watch()

    async def _watch_status_log(self) -> None:
        log_dir = Path(self.profile.status_log_dir or "")
        if not log_dir.is_dir():
            LOG.warning("status_log_dir missing: %s", log_dir)
            return
        path: Optional[Path] = None
        pos = 0
        while not self._stop.is_set():
            day = datetime.now().strftime("%Y-%m-%d")
            candidate = log_dir / f"mercury_{day}.log"
            if not candidate.is_file():
                files = sorted(log_dir.glob("mercury_*.log"))
                candidate = files[-1] if files else candidate
            if candidate != path:
                path = candidate
                pos = path.stat().st_size if path.is_file() else 0
                LOG.info("watching modem status log %s @ %s", path, pos)
            try:
                if path is None or not path.is_file():
                    await asyncio.sleep(1.0)
                    continue
                size = path.stat().st_size
                if size < pos:
                    pos = 0
                if size > pos:
                    with path.open("r", errors="replace") as f:
                        f.seek(pos)
                        chunk = f.read()
                        pos = f.tell()
                    for raw in chunk.splitlines():
                        m = MERCURY_CALL_HELD_RE.search(raw)
                        if not m:
                            continue
                        detail = m.group(1).strip()
                        if self._awaiting_ptt_owner:
                            await self._announce_call_held(detail)
                await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                LOG.warning("status log watch: %s", exc)
                await asyncio.sleep(2.0)

    async def stop(self) -> None:
        self._stop.set()
        self._clear_ptt_watch()
        for s in self._servers:
            s.close()
            await s.wait_closed()
        writers = [self.modem_cmd_w, self.modem_data_w, self.bpq.cmd_writer]
        for c in self.rp_clients:
            writers.append(c.cmd_writer)
        for w in writers:
            if w is not None and not w.is_closing():
                w.close()
        for t in self._tasks:
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)


async def amain(argv: list[str]) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", default="mercury", help="name in profiles.json")
    ap.add_argument("--profiles", type=Path, default=here / "profiles.json")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="also append clerk lines here (face tags: who sent DISCONNECT)",
    )
    args = ap.parse_args(argv)

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log_file is not None:
        args.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(args.log_file, encoding="utf-8"))
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
        force=True,
    )
    profile = Profile.load(args.profile, args.profiles)
    clerk = Clerk(profile)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(clerk.stop()))

    await clerk.start()
    await clerk._stop.wait()
    return 0


def main() -> None:
    try:
        raise SystemExit(asyncio.run(amain(sys.argv[1:])))
    except KeyboardInterrupt:
        raise SystemExit(0)


if __name__ == "__main__":
    main()
