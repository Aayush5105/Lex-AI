"""Builds a large set of fictional test contracts for the overnight Lex AI test.
All names, companies and amounts are made up."""
import random
from pathlib import Path
import docx
import pymupdf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = Path(__file__).parent / "docs"
OUT.mkdir(exist_ok=True)
NIRMALA = r"C:\Windows\Fonts\Nirmala.ttc"
ARIAL = r"C:\Windows\Fonts\arial.ttf"
random.seed(7)

# ---------------- English ----------------
SERVICE_CLAUSES = [
    ("DEFINITIONS", "In this Agreement, 'Services' means the cloud hosting, monitoring and support services described in Schedule A. 'Business Day' means any day other than Saturday, Sunday or a public holiday in Hyderabad."),
    ("APPOINTMENT", "The Client appoints the Provider on a non-exclusive basis to deliver the Services from 1 September 2026."),
    ("TERM", "This Agreement starts on the Effective Date and continues for three (3) years. It renews automatically for successive one (1) year periods unless either party gives ninety (90) days written notice before renewal."),
    ("FEES", "The Client shall pay a monthly fee of Rs. 4,50,000 plus GST. Fees increase by 10% every year on the anniversary of the Effective Date."),
    ("INVOICING AND PAYMENT", "The Provider invoices monthly in advance. Invoices are payable within fifteen (15) days. Late payments attract interest at 24% per annum."),
    ("SERVICE LEVELS", "The Provider targets 99.5% monthly uptime. If uptime falls below target, the Client's only remedy is a service credit of 5% of the monthly fee, capped at 10% per month."),
    ("CLIENT OBLIGATIONS", "The Client shall provide timely access to systems, appoint a single point of contact, and keep its own data backups."),
    ("SUBCONTRACTING", "The Provider may subcontract any part of the Services without the Client's consent."),
    ("DATA PROTECTION", "The Provider will process personal data only on the Client's instructions and in line with the Digital Personal Data Protection Act, 2023. Data may be stored in any country chosen by the Provider."),
    ("CONFIDENTIALITY", "Each party shall keep the other's confidential information secret for the term and five (5) years thereafter."),
    ("INTELLECTUAL PROPERTY", "All tools, scripts and improvements created by the Provider, including those built specifically for the Client, remain the Provider's property."),
    ("WARRANTIES", "The Provider warrants that the Services will be performed with reasonable skill and care. All other warranties are excluded."),
    ("LIMITATION OF LIABILITY", "The Provider's total liability shall not exceed the fees paid in the one (1) month before the claim. The Provider is not liable for loss of data, profits or business."),
    ("INDEMNITY", "The Client shall indemnify the Provider against all claims arising from the Client's use of the Services, without limit."),
    ("INSURANCE", "The Provider shall maintain professional indemnity insurance of at least Rs. 1 crore."),
    ("SUSPENSION", "The Provider may suspend the Services immediately if any invoice is unpaid for more than five (5) days."),
    ("TERMINATION FOR CONVENIENCE", "The Provider may terminate this Agreement for convenience on thirty (30) days notice. The Client may terminate only for material breach."),
    ("TERMINATION FOR BREACH", "Either party may terminate if the other commits a material breach and fails to cure it within thirty (30) days of notice."),
    ("EXIT ASSISTANCE", "On termination, the Provider will return Client data within sixty (60) days for an additional fee at its then-current rates."),
    ("NON-SOLICITATION", "The Client shall not hire any Provider employee for two (2) years after termination."),
    ("FORCE MAJEURE", "Neither party is liable for delays caused by events beyond its reasonable control, including pandemics and cyber-attacks."),
    ("ASSIGNMENT", "The Provider may assign this Agreement to any affiliate without consent. The Client may not assign it."),
    ("DISPUTE RESOLUTION", "Disputes shall be referred to arbitration by a sole arbitrator appointed by the Provider, seated in Hyderabad, under the Arbitration and Conciliation Act, 1996."),
    ("GOVERNING LAW", "This Agreement is governed by the laws of India."),
    ("ENTIRE AGREEMENT", "This Agreement is the entire agreement and supersedes all prior discussions. Amendments must be in writing and signed by both parties."),
]

