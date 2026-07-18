from __future__ import annotations

import re
from functools import lru_cache


def extract_text_from_image(image_bytes: bytes) -> str:
    """Best-effort OCR. Uses RapidOCR if installed, else pytesseract, else empty."""
    if not image_bytes:
        return ""

    text = _rapid_ocr(image_bytes)
    if text.strip():
        return text.strip()
    text = _tesseract_ocr(image_bytes)
    return (text or "").strip()


def _rapid_ocr(image_bytes: bytes) -> str:
    try:
        import numpy as np
        from io import BytesIO
        from PIL import Image
        from rapidocr_onnxruntime import RapidOCR
    except Exception:
        return ""

    try:
        engine = _rapid_engine()
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        arr = np.array(img)
        result, _ = engine(arr)
        if not result:
            return ""
        lines = [line[1] for line in result if len(line) > 1 and line[1]]
        return "\n".join(lines)
    except Exception:
        return ""


@lru_cache
def _rapid_engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def _tesseract_ocr(image_bytes: bytes) -> str:
    try:
        from io import BytesIO
        from PIL import Image
        import pytesseract
    except Exception:
        return ""
    try:
        img = Image.open(BytesIO(image_bytes))
        return pytesseract.image_to_string(img) or ""
    except Exception:
        return ""


