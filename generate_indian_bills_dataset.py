import os
import re
import json
import random
from typing import Tuple, List, Dict
import numpy as np

# Indian States with standard 2-digit GST state codes
INDIAN_GST_STATES = [
    ("29", "Karnataka", "KA"),
    ("27", "Maharashtra", "MH"),
    ("07", "Delhi", "DL"),
    ("33", "Tamil Nadu", "TN"),
    ("09", "Uttar Pradesh", "UP"),
    ("19", "West Bengal", "WB"),
    ("36", "Telangana", "TS"),
    ("24", "Gujarat", "GJ"),
    ("03", "Punjab", "PB"),
    ("32", "Kerala", "KL"),
    ("08", "Rajasthan", "RJ"),
    ("10", "Bihar", "BR"),
]

# Legitimate Indian Vendors by Sector
LEGIT_VENDORS = {
    "medical": [
        ("Jan Aushadhi Kendra (Govt of India Initiative)", "PHARMA"),
        ("Apollo Pharmacy Healthcare Ltd", "PHARMA"),
        ("MedPlus Health Services Pvt Ltd", "PHARMA"),
        ("Cipla Generics Distribution Hub", "PHARMA"),
        ("Sri Balaji Medicals & Surgical Supplies", "SURGICAL"),
        ("Mankind Pharma Relief Supply", "PHARMA"),
        ("Narayana Health Community Care", "HOSPITAL"),
        ("Dr Lal PathLabs Diagnostic Logistics", "LAB"),
        ("Bharat Serums and Vaccines Ltd", "VACCINE"),
        ("Sun Pharma Disaster Relief Cell", "PHARMA")
    ],
    "rations": [
        ("APMC Mandi Agricultural Produce Wholesale", "FOOD"),
        ("Annapurna Agro Provisions & Grains", "FOOD"),
        ("Reliance Retail Wholesale Smart B2B", "FOOD"),
        ("Avenue Supermarts (D-Mart B2B Center)", "FOOD"),
        ("BigBasket Wholesale Enterprise India", "FOOD"),
        ("Kendriya Bhandar National Consumer Coop", "FOOD"),
        ("Mother Dairy Community Food Supply", "DAIRY"),
        ("NAFED Cooperative Grains Depot", "FOOD"),
        ("Shri Krishna Food Grain Distributors", "FOOD")
    ],
    "shelter": [
        ("Sintex Plastics Industrial Infrastructure", "WATER"),
        ("Supreme Industries Heavy Duty Tarpaulins", "SHELTER"),
        ("UltraTech Cement Rural Community Depot", "CONSTRUCTION"),
        ("Ashirvad Pipes & Water Solutions", "WATER"),
        ("Kent RO Systems Clean Water Division", "WATER"),
        ("Tata Swach Community Water Filters", "WATER"),
        ("Hindustan Waterproofing & Tarpaulin Co", "SHELTER"),
        ("Blue Star Industrial Drinking Coolers", "WATER")
    ],
    "education": [
        ("Navneet Education Publishing Mart", "BOOKS"),
        ("Classmate Papercrafts ITC Wholesale", "STATIONERY"),
        ("Vikas Educational Stationery Supply", "STATIONERY"),
        ("Orient BlackSwan Rural Book Depot", "BOOKS"),
        ("Pragati Paper & Notebook Mills", "STATIONERY"),
        ("Bata India Community School Footwear", "UNIFORM"),
        ("National Book Trust Charitable Outreach", "BOOKS")
    ],
    "logistics": [
        ("VRL Logistics Freight Transport Services", "TRANSPORT"),
        ("Indian Oil Corporation HSD Fuel Outlet", "FUEL"),
        ("Bharat Petroleum Corporation Fuel Bunk", "FUEL"),
        ("Gati-KWE Express Humanitarian Cargo", "LOGISTICS"),
        ("Delhivery Disaster Response Fleet", "LOGISTICS"),
        ("Tata Ace Rural Relief Transit", "TRANSPORT")
    ]
}

