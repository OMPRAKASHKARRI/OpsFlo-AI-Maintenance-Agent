"""Number extraction used to check that model text does not change figures."""
import re
from decimal import Decimal


def numbers_in(text: str) -> set[Decimal]:
    # Drop thousands separators (including Indian grouping and thin spaces).
    text = re.sub(r"(?<=\d)[,\u00a0\u202f](?=\d)", "", text)
    return {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}
