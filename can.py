from dataclasses import dataclass
import struct
import csv
from collections import Counter

@dataclass(frozen=True)
class Frame:
    timestamp_ms: int
    can_id: int
    data: bytes

def decode(frame):
    if not 0 <= frame.can_id <= 0x7ff or len(frame.data)>8 or frame.timestamp_ms<0:
        raise ValueError("invalid standard CAN frame")
    if frame.can_id==0x180:
        if len(frame.data)!=6: raise ValueError("BMS frame length")
        mv,ma,temp=struct.unpack(">Hhh",frame.data)
        return {"kind":"battery","voltage_V":mv/1000,"current_A":ma/1000,"temp_C":temp/10}
    if frame.can_id==0x181:
        if len(frame.data)!=2: raise ValueError("fault frame length")
        bits=int.from_bytes(frame.data,"big")
        return {"kind":"fault","overvoltage":bool(bits&1),"overtemperature":bool(bits&2),"comms":bool(bits&4),"unknown_bits":bits&~7}
    return {"kind":"unknown","id":hex(frame.can_id)}

def monitor(frames, timeout_ms=500):
    last=None; last_bms=None; alerts=[]; counts=Counter()
    for f in frames:
        if last is not None and f.timestamp_ms<last:
            raise ValueError("out-of-order timestamp")
        last=f.timestamp_ms
        counts[f.can_id]+=1
        try: d=decode(f)
        except ValueError as e: alerts.append((last,str(e))); continue
        if d["kind"]=="battery" and (d["voltage_V"]<9 or d["temp_C"]>55):
            alerts.append((last,"battery limit"))
        if d["kind"]=="fault" and any(v for k,v in d.items() if k!="kind"):
            alerts.append((last,"fault flags"))
        if d["kind"]=="battery":
            if last_bms is not None and last-last_bms>timeout_ms: alerts.append((last,"BMS gap"))
            last_bms=last
    return dict(counts), alerts

def read_csv(path):
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            yield Frame(int(r["timestamp_ms"]),int(r["can_id"],16),bytes.fromhex(r["data_hex"]))

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("capture");args=p.parse_args()
    print(monitor(read_csv(args.capture)))
