"""Creates fictional sample contracts for testing Lex AI. All names and companies are made up."""
from pathlib import Path
import docx
import pymupdf

OUT = Path(__file__).parent

NDA = """MUTUAL NON-DISCLOSURE AGREEMENT

This Mutual Non-Disclosure Agreement ("Agreement") is made on 1 March 2026 between Brightleaf Software Pvt. Ltd., having its office at 12 MG Road, Pune 411001 ("Company A"), and Northwind Analytics LLP, having its office at 45 Park Street, Mumbai 400001 ("Company B"). Each party may disclose Confidential Information to the other.

1. PURPOSE. The parties wish to evaluate a possible joint project for a customer analytics platform (the "Purpose").

2. CONFIDENTIAL INFORMATION. "Confidential Information" means any business, technical or financial information disclosed by one party to the other, in any form, that is marked confidential or would reasonably be understood to be confidential.

3. OBLIGATIONS. The receiving party shall (a) use Confidential Information only for the Purpose; (b) not disclose it to any third party without prior written consent; and (c) protect it with at least the same care it uses for its own confidential information, and no less than reasonable care.

4. EXCLUSIONS. Obligations do not apply to information that is publicly available, already known to the receiving party, independently developed, or required to be disclosed by law or court order.

5. TERM. This Agreement remains in force for two (2) years from the date above. Confidentiality obligations survive for three (3) years after termination.

6. RETURN OF MATERIALS. On written request, the receiving party shall return or destroy all Confidential Information within fifteen (15) days.

7. NO LICENSE. Nothing in this Agreement grants any licence or ownership rights in Confidential Information.

8. REMEDIES. Unauthorised disclosure may cause irreparable harm, and the disclosing party may seek injunctive relief in addition to damages.

9. GOVERNING LAW. This Agreement is governed by the laws of India. Courts at Pune shall have exclusive jurisdiction.

Signed for Brightleaf Software Pvt. Ltd.: ____________   Signed for Northwind Analytics LLP: ____________
"""

LEASE = [
    "RESIDENTIAL RENTAL AGREEMENT",
    "This Rental Agreement is made on 5 January 2026 between Mr. Ramesh Kulkarni (\"Landlord\") and Ms. Sneha Joshi (\"Tenant\") for the flat at B-204, Green Valley Society, Nashik 422005 (\"Premises\").",
    "1. TERM. The tenancy is for eleven (11) months starting 1 February 2026.",
    "2. RENT. Monthly rent is Rs. 18,000, payable on or before the 5th of each month. A late fee of Rs. 1,000 per day applies to any delay, with no upper limit.",
    "3. SECURITY DEPOSIT. The Tenant pays a deposit of Rs. 2,00,000. The Landlord may deduct any amount at his sole discretion and is not required to give reasons or receipts.",
    "4. RENT INCREASE. The Landlord may increase the rent at any time during the term by giving seven (7) days notice.",
    "5. ENTRY. The Landlord may enter the Premises at any time without notice for inspection.",
    "6. MAINTENANCE. The Tenant is responsible for all repairs, including structural repairs, roof leaks and plumbing inside the walls.",
    "7. TERMINATION. The Landlord may terminate this agreement at any time with three (3) days notice. If the Tenant leaves before the end of the term, the entire deposit is forfeited.",
    "8. LIABILITY. The Landlord is not liable for any injury, loss or damage on the Premises, even if caused by the Landlord's negligence.",
    "9. SUBLETTING. The Tenant shall not sublet or share the Premises without written permission.",
    "10. GOVERNING LAW. This agreement is governed by the laws of Maharashtra.",
    "Landlord: ____________     Tenant: ____________     Witness: ____________",
]

EMPLOYMENT = """EMPLOYMENT AGREEMENT

This Employment Agreement is entered into on 10 April 2026 between Orbit Retail Solutions Pvt. Ltd., Bengaluru ("Employer"), and Mr. Karan Mehta ("Employee").

1. POSITION. The Employee is appointed as Junior Data Analyst, reporting to the Head of Analytics, starting 2 May 2026.

2. PROBATION. The first six (6) months are a probation period. During probation, either party may end employment with seven (7) days notice.

3. SALARY. The Employee will receive a gross annual salary of Rs. 6,00,000, paid monthly, subject to statutory deductions.

4. WORKING HOURS. Normal hours are 9:30 am to 6:30 pm, Monday to Friday. The Employee may be required to work additional hours without extra pay as business needs require.

5. LEAVE. The Employee is entitled to 18 days of paid leave per year, plus public holidays as notified by the Employer.

6. NOTICE PERIOD. After probation, the Employee must give ninety (90) days written notice to resign. The Employer may terminate with thirty (30) days notice or pay in lieu of notice.

7. NON-COMPETE. For two (2) years after leaving, the Employee shall not work for any company in the retail or analytics sector anywhere in India.

8. TRAINING BOND. If the Employee resigns within eighteen (18) months, the Employee shall repay Rs. 1,50,000 as training costs.

9. INTELLECTUAL PROPERTY. All work product created during employment, including work done outside office hours on personal devices, belongs to the Employer.

10. CONFIDENTIALITY. The Employee shall keep all business information confidential during and after employment.

11. GOVERNING LAW. This Agreement is governed by the laws of India, with courts at Bengaluru having jurisdiction.

For Orbit Retail Solutions Pvt. Ltd.: ____________     Employee: ____________
"""

HINDI = """किराया अनुबंध

यह किराया अनुबंध 1 जून 2026 को श्री अमित शर्मा ("मकान मालिक") और श्री राहुल वर्मा ("किरायेदार") के बीच किया गया है।

1. अवधि: यह किरायेदारी 1 जुलाई 2026 से ग्यारह (11) महीने के लिए है।
2. किराया: मासिक किराया 15,000 रुपये है, जो हर महीने की 5 तारीख तक देना होगा।
3. जमा राशि: किरायेदार 45,000 रुपये की सुरक्षा राशि जमा करेगा, जो अनुबंध समाप्त होने पर 30 दिनों के भीतर लौटाई जाएगी।
4. समाप्ति: कोई भी पक्ष एक (1) महीने का लिखित नोटिस देकर अनुबंध समाप्त कर सकता है।
5. रखरखाव: छोटी मरम्मत किरायेदार करेगा, बड़ी मरम्मत मकान मालिक की जिम्मेदारी होगी।
6. कानून: यह अनुबंध भारत के कानून के अधीन है।

मकान मालिक: ____________     किरायेदार: ____________
"""

(OUT / "1_NDA_mutual.txt").write_text(NDA, encoding="utf-8")

d = docx.Document()
d.add_heading(LEASE[0], level=1)
for p in LEASE[1:]:
    d.add_paragraph(p)
d.save(OUT / "2_Rental_agreement_risky.docx")

pdf = pymupdf.open()
page = pdf.new_page()
rect = pymupdf.Rect(50, 50, 545, 800)
page.insert_textbox(rect, EMPLOYMENT, fontsize=9.5, fontname="helv")
pdf.save(OUT / "3_Employment_agreement.pdf")

(OUT / "4_Hindi_rental_agreement.txt").write_text(HINDI, encoding="utf-8")
print("created:", sorted(p.name for p in OUT.iterdir() if p.suffix != ".py"))
