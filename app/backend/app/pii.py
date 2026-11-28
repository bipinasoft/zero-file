"""Mask personal data before it reaches logs or the LLM (DPDP: data minimisation)."""
import re

PAN_RE = re.compile(r"\b([A-Z]{5})(\d{4})([A-Z])\b", re.IGNORECASE)
AADHAAR_RE = re.compile(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?([6-9]\d)(\d{6})(\d{2})(?!\d)")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*(@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
# Asking for secrets: never allowed in an assistant reply
SECRET_ASK_RE = re.compile(
    r"\b(share|send|give|tell|enter|type|provide)\b[^.?!\n]{0,40}\b(password|otp|one[- ]time password|pin)\b",
    re.IGNORECASE,
)


def mask_pan(pan: str) -> str:
    m = PAN_RE.fullmatch(pan.strip()) if pan else None
    return f"{m.group(1).upper()}****{m.group(3).upper()}" if m else pan


def mask_text(text: str) -> str:
    if not text:
        return text
    text = PAN_RE.sub(lambda m: f"{m.group(1).upper()}****{m.group(3).upper()}", text)
    text = AADHAAR_RE.sub(lambda m: f"XXXX-XXXX-{m.group(3)}", text)
    text = PHONE_RE.sub(lambda m: f"{m.group(1)}XXXXXX{m.group(3)}", text)
    text = EMAIL_RE.sub(lambda m: f"{m.group(1)}***{m.group(2)}", text)
    return text


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")[-10:]
    return f"{digits[:2]}XXXXXX{digits[-2:]}" if len(digits) == 10 else "XXXXXXXXXX"


def asks_for_secret(text: str) -> bool:
    return bool(SECRET_ASK_RE.search(text or ""))
