import re
import io
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from pypdf import PdfReader
from PIL import Image

# Indian GST State Code Directory
GST_STATE_MAP = {
    "01": "Jammu & Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh",
    "05": "Uttarakhand", "06": "Haryana", "07": "Delhi", "08": "Rajasthan",
    "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh",
    "13": "Nagaland", "14": "Manipur", "15": "Mizoram", "16": "Tripura",
    "17": "Meghalaya", "18": "Assam", "19": "West Bengal", "20": "Jharkhand",
    "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "25": "Daman & Diu", "26": "Dadra & Nagar Haveli", "27": "Maharashtra", "28": "Andhra Pradesh (Old)",
    "29": "Karnataka", "30": "Goa", "31": "Lakshadweep", "32": "Kerala",
    "33": "Tamil Nadu", "34": "Puducherry", "35": "Andaman & Nicobar Islands", "36": "Telangana",
    "37": "Andhra Pradesh (New)"
}

# Keywords for suspicious bill line items (Indian + International)
SUSPICIOUS_KEYWORDS = [
    "gift card", "personal", "entertainment", "vacation", "resort", "casino",
    "luxury", "cash advance", "cash withdrawal", "unspecified", "broker fee",
    "offshore", "crypto purchase", "jewelry", "jewellery", "gold coin", "tanishq",
    "kalyan jewellers", "malabar gold", "diamond", "bar & restaurant", "pub",
    "club membership", "spa", "resort stay", "luxury hotel", "rolex", "iphone",
    "playstation", "cash voucher", "unregistered dealer bogus", "shell co",
    "personal expenses", "scotch whisky", "liquor"
]

# Keywords for legitimate relief / operational charity expenses (Indian + International)
LEGITIMATE_KEYWORDS = [
    "medical", "purification", "solar", "water", "filter", "food relief",
    "emergency", "shelter", "distribution", "freight", "logistics", "sanitation",
    "clinic", "vaccine", "textbook", "construction", "ration", "transport",
    "jan aushadhi", "paracetamol", "amoxicillin", "ors", "cotton", "gauze",
    "gloves", "oximeter", "thermometer", "atta", "rice", "dal", "toor dal",
    "wheat", "cooking oil", "salt", "sugar", "tarpaulin", "blanket", "sleeping mat",
    "sintex", "water tank", "ro plant", "notebooks", "stationery", "school shoes",
    "midday meal", "diesel", "ambulance", "hsd", "cold chain", "relief camp"
]

# Regex patterns for invoice information extraction
REGEX_AMOUNTS = [
    # Indian Rs. / INR / ₹ / $ with Indian or international comma formatting
    re.compile(r"(?:grand\s*total|total\s*due|net\s*amount|total\s*amount|taxable\s*subtotal|amount\s*payable|amount\s*due|total)\s*[:=]?\s*(?:rs\.?|inr|₹|\$|usd)?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{2})?)", re.IGNORECASE),
    re.compile(r"(?:rs\.?|inr|₹|\$|usd)\s*[:=]?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{2})?)", re.IGNORECASE),
    re.compile(r"([0-9]{1,3}(?:,[0-9]{2,3})*\.[0-9]{2})\s*(?:rs\.?|inr|₹|usd|\$)?", re.IGNORECASE)
]

REGEX_INVOICE_NO = [
    re.compile(r"(?:invoice\s*number|tax\s*invoice\s*no\.?|invoice\s*no\.?|inv\s*#|inv\s*no\.?|bill\s*no\.?|receipt\s*#|receipt\s*no\.?)\s*[:=]?\s*([A-Za-z0-9\-_/]+)", re.IGNORECASE),
    re.compile(r"(?:invoice|inv|bill|receipt)\s*(?:#|no\.?|number|id)\s*[:=]?\s*([A-Za-z0-9\-_/]+)", re.IGNORECASE)
]

REGEX_GSTIN = re.compile(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}[Z|z][0-9A-Z]{1})\b")
REGEX_PAN = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z]{1})\b")
REGEX_HSN = re.compile(r"(?:hsn|sac)(?:/sac)?[\s\n:=]*([0-9]{4,8})\b", re.IGNORECASE)

REGEX_TAX_ID = [
    re.compile(r"(?:gstin|gst\s*no\.?|gst\s*id)\s*[:=]?\s*([0-9]{2}[A-Za-z0-9]{13})", re.IGNORECASE),
    re.compile(r"(?:tax\s*id|ein|vat|tin|pan|reg(?:istration)?\s*no\.?)\s*[:=]?\s*([A-Za-z0-9\-]+)", re.IGNORECASE)
]

REGEX_DATE = [
    re.compile(r"(?:date|dated|invoice\s*date)\s*[:=]?\s*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4}|[0-9]{4}[-/][0-9]{1,2}[-/][0-9]{1,2}|[A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})", re.IGNORECASE)
]

REGEX_VENDOR = [
    re.compile(r"(?:vendor|merchant|billed\s*by|from|payable\s*to)\s*[:=]?\s*([A-Za-z0-9\s&,\.\-]{3,40})", re.IGNORECASE)
]


