import re

EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PHONE_RE = re.compile(r"(?<!\d)01[016789][-. ]?\d{3,4}[-. ]?\d{4}(?!\d)")


def mask_email(email: str) -> str:
    local, sep, domain = email.partition("@")
    if not sep:
        return email

    visible = local[:1] if len(local) <= 2 else local[:2]
    return f"{visible}***@{domain}"


def mask_phone(phone: str | None) -> str | None:
    if not phone:
        return None

    digits = phone.replace("-", "")
    if len(digits) < 7:
        return phone

    return f"{digits[:3]}-****-{digits[-4:]}"


def mask_text(text: str) -> str:
    text = EMAIL_RE.sub(lambda m: mask_email(m[0]), text)
    return PHONE_RE.sub(lambda m: mask_phone(re.sub(r"\D", "", m[0])), text)