def service_text(repeat_schedules=0):
    t = ["MASTER SERVICES AGREEMENT",
         "This Master Services Agreement is made on 20 August 2026 between Skyline Cloud Services Pvt. Ltd., Hyderabad (\"Provider\") and Lotus Health Diagnostics Ltd., Chennai (\"Client\")."]
    for i, (h, b) in enumerate(SERVICE_CLAUSES, 1):
        t.append(f"{i}. {h}. {b}")
    for s in range(repeat_schedules):
        t.append(f"SCHEDULE {chr(66 + s % 20)}{s // 20 or ''}: SERVICE DESCRIPTION PART {s + 1}")
        for j in range(1, 9):
            t.append(f"{s + 1}.{j} The Provider shall monitor server cluster {s + 1}-{j} on a 24x7 basis, respond to Priority 1 incidents within 30 minutes, Priority 2 within 4 hours and Priority 3 within 2 Business Days, and report monthly on availability, patch status and capacity usage for that cluster.")
    t.append("Signed for the Provider: ____________   Signed for the Client: ____________")
    return "\n\n".join(t)

SALE_DEED = """AGREEMENT FOR SALE OF FLAT

This Agreement for Sale is executed at Pune on 3 October 2026 between Mrs. Kavita Deshmukh ("Seller") and Mr. Arjun Iyer ("Buyer").

1. PROPERTY. Flat No. 702, Seventh Floor, Sunrise Towers, Baner, Pune 411045, carpet area 850 sq. ft., with one covered parking space.
2. PRICE. The total sale price is Rs. 95,00,000.
3. PAYMENT. Rs. 10,00,000 is paid today as earnest money. The balance of Rs. 85,00,000 shall be paid on or before 31 December 2026 at the time of registration of the sale deed.
4. TITLE. The Seller confirms the flat is free from mortgages, liens and legal disputes, and will hand over all original title documents.
5. POSSESSION. Vacant possession will be given on registration and full payment.
6. DEFAULT BY BUYER. If the Buyer fails to pay the balance on time, the Seller may cancel this agreement and forfeit the entire earnest money.
7. DEFAULT BY SELLER. If the Seller fails to complete the sale, the Seller shall refund the earnest money. No interest or compensation is payable.
8. TAXES AND CHARGES. Stamp duty and registration charges are borne by the Buyer. Society dues up to the possession date are borne by the Seller.
9. GOVERNING LAW. This agreement is governed by the laws of India, and courts at Pune have jurisdiction.

Seller: ____________   Buyer: ____________   Witnesses: 1. ____________ 2. ____________
"""

POA = """GENERAL POWER OF ATTORNEY

I, Mr. Prakash Rao, aged 68, residing at 14 Lake View Road, Mysuru, appoint my son Mr. Nikhil Rao as my lawful attorney to act on my behalf in the following matters:

1. To operate my savings account at any bank and sign cheques.
2. To sell, lease or mortgage my agricultural land at Survey No. 112, Hunsur, on such terms as he thinks fit.
3. To appear before any court, tax office or government authority.
4. To sign and register documents on my behalf.

This Power of Attorney is irrevocable and remains valid even after my mental incapacity. I agree to ratify everything my attorney lawfully does.

Executed at Mysuru on 12 November 2026.
Executant: ____________   Attorney: ____________   Witnesses: ____________
"""

OFFER = """OFFER LETTER

Date: 1 December 2026
Dear Ms. Priya Menon,

We are pleased to offer you the position of Marketing Executive at Zenith Foods Pvt. Ltd., Kochi, with a joining date of 5 January 2027.
Your annual cost to company will be Rs. 4,80,000. You will be on probation for 3 months.
Either party may end employment with 30 days notice. You must not take up any other paid work while employed with us.
Please sign and return a copy to accept this offer by 10 December 2026.

For Zenith Foods Pvt. Ltd.: ____________   Accepted by: ____________
"""

WILL = """LAST WILL AND TESTAMENT

I, Mrs. Shanta Gokhale, aged 74, of Nagpur, being of sound mind, make this my last Will on 2 February 2026 and revoke all earlier wills.

1. I appoint my daughter Mrs. Meera Joshi as executor of this Will.
2. My house at 9 Civil Lines, Nagpur goes to my son Mr. Rohan Gokhale.
3. My fixed deposits and jewellery are to be divided equally between my son and my daughter.
4. Rs. 2,00,000 is to be given to the Nagpur Blind Relief Association.
5. If any beneficiary dies before me, their share passes to their children equally.

Signed by the testator: ____________
Witnesses: 1. ____________ 2. ____________
"""

