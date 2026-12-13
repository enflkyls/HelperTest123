import re
import unicodedata
from typing import List

from ..config import CharacterRuleConfig


def check_name_rules(name: str, config: CharacterRuleConfig) -> List[str]:
    reasons = []
    parts = name.split()
    if config.require_two_name_parts and len(parts) < 2:
        reasons.append("İsim ve soyisim birlikte yazılmamış.")
    if config.disallow_digits and re.search(r"\d", name):
        reasons.append("İsimde rakam var.")
    if re.search(r"[^A-Za-zÀ-ÖØ-öø-ÿĞğİıŞş0-9'’\-\s]", name):
        reasons.append("İsimde geçersiz karakter var.")
    if any(len(part) < 2 for part in parts):
        reasons.append("İsim parçalarından biri çok kısa.")
    if any(len(part) > 20 for part in parts):
        reasons.append("İsim parçalarından biri çok uzun.")

    normalized_name = unicodedata.normalize("NFKC", name).casefold()
    banned = {
        unicodedata.normalize("NFKC", word).casefold()
        for word in config.banned_words
    }
    hits = sorted({part for part in normalized_name.split() if part in banned})
    if hits:
        reasons.append("Yasaklı kelime bulundu, yetkili kontrol etsin: " + ", ".join(hits))
    return reasons
