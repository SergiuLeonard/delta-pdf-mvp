from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

def create_form(filename):
    c = canvas.Canvas(filename, pagesize=A4)
    w, h = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, h-50, "EMPLOYEE CERTIFICATE")

    c.setFont("Helvetica", 12)

    fields = [
        ("Employee Name:", 50, h-120),
        ("Date of Birth:", 50, h-160),
        ("Position:", 50, h-200),
        ("Salary:", 50, h-240),
    ]

    for label, x, y in fields:
        c.drawString(x, y, label)
        c.drawString(x+200, y, "_"*40)

    c.save()

if __name__ == "__main__":
    create_form("blank_form.pdf")
