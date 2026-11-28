"""Validation for integer-count inventory. Booleans are not quantities."""

def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value.strip()

def quantity(value, *, positive=False):
    if type(value) is not int or value < (1 if positive else 0):
        raise ValueError("Quantity must be a positive integer" if positive else "Quantity must be a nonnegative integer")
    return value

def parse_quantity(value, *, positive=False):
    if not isinstance(value, str):
        raise ValueError("Enter a whole number")
    value = value.strip()
    if not value or not value.isascii() or not value.isdecimal():
        raise ValueError("Enter a whole number using digits 0-9")
    return quantity(int(value), positive=positive)
