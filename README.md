# CAN Diagnostics Workbench

[![Verification](https://github.com/hrushikeshgalagali/can-diagnostics/actions/workflows/ci.yml/badge.svg)](https://github.com/hrushikeshgalagali/can-diagnostics/actions/workflows/ci.yml)

Decode an illustrative classical CAN battery protocol and monitor periodic-message gaps, fault flags and operating limits. Supports validated CSV and timestamped candump files, passive Linux SocketCAN capture, a DBC signal map, interval statistics and deterministic simulated evidence.

**Provenance:** New AI-assisted portfolio implementation inspired by Hrushikesh’s earlier project experience; not the original hardware or coursework source.

## Architecture
CSV / candump / passive SocketCAN → parsed frame → typed signal decode → stateful limits and gap checks → interval statistics and alerts.

## Run and test
```sh
python can_diagnostics.py example.csv
python -m unittest -v
python -m pip install -r requirements-dev.txt
python simulate_capture.py
# Optional offline candump log:
python can_diagnostics.py capture.log --format candump
```

## Scope and limitations
Uses synthetic captures and a custom **illustrative** DBC, not an OEM definition. SocketCAN is passive only, requires an already configured Linux interface, and binary framing is tested without a live bus. No live ESP32/MCP2515 or vehicle testing. CAN FD, extended identifiers, remote and error frames are outside scope. A timeout is observed on a subsequent frame or explicit Monitor.poll call; silence at end of file is not inferred.

See [interview guide](docs/INTERVIEW.md). No claim of hardware deployment or personal authorship of AI-generated implementation.

## License
MIT for this new implementation. See LICENSE.

## Verification
See TEST_RESULTS.txt for local run. The initial workflow passed. The extended module was renamed to avoid shadowing python-can, after the first optional DBC parity test exposed that conflict. Extended local run: 14 tests passed and optional cantools parity skipped because the local dependency is absent; [Expanded CI](https://github.com/hrushikeshgalagali/can-diagnostics/actions/runs/51911305695) passed all 15 tests, including cantools 41.4.3 decoding parity, and regenerated and uploaded the synthetic evidence.

## Simulated diagnostic evidence
31 generated frames, 12 alerts, maximum battery-message interval 800 ms. These are deliberately injected synthetic conditions, not measurements.

![Generated CAN capture chart](evidence/capture.png)

[CSV](evidence/simulated_capture.csv) · [JSON report](evidence/simulated_report.json)
