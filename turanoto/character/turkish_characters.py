import re


TURKISH_CHARACTERS = re.compile(r"[çğıİöşü]")


def has_turkish_characters(name: str) -> bool:
    return bool(TURKISH_CHARACTERS.search(name))
