import re


def normalize_phone(raw: str) -> str:
    """Normalise to +91XXXXXXXXXX. Accepts 10-digit Indian mobile numbers with optional +91 / 0 prefix."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 10 or digits[0] not in "6789":
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return f"+91{digits}"
