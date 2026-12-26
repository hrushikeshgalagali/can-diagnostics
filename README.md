# CAN Diagnostics Workbench

[![Verification](https://github.com/hrushikeshgalagali/can-diagnostics/actions/workflows/ci.yml/badge.svg)](https://github.com/hrushikeshgalagali/can-diagnostics/actions/workflows/ci.yml)

Decode an illustrative battery CAN protocol and monitor timestamp gaps, fault flags and operating limits.

**Provenance:** New AI-assisted portfolio implementation inspired by Hrushikesh’s earlier project experience; not the original hardware or coursework source.

## Architecture
CSV capture → parsed frame → typed signal decode → limits and gap checks → alerts.

## Run and test
```sh
python can.py example.csv
python -m unittest -v
```

## Scope and limitations
Uses simulated captures and a custom signal map; no live ESP32/MCP2515 or vehicle testing.

See [interview guide](docs/INTERVIEW.md). No claim of hardware deployment or personal authorship of AI-generated implementation.

## License
MIT for this new implementation. See LICENSE.

## Verification
See TEST_RESULTS.txt for local run. The GitHub Actions verification workflow passed on the initial published implementation.