# ---------------- Other languages ----------------
HINDI_EMPLOYMENT = """रोजगार अनुबंध

यह रोजगार अनुबंध 1 मार्च 2026 को सनराइज़ टेक्नोलॉजीज़ प्रा. लि., नोएडा ("नियोक्ता") और सुश्री पूजा सिंह ("कर्मचारी") के बीच किया गया है।

1. पद: कर्मचारी को सॉफ्टवेयर टेस्टर के पद पर नियुक्त किया जाता है।
2. वेतन: वार्षिक वेतन 5,40,000 रुपये होगा, जो हर महीने दिया जाएगा।
3. परिवीक्षा: पहले छह महीने परिवीक्षा अवधि होगी।
4. काम के घंटे: सोमवार से शनिवार, सुबह 9 बजे से शाम 7 बजे तक। अतिरिक्त काम का कोई अतिरिक्त भुगतान नहीं होगा।
5. नोटिस अवधि: इस्तीफा देने के लिए कर्मचारी को 90 दिन का नोटिस देना होगा, जबकि नियोक्ता बिना नोटिस के नौकरी समाप्त कर सकता है।
6. गैर-प्रतिस्पर्धा: नौकरी छोड़ने के बाद तीन साल तक कर्मचारी किसी भी आईटी कंपनी में काम नहीं करेगा।
7. प्रशिक्षण बॉन्ड: दो साल से पहले नौकरी छोड़ने पर कर्मचारी को 2,00,000 रुपये देने होंगे।
8. कानून: यह अनुबंध भारत के कानून के अधीन है और नोएडा की अदालतों का अधिकार क्षेत्र होगा।

नियोक्ता: ____________     कर्मचारी: ____________
"""

HINDI_SALE = """विक्रय अनुबंध

यह विक्रय अनुबंध 10 अप्रैल 2026 को जयपुर में श्री मोहन लाल गुप्ता ("विक्रेता") और श्री दीपक अग्रवाल ("क्रेता") के बीच किया गया है।

1. संपत्ति: प्लॉट संख्या 45, वैशाली नगर, जयपुर, क्षेत्रफल 200 वर्ग गज।
2. मूल्य: कुल बिक्री मूल्य 60,00,000 रुपये है।
3. अग्रिम राशि: आज 5,00,000 रुपये अग्रिम दिए गए हैं। शेष राशि 30 जून 2026 तक रजिस्ट्री के समय दी जाएगी।
4. स्वामित्व: विक्रेता पुष्टि करता है कि संपत्ति पर कोई ऋण या विवाद नहीं है।
5. चूक: यदि क्रेता समय पर भुगतान नहीं करता, तो अग्रिम राशि जब्त हो जाएगी।
6. खर्च: स्टांप शुल्क और रजिस्ट्री खर्च क्रेता देगा।
7. कानून: यह अनुबंध भारत के कानून के अधीन है।

विक्रेता: ____________     क्रेता: ____________     गवाह: ____________
"""

MARATHI_RENT = """भाडे करार

हा भाडे करार 1 मे 2026 रोजी पुणे येथे श्री. सुनील पाटील ("घरमालक") आणि श्री. अमोल कदम ("भाडेकरू") यांच्यात केला आहे.

1. कालावधी: हा करार 1 जून 2026 पासून अकरा (11) महिन्यांसाठी आहे.
2. भाडे: मासिक भाडे 20,000 रुपये असून ते दर महिन्याच्या 5 तारखेपर्यंत द्यावे लागेल.
3. अनामत रक्कम: भाडेकरू 1,00,000 रुपये अनामत रक्कम देईल. करार संपल्यावर ती परत केली जाईल, परंतु घरमालक कोणतेही कारण न देता कपात करू शकतो.
4. देखभाल: सर्व दुरुस्तीचा खर्च भाडेकरू करेल.
5. समाप्ती: घरमालक सात दिवसांची नोटीस देऊन करार संपवू शकतो.
6. कायदा: हा करार महाराष्ट्राच्या कायद्यानुसार आहे.

घरमालक: ____________     भाडेकरू: ____________
"""

