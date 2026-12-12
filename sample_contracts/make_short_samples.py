"""Short (one page or less) fictional contracts for testing Lex AI."""
from pathlib import Path
import pymupdf, docx

OUT = Path(__file__).parent

HALF = """LOAN AGREEMENT

This Loan Agreement is made on 15 July 2026 between Mr. Vikas Patil ("Lender") and Mr. Suresh Nair ("Borrower").

1. LOAN. The Lender lends Rs. 50,000 to the Borrower.
2. REPAYMENT. The Borrower shall repay the full amount by 15 January 2027.
3. INTEREST. Interest is 2% per month, payable monthly.
4. DEFAULT. If any payment is late, the full amount becomes due immediately.
5. LAW. Governed by the laws of India.

Lender: ________    Borrower: ________
"""

TINY = """FREELANCE WORK ORDER
Date: 2 August 2026. Client: Pixel Studio. Freelancer: Neha Rao.
Neha Rao will design a company logo for Rs. 8,000, delivered by 20 August 2026.
50% is paid in advance and 50% on delivery. The client owns the final logo after full payment.
"""

def pdf(text, name, size=11):
    d = pymupdf.open(); p = d.new_page()
    p.insert_textbox(pymupdf.Rect(60, 60, 540, 790), text, fontsize=size, fontname="helv")
    d.save(OUT / name)
    return d

pdf(HALF, "5_Loan_half_page.pdf")
pdf(TINY, "6_Work_order_few_lines.pdf")

d = docx.Document()
for line in TINY.strip().splitlines():
    d.add_paragraph(line)
d.save(OUT / "7_Work_order_few_lines.docx")

# One-page "scanned" image: render the half-page PDF to PNG (no text layer)
src = pymupdf.open(OUT / "5_Loan_half_page.pdf")
src[0].get_pixmap(dpi=150).save(OUT / "8_Loan_scanned_image.png")

# Scanned PDF: image-only PDF (simulates a phone scan saved as PDF)
img_pdf = pymupdf.open()
pg = img_pdf.new_page()
pg.insert_image(pg.rect, filename=str(OUT / "8_Loan_scanned_image.png"))
img_pdf.save(OUT / "9_Loan_scanned.pdf")
print("done")