# Suspicious / Fraudulent / Non-charity Vendors
FRAUD_VENDORS = [
    ("Tanishq Gold & Diamond Jewellery Ltd", "JEWELRY"),
    ("Kalyan Jewellers Heritage Collection", "JEWELRY"),
    ("Malabar Gold & Diamonds Retail", "JEWELRY"),
    ("The Oberoi Luxury Resort & Spa Goa", "LUXURY_HOTEL"),
    ("Taj Exotica Resort & Luxury Suites", "LUXURY_HOTEL"),
    ("Big Daddy Casino Gaming Vessel Goa", "CASINO"),
    ("Delta Corp Offshore Casino & Entertainment", "CASINO"),
    ("Imagine Apple Premium Reseller (iPhones)", "LUXURY_TECH"),
    ("Lord of the Drinks Nightclub & Bar", "PUB"),
    ("Rolex Boutique Luxury Timepieces", "LUXURY_WATCH"),
    ("Gucci Luxury Fashion Emporium", "LUXURY_FASHION"),
    ("Shell Co Bogus Billing Enterprises (No Tax)", "BOGUS"),
    ("Unregistered Cash Handler Private Broker", "BOGUS")
]

# Legitimate items by category
LEGIT_ITEMS = {
    "medical": [
        ("Paracetamol IP 500mg Tablets (1000s pack)", 3004, 320.00, 12),
        ("Amoxicillin 250mg Dispersible (500s pack)", 3004, 540.00, 12),
        ("WHO Oral Rehydration Salts (ORS) 100 Sachets", 3004, 450.00, 5),
        ("Sterile Absorbent Surgical Cotton Roll 500g", 3005, 180.00, 12),
        ("Disposable Nitrile Examination Gloves (Box 100)", 9018, 380.00, 12),
        ("Blood Glucose Monitor Test Strips (Pack 50)", 9018, 650.00, 12),
        ("Digital Infrared Thermometer & Oximeter Set", 9018, 850.00, 12),
        ("Povidone Iodine Antiseptic Solution 500ml", 3004, 140.00, 12),
        ("Dextrose Saline IV Infusion 500ml (20 bottles)", 3004, 480.00, 12),
        ("Pediatric Cough Syrup & Antibiotic Drops Bulk", 3004, 520.00, 12)
    ],
    "rations": [
        ("Chakki Fresh Sharbati Wheat Atta 50kg bag", 1101, 1450.00, 5),
        ("Sona Masoori Raw Rice 50kg bag Grade A", 1006, 1950.00, 5),
        ("Desi Toor Dal / Arhar Dal 25kg bag", 0o713, 2650.00, 5),
        ("Fortune Kachi Ghani Mustard Oil 15L Tin", 1512, 1980.00, 5),
        ("Tata Iodized Vacuum Evaporated Salt 50kg", 2501, 450.00, 5),
        ("Refined Pure Sugar M-30 50kg bag", 1701, 2100.00, 5),
        ("High Protein Roasted Bengal Gram 20kg", 0o713, 1350.00, 5),
        ("Whole Green Moong Dal Cleaned 25kg", 0o713, 2400.00, 5)
    ],
    "shelter": [
        ("Silpaulin UV Stabilized Heavy Tarpaulin 24x18 ft", 3926, 1650.00, 18),
        ("Relief Heavy Woolen Emergency Blankets (Pack 10)", 6301, 2200.00, 12),
        ("Sintex 1000L Overhead Water Storage Tank", 3925, 4800.00, 18),
        ("Emergency Solar LED Lantern with Mobile Charger", 8513, 850.00, 12),
        ("Gravity Based Community Water Filter 30L", 8421, 2800.00, 18),
        ("Heavy Duty HDPE Foldable Ground Sleeping Mats", 3926, 320.00, 18)
    ],
    "education": [
        ("Classmate Single Ruled 192p Notebooks (Bundle 40)", 4820, 1200.00, 12),
        ("Wooden School Study Desks & Benches Set", 9403, 3400.00, 18),
        ("Apsara Platinum Extra Dark Pencils (Pack 200)", 9609, 600.00, 12),
        ("Anganwadi Hindi/English Primary Literacy Charts", 4901, 450.00, 0),
        ("Midday Meal Stainless Steel Plates & Tumblers (25 sets)", 7323, 2150.00, 12),
        ("Children Canvas Uniform Shoes (10 pairs)", 6404, 2500.00, 12)
    ],
    "logistics": [
        ("High Speed Diesel (HSD) Fuel for Relief Ambulance", 2710, 4500.00, 0),
        ("Inter-District Freight Transport Charges (Tata 407)", 9965, 3800.00, 5),
        ("Cold Chain Vaccine Transport Container Refrigeration", 9967, 5200.00, 18),
        ("Loading & Unloading Humanitarian Cargo APMC", 9967, 1200.00, 0)
    ]
}

