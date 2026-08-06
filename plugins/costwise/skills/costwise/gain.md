---
name: costwise-gain
description: Show unified cost savings across routing, RTK, and Ponytail
---

# Costwise Gain

Show the user a unified view of cost savings across all three Costwise layers.

## Steps

1. Run `costwise gain --json-output` to get routing savings (downgrades, total requests, estimated cost and savings).
2. Run `rtk gain` to get RTK token savings (command-level filtering stats).
3. Present a unified summary table like this:

```
Layer       | Metric              | Value
------------|---------------------|------------------
Routing     | Requests            | <total_requests>
Routing     | Downgrades          | <downgraded count>
Routing     | Cost                | $<total_cost_usd>
Routing     | Saved               | $<total_saved_usd> (<pct>%)
RTK         | Commands tracked    | <from rtk gain>
RTK         | Tokens saved        | <from rtk gain>
Ponytail    | Mode                | <ponytail mode from routing JSON>
Ponytail    | Requests            | <ponytail request count>
Ponytail    | Output reduction    | ~<pct>%
```

## Notes

- If `costwise gain --json-output` fails or the DB is empty, show "No routing data yet" for that layer.
- If `rtk gain` fails or rtk is not installed, show "RTK not available" for that layer.
- Ponytail stats are included in the `costwise gain --json-output` output under the `ponytail` key.
- Keep the output compact. No essays.