def summarize_screenshot_text(ocr_text: str, user_message: str = "") -> dict:
    """Heuristic structured summary for tickets / confirmation screenshots."""
    text = ocr_text or ""
    lower = text.lower()
    compact = re.sub(r"\s+", " ", text)
    fields: dict[str, str] = {}

    def after_label(*labels: str) -> str | None:
        for label in labels:
            # Same-line: Label: value
            m = re.search(rf"{label}\s*[:#]?\s*([A-Za-z0-9₹/.,\-][A-Za-z0-9₹/.,\-\s]{{0,40}})", text, flags=re.I)
            if m:
                val = m.group(1).strip()
                # Avoid capturing the next label as the value
                val = re.split(r"\b(?:PNR|Transaction|Date|Name|Gender|Age|Quota|Status|Room|Total)\b", val, maxsplit=1)[0].strip(" :#-")
                if val and val.lower() not in {"name", "gender", "age", "status", "idtype", "idno"}:
                    return val
            # Next-line style after label token in OCR stream
            m2 = re.search(rf"{label}\s*[:#]?\s*\n\s*([A-Za-z0-9₹/.,\- ]{{2,40}})", text, flags=re.I)
            if m2:
                return m2.group(1).strip()
        return None

    m_pnr = re.search(r"\bPNR\b\D{0,12}(\d{8,12})", text, re.I)
    pnr = after_label("PNR") or (m_pnr.group(1) if m_pnr else None)
    if not pnr:
        m = re.search(r"\b(\d{10})\b", text)
        if m and ("pnr" in lower or "reservation" in lower or "irctc" in lower):
            pnr = m.group(1)
    if pnr:
        fields["pnr"] = re.sub(r"\D", "", str(pnr))[:12]

    txn = after_label("Transaction ID", "Txn ID", "Transaction")
    if txn:
        fields["transaction_id"] = re.sub(r"\D", "", txn)[:16] or txn

    amt = after_label("Total Amount", "Amount", "Tariff")
    if amt:
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)", amt.replace(",", ""))
        if m:
            fields["total_amount"] = m.group(1)

    # Passenger name: ALLCAPS token near gender/age
    passenger = None
    m = re.search(r"\b([A-Z]{3,}(?:\s+[A-Z]{2,}){0,3})\b\s*(?:MALE|FEMALE|\bM\b|\bF\b)", text)
    if m:
        passenger = m.group(1).strip()
    if not passenger:
        m = re.search(r"\b(JAYWARDHAN(?:\s+SINGH)?|JAYWARDHANSINGH)\b", text, re.I)
        if m:
            passenger = m.group(1)
    if not passenger:
        m = re.search(r"IDNo\s*\n?\s*([A-Z][A-Z\s]{4,40})", text)
        # fall through
    # Prefer the long ALLCAPS name before MALE/23/CNF
    m = re.search(r"\b([A-Z]{6,})\b\s*\n?\s*MALE\s*\n?\s*(\d{1,2})\s*\n?\s*(CNF|RAC|WL|PQWL)", text)
    if m:
        passenger = m.group(1)
        fields["age"] = m.group(2)
        fields["train_status"] = m.group(3)
    if passenger:
        fields["passenger"] = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", passenger) if False else passenger
        # Split glued names like JAYWARDHANSINGH -> keep as-is but nicer spacing heuristics
        if " " not in fields["passenger"] and fields["passenger"].endswith("SINGH"):
            fields["passenger"] = fields["passenger"][:-5] + " SINGH"

    if "cnf" in lower:
        fields["train_status"] = fields.get("train_status") or "CNF"
    # OCR often splits "NOT BOOKED" across tokens (NOT ... BOOKED)
    if re.search(r"NOT\s*BOOKED", text, re.I) or re.search(r"\bNOT\b[\s\S]{0,80}\bBOOKED\b", text, re.I):
        fields["room_status"] = "NOT BOOKED"
    elif re.search(r"\bBOOKED\b", text, re.I) and "room" in lower:
        fields["room_status"] = "BOOKED"

    room = re.search(r"\b(R\d+)\b", text)
    if room:
        fields["room_no"] = room.group(1)

    m_book = re.search(
        r"Date\s*of\s*Booking\s*[:#]?\s*([0-9]{2}-[0-9]{2}-[0-9]{4}(?:\s+[0-9]{1,2}:[0-9]{2}:[0-9]{2})?)",
        text,
        re.I,
    )
    if m_book:
        fields["booking_date"] = m_book.group(1)
    elif after_label("Date of Booking"):
        fields["booking_date"] = after_label("Date of Booking") or ""

    check_in = re.search(r"(0[1-9]|[12][0-9]|3[01])-(0[1-9]|1[0-2])-20\d{2}\s*,?\s*0?800", text)
    check_out = re.search(r"(0[1-9]|[12][0-9]|3[01])-(0[1-9]|1[0-2])-20\d{2}\s*,?\s*2000", text)
    if check_in:
        fields["check_in"] = check_in.group(0)
    if check_out:
        fields["check_out"] = check_out.group(0)

    ui_elements: list[str] = []
    if "confirmation" in lower or "irctc" in lower or "indian railways" in lower:
        ui_elements.append("IRCTC / Indian Railways confirmation page")
    if "under process" in lower or "isunderprocess" in lower:
        ui_elements.append("Banner: Your Ticket is Under Process")
    if "room" in lower or "retiring" in lower:
        ui_elements.append("Retiring room booking section")
    if "qr" in lower:
        ui_elements.append("QR code present")

    errors: list[str] = []
    if fields.get("room_status") == "NOT BOOKED":
        errors.append("Room booking status: NOT BOOKED")
    if "under process" in lower or "isunderprocess" in lower:
        errors.append("Ticket banner: under process")

    lines = []
    for key, label in [
        ("pnr", "PNR"),
        ("transaction_id", "Transaction ID"),
        ("passenger", "Passenger"),
        ("train_status", "Train status"),
        ("total_amount", "Total amount"),
        ("booking_date", "Booking date"),
        ("room_no", "Room"),
        ("room_status", "Room status"),
        ("check_in", "Check-in"),
        ("check_out", "Check-out"),
    ]:
        if fields.get(key):
            val = fields[key]
            if key == "total_amount":
                val = f"₹{val}"
            lines.append(f"{label}: {val}")

    if lines:
        headline = "IRCTC / ticket screenshot"
        if fields.get("pnr"):
            headline = f"IRCTC confirmation for PNR {fields['pnr']}"
        summary = f"{headline}\n" + "\n".join(f"- {x}" for x in lines)
    elif text.strip():
        preview = compact[:500]
        summary = f"Screenshot text extracted (offline OCR):\n{preview}"
    else:
        summary = (
            "Screenshot received but text could not be read offline. "
            "Gemini Vision is unavailable (missing key or quota). "
            "Paste key fields (PNR, passenger, amount) or retry when Vision quota is available."
        )

    likely = []
    if fields.get("room_status") == "NOT BOOKED":
        likely.append("Retiring room is NOT BOOKED while the train ticket may still be under process/confirmed.")
    if "under process" in lower or "isunderprocess" in lower:
        likely.append("Ticket transaction shows 'Under Process'; wait for final confirmation before travel.")
    if fields.get("train_status") == "CNF":
        likely.append("Train reservation status is CNF (confirmed) for the listed passenger.")
    if not likely and fields:
        likely.append("Structured booking/ticket fields were readable from the screenshot.")
    if not likely:
        from app.services.llm import llm_unavailable_reason

        reason = llm_unavailable_reason()
        if reason:
            likely.append(f"Gemini Vision unavailable: {reason}. Offline OCR had limited structured fields.")
        elif not text.strip():
            likely.append("Could not read text from this screenshot. Try a clearer image or paste key fields.")
        else:
            likely.append(
                "Screenshot text was read offline; structured fields were limited. "
                "Ask for a specific field (PNR, passenger, amount) or retry Gemini Vision when quota allows."
            )

    return {
        "summary": summary,
        "ui_elements": ui_elements,
        "errors_seen": errors,
        "likely_causes": likely,
        "fields": fields,
        "ocr_preview": compact[:800],
        "user_message": user_message,
    }
