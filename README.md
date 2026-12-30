# Freight Desk

I built a dispatch and billing system for GRL Freightways to help my dad manage container orders that he used to track in spreadsheets. One part of that work was keeping track of containers that needed two or three trips. A different driver could handle each trip, but the customer still needed one invoice for the whole move.

GRL uses the full system to manage about **170 containers a week**. We estimate it saves about **6 hours a week on dispatch** and **2 hours a month on invoice preparation**.

I rebuilt the dispatch and billing workflow here with fictional drivers, customers, routes and rates. The original repository and its commit history are private because they contain sensitive company data.

## Architecture

```mermaid
flowchart LR
    Board[Dispatch board] <-->|HTML and form submissions| Flask[Flask · app.py]
    Flask -->|Assign, pick up, deliver, invoice| Dispatch[dispatch.py]
    Dispatch -->|Save trips and activity| DB[(SQLite)]
    DB -->|Read board and recent activity| Flask
```

[app.py](app.py) reads the current trips and recent activity from SQLite and renders the [dispatch board](templates/board.html) with Jinja. When a dispatcher submits a form, Flask passes the update to [dispatch.py](dispatch.py).

Each trip has a container number and a leg number. For example, `DEMO-101` goes from Pier A to East Yard, then from East Yard to Depot 7. Once the first driver delivers the container to the yard, dispatch can assign the second trip.

After the last delivery, the dispatcher can invoice the container. The app calculates the fuel surcharge for each trip, saves the billed amounts and records the updates in the activity log.

## Run locally

These commands assume Python 3.10 or newer on macOS or Linux.

```sh
git clone https://github.com/longboi1875/freight-management-platform.git
cd freight-management-platform
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:5050](http://localhost:5050). The first run seeds a local SQLite database. No accounts, API keys or external services are required. To start fresh, stop the server and rename `showcase.db` before restarting.

## Try it out

Find `DEMO-101` on the board and work through both trips. Assign a driver, then click **Pick up** and **Deliver** for each leg. After the second delivery, click **Invoice $316.13** to mark both trips as invoiced.

| Leg | Base (CAD) | Fuel at 12.5% | Total |
| --- | ---: | ---: | ---: |
| Pier A → East Yard | $185.00 | $23.13 | $208.13 |
| East Yard → Depot 7 | $96.00 | $12.00 | $108.00 |
| **Container** | **$281.00** | **$35.13** | **$316.13** |

## Tests

Run `python -m unittest -v` to check trip order, conflicting edits, rounding, duplicate invoices and transaction rollback. The [tests](test_dispatch.py) also run on GitHub Actions for pushes and pull requests.
