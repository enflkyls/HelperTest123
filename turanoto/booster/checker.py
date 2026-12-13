from typing import Optional


def booster_notification(is_boosting: Optional[bool]) -> Optional[str]:
    if is_boosting is True:
        return "Booster, kontrol et."
    if is_boosting is None:
        return "Booster durumu kontrol edilemedi; manuel kontrol gerekli."
    return None
