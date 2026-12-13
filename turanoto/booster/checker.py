from typing import Optional


def booster_notification(is_boosting: Optional[bool]) -> Optional[str]:
    if is_boosting is True:
        return "Kullanıcı sunucuyu takviye ediyor, kontrol et."
    if is_boosting is None:
        return "Sunucu takviyesi bilgisi kontrol edilemedi; yetkili kontrol etsin."
    return None
