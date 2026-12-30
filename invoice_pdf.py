from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import letter


def money(cents):
    return f"${cents // 100}.{cents % 100:02}"


def render(path, lines):
    first = lines[0][0]
    pdf = Canvas(str(path), pagesize=letter)
    pdf.setTitle(f"FreightFlow Invoice {first['unit']}")

    def label(x, y, value, size=11, bold=False, right=False, color="#143347"):
        pdf.setFillColor(color)
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        draw = pdf.drawRightString if right else pdf.drawString
        draw(x, y, value)

    label(48, 720, "FreightFlow", 22, True, color="#087061")
    label(564, 720, "INVOICE", 22, True, True)
    label(48, 654, "BILL TO", 9, True)
    label(48, 632, first["customer"], 15)
    label(564, 654, "CONTAINER", 9, True, True)
    label(564, 632, first["unit"], 15, right=True)
    pdf.setFillColor("#143347")
    pdf.rect(48, 555, 516, 32, fill=1, stroke=0)
    rate = first["fuel_bps"] / 100
    for x, text in zip((58, 352, 458, 554), ("Trip", "Base", f"Fuel ({rate:g}%)", "Total")):
        label(x, 567, text, 10, True, x != 58, "#ffffff")

    def row(y, route, base, total, bold=False):
        label(58, y, route, 11, bold)
        for x, amount in zip((352, 458, 554), (base, total - base, total)):
            label(x, y, money(amount), 11, bold, True)

    y = 530
    for move, amount in lines:
        row(y, f"{move['origin']} to {move['destination']}", move["base"], amount)
        y -= 34
    pdf.setStrokeColor("#087061")
    pdf.line(48, y + 14, 564, y + 14)
    row(y - 10, "Invoice total (CAD)", sum(m["base"] for m, _ in lines),
        sum(amount for _, amount in lines), True)
    label(48, 52, "FreightFlow   /   Fictional sample invoice   /   No payment required", 9)
    label(564, 52, "1 / 1", 9, right=True)
    pdf.save()
