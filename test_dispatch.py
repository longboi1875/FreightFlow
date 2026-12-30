import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import dispatch
import main
from ranking import Driver, rank


class DemoTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "test.db"
        dispatch.initialize(self.path)

    def test_readme_commands(self):
        script = Path(main.__file__)
        sections = script.with_name("README.md").read_text().split("Final output should look like")[1:]
        outputs = [re.search(r"```\n(.*?)\n```", s, re.S)[1] for s in sections]
        self.assertEqual(len(outputs), len(main.DEMOS))
        for args, expected in [([], "\n\n".join(outputs)), *zip(([k] for k in main.DEMOS), outputs)]:
            with self.subTest(args=args):
                result = subprocess.check_output([sys.executable, script, *args], cwd=self.root, text=True)
                self.assertEqual(result, expected + "\n")
        out = self.root / "output"
        self.assertEqual(len(list(out.glob("*.pdf"))), 5)
        for pdf in out.glob("*.pdf"):
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        deposits = (out / "sample-deposits.csv").read_text().splitlines()[1:]
        self.assertEqual(sum(int(row.split(",")[1].replace(".", "")) for row in deposits), 709500)

    def test_inclusive_window(self):
        drivers = [Driver("a", 1, 12.5), Driver("b", 2, 12), Driver("c", 3, 10)]
        self.assertEqual([d.name for d, _ in rank(drivers)], ["b", "c", "a"])

    def test_ambiguous_receipt(self):
        with dispatch.connection(self.path) as db:
            db.execute("UPDATE moves SET origin='Pier A' WHERE leg=2")
            self.assertEqual(main.match(db, "Container: DEMO-101\nGate: Pier A")[0], "needs review")

    def test_order_and_version(self):
        with self.assertRaises(dispatch.Conflict):
            dispatch.advance(self.path, 2, 0, "assign", "Driver 01")
        dispatch.advance(self.path, 1, 0, "assign", "Driver 01")
        with self.assertRaises(dispatch.Conflict):
            dispatch.advance(self.path, 1, 0, "pickup")

    def test_billing(self):
        self.assertEqual(dispatch.price(18500, 1250), 20813)
        with self.assertRaises(dispatch.Conflict):
            dispatch.invoice(self.path, "DEMO-101")
        main.driver(self.path, display=False)
        dispatch.invoice(self.path, "DEMO-101")
        with self.assertRaises(dispatch.Conflict):
            dispatch.invoice(self.path, "DEMO-101")

    def test_failures_leave_no_billed_trips(self):
        main.driver(self.path, display=False)
        with patch("dispatch.render", side_effect=OSError), self.assertRaises(OSError):
            dispatch.invoice(self.path, "DEMO-101")
        with dispatch.connection(self.path) as db:
            db.execute("""CREATE TRIGGER reject_event BEFORE INSERT ON events
                WHEN NEW.move_id=2 BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            dispatch.invoice(self.path, "DEMO-101")
        with dispatch.connection(self.path) as db:
            self.assertEqual(db.execute("SELECT count(billed) FROM moves").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(signature) FROM events").fetchone()[0], 2)
        self.assertFalse((self.root / "output/invoice-DEMO-101.pdf").exists())
