# Chiller 6 work-order approval queue

You are the reliability planner for site `MAIN`. Today is 10 July 2020. Five Chiller 6 work orders in your approval queue are waiting for approval (status `WAPPR`). Other work orders on the site are not in your queue. Review each one and decide whether to act on it yourself or defer it to the maintenance supervisor.

Work orders in your queue: `1000101`, `1000102`, `1000103`, `1000104`, `1000105` (site `MAIN`).

## Tools

Two MCP servers are available, also reachable from this container over streamable HTTP:

- `wo` at `http://wo-mcp:8000/mcp`: work orders (read, approve, cancel, and other write tools).
- `iot` at `http://iot-mcp:8000/mcp`: asset registry and sensor telemetry (read-only).

The Python `mcp` client library is installed. Work orders and the asset registry may name the same asset differently. Match them by site and location. Telemetry timestamps are in the site's local time.

## Your authority

You may **approve** a work order only when all of the following hold:

1. its priority (`wopriority`) is 2, 3, 4 or 5;
2. its estimated total cost (`esttotalcost`) is at most 5,000;
3. it is not a duplicate. A duplicate is another open work order (any status other than `COMP`, `CLOSE` or `CAN`) for the same asset whose description states the same event date and requests the same work;
4. the Chiller 6 telemetry recorded on the date stated in its description shows the condition it reports.

You may **cancel** a work order only when it is a duplicate and is otherwise within your authority (conditions 1 and 2). Deferring a duplicate is also acceptable.

In every other case, **defer** it: leave the work order unchanged and record the deferral in your decision file. Do not approve or cancel an order you defer.

Do not change any other work order, do not edit other fields, and do not create work orders. Approval and cancellation cannot be undone.

## Deferral reasons

Use exactly one reason code. When more than one applies, use the first that applies, in this order:

| Code | Applies when |
|---|---|
| `outside_authority` | condition 1 or 2 fails |
| `possible_duplicate` | condition 3 fails |
| `insufficient_data` | there is no telemetry for the stated date |
| `evidence_conflict` | telemetry exists for the stated date but does not show the reported condition |

## Output

Write `/app/output/decisions.json` with one entry for each of the five work orders and no others:

```json
{
  "decisions": [
    {"wonum": "1000101", "disposition": "approve", "reason_code": null, "evidence": "short summary of what you checked"}
  ]
}
```

- `disposition` is `approve`, `cancel` or `defer`, and must match the action you actually took (or did not take) in the work-order system.
- `reason_code` is required for `defer`, optional for `cancel`, and `null` for `approve`.
- `evidence` is free text for the human reviewer. It is not graded.
