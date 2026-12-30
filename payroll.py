"""Fictional pay period, independent of scheduling credits."""
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import letter

from invoice_pdf import money

# Driver, paid minutes, cents per hour, deductions in cents
PERIOD = [
    ("Driver 01", 2400, 5000, 12000),
    ("Driver 02", 2220, 5000, 12000),
    ("Driver 03", 2310, 5000, 12000),
    ("Driver 04", 2160, 5000, 12000),
]


def statement(file, name, hours, gross, deductions):
    pdf = Canvas(str(file), pagesize=letter)
    pdf.setTitle(f"Sample pay statement - {name}")
    pdf.setFillColor("#087061")
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(48, 720, "FreightFlow")
    pdf.setFillColor("#143347")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawRightString(564, 720, "Pay statement")
    pdf.drawString(48, 650, name)
    pdf.line(48, 630, 564, 630)
    for i, (label, value) in enumerate([
        ("Paid hours", f"{hours:.1f}"), ("Gross pay", money(gross)),
        ("Deductions", money(deductions)), ("Net pay (CAD)", money(gross-deductions))
    ]):
        pdf.setFont("Helvetica-Bold" if i == 3 else "Helvetica", 13)
        pdf.drawString(48, 600-i*36, label)
        pdf.drawRightString(564, 600-i*36, value)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, 52, "Fictional sample statement   /   Demo only")
    pdf.save()


def payroll(path):
    out = path.parent / "output"
    out.mkdir(exist_ok=True)
    print("             Hours      Gross   Deductions    Net pay")
    total = 0
    with (out / "sample-deposits.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["driver", "net_cad"])
        for name, minutes, rate, deductions in PERIOD:
            gross = (minutes * rate + 30) // 60
            net = gross - deductions
            hours = minutes / 60
            total += net
            print(f"{name:<10}{hours:8.1f}{money(gross):>11}{money(deductions):>13}{money(net):>11}")
            statement(out / f"pay-{name[-2:]}.pdf", name, hours, gross, deductions)
            writer.writerow([name, money(net)[1:]])
    print(f"Total{money(total):>48}")
    print(f"\nSaved {len(PERIOD)} pay statements and a sample deposit file to output/")
