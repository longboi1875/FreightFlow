from flask import Flask, render_template, request, redirect, url_for

import dispatch


def create_app(path="showcase.db"):
    app = Flask(__name__)
    dispatch.initialize(path)

    @app.get("/")
    def board():
        with dispatch.connection(path) as db:
            moves = [dict(row) for row in db.execute("SELECT * FROM moves ORDER BY unit, leg")]
            events = db.execute("""SELECT unit, leg, action, created FROM events
                JOIN moves ON moves.id=events.move_id ORDER BY events.rowid DESC LIMIT 10""").fetchall()
        totals = {}
        for move in moves:
            unit = move["unit"]
            move["amount"] = move["billed"] if move["billed"] is not None else dispatch.price(
                move["base"], move["fuel_bps"])
            totals[unit] = totals.get(unit, 0) + move["amount"]
        ready = {unit for unit in totals if all(
            m["status"] == "Delivered" for m in moves if m["unit"] == unit)}
        return render_template("board.html", moves=moves, drivers=dispatch.DRIVERS,
                               events=events, totals=totals, ready=ready,
                               billed=sum(m["billed"] or 0 for m in moves))

    @app.post("/trips/<int:key>")
    def update(key):
        dispatch.advance(path, key, request.form.get("version", type=int), request.form.get("driver"))
        return redirect(url_for("board"), 303)

    @app.post("/invoice/<unit>")
    def bill(unit):
        dispatch.invoice(path, unit)
        return redirect(url_for("board"), 303)

    @app.errorhandler(dispatch.Conflict)
    def conflict(error):
        return render_template("board.html", error=error), 409

    return app


if __name__ == "__main__":
    create_app().run(port=5050)