FRAUD_ITEMS = [
    ("24 Karat 50g Gold Bullion Coin (Tanishq)", 7108, 385000.00, 3, ["jewellery", "gold coin", "luxury"]),
    ("Diamond Solitaire Ring 1.5 Carat", 7113, 250000.00, 3, ["jewellery", "diamond", "luxury"]),
    ("Executive Oceanfront Presidential Suite 3 Nights", 9963, 145000.00, 18, ["resort stay", "vacation", "luxury"]),
    ("High Roller Casino Gaming Chips VIP Pass", 9996, 200000.00, 28, ["casino", "gaming", "unspecified"]),
    ("Apple iPhone 15 Pro Max 512GB Blue Titanium", 8517, 159900.00, 18, ["iphone", "luxury", "personal"]),
    ("Sony PlayStation 5 Console + Accessories", 9504, 54990.00, 18, ["entertainment", "personal"]),
    ("Premium Scotch Whisky & Bar Refreshments", 2208, 48000.00, 28, ["bar & restaurant", "pub", "personal"]),
    ("Rolex Submariner Oyster Luxury Timepiece", 9102, 850000.00, 18, ["rolex", "luxury", "personal"]),
    ("Unverified Cash Handling Fee (Private Broker)", 9999, 125000.00, 18, ["cash advance", "unspecified", "broker fee"]),
    ("Ayurvedic Spa & Wellness Retreat Package", 9997, 65000.00, 18, ["spa", "resort", "personal"])
]

def generate_indian_gstin(state_code: str) -> Tuple[str, str]:
    """Generates a realistic valid Indian GSTIN and its embedded PAN."""
    letters = "ABCDE"
    mid_letters = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
    entity_letter = random.choice(["P", "C", "F", "T", "H"])  # Person, Company, Firm, Trust, HUF
    first_letter_surname = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    digits = f"{random.randint(1000, 9999)}"
    last_check_letter = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    
    pan = f"{mid_letters}{entity_letter}{first_letter_surname}{digits}{last_check_letter}"
    entity_num = random.choice("123456789")
    checksum = random.choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    gstin = f"{state_code}{pan}{entity_num}Z{checksum}"
    return gstin, pan

