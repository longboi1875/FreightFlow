"""Run the FreightFlow examples on an isolated set of fictional trips."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import dispatch
import ranking
from invoice_pdf import money
from payroll import payroll


def driver(path, *, display=True):
    schedule = [
        ("Driver 02", ("08:00", "08:45", "09:30"), "East Yard receiver"),
        ("Driver 04", ("10:15", "10:40", "11:20"), "Depot 7 receiver"),
    ]
    with dispatch.connection(path) as db:
        trips = db.execute("SELECT * FROM moves WHERE unit='DEMO-101' ORDER BY leg").fetchall()
    output = []
    for trip, (name, times, signature) in zip(trips, schedule):
        leg = trip["leg"]
        if leg > 1:
            output.append("")
        output.append(f"{trip['unit']}, trip {leg}   {trip['origin']} to {trip['destination']}")
        if leg > 1:
            output.append(f"  {schedule[leg-2][1][-1]}   unlocked, trip {leg-1} is done")
        for version, (action, time) in enumerate(zip(("assign", "pickup", "deliver"), times)):
            status = dispatch.advance(path, trip["id"], version, action, name,
                                      signature if action == "deliver" else None)
            label = {"Assigned": "accepted", "Picked up": "picked up",
                     "Delivered": "delivered, signature saved"}[status]
            output.append(f"  {time}   {name}   {label}")
    if display:
        print("\n".join(output))


def match(db, text):
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if not sep or key in fields:
            return "needs review", "unclear receipt"
        fields[key] = value.strip()
    if not fields.get("Container"):
        return "needs review", "container number missing"
    trips = db.execute("SELECT unit, leg FROM moves WHERE unit=? AND origin=?",
                       (fields["Container"], fields.get("Gate"))).fetchall()
    if len(trips) != 1:
        return "needs review", "no unique trip"
    return f"{trips[0]['unit']}, trip {trips[0]['leg']}", "matched"


def receipts(path):
    with dispatch.connection(path) as db:
        for file in sorted(Path(__file__).with_name("receipts").glob("*.txt")):
            trip, reason = match(db, file.read_text())
            print(f"{file.name}   {trip:<16}   {reason}")


def rank(path):
    for i, (d, reason) in enumerate(ranking.rank(), 1):
        print(f"{i}  {d.name}   {d.balance:.1f} h   {reason}")
    for d in ranking.ROSTER:
        if d.unavailable:
            print(f"-  {d.name}   {d.unavailable.lower()}")


def invoice(path):
    dest, lines = dispatch.invoice(path, "DEMO-101")
    print("DEMO-101                  Base      Fuel     Total")

    def row(label, base, total):
        print(f"{label:<20}{money(base):>10}{money(total-base):>10}{money(total):>10}")

    for m, amount in lines:
        row(f"{m['origin']} to {m['destination']}", m["base"], amount)
    row("Total", sum(m["base"] for m, _ in lines), sum(amount for _, amount in lines))
    print(f"\nSaved to output/{dest.name}")


DEMOS = {
    "driver": ("DRIVER APP", driver),
    "receipts": ("GATE RECEIPTS", receipts),
    "rank": ("TOMORROW'S DRIVERS", rank),
    "invoice": ("INVOICE", invoice),
    "payroll": ("PAYROLL", payroll),
}


def main(argv=None, root=Path(".")):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", nargs="?", choices=DEMOS)
    selected = parser.parse_args(argv).demo
    with TemporaryDirectory(dir=root) as folder:
        path = Path(folder) / "sample.db"
        dispatch.initialize(path)
        if selected == "invoice":
            driver(path, display=False)
        for i, key in enumerate([selected] if selected else DEMOS):
            title, run = DEMOS[key]
            if i:
                print()
            print(f" {title} ".center(52, "="))
            run(path)
        for file in (path.parent / "output").glob("*"):
            directory = root / "output"
            directory.mkdir(exist_ok=True)
            file.replace(directory / file.name)


if __name__ == "__main__":
    main()
