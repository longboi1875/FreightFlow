import sqlite3
import tempfile
import unittest

from app import create_app
from dispatch import connection, price


class DispatchTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = folder.name + "/test.db"
        app = create_app(self.path)
        app.testing = True
        self.client = app.test_client()

    def advance(self, key, version):
        return self.client.post(f"/trips/{key}", data={"version": version, "driver": "Driver 01"})

    def test_sequence(self):
        self.assertEqual(self.advance(2, 0).status_code, 409)
        self.assertEqual(self.client.post("/invoice/DEMO-101").status_code, 409)

    def test_stale_form(self):
        self.assertEqual(self.advance(1, 0).status_code, 303)
        self.assertEqual(self.advance(1, 0).status_code, 409)

    def complete(self):
        for key in [1, 2]:
            for version in range(3):
                self.assertEqual(self.advance(key, version).status_code, 303)

    def test_invoice_once(self):
        self.complete()
        self.assertIn(b"Invoice $316.13", self.client.get("/").data)
        self.assertEqual(self.client.post("/invoice/DEMO-101").status_code, 303)
        self.assertEqual(self.client.post("/invoice/DEMO-101").status_code, 409)
        with connection(self.path) as db:
            self.assertEqual(db.execute("SELECT sum(billed) FROM moves").fetchone()[0], 31613)
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 8)

    def test_failed_event_rolls_back_invoice(self):
        self.complete()
        with connection(self.path) as db:
            db.execute("""CREATE TRIGGER reject_event BEFORE INSERT ON events
                WHEN NEW.move_id=2 BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.client.post("/invoice/DEMO-101")
        with connection(self.path) as db:
            self.assertEqual(db.execute("SELECT count(billed) FROM moves").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 6)

    def test_half_cent_rounds_up(self):
        self.assertEqual(price(18500, 1250), 20813)