MARATHI_PARTNERSHIP = """भागीदारी करार

हा भागीदारी करार 15 जानेवारी 2026 रोजी नाशिक येथे श्री. राहुल जाधव आणि श्रीमती स्नेहा कुलकर्णी यांच्यात केला आहे.

1. व्यवसाय: "जाधव कुलकर्णी ट्रेडर्स" या नावाने किराणा मालाचा घाऊक व्यवसाय.
2. भांडवल: श्री. राहुल जाधव 6,00,000 रुपये आणि श्रीमती स्नेहा कुलकर्णी 4,00,000 रुपये गुंतवतील.
3. नफा-तोटा: नफा आणि तोटा 60:40 या प्रमाणात वाटला जाईल.
4. बँक खाते: बँक खाते दोन्ही भागीदारांच्या संयुक्त सहीने चालवले जाईल.
5. निवृत्ती: कोणताही भागीदार तीन महिन्यांची लेखी नोटीस देऊन निवृत्त होऊ शकतो.
6. वाद: वाद लवादाद्वारे सोडवले जातील.

भागीदार 1: ____________     भागीदार 2: ____________
"""

TAMIL_NDA = """இரகசியத்தன்மை ஒப்பந்தம்

இந்த இரகசியத்தன்மை ஒப்பந்தம் 5 ஜூலை 2026 அன்று சென்னையில் கிரீன்லீஃப் சாஃப்ட்வேர் பிரைவேட் லிமிடெட் ("வெளிப்படுத்துபவர்") மற்றும் திரு. கார்த்திக் ராஜா ("பெறுபவர்") இடையே செய்யப்படுகிறது.

1. நோக்கம்: புதிய மொபைல் செயலி திட்டம் பற்றிய விவாதம்.
2. இரகசிய தகவல்: வணிக, தொழில்நுட்ப மற்றும் நிதி தகவல்கள் அனைத்தும் இரகசியமானவை.
3. கடமைகள்: பெறுபவர் இந்த தகவல்களை மூன்றாம் தரப்பினருக்கு வெளிப்படுத்தக்கூடாது.
4. காலம்: இந்த ஒப்பந்தம் ஐந்து (5) ஆண்டுகளுக்கு செல்லுபடியாகும்.
5. அபராதம்: விதிமீறல் ஏற்பட்டால் பெறுபவர் 10,00,000 ரூபாய் இழப்பீடு செலுத்த வேண்டும்.
6. சட்டம்: இந்த ஒப்பந்தம் இந்திய சட்டங்களுக்கு உட்பட்டது. சென்னை நீதிமன்றங்களுக்கு அதிகாரம் உண்டு.

வெளிப்படுத்துபவர்: ____________     பெறுபவர்: ____________
"""

GUJARATI_LOAN = """લોન કરાર

આ લોન કરાર 20 ઓગસ્ટ 2026ના રોજ અમદાવાદમાં શ્રી હિતેશ પટેલ ("ધિરાણકર્તા") અને શ્રી જયેશ શાહ ("ઉધાર લેનાર") વચ્ચે કરવામાં આવ્યો છે.

1. લોન રકમ: ધિરાણકર્તા ઉધાર લેનારને 3,00,000 રૂપિયા આપે છે.
2. વ્યાજ: વાર્ષિક 18% વ્યાજ દર મહિને ચૂકવવાનું રહેશે.
3. ચુકવણી: સંપૂર્ણ રકમ 20 ઓગસ્ટ 2027 સુધીમાં ચૂકવવાની રહેશે.
4. જામીન: ઉધાર લેનાર પોતાની કાર જામીન તરીકે આપે છે.
5. ડિફોલ્ટ: હપ્તો ચૂકી જાય તો સંપૂર્ણ રકમ તરત જ ચૂકવવાપાત્ર બનશે.
6. કાયદો: આ કરાર ભારતના કાયદા હેઠળ છે.

ધિરાણકર્તા: ____________     ઉધાર લેનાર: ____________
"""

