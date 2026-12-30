# FreightFlow

Dispatch, paperwork, billing and payroll for container trucking.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage (Full Demo)](#usage-full-demo)
- [Usage (Driver App)](#usage-driver-app)
- [Usage (Paperwork)](#usage-paperwork)
- [Usage (Scheduling)](#usage-scheduling)
- [Usage (Billing)](#usage-billing)
- [Usage (Payroll)](#usage-payroll)
- [Tests](#tests)

## Overview

This repository is inspired by my work at GRL Freightways, a port trucking company that ran on spreadsheets. I designed and built the software that now runs the whole operation, from the customer's order to the driver's pay. GRL uses it every day to manage 24 drivers and about 170 containers a week, and it saves the office about 8 hours a week.

**Note on IP and confidentiality:** GRL's original repository and commit history remain private because they contain sensitive company data. I wrote this demo separately using fictional drivers, customers, routes and rates. It includes no GRL production code or business records.

## Features

The full system includes

- **Driver mobile app** used by all 24 drivers to get assignments, message dispatch, scan paperwork and collect delivery signatures
- **Dispatch board** for planning every container trip, with each driver's workload and availability in one place
- **Live port tracking** that checks container status at Vancouver's GCT and DP World terminals
- **Automatic paperwork** that reads gate receipts from email and matches each one to the right trip
- **Billing** that prices each trip from the customer's rates, fuel and port fees, then creates the invoice
- **Payroll** that calculates driver pay, emails statements and creates RBC direct-deposit files
- **Fair scheduling** that ranks drivers for the next day's work by hours and seniority

You can try simplified versions of five of these below. They run in the terminal on sample data.

## Tech Stack

- **Demo** Python, SQLite, ReportLab
- **Full system** Python, Flask, PostgreSQL, Docker, Google Cloud Run

## Prerequisites

- Python 3.10+

## Installation

```sh
git clone https://github.com/longboi1875/freightflow.git
cd freightflow
pip install -r requirements.txt
```

## Usage (Full Demo)

To follow one container from dispatch to driver pay

```sh
python main.py
```

This runs all five demos below in order. You can also run them one at a time. Each one starts from the same sample data, so you'll always see the same results.

## Usage (Driver App)

To see a container move through two trips with two drivers

```sh
python main.py driver
```

Final output should look like

```
==================== DRIVER APP ====================
DEMO-101, trip 1   Pier A to East Yard
  08:00   Driver 02   accepted
  08:45   Driver 02   picked up
  09:30   Driver 02   delivered, signature saved

DEMO-101, trip 2   East Yard to Depot 7
  09:30   unlocked, trip 1 is done
  10:15   Driver 04   accepted
  10:40   Driver 04   picked up
  11:20   Driver 04   delivered, signature saved
```

## Usage (Paperwork)

To read a folder of sample gate receipts and match them to trips

```sh
python main.py receipts
```

Final output should look like

```
================== GATE RECEIPTS ===================
receipt-1.txt   DEMO-101, trip 1   matched
receipt-2.txt   DEMO-102, trip 1   matched
receipt-3.txt   needs review       container number missing
```

A receipt is only matched when it fits exactly one trip. Anything unclear goes to a person.

## Usage (Scheduling)

To rank drivers for tomorrow

```sh
python main.py rank
```

Final output should look like

```
================ TOMORROW'S DRIVERS ================
1  Driver 02   37.0 h   most senior within 2 h of the lowest
2  Driver 04   36.0 h   lowest hours
3  Driver 01   40.0 h   most senior within 2 h of the lowest
4  Driver 03   38.5 h   lowest hours
-  Driver 05   on leave
```

## Usage (Billing)

To price both trips and create one invoice

```sh
python main.py invoice
```

Final output should look like

```
===================== INVOICE ======================
DEMO-101                  Base      Fuel     Total
Pier A to East Yard    $185.00    $23.13   $208.13
East Yard to Depot 7    $96.00    $12.00   $108.00
Total                  $281.00    $35.13   $316.13

Saved to output/invoice-DEMO-101.pdf
```

## Usage (Payroll)

To calculate driver pay and create the statements

```sh
python main.py payroll
```

Final output should look like

```
===================== PAYROLL ======================
             Hours      Gross   Deductions    Net pay
Driver 01     40.0   $2000.00      $120.00   $1880.00
Driver 02     37.0   $1850.00      $120.00   $1730.00
Driver 03     38.5   $1925.00      $120.00   $1805.00
Driver 04     36.0   $1800.00      $120.00   $1680.00
Total                                        $7095.00

Saved 4 pay statements and a sample deposit file to output/
```

## Tests

```sh
python -m unittest
```
