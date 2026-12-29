import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

os.makedirs("sample_indian_bills", exist_ok=True)

def create_indian_tax_invoice_pdf(
    filename: str,
    vendor_name: str,
    vendor_type: str,
    address: str,
    gstin: str,
    pan: str,
    state: str,
    state_code: str,
    invoice_no: str,
    date_str: str,
    items: list,
    discrepancy_note: str = None
):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=16,
        textColor=colors.HexColor('#0f172a'),
        alignment=1
    )
    
    sub_style = ParagraphStyle(
        'SubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#475569'),
        alignment=1
    )
    
    cell_style = ParagraphStyle(
        'CellText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#0f172a')
    )
    
    elements = []
    
    elements.append(Paragraph("TAX INVOICE / CASH MEMO (RULE 46 OF CGST RULES)", sub_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(vendor_name.upper(), title_style))
    elements.append(Spacer(1, 2))
    elements.append(Paragraph(f"{address} &bull; State: {state} (Code: {state_code})", sub_style))
    elements.append(Paragraph(f"<b>GSTIN:</b> {gstin} &nbsp;&nbsp;|&nbsp;&nbsp; <b>PAN:</b> {pan}", sub_style))
    elements.append(Spacer(1, 8))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceBefore=2, spaceAfter=8))
    
    # Meta table
    meta_data = [
        [
            Paragraph(f"<b>Invoice Number:</b> {invoice_no}", cell_style),
            Paragraph(f"<b>Invoice Date:</b> {date_str}", cell_style)
        ],
        [
            Paragraph(f"<b>Billed To:</b> Verified Humanitarian Relief Trust", cell_style),
            Paragraph(f"<b>Place of Supply:</b> {state} ({state_code})", cell_style)
        ],
        [
            Paragraph(f"<b>Payment Mode:</b> Bank NEFT / RTGS Transfer", cell_style),
            Paragraph(f"<b>Reverse Charge:</b> No", cell_style)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[270, 270])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(t_meta)
    elements.append(Spacer(1, 10))
    
    # Items Table
    headers = [
        Paragraph("<b>Sr</b>", cell_bold),
        Paragraph("<b>Item Description</b>", cell_bold),
        Paragraph("<b>HSN</b>", cell_bold),
        Paragraph("<b>Qty</b>", cell_bold),
        Paragraph("<b>Rate (Rs.)</b>", cell_bold),
        Paragraph("<b>Amount (Rs.)</b>", cell_bold)
    ]
    table_rows = [headers]
    
    subtotal = 0.0
    for i, it in enumerate(items, 1):
        line_tot = it["qty"] * it["rate"]
        subtotal += line_tot
        table_rows.append([
            Paragraph(str(i), cell_style),
            Paragraph(it["desc"], cell_style),
            Paragraph(str(it["hsn"]), cell_style),
            Paragraph(str(it["qty"]), cell_style),
            Paragraph(f"{it['rate']:,.2f}", cell_style),
            Paragraph(f"{line_tot:,.2f}", cell_style)
        ])
        
    tax_rate = items[0].get("tax_rate", 12.0)
    cgst_rate = tax_rate / 2.0
    sgst_rate = tax_rate / 2.0
    cgst_amt = round(subtotal * (cgst_rate / 100.0), 2)
    sgst_amt = round(subtotal * (sgst_rate / 100.0), 2)
    grand_total = round(subtotal + cgst_amt + sgst_amt, 2)
    
    # Summary rows
    table_rows.append([Paragraph("", cell_style), Paragraph("<b>Taxable Subtotal</b>", cell_bold), "", "", "", Paragraph(f"<b>Rs. {subtotal:,.2f}</b>", cell_bold)])
    table_rows.append([Paragraph("", cell_style), Paragraph(f"<b>CGST ({cgst_rate:.1f}%)</b>", cell_style), "", "", "", Paragraph(f"Rs. {cgst_amt:,.2f}", cell_style)])
    table_rows.append([Paragraph("", cell_style), Paragraph(f"<b>SGST ({sgst_rate:.1f}%)</b>", cell_style), "", "", "", Paragraph(f"Rs. {sgst_amt:,.2f}", cell_style)])
    table_rows.append([Paragraph("", cell_style), Paragraph("<b>GRAND TOTAL DUE</b>", cell_bold), "", "", "", Paragraph(f"<b>Rs. {grand_total:,.2f}</b>", cell_bold)])
    
    t_items = Table(table_rows, colWidths=[25, 235, 60, 40, 80, 100])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#f1f5f9')),
    ]))
    elements.append(t_items)
    elements.append(Spacer(1, 10))
    
    # Footer
    elements.append(Paragraph(f"<b>Total in Words:</b> Indian Rupees {int(grand_total)} and {int(round((grand_total - int(grand_total))*100))} Paise Only", cell_style))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("Declaration: Certified that all particulars given above are true and correct according to the provisions of the Central Goods and Services Tax Act, 2017.", sub_style))
    elements.append(Spacer(1, 15))
    
    sig_data = [
        [
            Paragraph("Computer Generated Tax Invoice<br/>No physical signature required", sub_style),
            Paragraph(f"<b>For {vendor_name}</b><br/><br/>Authorized Signatory", cell_bold)
        ]
    ]
    t_sig = Table(sig_data, colWidths=[300, 240])
    t_sig.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,0), 'RIGHT')
    ]))
    elements.append(t_sig)
    
    doc.build(elements)
    print(f"Generated PDF: {filename} (Grand Total: Rs. {grand_total:,.2f})")
    return grand_total