BENGALI_LEASE = """দোকান ভাড়া চুক্তি

এই ভাড়া চুক্তি ১ সেপ্টেম্বর ২০২৬ তারিখে কলকাতায় শ্রী অমিত ব্যানার্জি ("মালিক") এবং শ্রী সুব্রত দাস ("ভাড়াটে") এর মধ্যে সম্পাদিত হল।

১. সম্পত্তি: ১২ নং পার্ক স্ট্রিট, কলকাতার একতলার দোকান ঘর।
২. মেয়াদ: তিন (৩) বছর।
৩. ভাড়া: মাসিক ভাড়া ৩৫,০০০ টাকা, প্রতি বছর ৫% বৃদ্ধি পাবে।
৪. জামানত: ভাড়াটে ২,০০,০০০ টাকা জামানত দেবেন।
৫. ব্যবহার: দোকানটি শুধুমাত্র পোশাক বিক্রির জন্য ব্যবহার করা যাবে।
৬. সমাপ্তি: যেকোনো পক্ষ তিন মাসের লিখিত নোটিশ দিয়ে চুক্তি শেষ করতে পারবে।
৭. আইন: এই চুক্তি ভারতের আইন অনুযায়ী পরিচালিত হবে।

মালিক: ____________     ভাড়াটে: ____________
"""

FRENCH_EMPLOYMENT = """CONTRAT DE TRAVAIL À DURÉE INDÉTERMINÉE

Entre la société Atelier Lumière SARL, dont le siège est à Lyon (« l'Employeur »), et Mme Claire Dubois (« la Salariée »), il est convenu ce qui suit, le 1er mars 2026.

Article 1 – Fonctions : La Salariée est engagée en qualité de graphiste.
Article 2 – Période d'essai : Une période d'essai de quatre (4) mois est prévue, renouvelable une fois.
Article 3 – Rémunération : La rémunération brute annuelle est de 38 000 euros, versée en douze mensualités.
Article 4 – Durée du travail : 35 heures par semaine. Les heures supplémentaires ne seront pas rémunérées.
Article 5 – Congés : La Salariée bénéficie de 25 jours ouvrés de congés payés par an.
Article 6 – Clause de non-concurrence : Pendant deux ans après la fin du contrat, la Salariée ne pourra travailler pour aucun concurrent en France, sans contrepartie financière.
Article 7 – Préavis : En cas de démission, le préavis est de trois mois.
Article 8 – Droit applicable : Le présent contrat est soumis au droit français.

L'Employeur : ____________     La Salariée : ____________
"""

SPANISH_LEASE = """CONTRATO DE ARRENDAMIENTO DE VIVIENDA

En Madrid, a 15 de enero de 2026, comparecen D. Javier Moreno (« el Arrendador ») y Dña. Lucía Fernández (« la Arrendataria »).

Primera – Objeto: El Arrendador alquila la vivienda situada en Calle Mayor 22, 3º B, Madrid.
Segunda – Duración: El contrato tiene una duración de un (1) año, prorrogable.
Tercera – Renta: La renta mensual es de 1.100 euros, pagadera dentro de los cinco primeros días de cada mes.
Cuarta – Fianza: La Arrendataria entrega una fianza de dos mensualidades.
Quinta – Gastos: Todos los gastos de comunidad, IBI y reparaciones serán por cuenta de la Arrendataria.
Sexta – Resolución: El Arrendador podrá resolver el contrato en cualquier momento con quince días de preaviso.
Séptima – Ley aplicable: El contrato se rige por la Ley de Arrendamientos Urbanos.

El Arrendador: ____________     La Arrendataria: ____________
"""

MIXED = """SERVICE AGREEMENT / सेवा अनुबंध

This agreement is made on 1 October 2026 between Ganesh Caterers ("Service Provider") and Shubh Events ("Client").
यह अनुबंध 1 अक्टूबर 2026 को गणेश कैटरर्स और शुभ इवेंट्स के बीच किया गया है।

1. SERVICES / सेवाएं: The Service Provider will supply food for 500 guests at a wedding on 12 December 2026.
2. FEES / शुल्क: कुल शुल्क 4,00,000 रुपये है। 50% advance is payable on signing.
3. CANCELLATION / रद्दीकरण: If the Client cancels within 15 days of the event, the advance will not be refunded.
4. LIABILITY / दायित्व: सेवा प्रदाता खाद्य गुणवत्ता के लिए जिम्मेदार होगा।
5. LAW / कानून: Governed by the laws of India.

Service Provider: ________   Client: ________
"""

