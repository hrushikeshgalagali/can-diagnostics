# Interview guide

## One-minute overview
Decode an illustrative battery CAN protocol and monitor timestamp gaps, fault flags and operating limits. The system is organized around csv capture → parsed frame → typed signal decode → limits and gap checks → alerts. Testing is focused on observable behavior and boundary conditions. Uses simulated captures and a custom signal map; no live ESP32/MCP2515 or vehicle testing.

## Discussion questions
- Why CAN? Differential bus with message arbitration.
- Why signed current? Charge and discharge need distinct signs.
- What is a timeout? Missing periodic telemetry may indicate communication failure.
