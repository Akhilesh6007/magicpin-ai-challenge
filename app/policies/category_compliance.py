UNSAFE = ("guaranteed cure", "guarantee cure", "100% cure", "no side effects", "definitely cure")


def is_compliant(text: str) -> bool:
    low = text.casefold()
    return not any(term in low for term in UNSAFE)