NOT_CONTRACT = """Masala Chai Recipe

Boil one cup of water with crushed ginger, two cardamom pods and a small piece of cinnamon for three minutes.
Add one teaspoon of black tea leaves and boil for one more minute.
Pour in half a cup of milk and add sugar to taste. Bring to a boil twice, then strain into cups and serve hot.
This recipe makes two small cups. Adjust the ginger if you like it stronger.
"""

# ---------------- writers ----------------
def write_txt(name, text):
    (OUT / name).write_text(text, encoding="utf-8")

def write_docx(name, text, table=None):
    d = docx.Document()
    lines = text.strip().split("\n")
    d.add_heading(lines[0], level=1)
    for line in lines[1:]:
        if line.strip():
            d.add_paragraph(line)
    if table:
        t = d.add_table(rows=0, cols=len(table[0]))
        t.style = "Table Grid"
        for row in table:
            cells = t.add_row().cells
            for c, v in zip(cells, row):
                c.text = v
    d.save(OUT / name)

def write_pdf(name, text, font=None, size=10.5):
    doc = pymupdf.open()
    paras = [p for p in text.split("\n") if p.strip()]
    page = None; y = 60
    fontname = "helv"
    for p in paras:
        if page is None or y > 760:
            page = doc.new_page(); y = 60
            if font:
                page.insert_font(fontname="nirm", fontfile=font)
        fn = "nirm" if font else fontname
        rect = pymupdf.Rect(55, y, 540, 800)
        # estimate height by trying to insert; insert_textbox returns remaining space (negative if overflow)
        rc = page.insert_textbox(rect, p, fontsize=size, fontname=fn)
        if rc < 0:
            page = doc.new_page(); y = 60
            if font:
                page.insert_font(fontname="nirm", fontfile=font)
            rc = page.insert_textbox(pymupdf.Rect(55, y, 540, 800), p, fontsize=size, fontname=fn)
        used = (800 - y) - rc
        y += used + 8
    doc.save(OUT / name)
    return len(doc)

def render_image(text, font_path, size=26, width=1700, noise=False, rotate=0, blur=0, scale=1.0):
    font = ImageFont.truetype(font_path, size)
    lines = []
    for para in text.split("\n"):
        words = para.split(" "); cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if font.getlength(test) > width - 160:
                lines.append(cur); cur = w
            else:
                cur = test
        lines.append(cur)
    h = 120 + int(len(lines) * size * 1.5)
    img = Image.new("RGB", (width, h), "white")
    d = ImageDraw.Draw(img)
    y = 70
    for l in lines:
        d.text((80, y), l, fill="black", font=font); y += int(size * 1.5)
    if noise:
        px = img.load()
        for _ in range(width * h // 60):
            x, yy = random.randrange(width), random.randrange(h)
            px[x, yy] = (random.randint(120, 200),) * 3
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor="white")
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    return img

def image_pdf(name, img):
    tmp = OUT / "_tmp.png"; img.save(tmp)
    doc = pymupdf.open(); pg = doc.new_page(width=595, height=595 * img.height / img.width)
    pg.insert_image(pg.rect, filename=str(tmp)); doc.save(OUT / name); tmp.unlink()

# ---------------- build ----------------
pages = {}
pages["E01_service_agreement_long.pdf"] = write_pdf("E01_service_agreement_long.pdf", service_text(4))
pages["E02_service_agreement_very_long_30p.pdf"] = write_pdf("E02_service_agreement_very_long_30p.pdf", service_text(60))
write_docx("E03_partnership_with_table.docx",
           "PARTNERSHIP DEED\nThis Partnership Deed is made on 10 February 2026 at Indore between the partners listed in the table below, who agree to run a pharmacy business named \"CarePlus Medicals\".\n1. CAPITAL AND PROFIT SHARE. Each partner contributes capital and shares profits as shown in the table.\n2. MANAGEMENT. Mr. Anil Verma is the managing partner and may sign cheques up to Rs. 50,000 alone.\n3. RETIREMENT. A partner may retire by giving six months written notice.\n4. DEATH. On the death of a partner, the firm continues and the legal heir receives the capital balance within one year.\n5. DISPUTES. Disputes go to arbitration at Indore.",
           table=[["Partner", "Capital (Rs.)", "Profit share"], ["Mr. Anil Verma", "10,00,000", "50%"], ["Mrs. Rekha Jain", "6,00,000", "30%"], ["Mr. Salim Khan", "4,00,000", "20%"]])
