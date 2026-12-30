# FreightFlow

This repository is inspired by my work at GRL Freightways, a port trucking company that managed container orders in spreadsheets. In April 2026, I built a small tool to record driver hours and generate Excel reports. I expanded it into FreightFlow, which GRL now uses to manage dispatch, billing and payroll for 24 drivers and about 170 containers a week.

I rebuilt two of the workflows I developed at GRL for this demo.

- **Multi-trip dispatch.** Dispatchers can assign a different driver to each leg of a container's journey and track it from pickup to delivery.
- **Container invoicing.** Once the final leg is complete, the app calculates the fuel surcharge for each trip and combines all charges into one invoice.

**Note on IP and confidentiality:** GRL's original repository and commit history remain private because they contain sensitive company data. I wrote this demo separately using fictional drivers, customers, routes and rates. It includes no GRL production code or business records.

## What the full system does

- **Dispatch.** Staff enter container orders, plan trips, assign drivers and check container status at the GCT and DP World terminals.
- **Driver app.** Drivers get their assignments, scan gate receipts and collect delivery signatures on their phones.
- **Billing.** The app prices each trip from the customer's rates, adds fuel and port fees, and creates the invoice.
- **Payroll and accounting.** It calculates driver pay, emails statements, and creates RBC direct-deposit files and QuickBooks exports.
- **Fair work allocation.** It suggests who should get the next day's work based on hours so far this month and seniority.

It's built with Python, Flask and PostgreSQL, and runs on Google Cloud Run. I designed and built it myself, using AI coding tools along the way. We estimate it saves the office about 8 hours a week.

## The problem this demo covers

A container often takes more than one trip. It might go from the port to a yard today, then from the yard to a depot tomorrow with a different driver. The customer still expects one invoice.

That sounds simple, but a few things can go wrong.

| What can go wrong | What the demo does |
| --- | --- |
| Someone starts the second trip before the first is delivered | Blocks it until the earlier trip is done |
| Two dispatchers change the same trip | Gives each trip a version number and rejects the older edit |
| Someone clicks Invoice twice | Bills the container only once |
| Something fails halfway through an invoice | Undoes the whole invoice, so no trip is left half billed |
| Fuel surcharges create rounding errors | Stores money as whole cents and rounds each trip once |

The demo uses SQLite so you can run it without setting anything up. The real system uses PostgreSQL.

## Try it

You'll need Python 3.10 or newer. These commands are for macOS or Linux.

```sh
git clone https://github.com/longboi1875/freightflow.git
cd freightflow
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Then open [localhost:5050](http://localhost:5050/) and find `DEMO-101`, which needs two trips.

1. Assign a driver to the first trip, then pick it up and deliver it. The second trip stays locked until you do.
2. Do the same for the second trip.
3. Click **Invoice $316.13**. Both trips are billed together.

To see the conflict check, open the board in two tabs and update the same trip in both. The second tab will be told the trip has changed.

To start over, stop the app and delete `showcase.db`.

## Run the tests

```sh
python -m unittest -v
```

They also run on GitHub Actions for every push and pull request.