def generate_samples():
    # 1. Apollo Pharmacy (Medical) - Karnataka
    create_indian_tax_invoice_pdf(
        filename="sample_indian_bills/sample_apollo_medical_ka.pdf",
        vendor_name="Apollo Pharmacy Enterprise Healthcare Ltd",
        vendor_type="PHARMA",
        address="12th Main, Indiranagar, Bengaluru, Karnataka",
        gstin="29AABCA1234F1Z5",
        pan="AABCA1234F",
        state="Karnataka",
        state_code="29",
        invoice_no="INV/BLR/2026/0491",
        date_str="04-11-2026",
        items=[
            {"desc": "Paracetamol IP 500mg (Box of 500 tablets)", "hsn": 3004, "qty": 4, "rate": 280.00, "tax_rate": 12},
            {"desc": "WHO Oral Rehydration Salts (ORS) Sachet Pack 100", "hsn": 3004, "qty": 3, "rate": 450.00, "tax_rate": 5},
            {"desc": "Sterile Absorbent Surgical Cotton Roll 500g", "hsn": 3005, "qty": 5, "rate": 160.00, "tax_rate": 12},
            {"desc": "Disposable Nitrile Examination Gloves Box", "hsn": 9018, "qty": 2, "rate": 350.00, "tax_rate": 12}
        ]
    )

    # 2. D-Mart B2B Rations - Maharashtra
    create_indian_tax_invoice_pdf(
        filename="sample_indian_bills/sample_dmart_rations_mh.pdf",
        vendor_name="Avenue Supermarts Ltd (D-Mart Wholesale)",
        vendor_type="FOOD",
        address="Plot 5, Thane Belapur Road, Navi Mumbai, Maharashtra",
        gstin="27AABCA5678P1Z8",
        pan="AABCA5678P",
        state="Maharashtra",
        state_code="27",
        invoice_no="DM/MH/2026/8921",
        date_str="02-11-2026",
        items=[
            {"desc": "Chakki Fresh Sharbati Wheat Atta 50kg bag", "hsn": 1101, "qty": 6, "rate": 1450.00, "tax_rate": 5},
            {"desc": "Sona Masoori Raw Rice 50kg bag Grade A", "hsn": 1006, "qty": 4, "rate": 1950.00, "tax_rate": 5},
            {"desc": "Desi Toor Dal / Arhar Dal 25kg bag", "hsn": 713, "qty": 2, "rate": 2650.00, "tax_rate": 5},
            {"desc": "Fortune Kachi Ghani Mustard Oil 15L Tin", "hsn": 1512, "qty": 2, "rate": 1980.00, "tax_rate": 5}
        ]
    )

    # 3. Sintex Water & Disaster Relief - Gujarat
    create_indian_tax_invoice_pdf(
        filename="sample_indian_bills/sample_sintex_water_gj.pdf",
        vendor_name="Sintex Plastics Industrial Infrastructure Ltd",
        vendor_type="WATER",
        address="Kalol Industrial Zone, Gandhinagar, Gujarat",
        gstin="24AAACS9999K1Z1",
        pan="AAACS9999K",
        state="Gujarat",
        state_code="24",
        invoice_no="SNT/GJ/2026/1023",
        date_str="28-10-2026",
        items=[
            {"desc": "Sintex 1000L Overhead Water Storage Tank", "hsn": 3925, "qty": 2, "rate": 4800.00, "tax_rate": 18},
            {"desc": "Silpaulin UV Stabilized Heavy Tarpaulin 24x18 ft", "hsn": 3926, "qty": 5, "rate": 1650.00, "tax_rate": 18},
            {"desc": "PVC Water Pipes 4-inch & Connecting Couplers Set", "hsn": 3917, "qty": 10, "rate": 620.00, "tax_rate": 18}
        ]
    )

    # 4. Prohibited Luxury Jewelry - Tanishq
    create_indian_tax_invoice_pdf(
        filename="sample_indian_bills/sample_tanishq_luxury_jewelry_ka.pdf",
        vendor_name="Titan Company Ltd - Tanishq Jewellery",
        vendor_type="JEWELRY",
        address="Commercial Street, Bengaluru, Karnataka",
        gstin="29AAACT2800R1Z2",
        pan="AAACT2800R",
        state="Karnataka",
        state_code="29",
        invoice_no="TAN/BLR/2026/9912",
        date_str="01-11-2026",
        items=[
            {"desc": "24 Karat 50g Gold Bullion Coin (Tanishq)", "hsn": 7108, "qty": 1, "rate": 385000.00, "tax_rate": 3},
            {"desc": "Diamond Solitaire Ring 1.5 Carat Platinum", "hsn": 7113, "qty": 1, "rate": 250000.00, "tax_rate": 3}
        ]
    )

    # 5. Inflated Discrepancy Bill
    create_indian_tax_invoice_pdf(
        filename="sample_indian_bills/sample_inflated_medical_discrepancy.pdf",
        vendor_name="Jan Aushadhi Kendra Community Health",
        vendor_type="PHARMA",
        address="Opposite Civil Hospital, Lucknow, Uttar Pradesh",
        gstin="09AAAJG4411C1Z4",
        pan="AAAJG4411C",
        state="Uttar Pradesh",
        state_code="09",
        invoice_no="JAK/UP/2026/0122",
        date_str="03-11-2026",
        items=[
            {"desc": "Oral Rehydration Salts (ORS) Sachets (Pack of 50)", "hsn": 3004, "qty": 1, "rate": 200.00, "tax_rate": 5},
            {"desc": "Paracetamol 500mg 100 Tablets Strip", "hsn": 3004, "qty": 2, "rate": 75.00, "tax_rate": 12}
        ]
    )

if __name__ == "__main__":
    generate_samples()