write_txt("E04_sale_agreement_flat.txt", SALE_DEED)
render_image(POA, ARIAL, noise=True, rotate=1.5).convert("RGB").save(OUT / "E05_power_of_attorney_photo.jpg", quality=70)
write_docx("E06_offer_letter_short.docx", OFFER)
render_image(WILL, ARIAL, size=22, scale=0.6).save(OUT / "E07_will_lowres.png")
image_pdf("E08_sale_agreement_scanned_2pages.pdf", render_image(SALE_DEED, ARIAL, noise=True))
render_image(OFFER, ARIAL, blur=1.6, scale=0.55).save(OUT / "E09_offer_letter_blurry.jpg", quality=60)

write_docx("H01_hindi_employment.docx", HINDI_EMPLOYMENT)
pages["H02_hindi_sale.pdf"] = write_pdf("H02_hindi_sale.pdf", HINDI_SALE, font=NIRMALA)
render_image(HINDI_SALE, NIRMALA).save(OUT / "H03_hindi_sale_image.png")
write_txt("M01_marathi_rent.txt", MARATHI_RENT)
pages["M02_marathi_partnership.pdf"] = write_pdf("M02_marathi_partnership.pdf", MARATHI_PARTNERSHIP, font=NIRMALA)
write_docx("T01_tamil_nda.docx", TAMIL_NDA)
write_txt("G01_gujarati_loan.txt", GUJARATI_LOAN)
pages["B01_bengali_shop_lease.pdf"] = write_pdf("B01_bengali_shop_lease.pdf", BENGALI_LEASE, font=NIRMALA)
pages["F01_french_employment.pdf"] = write_pdf("F01_french_employment.pdf", FRENCH_EMPLOYMENT, font=ARIAL)
write_docx("S01_spanish_lease.docx", SPANISH_LEASE)
write_txt("X01_mixed_english_hindi.txt", MIXED)

# edge cases
write_txt("Z01_empty.txt", "")
write_txt("Z02_too_short.txt", "Rent: Rs. 5,000 per month. Signed.")
(OUT / "Z03_corrupt.pdf").write_bytes(b"%PDF-1.4\n" + bytes(random.getrandbits(8) for _ in range(3000)))
write_txt("Z04_not_a_contract_recipe.txt", NOT_CONTRACT)
write_txt("Z05_unsupported.rtf", "{\\rtf1 This is an RTF contract.}")
d = pymupdf.open(OUT / "E04_sale_agreement_flat.txt".replace(".txt", ".pdf")) if False else None
pw = pymupdf.open(); p = pw.new_page(); p.insert_textbox(pymupdf.Rect(55, 55, 540, 800), SALE_DEED, fontsize=10)
pw.save(OUT / "Z06_password_protected.pdf", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="1234", owner_pw="1234")
d2 = docx.Document(); t = d2.add_table(rows=0, cols=2); t.style = "Table Grid"
for k, v in [("Landlord", "Mr. Kiran Shetty"), ("Tenant", "Ms. Asha Nair"), ("Premises", "Flat 3B, Sea Breeze Apartments, Mangaluru"),
             ("Rent", "Rs. 22,000 per month, due on the 1st"), ("Deposit", "Rs. 66,000, refundable within 30 days of vacating"),
             ("Term", "11 months from 1 March 2026"), ("Notice", "One month by either party"), ("Law", "Laws of Karnataka")]:
    c = t.add_row().cells; c[0].text = k; c[1].text = v
d2.save(OUT / "Z07_table_only_rental.docx")
Image.new("RGB", (1200, 1600), "white").save(OUT / "Z08_blank_page.png")
render_image(OFFER, ARIAL).save(OUT / "Z09_UPPERCASE_EXT.JPG", format="JPEG")
write_txt("Z10_रेंट एग्रीमेंट file name.txt", MARATHI_RENT)

print("pages:", pages)
print(sorted(p.name for p in OUT.iterdir()))
