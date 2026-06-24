"""Custom password validators for the banking system.

Adds complexity rules on top of Django's built-in validators:
- Mixed case
- At least one digit
- At least one special character

Raised messages are in French to match the rest of the UI.
"""
import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


SPECIAL_CHARS = r"[!@#$%^&*()_\-+=\[\]{};:'\",.<>/?\\|`~]"


class ComplexityValidator:
    """Require uppercase, lowercase, digit, and special char."""

    def __init__(self, require_upper=True, require_lower=True,
                 require_digit=True, require_special=True):
        self.require_upper = require_upper
        self.require_lower = require_lower
        self.require_digit = require_digit
        self.require_special = require_special

    def validate(self, password, user=None):
        errors = []
        if self.require_upper and not re.search(r"[A-Z]", password):
            errors.append(_("au moins une lettre majuscule"))
        if self.require_lower and not re.search(r"[a-z]", password):
            errors.append(_("au moins une lettre minuscule"))
        if self.require_digit and not re.search(r"\d", password):
            errors.append(_("au moins un chiffre"))
        if self.require_special and not re.search(SPECIAL_CHARS, password):
            errors.append(_("au moins un caractère spécial (!@#$%^&* etc.)"))
        if errors:
            raise ValidationError(
                _("Le mot de passe doit contenir : ") + ", ".join(str(e) for e in errors) + ".",
                code="password_too_simple",
            )

    def get_help_text(self):
        bits = []
        if self.require_upper:   bits.append(_("une majuscule"))
        if self.require_lower:   bits.append(_("une minuscule"))
        if self.require_digit:   bits.append(_("un chiffre"))
        if self.require_special: bits.append(_("un caractère spécial"))
        return _("Votre mot de passe doit contenir au minimum : ") + ", ".join(str(b) for b in bits) + "."


class MaximumLengthValidator:
    """Refuse absurdly long passwords (DoS protection — Argon2 is expensive)."""

    def __init__(self, max_length=128):
        self.max_length = max_length

    def validate(self, password, user=None):
        if len(password) > self.max_length:
            raise ValidationError(
                _("Le mot de passe ne peut pas dépasser %(max)d caractères.") % {"max": self.max_length},
                code="password_too_long",
            )

    def get_help_text(self):
        return _("Maximum %(max)d caractères.") % {"max": self.max_length}
