"""Compare signed figures, retaining the number of occurrences."""
import re
from collections import Counter
from decimal import Decimal


def figures(text: str) -> Counter[Decimal]:
    text = text.replace("−", "-")
    text = re.sub(r"(?<=\d)[,\u00a0\u202f](?=\d)", "", text)
    tokens = re.findall(r"[-+]?\s*(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d{1,4})?", text)
    return Counter(Decimal("".join(token.split())) for token in tokens)


def numbers_in(text: str) -> set[Decimal]:
    return set(figures(text))
