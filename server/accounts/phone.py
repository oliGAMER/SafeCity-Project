import re

# 03xx xxxxxxx, also written with +92, 0092 or 92 in place of the leading 0.
_PAKISTANI_MOBILE = re.compile(r"(?:\+92|0092|92|0)(3\d{9})")


def normalize_phone(value):
    """Return a Pakistani mobile number as 03001234567, or None if it isn't one.

    Sign-up saves numbers in this one format, so login can find them however
    the person types their number.
    """
    digits = re.sub(r"[\s\-()]", "", value or "")
    match = _PAKISTANI_MOBILE.fullmatch(digits)
    return "0" + match.group(1) if match else None