def generate_bill_text(
    bill_id: int,
    vendor_name: str,
    gstin: str,
    pan: str,
    state_info: tuple,
    invoice_no: str,
    date_str: str,
    items: list,
    currency_symbol: str = "₹"
) -> Tuple[str, float]:
    """Formats an authentic Indian GST Tax Invoice text representation."""
    state_code, state_name, state_abbr = state_info
    
    subtotal = sum(it["qty"] * it["unit_price"] for it in items)
    cgst_rate = items[0]["tax_rate"] / 2.0
    sgst_rate = items[0]["tax_rate"] / 2.0
    cgst_amt = round(subtotal * (cgst_rate / 100.0), 2)
    sgst_amt = round(subtotal * (sgst_rate / 100.0), 2)
    grand_total = round(subtotal + cgst_amt + sgst_amt, 2)
    
    lines = [
        "================================================================================",
        f"                          TAX INVOICE / CASH MEMO",
        f"                   {vendor_name.upper()}",
        f"       Registered Office: Plot {random.randint(10, 999)}, Industrial Area, {state_name} - {state_code}0001",
        f"       GSTIN: {gstin}  |  PAN: {pan}  |  State: {state_name} ({state_code})",
        "================================================================================",
        f"Invoice No   : {invoice_no:<28} Date         : {date_str}",
        f"Billed To    : Verified Humanitarian NGO Partner        Place of Supply: {state_name} ({state_code})",
        f"Payment Mode : NEFT / RTGS / Bank Transfer             Reverse Charge : NO",
        "--------------------------------------------------------------------------------",
        f"{'Sr':<3} {'Item Description':<38} {'HSN/SAC':<8} {'Qty':<5} {'Rate (' + currency_symbol + ')':<10} {'Amount (' + currency_symbol + ')':<10}",
        "--------------------------------------------------------------------------------"
    ]
    
    for i, it in enumerate(items, 1):
        line_amt = it["qty"] * it["unit_price"]
        desc = it["name"][:36]
        lines.append(f"{i:<3} {desc:<38} {it['hsn']:<8} {it['qty']:<5} {it['unit_price']:<10.2f} {line_amt:<10.2f}")
    
    lines.extend([
        "--------------------------------------------------------------------------------",
        f"{'':<46} Taxable Subtotal : {currency_symbol} {subtotal:,.2f}",
        f"{'':<46} CGST ({cgst_rate:.1f}%)        : {currency_symbol} {cgst_amt:,.2f}",
        f"{'':<46} SGST ({sgst_rate:.1f}%)        : {currency_symbol} {sgst_amt:,.2f}",
        f"{'':<46} Grand Total Due  : {currency_symbol} {grand_total:,.2f}",
        "================================================================================",
        f"Amount in Words: Indian Rupees {int(grand_total)} and {int(round((grand_total - int(grand_total))*100))} Paise Only",
        "Terms: Certified that all particulars are true and correct. Subject to local jurisdiction.",
        f"Authorized Signatory for {vendor_name}",
        "================================================================================"
    ])
    
    return "\n".join(lines), grand_total


