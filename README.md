# Freight Desk

A runnable dispatch and billing demo inspired by my work at GRL Freightways. One container can travel on multiple trucks before it reaches its destination. Dispatchers need to track each leg separately, while the customer expects a single invoice.

**Python · Flask · Jinja · SQLite · GitHub Actions**

## Production context

The original platform handles roughly **170 containers per week**. GRL estimates the broader automation saves **6 hours of dispatch work per week** and **2 hours of invoice preparation per month**. These figures describe the private system. This demo focuses on the handoff from dispatch to billing.

I rebuilt this example with fictional customers, routes, drivers and prices. Its Git history starts with the demo. Production code, internal commits, operational records and infrastructure stay private.

## Run locally

With Python 3.10+ on macOS or Linux, run

```sh
git clone https://github.com/longboi1875/freight-management-platform.git
cd freight-management-platform
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:5050](http://localhost:5050). The first run seeds a local SQLite database. No accounts, API keys or external services are required. To start fresh, stop the server and rename `showcase.db` before restarting.

## Try a two-leg shipment

1. Assign **DEMO-101** to a driver. Pick up the container at Pier A and deliver it to East Yard. The second leg unlocks.
2. Choose another driver for the trip to Depot 7. After delivery, a single **Invoice $316.13** button appears.
3. Issue the simulated invoice. Both trips move to Invoiced and the activity feed records each change. No funds move and no messages are sent.
4. Open the board in two tabs. Pick up **DEMO-102** in one and repeat in the other. The stale request returns HTTP 409 and leaves the trip unchanged.

| Leg | Base (CAD) | Fuel at 12.5% | Total |
| --- | ---: | ---: | ---: |
| Pier A → East Yard | $185.00 | $23.13 | $208.13 |
| East Yard → Depot 7 | $96.00 | $12.00 | $108.00 |
| **Container** | **$281.00** | **$35.13** | **$316.13** |

## Design decisions

```mermaid
flowchart LR
    A[Queued] --> B[Assigned] --> C[Picked up] --> D[Delivered]
    D --> E{All legs delivered?}
    E -->|Yes| F[Invoice container]
    E -->|No| G[Unlock next leg]
```

- [Flask routes](app.py) render the board and translate conflicting updates into HTTP 409 responses.
- [Dispatch logic](dispatch.py) checks the submitted trip version inside a SQLite write transaction. Each state change and its audit event commit together.
- **Billing** uses integer cents and basis points. Fuel rounds half up per leg. The invoice transaction saves each billed amount and rejects a second invoice for the same container.
- **Trade-off** SQLite serializes writers, which keeps the local demo simple. A multi-user deployment would need authentication, authorization, CSRF protection and a concurrency strategy for a shared database. Run this demo locally with synthetic data only.

## Tests

Run `python -m unittest -v`. The [test suite](test_dispatch.py) covers leg ordering, stale submissions, rounding, duplicate billing and rollback when an audit insert fails. GitHub Actions runs the suite on pushes and pull requests.
