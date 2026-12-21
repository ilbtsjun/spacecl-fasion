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