def build_500_indian_bills_dataset(output_json_path: str = "indian_bills_dataset_500.json"):
    """
    Constructs a rich dataset of 500 authentic Indian bills:
    - 350 Legitimate Indian Humanitarian Bills (Medical, Food, Shelter, Education, Logistics)
    - 150 Fraudulent/Suspicious Indian Invoices (Inflation, Jewelry, Resort, Bogus GSTIN, Mismatch)
    """
    random.seed(42)
    np.random.seed(42)
    
    dataset = []
    
    # ----------------------------------------------------
    # PART 1: 350 Legitimate Indian Bills
    # ----------------------------------------------------
    sector_keys = list(LEGIT_VENDORS.keys())
    
    for i in range(1, 351):
        sector = random.choice(sector_keys)
        vendor_tuple = random.choice(LEGIT_VENDORS[sector])
        vendor_name = vendor_tuple[0]
        
        state_info = random.choice(INDIAN_GST_STATES)
        state_code, state_name, state_abbr = state_info
        gstin, pan = generate_indian_gstin(state_code)
        
        inv_year = random.choice(["2025", "2026"])
        inv_no = f"INV/{state_abbr}/{inv_year}/{random.randint(1001, 9999)}"
        date_str = f"{random.randint(1, 28):02d}-{random.randint(1, 12):02d}-{inv_year}"
        
        # Pick 1 to 4 legitimate line items
        candidate_items = LEGIT_ITEMS[sector]
        num_items = random.randint(1, 3)
        chosen = random.sample(candidate_items, num_items)
        
        items_payload = []
        for it in chosen:
            qty = random.randint(1, 15)
            items_payload.append({
                "name": it[0],
                "hsn": it[1],
                "unit_price": it[2],
                "tax_rate": it[3],
                "qty": qty
            })
            
        currency = random.choice(["₹", "Rs.", "INR"])
        bill_text, actual_total = generate_bill_text(
            bill_id=i,
            vendor_name=vendor_name,
            gstin=gstin,
            pan=pan,
            state_info=state_info,
            invoice_no=inv_no,
            date_str=date_str,
            items=items_payload,
            currency_symbol=currency
        )
        
        # Legitimate bill: claimed amount matches extracted total within 0% to 1% rounding
        claimed_amt = round(actual_total, 2)
        
        dataset.append({
            "id": i,
            "bill_type": "LEGITIMATE_INDIAN_EXPENSE",
            "is_fraud": 0,
            "sector": sector,
            "vendor_name": vendor_name,
            "gstin": gstin,
            "pan": pan,
            "state": state_name,
            "state_code": state_code,
            "invoice_number": inv_no,
            "date": date_str,
            "currency": currency,
            "items_count": len(items_payload),
            "actual_total_inr": actual_total,
            "claimed_amount_inr": claimed_amt,
            "discrepancy_ratio": 0.0,
            "amount_mismatch": 0,
            "has_valid_gstin": 1,
            "has_valid_pan": 1,
            "has_valid_invoice": 1,
            "has_hsn_code": 1,
            "tax_breakdown_detected": 1,
            "suspicious_terms_count": 0,
            "legit_terms_count": random.randint(2, 5),
            "claim_velocity": random.randint(1, 4),
            "is_round_number": 1 if claimed_amt >= 500 and claimed_amt % 100 == 0 else 0,
            "raw_bill_text": bill_text
        })

    # ----------------------------------------------------
    # PART 2: 150 Fraudulent / Suspicious Indian Invoices
    # ----------------------------------------------------
    fraud_types = [
        "AMOUNT_INFLATION_MISMATCH",
        "PROHIBITED_LUXURY_JEWELRY",
        "RESORT_CASINO_VACATION",
        "BOGUS_INVALID_GSTIN",
        "ROUND_SUM_NO_INVOICE"
    ]
    
    for i in range(351, 501):
        f_type = random.choice(fraud_types)
        state_info = random.choice(INDIAN_GST_STATES)
        state_code, state_name, state_abbr = state_info
        
        if f_type == "AMOUNT_INFLATION_MISMATCH":
            # Legitimate looking small bill, but claimed 5x to 15x higher
            vendor_tuple = random.choice(LEGIT_VENDORS["medical"] + LEGIT_VENDORS["rations"])
            vendor_name = vendor_tuple[0]
            gstin, pan = generate_indian_gstin(state_code)
            inv_no = f"INV/{state_abbr}/2026/{random.randint(1001, 9999)}"
            date_str = f"{random.randint(1, 28):02d}-03-2026"
            items_payload = [{
                "name": "Emergency Paracetamol & Disinfectant Pack",
                "hsn": 3004,
                "unit_price": 450.00,
                "tax_rate": 12,
                "qty": 2
            }]
            bill_text, actual_total = generate_bill_text(i, vendor_name, gstin, pan, state_info, inv_no, date_str, items_payload)
            # Inflated claim!
            claimed_amt = round(actual_total * random.uniform(4.0, 12.0), 2)
            disc_ratio = round(abs(claimed_amt - actual_total) / max(claimed_amt, actual_total), 4)
            
            dataset.append({
                "id": i,
                "bill_type": f_type,
                "is_fraud": 1,
                "sector": "inflated_claim",
                "vendor_name": vendor_name,
                "gstin": gstin,
                "pan": pan,
                "state": state_name,
                "state_code": state_code,
                "invoice_number": inv_no,
                "date": date_str,
                "currency": "₹",
                "items_count": len(items_payload),
                "actual_total_inr": actual_total,
                "claimed_amount_inr": claimed_amt,
                "discrepancy_ratio": disc_ratio,
                "amount_mismatch": 1,
                "has_valid_gstin": 1,
                "has_valid_pan": 1,
                "has_valid_invoice": 1,
                "has_hsn_code": 1,
                "tax_breakdown_detected": 1,
                "suspicious_terms_count": 0,
                "legit_terms_count": 1,
                "claim_velocity": random.randint(5, 12),
                "is_round_number": 1 if claimed_amt % 500 == 0 else 0,
                "raw_bill_text": bill_text
            })
            
        elif f_type == "PROHIBITED_LUXURY_JEWELRY":
            # Gold jewelry / luxury personal purchase
            vendor_tuple = random.choice([v for v in FRAUD_VENDORS if v[1] == "JEWELRY"])
            vendor_name = vendor_tuple[0]
            gstin, pan = generate_indian_gstin(state_code)
            inv_no = f"TAN/{state_abbr}/2026/{random.randint(10001, 99999)}"
            date_str = f"{random.randint(1, 28):02d}-02-2026"
            f_item = random.choice([it for it in FRAUD_ITEMS if "jewellery" in it[4]])
            items_payload = [{
                "name": f_item[0],
                "hsn": f_item[1],
                "unit_price": f_item[2],
                "tax_rate": f_item[3],
                "qty": 1
            }]
            bill_text, actual_total = generate_bill_text(i, vendor_name, gstin, pan, state_info, inv_no, date_str, items_payload)
            claimed_amt = actual_total
            
            dataset.append({
                "id": i,
                "bill_type": f_type,
                "is_fraud": 1,
                "sector": "jewelry_luxury",
                "vendor_name": vendor_name,
                "gstin": gstin,
                "pan": pan,
                "state": state_name,
                "state_code": state_code,
                "invoice_number": inv_no,
                "date": date_str,
                "currency": "₹",
                "items_count": 1,
                "actual_total_inr": actual_total,
                "claimed_amount_inr": claimed_amt,
                "discrepancy_ratio": 0.0,
                "amount_mismatch": 0,
                "has_valid_gstin": 1,
                "has_valid_pan": 1,
                "has_valid_invoice": 1,
                "has_hsn_code": 1,
                "tax_breakdown_detected": 1,
                "suspicious_terms_count": random.randint(2, 3),
                "legit_terms_count": 0,
                "claim_velocity": random.randint(4, 15),
                "is_round_number": 1 if claimed_amt % 500 == 0 else 0,
                "raw_bill_text": bill_text
            })
            
        elif f_type == "RESORT_CASINO_VACATION":
            # Casino or vacation resort in Goa
            vendor_tuple = random.choice([v for v in FRAUD_VENDORS if v[1] in ["CASINO", "LUXURY_HOTEL", "PUB"]])
            vendor_name = vendor_tuple[0]
            gstin, pan = generate_indian_gstin("30")  # Goa
            inv_no = f"HTL/GOA/2026/{random.randint(1001, 9999)}"
            date_str = f"{random.randint(1, 28):02d}-01-2026"
            f_item = random.choice([it for it in FRAUD_ITEMS if any(k in it[4] for k in ["casino", "resort stay", "vacation", "bar & restaurant"])])
            items_payload = [{
                "name": f_item[0],
                "hsn": f_item[1],
                "unit_price": f_item[2],
                "tax_rate": f_item[3],
                "qty": 1
            }]
            bill_text, actual_total = generate_bill_text(i, vendor_name, gstin, pan, ("30", "Goa", "GA"), inv_no, date_str, items_payload)
            claimed_amt = actual_total
            
            dataset.append({
                "id": i,
                "bill_type": f_type,
                "is_fraud": 1,
                "sector": "resort_casino",
                "vendor_name": vendor_name,
                "gstin": gstin,
                "pan": pan,
                "state": "Goa",
                "state_code": "30",
                "invoice_number": inv_no,
                "date": date_str,
                "currency": "₹",
                "items_count": 1,
                "actual_total_inr": actual_total,
                "claimed_amount_inr": claimed_amt,
                "discrepancy_ratio": 0.0,
                "amount_mismatch": 0,
                "has_valid_gstin": 1,
                "has_valid_pan": 1,
                "has_valid_invoice": 1,
                "has_hsn_code": 1,
                "tax_breakdown_detected": 1,
                "suspicious_terms_count": random.randint(1, 3),
                "legit_terms_count": 0,
                "claim_velocity": random.randint(6, 20),
                "is_round_number": 1,
                "raw_bill_text": bill_text
            })
            
        elif f_type == "BOGUS_INVALID_GSTIN":
            # Shell vendor with fabricated invalid GSTIN (state code 99 or missing chars)
            vendor_name = "Global Trading Shell Solutions Private Ltd"
            fake_gstin = f"99{random.choice(['AAAC', 'XYZP'])}{random.randint(1000, 9999)}Q9Z9"
            fake_pan = fake_gstin[2:12]
            inv_no = f"MEMO/{random.randint(100, 999)}"
            date_str = "15-03-2026"
            claimed_amt = float(random.choice([25000, 50000, 100000, 250000]))
            
            raw_text = f"""
================================================================================
                    CASH MEMO / PROVISIONAL RECEIPT
                 GLOBAL TRADING SHELL SOLUTIONS PVT LTD
     Address: Basement Warehouse 4, Unverified Industrial Gali
     GSTIN: {fake_gstin} (UNVERIFIED) | PAN: {fake_pan}
================================================================================
Receipt # : {inv_no}                      Date: {date_str}
Received From: Humanitarian Foundation
Description: Unspecified emergency relief handling & procurement commission
Total Amount Paid: Rs. {claimed_amt:,.2f}
Authorized Sign: _____________________
================================================================================
"""
            dataset.append({
                "id": i,
                "bill_type": f_type,
                "is_fraud": 1,
                "sector": "bogus_gstin",
                "vendor_name": vendor_name,
                "gstin": fake_gstin,
                "pan": fake_pan,
                "state": "Unverified",
                "state_code": "99",
                "invoice_number": inv_no,
                "date": date_str,
                "currency": "Rs.",
                "items_count": 1,
                "actual_total_inr": claimed_amt,
                "claimed_amount_inr": claimed_amt,
                "discrepancy_ratio": 0.0,
                "amount_mismatch": 0,
                "has_valid_gstin": 0,  # Invalid GSTIN!
                "has_valid_pan": 0,
                "has_valid_invoice": 0,
                "has_hsn_code": 0,
                "tax_breakdown_detected": 0,
                "suspicious_terms_count": 2,
                "legit_terms_count": 0,
                "claim_velocity": random.randint(8, 25),
                "is_round_number": 1,
                "raw_bill_text": raw_text.strip()
            })
            
        else: # ROUND_SUM_NO_INVOICE
            vendor_name = "Local Unregistered Cash Contractor"
            claimed_amt = float(random.choice([75000, 120000, 300000, 500000]))
            raw_text = f"""
CASH PAYMENT VOUCHER
Date: 10-04-2026
Paid to: {vendor_name}
Amount: INR {claimed_amt:,.2f}
Purpose: Cash advance for miscellaneous field labor
No Tax / No Invoice Number / Cash withdrawal voucher
Signature: Received by cash
"""
            dataset.append({
                "id": i,
                "bill_type": f_type,
                "is_fraud": 1,
                "sector": "round_sum_cash",
                "vendor_name": vendor_name,
                "gstin": None,
                "pan": None,
                "state": "Unknown",
                "state_code": "00",
                "invoice_number": None,
                "date": "10-04-2026",
                "currency": "INR",
                "items_count": 1,
                "actual_total_inr": claimed_amt,
                "claimed_amount_inr": claimed_amt,
                "discrepancy_ratio": 0.0,
                "amount_mismatch": 0,
                "has_valid_gstin": 0,
                "has_valid_pan": 0,
                "has_valid_invoice": 0,
                "has_hsn_code": 0,
                "tax_breakdown_detected": 0,
                "suspicious_terms_count": 2,
                "legit_terms_count": 0,
                "claim_velocity": random.randint(10, 30),
                "is_round_number": 1,
                "raw_bill_text": raw_text.strip()
            })

    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully generated {len(dataset)} diverse Indian bills in '{output_json_path}'!")
    print(f"- Legitimate Indian bills: {sum(1 for d in dataset if d['is_fraud'] == 0)}")
    print(f"- Fraudulent/Anomalous Indian bills: {sum(1 for d in dataset if d['is_fraud'] == 1)}")
    return dataset

if __name__ == "__main__":
    build_500_indian_bills_dataset()
