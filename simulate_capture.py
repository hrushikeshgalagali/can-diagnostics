"""Deterministically generate illustrative CAN capture and report; no hardware."""
import csv
import json
import struct
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from can_diagnostics import Frame,Monitor,decode

def main(outdir="evidence"):
    out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
    frames=[]
    for ms in range(0,3001,100):
        if not 1200<=ms<=1800:
            mv=12000 if ms<2200 else 8200
            current=1400 if ms<1000 else -750
            temp=250 if ms<2400 else 610
            frames.append(Frame(ms,0x180,struct.pack(">Hhh",mv,current,temp)))
        if ms%500==0:
            flags=0 if ms<2500 else 3
            frames.append(Frame(ms,0x181,flags.to_bytes(2,"big")))
    frames.sort(key=lambda f:f.timestamp_ms)
    m=Monitor(500);rows=[]
    for f in frames:
        m.ingest(f)
        d=decode(f)
        if d["kind"]=="battery":rows.append((f.timestamp_ms/1000,d["voltage_V"],d["current_A"],d["temp_C"]))
    with (out/"simulated_capture.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["timestamp_ms","can_id","data_hex"])
        w.writerows((x.timestamp_ms,f"{x.can_id:03X}",x.data.hex()) for x in frames)
    (out/"simulated_report.json").write_text(json.dumps({"provenance":"deterministic synthetic capture; not real bus measurements","counts":dict(m.counts),"alerts":m.alerts,"intervals":m.interval_stats()},indent=2)+"\n")
    t,v,i,temp=zip(*rows)
    fig,axes=plt.subplots(3,1,sharex=True,figsize=(8,6),layout="constrained")
    for ax,values,name,color in zip(axes,(v,i,temp),("Voltage (V)","Current (A)","Temperature (°C)"),("#2563eb","#0f766e","#b45309")):
        ax.scatter(t,values,color=color,s=22);ax.set_ylabel(name);ax.grid(alpha=.25);ax.axvspan(1.2,1.8,color="#64748b",alpha=.15)
    axes[0].axhline(9,ls="--",color="#dc2626",lw=1,label="Low-voltage threshold")
    axes[0].legend(fontsize=8)
    axes[2].axhline(55,ls="--",color="#dc2626",lw=1)
    axes[2].set_xlabel("Simulation time (s)")
    fig.suptitle("Synthetic CAN capture: dropout and operating-limit violations")
    fig.savefig(out/"capture.png",dpi=130);plt.close(fig)
    print(f"Generated {len(frames)} simulated frames and {len(m.alerts)} alerts")
if __name__=="__main__":main()