def extract_raw_text(file_bytes: bytes, filename: str) -> str:
    """
    Extracts text from PDF, Text, CSV, or Image files.
    """
    fn = filename.lower()
    text = ""

    # 1. PDF Extraction
    if fn.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        except Exception:
            pass

    # 2. Text / CSV / JSON Extraction
    if not text and (fn.endswith(".txt") or fn.endswith(".csv") or fn.endswith(".json") or fn.endswith(".dat")):
        try:
            text = file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            pass

    # 3. Image Metadata / Embedded text scan
    if not text and (fn.endswith(".png") or fn.endswith(".jpg") or fn.endswith(".jpeg") or fn.endswith(".webp")):
        try:
            img = Image.open(io.BytesIO(file_bytes))
            text += f"[Image {img.format} {img.width}x{img.height}] "
            if hasattr(img, "info") and img.info:
                for k, v in img.info.items():
                    if isinstance(v, str):
                        text += f"{k}: {v}\n"
        except Exception:
            pass

        try:
            ascii_strings = re.findall(b"[ -~]{4,}", file_bytes)
            printable_text = " ".join(s.decode("latin-1") for s in ascii_strings if len(s) < 100)
            text += " " + printable_text[:1000]
        except Exception:
            pass

    return text.strip()


def parse_bill_content(raw_text: str, claimed_amount: float) -> Dict[str, Any]:
    """
    Reads bill text and parses invoice amount, vendor, GSTIN, PAN, HSN, invoice number,
    tax breakdown, and Indian fraud markers.
    """
    text_lower = raw_text.lower()

    # 1. Parse Invoice Amount
    extracted_amount: Optional[float] = None
    all_amounts_found: List[float] = []
    for pattern in REGEX_AMOUNTS:
        for match in pattern.findall(raw_text):
            try:
                clean_num = float(match.replace(",", ""))
                if clean_num > 0.5:
                    all_amounts_found.append(clean_num)
            except ValueError:
                continue

    if all_amounts_found:
        extracted_amount = max(all_amounts_found)

    # 2. Parse Invoice Number
    invoice_no: Optional[str] = None
    for pattern in REGEX_INVOICE_NO:
        m = pattern.search(raw_text)
        if m:
            invoice_no = m.group(1).strip()
            break

    # 3. Parse Indian GSTIN & State
    gstin: Optional[str] = None
    gstin_state: Optional[str] = None
    m_gst = REGEX_GSTIN.search(raw_text)
    if m_gst:
        gstin = m_gst.group(1).upper()
        state_code = gstin[:2]
        gstin_state = GST_STATE_MAP.get(state_code, f"State Code {state_code}")

    # 4. Parse PAN
    pan: Optional[str] = None
    if gstin:
        pan = gstin[2:12]
    else:
        m_pan = REGEX_PAN.search(raw_text)
        if m_pan:
            pan = m_pan.group(1).upper()

    # Generic Tax ID fallback
    tax_id: Optional[str] = gstin or pan
    if not tax_id:
        for pattern in REGEX_TAX_ID:
            m = pattern.search(raw_text)
            if m:
                tax_id = m.group(1).strip()
                break

    # 5. Parse HSN / SAC Codes
    hsn_codes = list(set(REGEX_HSN.findall(raw_text)))

    # 6. Parse Date
    date_str: Optional[str] = None
    for pattern in REGEX_DATE:
        m = pattern.search(raw_text)
        if m:
            date_str = m.group(1).strip()
            break

    # 7. Parse Vendor Name
    vendor_name_found: Optional[str] = None
    for pattern in REGEX_VENDOR:
        m = pattern.search(raw_text)
        if m:
            vendor_name_found = m.group(1).strip()
            break

    # 8. Tax Breakdown Detection (CGST / SGST / IGST)
    has_gst_breakdown = bool("cgst" in text_lower or "sgst" in text_lower or "igst" in text_lower)

    # 9. Currency Detection
    currency_detected = "INR" if ("₹" in raw_text or "rs." in text_lower or "inr" in text_lower or "rupees" in text_lower) else "USD"

    # 10. Keyword analysis
    suspicious_terms_found = [kw for kw in SUSPICIOUS_KEYWORDS if kw in text_lower]
    legit_terms_found = [kw for kw in LEGITIMATE_KEYWORDS if kw in text_lower]

    # 11. Discrepancy analysis
    amount_mismatch = False
    discrepancy_ratio = 0.0

    if extracted_amount is not None and claimed_amount > 0:
        diff = abs(claimed_amount - extracted_amount)
        discrepancy_ratio = diff / max(claimed_amount, extracted_amount)
        if discrepancy_ratio > 0.15:  # Greater than 15% discrepancy
            amount_mismatch = True

    return {
        "raw_text_snippet": raw_text[:300] if raw_text else "[No embedded readable text in receipt]",
        "extracted_amount": extracted_amount,
        "claimed_amount": claimed_amount,
        "amount_mismatch": amount_mismatch,
        "discrepancy_ratio": round(discrepancy_ratio, 4),
        "invoice_number": invoice_no,
        "tax_id": tax_id,
        "gstin": gstin,
        "gstin_state": gstin_state,
        "pan": pan,
        "hsn_codes": hsn_codes,
        "has_gst_breakdown": has_gst_breakdown,
        "currency_detected": currency_detected,
        "date_str": date_str,
        "vendor_found": vendor_name_found,
        "suspicious_terms": suspicious_terms_found,
        "legit_terms": legit_terms_found,
        "has_invoice_number": invoice_no is not None,
        "has_tax_id": tax_id is not None,
        "has_valid_gstin": gstin is not None,
        "has_valid_pan": pan is not None,
        "has_hsn_code": bool(len(hsn_codes) > 0 or "hsn" in text_lower or "sac" in text_lower)
    }


def read_bill(file_bytes: bytes, filename: str, claimed_amount: float) -> Dict[str, Any]:
    """
    Main entry point: Extracts text from bill document and produces structured invoice metadata.
    """
    text = extract_raw_text(file_bytes, filename)
    return parse_bill_content(text, claimed_amount)
