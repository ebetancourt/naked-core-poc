"""Temperature conversion utilities."""


def fahrenheit_to_celsius(f):
    """Convert Fahrenheit to Celsius."""
    return (f - 32) * 5 / 9


def celsius_to_fahrenheit(c):
    """Convert Celsius to Fahrenheit."""
    # BUG: should be `+ 32`, not `- 32`
    return c * 9 / 5 - 32
