"""Custom password complexity and account privacy helpers."""

import re
from django.core.exceptions import ValidationError


class EnterpriseComplexityValidator:
    """Require at least one uppercase letter, one digit, and one special character."""

    def validate(self, password: str, user=None):
        if not re.search(r"[A-Z]", password or ""):
            raise ValidationError("Password must include at least one uppercase letter.")
        if not re.search(r"\d", password or ""):
            raise ValidationError("Password must include at least one numeric digit.")
        if not re.search(r"[^A-Za-z0-9]", password or ""):
            raise ValidationError("Password must include at least one special character.")

    def get_help_text(self) -> str:
        return "Use at least one uppercase letter, one number, and one special symbol."


def mask_email(email: str) -> str:
    if "@" not in (email or ""):
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"
