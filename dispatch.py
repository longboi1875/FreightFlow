"""Small transactional dispatch model. All money is in Canadian cents."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from ranking import ROSTER
from invoice_pdf import render
from contextlib import contextmanager

STAGES = {"Queued": "Assigned", "Assigned": "Picked up", "Picked up": "Delivered"}
DRIVERS = tuple(d.name for d in ROSTER if not d.unavailable)


class Conflict(Exception):
    pass


@contextmanager
def connection(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path, reset=False):
    with connection(path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS moves (
            id INTEGER PRIMARY KEY, customer TEXT, unit TEXT, leg INTEGER,
            origin TEXT, destination TEXT, driver TEXT, status TEXT,
            base INTEGER, fuel_bps INTEGER, billed INTEGER, version INTEGER DEFAULT 0,
            UNIQUE(unit, leg)
        );
        CREATE TABLE IF NOT EXISTS events (
            move_id INTEGER, version INTEGER, action TEXT,
            signature TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(move_id, version)
        );
        """)
        if reset:
            db.execute("DELETE FROM events")
            db.execute("DELETE FROM moves")
        db.executemany("""INSERT OR IGNORE INTO moves
            (customer, unit, leg, origin, destination, driver, status, base, fuel_bps)
            VALUES (?,?,?,?,?,?,?,?,?)""", [
            ("Pine & Kite", "DEMO-101", 1, "Pier A", "East Yard", None, "Queued", 18500, 1250),
            ("Pine & Kite", "DEMO-101", 2, "East Yard", "Depot 7", None, "Queued", 9600, 1250),
            ("Orbit Paper", "DEMO-102", 1, "Pier B", "West Hub", DRIVERS[1], "Assigned", 21500, 1000),
            ("Orbit Paper", "DEMO-103", 1, "Pier A", "West Hub", DRIVERS[0], "Picked up", 19500, 1000),
            ("Pine & Kite", "DEMO-104", 1, "Depot 7", "Pier B", DRIVERS[2], "Delivered", 16500, 1250),
        ])


def price(base, fuel_bps):
    return base + (base * fuel_bps + 5000) // 10000


def advance(path, move_id, version, command, driver=None, signature=None):
    with connection(path) as db:
        db.execute("BEGIN IMMEDIATE")
        move = db.execute("SELECT * FROM moves WHERE id=?", (move_id,)).fetchone()
        if not move or move["version"] != version:
            raise Conflict("The trip changed since it was loaded")
        previous = db.execute("""SELECT leg FROM moves WHERE unit=? AND leg<?
                         AND status NOT IN ('Delivered','Invoiced') ORDER BY leg""",
                      (move["unit"], move["leg"])).fetchone()
        if previous:
            raise Conflict(f"Deliver trip {previous['leg']} first.")
        target = STAGES.get(move["status"])
        if target != {"assign": "Assigned", "pickup": "Picked up", "deliver": "Delivered"}[command]:
            raise Conflict(f"Cannot {command} a trip with status {move['status']}.")
        if target == "Delivered" and not signature:
            raise Conflict("Signature required.")
        assigned = move["driver"] or driver
        if assigned not in DRIVERS:
            raise Conflict("Select an available demo driver.")
        db.execute("UPDATE moves SET status=?, driver=?, version=version+1 WHERE id=?",
                   (target, assigned, move_id))
        db.execute("INSERT INTO events(move_id, version, action, signature) VALUES (?,?,?,?)",
                   (move_id, version + 1, target, signature))
        return target


def invoice(path, unit):
    directory = Path(path).parent / "output"
    directory.mkdir(exist_ok=True)
    destination = directory / f"invoice-{unit}.pdf"
    with TemporaryDirectory(dir=directory) as staging:
        draft = Path(staging) / "invoice.pdf"
        with connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            legs = db.execute("SELECT * FROM moves WHERE unit=? ORDER BY leg", (unit,)).fetchall()
            if not legs or any(m["status"] != "Delivered" for m in legs):
                raise Conflict("All trips must be delivered and unbilled.")
            lines = [(m, price(m["base"], m["fuel_bps"])) for m in legs]
            render(draft, lines)
            for move, amount in lines:
                db.execute("""UPDATE moves SET billed=?, status='Invoiced',
                              version=version+1 WHERE id=?""", (amount, move["id"]))
                db.execute("INSERT INTO events(move_id, version, action) VALUES (?,?,?)",
                           (move["id"], move["version"] + 1, "Invoiced"))
            # Publish the complete PDF before allowing SQLite to commit.
            draft.replace(destination)
    return destination, lines
