"""Classical standard-ID CAN diagnostics for an illustrative BMS protocol."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import struct
import csv
import re
import socket
import time
from collections import Counter, defaultdict

@dataclass(frozen=True)
class Frame:
    timestamp_ms: int
    can_id: int
    data: bytes

def decode(frame):
    if not (isinstance(frame.timestamp_ms, int) and frame.timestamp_ms >= 0
            and isinstance(frame.can_id, int) and 0 <= frame.can_id <= 0x7ff
            and isinstance(frame.data, bytes) and len(frame.data) <= 8):
        raise ValueError("invalid standard CAN frame")
    if frame.can_id == 0x180:
        if len(frame.data) != 6:
            raise ValueError("BMS frame length")
        mv, ma, temp = struct.unpack(">Hhh", frame.data)
        return {"kind": "battery", "voltage_V": mv/1000, "current_A": ma/1000,
                "temp_C": temp/10}
    if frame.can_id == 0x181:
        if len(frame.data) != 2:
            raise ValueError("fault frame length")
        bits = int.from_bytes(frame.data, "big")
        return {"kind": "fault", "overvoltage": bool(bits & 1),
                "overtemperature": bool(bits & 2), "comms": bool(bits & 4),
                "unknown_bits": bits & ~7}
    return {"kind": "unknown", "id": hex(frame.can_id)}

class Monitor:
    """Stateful monitor; poll with a monotonic time even in the absence of frames."""
    def __init__(self, timeout_ms=500):
        if not isinstance(timeout_ms, int) or timeout_ms < 0:
            raise ValueError("timeout must be nonnegative integer milliseconds")
        self.timeout_ms = timeout_ms
        self.last = self.last_bms = None
        self.stale = False
        self.alerts = []
        self.counts = Counter()
        self.timestamps = defaultdict(list)

    def poll(self, now):
        if not isinstance(now, int) or now < 0 or (self.last is not None and now < self.last):
            raise ValueError("out-of-order or invalid timestamp")
        self.last = now
        if self.last_bms is not None and now-self.last_bms > self.timeout_ms and not self.stale:
            self.alerts.append((now, "BMS gap"))
            self.stale = True

    def ingest(self, f):
        self.poll(f.timestamp_ms)
        self.counts[f.can_id] += 1
        try:
            d = decode(f)
        except ValueError as exc:
            self.alerts.append((self.last, str(exc)))
            return
        self.timestamps[f.can_id].append(f.timestamp_ms)
        if d["kind"] == "battery":
            if d["voltage_V"] < 9 or d["temp_C"] > 55:
                self.alerts.append((self.last, "battery limit"))
            self.last_bms = self.last
            self.stale = False
        elif d["kind"] == "fault" and any(v for k, v in d.items() if k != "kind"):
            self.alerts.append((self.last, "fault flags"))

    def interval_stats(self):
        result = {}
        for can_id, times in self.timestamps.items():
            gaps = [b-a for a, b in zip(times, times[1:])]
            result[f"0x{can_id:03X}"] = {"frames": len(times), "interval_min_ms": min(gaps) if gaps else None,
                "interval_mean_ms": sum(gaps)/len(gaps) if gaps else None, "interval_max_ms": max(gaps) if gaps else None}
        return result

def monitor(frames, timeout_ms=500):
    m = Monitor(timeout_ms)
    for f in frames:
        m.ingest(f)
    return dict(m.counts), m.alerts

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not {"timestamp_ms", "can_id", "data_hex"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires timestamp_ms, can_id, data_hex")
        for line, row in enumerate(reader, 2):
            try:
                if row["data_hex"] is None:
                    raise ValueError("missing data")
                yield Frame(int(row["timestamp_ms"]), int(row["can_id"], 16),
                            bytes.fromhex(row["data_hex"]))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"CSV line {line}: {exc}") from exc

_CANDUMP = re.compile(r"^\((\d+(?:\.\d+)?)\)\s+\S+\s+([0-9A-Fa-f]{3})#([0-9A-Fa-f]{0,16})$")
def parse_candump(line):
    match = _CANDUMP.fullmatch(line.strip())
    if not match:
        raise ValueError("expected timestamped standard-ID classical candump frame")
    try:
        timestamp = int(Decimal(match[1])*1000)
        frame = Frame(timestamp, int(match[2], 16), bytes.fromhex(match[3]))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("invalid candump data") from exc
    # Validate basic framing here, but keep invalid BMS signal lengths for diagnostic alerts.
    if frame.can_id > 0x7ff:
        raise ValueError("extended or invalid standard CAN identifier")
    return frame

def read_candump(path):
    with open(path, encoding="utf-8") as f:
        for line, text in enumerate(f, 1):
            if text.strip():
                try:
                    yield parse_candump(text)
                except ValueError as exc:
                    raise ValueError(f"candump line {line}: {exc}") from exc

CAN_FRAME = struct.Struct("=IB3x8s")
def unpack_socketcan(raw, timestamp_ms):
    if len(raw) != CAN_FRAME.size:
        raise ValueError("expected 16-byte classical CAN frame")
    can_id, dlc, data = CAN_FRAME.unpack(raw)
    if can_id & 0xfffff800 or dlc > 8:
        raise ValueError("extended, remote, error, or malformed CAN frame unsupported")
    return Frame(timestamp_ms, can_id, data[:dlc])

def read_socketcan(interface, count=100, timeout_seconds=2.0):
    """Passive Linux capture. No CAN frames are transmitted or interface settings changed."""
    if count < 1 or timeout_seconds <= 0:
        raise ValueError("positive count and timeout required")
    if not hasattr(socket, "AF_CAN"):
        raise RuntimeError("SocketCAN requires Linux")
    start_ns = time.monotonic_ns()
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as bus:
        bus.bind((interface,))
        bus.settimeout(timeout_seconds)
        for _ in range(count):
            try:
                raw = bus.recv(CAN_FRAME.size)
            except socket.timeout:
                break
            yield unpack_socketcan(raw, (time.monotonic_ns()-start_ns)//1_000_000)

if __name__ == "__main__":
    import argparse
    import json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", help="CSV/candump file or configured Linux SocketCAN interface")
    p.add_argument("--format", choices=("csv","candump","socketcan"), default="csv")
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--timeout-ms", type=int, default=500)
    args=p.parse_args()
    sources={"csv":read_csv,"candump":read_candump,"socketcan":lambda x:read_socketcan(x,args.count)}
    m=Monitor(args.timeout_ms)
    for f in sources[args.format](args.capture):m.ingest(f)
    if args.format=="socketcan" and m.last is not None:
        # Inactive capture may have timed out; no fabricated frame timestamp.
        pass
    print(json.dumps({"counts":dict(m.counts),"alerts":m.alerts,"intervals":m.interval_stats()},indent=2))
