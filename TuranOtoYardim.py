# -*- coding: utf-8 -*-
"""
TuranOtoYardım  •  V1.2.1 Alfa
==============================
Discord için akıllı yardımcı (Windows / Python)

Modüller:
  1) Karakter Onay  -> Sağ alttaki "Turan Roleplay (#gelen-kayıtlar, KAYIT KANALLARI)"
                       bildirimini bulur, tıklayıp Gelen-Kayıtlar kanalına gider,
                       başvurudaki "Karakter Adı"nı okuyup araştırır ve ekrana
                       "Onaylayabilirsiniz" / "Lütfen Reddet tuşuna basınız" yazar.
                       (Bot onay/ret tuşuna ASLA basmaz; karar sende.)
  2) Ticket Yanıt   -> Sağ alttaki ticket bildirimini bulur, tıklar, "Buyrun" yazıp gönderir.

Kurulum:
  py -m pip install pyautogui pillow pytesseract keyboard
  + Tesseract OCR (Windows). Türkçe dil verisi (tur) önerilir.

Kısayollar:  F6 = Başlat / Durdur      F7 = Acil durdur
Acil durdurma: fareyi ekranın SOL ÜST köşesine götür.
Ayarlar şuraya kaydedilir:  %APPDATA%\\TuranOtoYardim\\settings.json
"""

import os
import re
import sys
import json
import time
import html
import queue
import random
import threading
import webbrowser
import urllib.parse
import urllib.request
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk
import shutil
import subprocess
from datetime import datetime
from difflib import SequenceMatcher

try:
    import winsound
except ImportError:  # Windows dışı sistemler
    winsound = None

try:
    import pystray  # sistem tepsisi (isteğe bağlı)
    HAS_TRAY = True
except Exception:
    pystray = None
    HAS_TRAY = False


# --------------------------------------------------------------------------
# Windows DPI ayarı (ekran ölçeklemesi yüzünden tıklama kaymasın diye)
# --------------------------------------------------------------------------
def _enable_dpi_awareness():
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


_enable_dpi_awareness()

try:
    import pyautogui
    import pytesseract
    from PIL import Image, ImageOps, ImageEnhance, ImageTk, ImageDraw
except ImportError as _exc:
    _r = tk.Tk()
    _r.withdraw()
    messagebox.showerror(
        "Eksik paket",
        f"Eksik paket: {_exc}\n\nCMD'de şunu çalıştır:\n"
        "py -m pip install pyautogui pillow pytesseract keyboard"
    )
    sys.exit(1)

try:
    import keyboard  # F6 / F7 kısayolları için (isteğe bağlı)
    HAS_KEYBOARD = True
except Exception:
    keyboard = None
    HAS_KEYBOARD = False

# --------------------------------------------------------------------------
# Sürüm ve güncelleme notları
# --------------------------------------------------------------------------
APP_NAME = "TuranOtoYardım"
APP_VERSION = "1.2.1"
APP_STAGE = "Alfa"
VERSION_TEXT = f"{APP_VERSION} {APP_STAGE}"

CHANGELOG = [
    {
        "version": "1.2.1",
        "stage": "Alfa",
        "title": "Gelen-Kayıtlar Sekmesi ve Booster Uyarısı",
        "date": "13.12.2026",
        "notes": [
            "YENİ: Gelen-Kayıtlar sekmesi. Kendi durum kartı, Başlat / Durdur "
            "düğmeleri, bildirim ayarları ve son analiz sonucu burada. Başlat'a "
            "basınca bildirim gelince tıklar, kanala gider ve karakter onayını yapar.",
            "YENİ: Türk isim uyarısı. Karakter adı Türk isim / soyisim içeriyorsa "
            "ekrana “TÜRK İSİM — BOOSTER MI KONTROL EDİNİZ” uyarısı çıkar. Sunucuda "
            "Türk isim sadece Booster'lara serbest olduğu için karar sende kalır.",
            "Türk isim listesi ve uyarı düğmesi: Karakter Onay > Kurallar & Ayarlar.",
            "Güncelleme zorunlu hale geldi: güncellemeyen kullanıcı Gelen-Kayıtlar, "
            "Karakter Onay, Ticket ve Tarama Testi'ni kullanamaz. Güncelleyince "
            "Gelen-Kayıtlar sekmesi açılır.",
            "DÜZELTME: Kartların sol renkli şeridi bazı kartlarda yarım / kayık "
            "görünüyordu; düzeltildi.",
            "DÜZELTME: Gelen-Kayıtlar ayarları Karakter Onay'daki kurallarla "
            "karışmasın diye kendi sekmesine taşındı.",
            "DÜZELTME: Karakter Onay'da Türk isimler artık fark ediliyor "
            "(ı, ğ, ş harfleri ve yaygın Türk isimleri).",
        ],
    },
    {
        "version": "1.2",
        "stage": "Alfa",
        "title": "Gelen-Kayıtlar Otomatik Takip",
        "date": "13.12.2026",
        "notes": [
            "YENİ: Gelen-Kayıtlar takibi. “Turan Roleplay (#gelen-kayıtlar, KAYIT "
            "KANALLARI)” bildirimi gelince bot üzerine tıklar ve direkt "
            "Gelen-Kayıtlar kanalına gider.",
            "Kanala gidince Karakter Onay otomatik devreye girer: karakter adını "
            "okur, araştırır ve “Onaylayabilirsiniz” / “Reddet” sonucunu gösterir.",
            "Bildirim yalnızca ekranın sağ-alt bölgesinde aranır; soldaki kanal "
            "listesinde yazan “gelen-kayıtlar” yanlışlıkla bildirim sanılmaz.",
            "OCR okuma hatalarına karşı toleranslı (bulanık) eşleştirme.",
            "Aranacak bildirim ifadeleri ve izleme düğmesi: Karakter Onay > "
            "Kurallar & Ayarlar.",
            "Tarama Testi artık Gelen-Kayıtlar bildirimini de gösteriyor.",
            "Yenilenen arayüz: canlı renkler, renkli kartlar, gradyan çizgiler ve "
            "3 tema (Canlı / Aydınlık / Koyu). Tema: Ayarlar > Genel.",
            "Sürüm adı V1.2 Alfa oldu.",
            "Hata düzeltmesi: pencere küçültme hatası giderildi.",
        ],
    },
    {
        "version": "1.1",
        "title": "Karakter Analiz Güncellemesi",
        "date": "12.12.2026",
        "notes": [
            "Karakter Onay artık başvuru mesajındaki \"Karakter Adı\" ve \"Yaşı\" "
            "alanlarını ekrandan kendisi okuyor.",
            "Okunan ismi otomatik araştırıyor: ünlü isim / yüksek takipçili hesap "
            "kontrolü (limit varsayılan 100.000, ayarlardan değiştirilebilir).",
            "Los Angeles teması kontrolü: isim + soyisim, rakam, yasaklı kelime ve "
            "ünlü isim listesi kuralları (hepsi ayarlanabilir).",
            "Sonuç ekrana açılır pencereyle gelir: \"Onaylayabilirsiniz\", "
            "\"Lütfen Reddet tuşuna basınız\" ya da emin değilse \"Elle kontrol ediniz\". "
            "Karar yine sende; bot onay/ret tuşuna basmaz.",
            "Manuel analiz kutusu ve \"Ekrandan oku ve analiz et\" butonu eklendi.",
            "Ayarları Kaydet: tüm ayarlar kalıcı, uygulama açılınca geri yüklenir.",
            "Tamamen yenilenen arayüz: renkli sonuç kartları, sekmeli Karakter sayfası.",
            "Güncelleme sistemi ve Yenilikler sayfası eklendi.",
        ],
    },
    {
        "version": "1.0",
        "title": "İlk Sürüm",
        "date": "12.12.2026",
        "notes": [
            "Karakter başvurusu bildirimini algılama ve tıklama.",
            "Ticket bildirimini algılama, tıklama ve hazır yanıt gönderme.",
            "F6 / F7 kısayolları ve fare köşesi ile acil durdurma.",
        ],
    },
]

# --------------------------------------------------------------------------
# Ayarlar
# --------------------------------------------------------------------------
SETTINGS_DIR = os.path.join(
    os.environ.get("APPDATA") or os.path.expanduser("~"), "TuranOtoYardim"
)
SETTINGS_PATH = os.path.join(SETTINGS_DIR, "settings.json")

DEFAULTS = {
    "char_interval": 2.5,
    "char_cooldown": 20.0,
    "char_click": True,
    "ticket_interval": 1.2,
    "ticket_cooldown": 20.0,
    "ticket_click_delay": 2.5,
    "ticket_send_delay": 1.0,
    "reply_text": "Buyrun",
    "sound_ticket": "İki bip",
    "sound_char": "Çan",
    "update_url": "",
    "update_check_on_start": True,
    "tray_mode": False,
    "reply_rules": [],
    "minimize_on_start": True,
    "tesseract_path": "",
    "analysis_enabled": True,
    "analysis_delay": 3.0,
    "follower_limit": 100000.0,
    "web_research": True,
    "theme_two_words": True,
    "theme_no_digits": True,
    "banned_words": "admin, owner, god, killer, zeus, hitler, ninja, dragon, noob, bot, test",
    "famous_names": "kim kardashian, kylie jenner, snoop dogg, dr dre, ice cube, eminem, "
                    "drake, travis scott, kanye west, elon musk, justin bieber",
    "channel_watch": True,
    "turkish_check": True,
    "turkish_names": "ahmet, mehmet, mustafa, hasan, hüseyin, ibrahim, ismail, yusuf, ömer, emre, burak, cem, efe, furkan, kaan, kerem, murat, onur, oğuz, serkan, tolga, umut, yasin, yiğit, barış, berkay, bülent, cengiz, erdem, gökhan, halil, kadir, mert, metin, osman, recep, selim, tarık, volkan, zeynep, ayşe, fatma, elif, merve, büşra, esra, emine, hatice, seda, selin, sibel, gül, derya, ebru, yılmaz, kaya, demir, şahin, çelik, yıldız, yıldırım, öztürk, aydın, özdemir, arslan, doğan, kılıç, aslan, çetin, koç, kurt, özkan, şimşek, polat, korkmaz, erdoğan, güneş, aksoy, tekin, acar, yavuz, karaca, bozkurt, öz, turan",
    "channel_phrases": "gelen-kayıtlar, kayıt kanalları",
    "theme": "Canlı",
    "applied_version": "1.0",
}


class Config:
    """Arayüzden canlı güncellenen, diske kaydedilebilen ayarlar."""

    def __init__(self):
        for key, value in DEFAULTS.items():
            setattr(self, key, value)

    def to_dict(self):
        return {key: getattr(self, key) for key in DEFAULTS}

    def load(self):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return "new"
        except Exception as exc:
            return f"error: {exc}"
        for key, default in DEFAULTS.items():
            if key not in data:
                continue
            value = data[key]
            if isinstance(default, bool):
                ok = isinstance(value, bool)
            elif isinstance(default, float):
                ok = isinstance(value, (int, float)) and not isinstance(value, bool)
                value = float(value) if ok else value
            else:
                ok = isinstance(value, type(default))
            if ok:
                setattr(self, key, value)
        return "ok"

    def save(self):
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------
# Genel sabitler
# --------------------------------------------------------------------------
TESSERACT_CANDIDATES = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]
for _p in TESSERACT_CANDIDATES:
    if os.path.isfile(_p):
        pytesseract.pytesseract.tesseract_cmd = _p
        break
else:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CANDIDATES[0]

def find_tesseract():
    """Tesseract'ı PATH'te ve yaygın kurulum konumlarında arar."""
    candidates = []
    which = shutil.which("tesseract")
    if which:
        candidates.append(which)
    for env in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(env)
        if base:
            candidates.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(os.path.join(local, "Programs", "Tesseract-OCR", "tesseract.exe"))
    candidates += TESSERACT_CANDIDATES
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


CHAR_TARGET_PHRASE = "yeni bir karakter basvurusu var"
TICKET_WORDS = ("ticket", "tikcet", "talep")
MIN_WORD_CONFIDENCE = 25
TICKET_MIN_CONFIDENCE = 35
TOAST_X, TOAST_Y = 0.52, 0.38   # bildirimlerin arandığı sağ-alt bölge (oransal)
GLOBAL_GAP = 4.0
TEST_FPS = 5.0          # canlı testte hedef kare hızı
OV_W, OV_H = 560, 320  # canlı test penceresi boyutu

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.15

LETTERS = "A-Za-zÀ-ÖØ-öø-ÿĞğİıŞş"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TuranOtoYardim/1.2.1"

HEADLINES = {
    "approve": "ONAYLAYABİLİRSİNİZ",
    "reject": "LÜTFEN REDDET TUŞUNA BASINIZ",
    "check": "ELLE KONTROL EDİNİZ",
    "turkish": "TÜRK İSİM — BOOSTER MI KONTROL EDİNİZ",
}

# Renk temaları
THEMES = {
    "Canlı": {
        "BG": "#1A1744", "SIDEBAR": "#120F33", "CARD": "#25215C", "CARD2": "#332E70",
        "INPUT": "#16133A", "BORDER": "#4A43A0",
        "ACCENT": "#8B5CF6", "ACCENT_H": "#A78BFA", "ACCENT2": "#22D3EE", "ACCENT3": "#F472B6",
        "GREEN": "#10B981", "GREEN_H": "#34D399", "RED": "#F43F5E", "RED_H": "#FB7185",
        "TEXT": "#F5F3FF", "TEXT2": "#E0DBFF", "SUBTEXT": "#CFC9F5", "MUTED": "#A29DD8",
        "OK": "#4ADE80", "WARN": "#FACC15", "ERR": "#FB7185",
        "GHOST_H": "#413B8A", "DIS_BG": "#2B2760", "DIS_FG": "#6F6AA8",
        "SHADOW_COL": "#0B0924", "LOGFG": "#D9D5FA",
    },
    "Aydınlık": {
        "BG": "#EEF1FF", "SIDEBAR": "#FFFFFF", "CARD": "#FFFFFF", "CARD2": "#E6EAFE",
        "INPUT": "#F4F6FF", "BORDER": "#CFD6F5",
        "ACCENT": "#6366F1", "ACCENT_H": "#4F46E5", "ACCENT2": "#06B6D4", "ACCENT3": "#EC4899",
        "GREEN": "#10B981", "GREEN_H": "#059669", "RED": "#EF4444", "RED_H": "#DC2626",
        "TEXT": "#1E1B4B", "TEXT2": "#312E81", "SUBTEXT": "#4B5185", "MUTED": "#7C83B0",
        "OK": "#059669", "WARN": "#B45309", "ERR": "#DC2626",
        "GHOST_H": "#D5DBFB", "DIS_BG": "#E5E8F7", "DIS_FG": "#A5ABCB",
        "SHADOW_COL": "#C7CEF0", "LOGFG": "#2E3366",
    },
    "Koyu": {
        "BG": "#12141C", "SIDEBAR": "#0D0F16", "CARD": "#1A1E2A", "CARD2": "#232838",
        "INPUT": "#0F121A", "BORDER": "#2B3145",
        "ACCENT": "#5865F2", "ACCENT_H": "#6D79F5", "ACCENT2": "#38BDF8", "ACCENT3": "#F472B6",
        "GREEN": "#2E9F5B", "GREEN_H": "#38B96A", "RED": "#C23B3B", "RED_H": "#D94C4C",
        "TEXT": "#E8EBF4", "TEXT2": "#D6DAE5", "SUBTEXT": "#C4CADB", "MUTED": "#8D95AB",
        "OK": "#7EE0A0", "WARN": "#F2C94C", "ERR": "#FF7B7B",
        "GHOST_H": "#2C3348", "DIS_BG": "#2A2F3D", "DIS_FG": "#6C7388",
        "SHADOW_COL": "#05050A", "LOGFG": "#C8D0E0",
    },
}
THEME_NAMES = list(THEMES)
POPUP_COLORS = {"approve": "#1F8A4C", "reject": "#B83232", "check": "#B98A12"}


def apply_theme(name):
    """Seçilen temanın renklerini modül geneline uygular (arayüz kurulmadan önce çağrılır)."""
    theme = THEMES.get(name) or THEMES["Canlı"]
    g = globals()
    g.update(theme)
    g["LEVEL_COLORS"] = {"ok": g["OK"], "warn": g["WARN"], "err": g["ERR"],
                         "idle": g["MUTED"], "info": g["TEXT"]}
    g["VERDICT_COLORS"] = {"approve": g["OK"], "reject": g["ERR"], "check": g["WARN"]}
    g["PALETTE"] = {
        "accent": (g["ACCENT"], g["ACCENT_H"]),
        "green": (g["GREEN"], g["GREEN_H"]),
        "red": (g["RED"], g["RED_H"]),
        "ghost": (g["CARD2"], g["GHOST_H"]),
    }


apply_theme("Canlı")


# --------------------------------------------------------------------------
# Saf yardımcı fonksiyonlar (metin ayrıştırma, kurallar, araştırma)
# --------------------------------------------------------------------------
def normalize_text(value: str) -> str:
    """Türkçe karakterleri ve noktalamayı eşleştirme için sadeleştirir."""
    value = value.replace("İ", "i").replace("I", "i").lower()
    value = value.replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    value = value.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_list(text):
    return [p.strip() for p in re.split(r"[,;\n]+", text or "") if p.strip()]


def fmt_num(n):
    return f"{int(n):,}".replace(",", ".")


def parse_count(text):
    """'1.2M', '350K', '12,345', '100 bin' gibi sayıları tam sayıya çevirir."""
    m = re.match(r"^\s*(\d[\d.,]*)\s*(mn|mln|bin|[kmb])?\s*$", text.strip(), re.I)
    if not m:
        return None
    num, suffix = m.group(1), (m.group(2) or "").lower()
    try:
        if suffix:
            num = num.replace(",", ".")
            if num.count(".") > 1:
                num = num.replace(".", "")
            value = float(num)
        else:
            value = float(num.replace(",", "").replace(".", ""))
    except ValueError:
        return None
    mult = {"k": 1e3, "bin": 1e3, "m": 1e6, "mn": 1e6, "mln": 1e6, "b": 1e9}.get(suffix, 1)
    return int(value * mult)


def split_name_age(line):
    """'david pavel 22' -> ('david pavel', 22)"""
    line = re.sub(r"[|_\[\]{}<>=~`^*]", " ", line)
    tokens = line.split()
    age = None
    if tokens and re.fullmatch(r"\d{1,3}", tokens[-1]):
        age = int(tokens.pop())
    name = " ".join(tokens)
    name = re.sub(rf"[^{LETTERS}0-9'’\- ]", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) < 2:
        return None
    return name, age


def parse_application_text(text):
    """OCR metninden 'Karakter Adı' değerini ve yaşı çıkarır."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i, line in enumerate(lines):
        if normalize_text(line).startswith("karakter ad"):
            for nxt in lines[i + 1:i + 3]:
                parsed = split_name_age(nxt)
                if parsed:
                    return parsed
    return None


def check_theme(name, cfg):
    """Los Angeles temasına uygunluk (isim kuralları). -> (uygun_mu, nedenler)"""
    reasons = []
    tokens = name.split()
    if cfg.theme_two_words and len(tokens) < 2:
        reasons.append("isim ve soyisim birlikte yazılmamış")
    if cfg.theme_no_digits and re.search(r"\d", name):
        reasons.append("isimde rakam var")
    if re.search(rf"[^{LETTERS}0-9'’\-\s]", name):
        reasons.append("isimde geçersiz karakter var")
    if any(len(re.sub(rf"[^{LETTERS}]", "", t)) < 2 for t in tokens):
        reasons.append("çok kısa isim parçası var")
    if any(len(t) > 20 for t in tokens):
        reasons.append("isim parçası çok uzun")
    banned = {normalize_text(b) for b in parse_list(cfg.banned_words)}
    hits = [w for w in normalize_text(name).split() if w in banned]
    if hits:
        reasons.append("yasaklı kelime: " + ", ".join(sorted(set(hits))))
    return (not reasons), reasons


def check_turkish(name, cfg):
    """İsim Türk ismi gibi mi? (Sunucuda Türk isim sadece Booster'a serbest.)
    -> (türk_mü, nedenler)"""
    reasons = []
    if re.search(r"[ıİğĞşŞ]", name):
        reasons.append("Türkçe harf var (ı / ğ / ş)")
    known = {normalize_text(x) for x in parse_list(cfg.turkish_names)}
    tokens = normalize_text(name).split()
    hits = sorted({t for t in tokens if t in known})
    if hits:
        reasons.append("Türk isim / soyisim: " + ", ".join(hits))
    if any(len(t) > 5 and t.endswith("oglu") for t in tokens):
        reasons.append("Türk soyadı eki (-oğlu)")
    return bool(reasons), reasons


def fuzzy_contains(text, phrase, threshold=0.84, fuzzy=True):
    """phrase, text içinde geçiyor mu? OCR hatalarına karşı küçük sapmalara izin verir."""
    if not phrase:
        return False
    if phrase in text:
        return True
    if not fuzzy:
        return False
    n = len(phrase)
    if len(text) < n - 2:
        return False
    for size in (n - 1, n, n + 1):
        for i in range(0, max(0, len(text) - size) + 1):
            if SequenceMatcher(None, text[i:i + size], phrase).ratio() >= threshold:
                return True
    return False


def parse_version(value):
    """'1.2.10' -> (1, 2, 10); karşılaştırma için."""
    return tuple(int(x) for x in re.findall(r"\d+", str(value)))[:4]


def http_get(url, timeout=8):
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en,tr;q=0.8"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def wiki_lookup(name):
    """Vikipedi'de aynı isimde kayıt var mı? (en + tr)"""
    hits = []
    target = normalize_text(name)
    for lang in ("en", "tr"):
        url = (
            f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search"
            "&format=json&srlimit=5&srsearch="
            + urllib.parse.quote('"' + name + '"')
        )
        data = json.loads(http_get(url))
        for item in data.get("query", {}).get("search", []):
            title = item.get("title", "")
            base = re.sub(r"\s*\(.*?\)\s*$", "", title)
            if normalize_text(base) == target:
                hits.append(title)
    return hits


FOLLOWER_PATTERN = re.compile(
    r"(\d[\d.,]*\s?(?:mn|mln|bin|[KMBkmb])?)\s+(?:followers|takipçi)", re.I
)


def follower_lookup(name):
    """Arama sonuç özetlerinden 'X Followers' bilgisini okumaya çalışır (en iyi çaba)."""
    query = urllib.parse.quote_plus('"' + name + '" instagram followers')
    page = http_get("https://html.duckduckgo.com/html/?q=" + query, timeout=10)
    low = page.lower()
    if "anomaly" in low or "captcha" in low:
        raise RuntimeError("arama motoru otomatik sorguyu engelledi")
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    tokens = normalize_text(name).split()
    best = None
    for m in FOLLOWER_PATTERN.finditer(text):
        context = normalize_text(text[max(0, m.start() - 160): m.end() + 160])
        if all(tok in context for tok in tokens):
            value = parse_count(m.group(1))
            if value is not None:
                best = max(best or 0, value)
    return best


def research_name(name, cfg):
    info = {"followers": None, "wiki": [], "follower_ok": False, "errors": []}
    if not cfg.web_research:
        return info
    try:
        info["wiki"] = wiki_lookup(name)
    except Exception as exc:
        info["errors"].append(f"Vikipedi: {exc}")
    try:
        info["followers"] = follower_lookup(name)
        info["follower_ok"] = True
    except Exception as exc:
        info["errors"].append(f"Arama: {exc}")
    return info


def build_verdict(name, age, info, cfg):
    limit = int(cfg.follower_limit)
    followers = info.get("followers")
    follower_ok = info.get("follower_ok", False)
    wiki = info.get("wiki", [])
    web = bool(cfg.web_research)
    theme_ok, theme_reasons = check_theme(name, cfg)
    famous_set = {normalize_text(x) for x in parse_list(cfg.famous_names)}
    famous = normalize_text(name) in famous_set

    lines = []
    head = f"Karakter: {name}"
    if age is not None:
        head += f"   •   Yaş: {age}"
    lines.append(head)

    if not web:
        lines.append("Takipçi: internet araştırması kapalı")
    elif followers is not None:
        lines.append(f"Takipçi (tahmini): {fmt_num(followers)}  /  limit {fmt_num(limit)}")
    elif follower_ok:
        lines.append("Takipçi: bu isimle bilinen yüksek takipçili hesap bulunamadı")
    else:
        lines.append("Takipçi: araştırma yapılamadı (internet / arama engeli)")
    if wiki:
        lines.append(f"Vikipedi'de aynı isimde kayıt var: {wiki[0]}")
    if famous:
        lines.append("Ünlü isim listesinde var")
    if theme_ok:
        lines.append("Tema (Los Angeles): uygun")
    else:
        lines.append("Tema (Los Angeles): uygun değil — " + "; ".join(theme_reasons))

    turkish, tr_reasons = (check_turkish(name, cfg) if cfg.turkish_check
                           else (False, []))
    if turkish:
        lines.append("⚠ Türk isim olabilir — " + "; ".join(tr_reasons))
        lines.append("Türk isim sadece Booster'lara serbest: Booster mı diye bakın.")

    reject = famous or (not theme_ok) or (followers is not None and followers >= limit)
    headline_key = None
    if reject:
        verdict = "reject"
    elif turkish:
        verdict = "check"
        headline_key = "turkish"
    elif web and ((not follower_ok) or (bool(wiki) and followers is None)):
        verdict = "check"
    else:
        verdict = "approve"

    return {
        "verdict": verdict,
        "headline": HEADLINES[headline_key or verdict],
        "name": name,
        "age": age,
        "followers": followers,
        "lines": lines,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def unreadable_result():
    return {
        "verdict": "check",
        "headline": HEADLINES["check"],
        "name": "",
        "age": None,
        "followers": None,
        "lines": [
            "Karakter adı ekrandan okunamadı.",
            "Başvuru mesajının ekranda görünür olduğundan emin ol, "
            "ya da ismi Manuel Analiz kutusuna yaz.",
        ],
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def type_text(text: str, interval: float = 0.08):
    """Metni yazar. Türkçe karakter varsa 'keyboard' paketi kullanılır."""
    if text.isascii():
        pyautogui.write(text, interval=interval)
    elif HAS_KEYBOARD:
        keyboard.write(text, delay=interval)
    else:
        raise RuntimeError(
            "Türkçe karakterli yanıt için 'keyboard' paketi gerekli "
            "(py -m pip install keyboard) ya da yanıtı ASCII yaz."
        )


SOUND_PRESETS = {
    "Sessiz": None,
    "İki bip": [(880, 120), (1175, 160)],
    "Üç bip": [(880, 110), (1175, 110), (1320, 160)],
    "Kısa bip": [(1000, 90)],
    "Çan": "MB_ICONASTERISK",
    "Uyarı": "MB_ICONEXCLAMATION",
    "Hata": "MB_ICONHAND",
}


def _play_preset(name):
    if winsound is None:
        return
    spec = SOUND_PRESETS.get(name)
    if not spec:
        return
    try:
        if isinstance(spec, str):
            winsound.MessageBeep(getattr(winsound, spec))
        else:
            for freq, dur in spec:
                winsound.Beep(freq, dur)
    except RuntimeError:
        pass


def play_sound_async(name):
    threading.Thread(target=_play_preset, args=(name,), daemon=True).start()


class ActionGate:
    """Fare/klavyeyi aynı anda iki modül kullanmasın diye ortak kilit."""

    def __init__(self):
        self.lock = threading.RLock()
        self.last_any = 0.0

    def click(self, x, y):
        if not self.lock.acquire(timeout=0.5):
            return False
        try:
            if time.time() - self.last_any < GLOBAL_GAP:
                return False
            pyautogui.click(x, y)
            self.last_any = time.time()
            return True
        finally:
            self.lock.release()


# --------------------------------------------------------------------------
# Motorlar (arka plan thread'leri)
# --------------------------------------------------------------------------
class Engine:
    key = ""
    title = ""

    def __init__(self, app):
        self.app = app
        self.running = False
        self.stop_event = threading.Event()
        self.thread = None
        self.count = 0

    def post(self, kind, *payload):
        self.app.events.put((kind, self.key) + payload)

    def log(self, message):
        self.post("log", message)

    def status(self, message, level="info"):
        self.post("status", message, level)

    def detected(self, message):
        self.count += 1
        self.post("count", self.count, datetime.now().strftime("%H:%M:%S"))
        self.log(message)

    def start(self):
        if self.running:
            return
        self.stop_event = threading.Event()
        self.running = True
        self.thread = threading.Thread(
            target=self._run, args=(self.stop_event,), daemon=True
        )
        self.thread.start()
        self.post("state", True)

    def stop(self):
        if not self.running:
            return
        self.running = False
        self.stop_event.set()
        self.log("Durduruldu.")
        self.post("state", False)

    def _run(self, stop_event):
        try:
            self.loop(stop_event)
        except pyautogui.FailSafeException:
            self.app.events.put(("failsafe", self.key))
        except Exception as exc:
            self.log(f"Beklenmeyen hata: {exc}")
        finally:
            if self.stop_event is stop_event and self.running:
                self.running = False
                self.post("state", False)

    def loop(self, stop_event):
        raise NotImplementedError


class CharacterEngine(Engine):
    key = "char"
    title = "Karakter Onay"

    def __init__(self, app):
        super().__init__(app)
        self.last_click = 0.0
        self.handled = False

    def loop(self, stop_event):
        cfg = self.app.cfg
        self.handled = False
        self.status("Çalışıyor — ekran taranıyor", "ok")
        self.log("Karakter bildirimi taraması başladı. Discord'u görünür tut.")
        while not stop_event.is_set():
            started = time.time()
            try:
                self.scan_once(stop_event)
            except pyautogui.FailSafeException:
                raise
            except Exception as exc:
                self.log(f"Tarama hatası: {exc}")
            stop_event.wait(max(0.1, cfg.char_interval - (time.time() - started)))

    def scan_once(self, stop_event):
        cfg = self.app.cfg
        shot = pyautogui.screenshot()
        processed = ImageOps.grayscale(shot)
        processed = ImageEnhance.Contrast(processed).enhance(1.6)
        data = pytesseract.image_to_data(
            processed, lang=self.app.ocr_lang, config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT
        )
        match, source = None, ""
        if cfg.channel_watch:
            match = self.find_channel(shot, data)
            source = "Gelen-Kayıtlar bildirimi"
        if not match:
            match = self.find_target(data)
            source = "Karakter başvurusu bildirimi"
        if not match:
            self.handled = False
            return
        if self.handled:
            return

        x, y, _text = match
        if not cfg.char_click:
            self.handled = True
            self.status(f"{source} algılandı (tıklama kapalı)", "warn")
            self.detected(f"{source} algılandı (otomatik tıklama kapalı).")
            return

        if time.time() - self.last_click < cfg.char_cooldown:
            return
        if self.app.gate.click(x, y):
            self.last_click = time.time()
            self.handled = True
            self.status(f"{source} algılandı — tıklama yapıldı", "ok")
            self.detected(f"{source} algılandı; tıklanıp kanala gidildi.")
            if cfg.analysis_enabled:
                self.analyze_after_click(stop_event, source)

    def analyze_after_click(self, stop_event, source="bildirim"):
        cfg = self.app.cfg
        self.status("Kanal açılıyor — başvuru okunuyor...", "warn")
        if stop_event.wait(cfg.analysis_delay):
            return
        found = self.read_application()
        self.app.gate.last_any = time.time()
        if found:
            self.app.events.put(("analyze", found[0], found[1]))
            self.status("Karakter adı okundu — araştırılıyor", "ok")
        else:
            self.status("Karakter adı okunamadı", "err")
            self.log("Karakter adı ekrandan okunamadı.")
            self.app.events.put(("verdict", unreadable_result()))

    def read_application(self):
        """Ekrandaki en alttaki 'Karakter Adı' alanını bulup (isim, yaş) döndürür."""
        shot = pyautogui.screenshot()
        gray = ImageOps.grayscale(shot)
        inv = ImageEnhance.Contrast(ImageOps.invert(gray)).enhance(1.4)
        data = pytesseract.image_to_data(
            inv, lang=self.app.ocr_lang, config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT
        )
        words = []
        for i in range(len(data["text"])):
            w = (data["text"][i] or "").strip()
            if w:
                words.append((i, normalize_text(w)))

        best = None  # (top, left, height)
        for pos, (i, nw) in enumerate(words):
            if not nw.startswith("karakt"):
                continue
            for j, nw2 in words[pos + 1:pos + 3]:
                same_row = abs(int(data["top"][j]) - int(data["top"][i])) <= int(data["height"][i])
                if same_row and nw2.startswith("ad") and len(nw2) <= 4:
                    left, top = int(data["left"][i]), int(data["top"][i])
                    height = max(10, int(data["height"][i]))
                    if self.app.in_own_window(left, top):
                        break
                    if best is None or top > best[0]:
                        best = (top, left, height)
                    break
        if not best:
            return None

        top, left, height = best
        sw, sh = shot.size
        x0, y0 = max(0, left - 20), max(0, top - 6)
        x1 = min(sw, left + max(380, 30 * height))
        y1 = min(sh, top + int(7 * height))
        crop = inv.crop((x0, y0, x1, y1))
        resample = getattr(Image, "Resampling", Image).LANCZOS
        crop = crop.resize((crop.width * 3, crop.height * 3), resample)
        text = pytesseract.image_to_string(
            crop, lang=self.app.ocr_lang, config="--oem 3 --psm 6"
        )
        return parse_application_text(text)

    @staticmethod
    def _group_lines(data):
        """OCR sonucunu satırlara böler (düşük güvenli kelimeler atılır)."""
        lines = {}
        for i in range(len(data.get("text", []))):
            word = (data["text"][i] or "").strip()
            if not word:
                continue
            try:
                confidence = float(data["conf"][i])
            except (ValueError, TypeError):
                confidence = -1
            if 0 <= confidence < MIN_WORD_CONFIDENCE:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            lines.setdefault(key, []).append({
                "text": word,
                "left": int(data["left"][i]),
                "top": int(data["top"][i]),
                "width": int(data["width"][i]),
                "height": int(data["height"][i]),
            })
        for words in lines.values():
            words.sort(key=lambda item: item["left"])
        return list(lines.values())

    def find_phrase(self, data, phrases, min_x=0, min_y=0, scale=1.0,
                    ox=0, oy=0, fuzzy=False):
        """phrases'ten birini içeren satırı bulur -> (x, y, satır_metni) ekran koordinatı."""
        for words in self._group_lines(data):
            line_text = " ".join(item["text"] for item in words)
            norm = normalize_text(line_text)
            if not any(fuzzy_contains(norm, ph, fuzzy=fuzzy) for ph in phrases):
                continue
            left = min(w["left"] for w in words)
            top = min(w["top"] for w in words)
            right = max(w["left"] + w["width"] for w in words)
            bottom = max(w["top"] + w["height"] for w in words)
            cx = ox + int(((left + right) / 2) / scale)
            cy = oy + int(((top + bottom) / 2) / scale)
            if cx < min_x or cy < min_y:
                continue
            if self.app.in_own_window(cx, cy):
                continue
            return cx, cy, line_text
        return None

    def find_target(self, data):
        return self.find_phrase(data, [CHAR_TARGET_PHRASE])

    def channel_phrases(self):
        found = (normalize_text(x) for x in parse_list(self.app.cfg.channel_phrases))
        return [p for p in found if p]

    def find_channel(self, shot, data):
        """Sağ-alttaki 'gelen-kayıtlar' bildirimini arar (kanal listesiyle karışmasın diye
        yalnızca ekranın sağ-alt bölgesine bakar)."""
        phrases = self.channel_phrases()
        if not phrases:
            return None
        sw, sh = shot.size
        min_x, min_y = int(sw * TOAST_X), int(sh * TOAST_Y)
        hit = self.find_phrase(data, phrases, min_x, min_y, fuzzy=True)
        if hit:
            return hit
        # İkinci deneme: bölgeyi 2 kat büyütüp tekrar oku (küçük bildirim yazısı için)
        crop = ImageOps.grayscale(shot.crop((min_x, min_y, sw, sh)))
        resample = getattr(Image, "Resampling", Image).LANCZOS
        crop = crop.resize((crop.width * 2, crop.height * 2), resample)
        crop = ImageEnhance.Contrast(crop).enhance(1.6)
        data2 = pytesseract.image_to_data(
            crop, lang=self.app.ocr_lang, config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT
        )
        return self.find_phrase(data2, phrases, min_x, min_y, scale=2.0,
                                ox=min_x, oy=min_y, fuzzy=True)


class TicketEngine(Engine):
    key = "ticket"
    title = "Ticket Yanıt"

    def __init__(self, app):
        super().__init__(app)
        self.last_action = 0.0

    def loop(self, stop_event):
        cfg = self.app.cfg
        self.status("Aktif — sağ alt bölgede ticket bildirimi bekleniyor", "ok")
        self.log("Ticket bildirimi taraması başladı.")
        while not stop_event.is_set():
            try:
                if time.time() - self.last_action >= cfg.ticket_cooldown:
                    self.step(stop_event)
            except pyautogui.FailSafeException:
                raise
            except Exception as exc:
                self.status(f"İşlem hatası: {exc}", "err")
                self.log(f"İşlem hatası: {exc}")
            stop_event.wait(cfg.ticket_interval)

    def find_toast(self):
        shot = pyautogui.screenshot()
        width, height = shot.size
        left = int(width * 0.52)
        top = int(height * 0.38)
        crop = shot.crop((left, top, width, height))

        data = pytesseract.image_to_data(
            crop, lang=self.app.ocr_lang, config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT
        )
        candidates = []
        for i, raw in enumerate(data["text"]):
            word = re.sub(r"[^a-zA-ZçğıöşüÇĞİÖŞÜ]", "", raw or "").lower()
            if not word:
                continue
            if any(k in word for k in TICKET_WORDS):
                try:
                    conf = float(data["conf"][i])
                except (ValueError, TypeError):
                    conf = 0
                if conf < TICKET_MIN_CONFIDENCE:
                    continue
                x = left + data["left"][i] + data["width"][i] // 2
                y = top + data["top"][i] + data["height"][i] // 2
                if self.app.in_own_window(x, y):
                    continue
                candidates.append((conf, x, y, word))
        if not candidates:
            return None
        candidates.sort(reverse=True)
        _, x, y, word = candidates[0]
        return x, y, word

    def step(self, stop_event):
        cfg = self.app.cfg
        found = self.find_toast()
        if not found:
            return
        x, y, word = found
        reply = self.app.pick_reply(word)

        gate = self.app.gate
        if not gate.lock.acquire(timeout=0.5):
            return
        try:
            if time.time() - gate.last_any < GLOBAL_GAP:
                return
            self.status("Ticket bildirimi bulundu — tıklanıyor...", "warn")
            pyautogui.click(x, y)
            self.last_action = time.time()
            gate.last_any = time.time()
            if stop_event.wait(cfg.ticket_click_delay):
                return
            self.send_reply(stop_event, reply)
            self.last_action = time.time()
            gate.last_any = time.time()
        finally:
            gate.lock.release()

        self.status(f"Ticket açıldı ve '{reply}' mesajı gönderildi", "ok")
        self.detected(f"Ticket yanıtlandı ('{reply}' gönderildi).")
        self.app.play_reply_sound()

    def send_reply(self, stop_event=None, text=None):
        cfg = self.app.cfg
        text = text or cfg.reply_text

        def wait(seconds):
            if stop_event is not None:
                return stop_event.wait(seconds)
            time.sleep(seconds)
            return False

        sw, sh = pyautogui.size()
        pyautogui.click(int(sw * 0.62), int(sh * 0.94))
        if wait(0.4):
            return
        type_text(text)
        if wait(cfg.ticket_send_delay):
            return
        pyautogui.press("enter")


# --------------------------------------------------------------------------
# Arayüz yardımcıları
# --------------------------------------------------------------------------
def mk_label(parent, text="", size=10, bold=False, fg=None, bg=None, **kw):
    return tk.Label(
        parent, text=text, bg=bg or parent.cget("bg"), fg=fg or TEXT,
        font=("Segoe UI", size, "bold" if bold else "normal"), **kw
    )


def _rr(x1, y1, x2, y2, r):
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


def _is_ticket_text(text, conf):
    word = re.sub(r"[^a-zA-ZçğıöşüÇĞİÖŞÜ]", "", text).lower()
    return conf >= TICKET_MIN_CONFIDENCE and any(k in word for k in TICKET_WORDS)


def _play_beep():
    if winsound is None:
        return
    try:
        winsound.Beep(880, 120)
        winsound.Beep(1175, 160)
    except RuntimeError:
        pass


def _hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _mix(c1, c2, t):
    a, b = _hex_rgb(c1), _hex_rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class GradientBar(tk.Canvas):
    """Birden fazla rengi yumuşak geçişle gösteren ince renkli çubuk."""

    def __init__(self, parent, colors, height=5):
        super().__init__(parent, height=height, bg=parent.cget("bg"),
                         highlightthickness=0, bd=0)
        self._colors = list(colors)
        self._h = height
        self.bind("<Configure>", lambda _e: self._draw())

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 4)
        n = len(self._colors) - 1
        steps = min(w, 120)
        for i in range(steps):
            t = i / max(1, steps - 1)
            seg = min(int(t * n), n - 1)
            col = _mix(self._colors[seg], self._colors[seg + 1], t * n - seg)
            x0, x1 = int(w * i / steps), int(w * (i + 1) / steps) + 1
            self.create_rectangle(x0, 0, x1, self._h, fill=col, outline="")


class RoundedButton(tk.Canvas):
    """Yuvarlak köşeli buton. Hover'da gövde yükselir ve altında gölge çıkar."""

    def __init__(self, parent, text, command, color, size, padx, pady, bg):
        base, hover = PALETTE[color]
        self._font = tkfont.Font(family="Segoe UI", size=size, weight="bold")
        self._text = text
        self._cmd = command
        self._base, self._hover_col = base, hover
        self._ghost = (color == "ghost")
        self._enabled = True
        self._hovered = False
        self._radius = 10
        self._bw = self._font.measure(text) + padx * 2
        self._bh = self._font.metrics("linespace") + pady * 2 + 4
        super().__init__(parent, width=self._bw, height=self._bh, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self._draw()

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if "state" in kw:
            self._enabled = str(kw.pop("state")) != "disabled"
            tk.Canvas.configure(self, cursor="hand2" if self._enabled else "arrow")
            self._draw()
        if kw:
            tk.Canvas.configure(self, **kw)

    config = configure

    def _draw(self):
        self.delete("all")
        w, h, r = self._bw, self._bh, self._radius
        if not self._enabled:
            fill, fg = DIS_BG, DIS_FG
        else:
            fill = self._hover_col if self._hovered else self._base
            fg = TEXT if self._ghost else "white"
        if self._enabled and self._hovered:
            self.create_polygon(_rr(3, 4, w - 3, h - 1, r), smooth=True,
                                fill=SHADOW_COL, outline=SHADOW_COL)
            body = (1, 0, w - 1, h - 4)
        else:
            body = (1, 2, w - 1, h - 2)
        self.create_polygon(_rr(*body, r), smooth=True, fill=fill, outline=fill)
        self.create_text((body[0] + body[2]) // 2, (body[1] + body[3]) // 2,
                         text=self._text, fill=fg, font=self._font)

    def _on_enter(self, _e):
        if self._enabled:
            self._hovered = True
            self._draw()

    def _on_leave(self, _e):
        self._hovered = False
        self._draw()

    def _on_click(self, _e):
        if self._enabled and self._cmd:
            self._cmd()


def mk_button(parent, text, command, color="accent", size=10, padx=18, pady=10):
    return RoundedButton(parent, text, command, color, size, padx, pady,
                         parent.cget("bg"))


def mk_entry(parent, variable, width=10):
    return tk.Entry(
        parent, textvariable=variable, width=width, bg=INPUT, fg=TEXT,
        insertbackground=TEXT, relief="flat", font=("Segoe UI", 10),
        highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT
    )


def mk_card(parent, padx=18, pady=16, accent=None):
    """Kart. Renkli şerit, kartın içinde ayrı bir sütun olarak durur (kaymaz)."""
    if not accent:
        return tk.Frame(parent, bg=CARD, padx=padx, pady=pady)
    outer = tk.Frame(parent, bg=CARD)
    tk.Frame(outer, bg=accent, width=4).pack(side="left", fill="y")
    inner = tk.Frame(outer, bg=CARD, padx=padx, pady=pady)
    inner.pack(side="left", fill="both", expand=True)
    # pack/grid/place çağrıları dıştaki çerçeveye gitsin
    for name in ("pack", "pack_configure", "grid", "grid_configure", "place",
                 "place_configure", "pack_forget", "grid_forget", "place_forget"):
        setattr(inner, name, getattr(outer, name))
    return inner


def mk_check(parent, text, variable):
    return tk.Checkbutton(
        parent, text=text, variable=variable, bg=CARD, fg=TEXT2,
        activebackground=CARD, activeforeground=TEXT, selectcolor=INPUT,
        font=("Segoe UI", 10), highlightthickness=0, bd=0, anchor="w"
    )


def auto_wrap(label, container, pad=0):
    def _on(event):
        label.configure(wraplength=max(160, event.width - pad))
    container.bind("<Configure>", _on, add="+")


LOCKED_PAGES = ("gelen", "char", "ticket", "test")


UPDATE_STAGES = [
    (0, "Güncelleme paketi hazırlanıyor…"),
    (20, "Dosyalar doğrulanıyor…"),
    (45, "Gelen-Kayıtlar izleme modülü kuruluyor…"),
    (58, "Gelen-Kayıtlar sekmesi hazırlanıyor…"),
    (70, "Ayarlar yeni sürüme aktarılıyor…"),
    (82, "Türk isim / Booster uyarısı kuruluyor…"),
    (90, "Son kontroller yapılıyor…"),
]


# --------------------------------------------------------------------------
# Ana uygulama
# --------------------------------------------------------------------------
class App:
    def __init__(self, root, progress=None):
        self.root = root
        self._progress = progress or (lambda pct, text: None)
        self.cfg = Config()
        self._progress(10, "Ayarlar okunuyor…")
        load_state = self.cfg.load()
        if self.cfg.tesseract_path and os.path.isfile(self.cfg.tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = self.cfg.tesseract_path
        else:
            found = find_tesseract()
            if found:
                pytesseract.pytesseract.tesseract_cmd = found
                self.cfg.tesseract_path = found

        self._progress(30, "Tesseract kontrol ediliyor…")
        self.gate = ActionGate()
        self.events = queue.Queue()
        self.engines = {
            "char": CharacterEngine(self),
            "ticket": TicketEngine(self),
        }
        self.ocr_lang = "tur+eng"
        self.tess_version = "?"
        self.own_rects = []
        self.minimized_by_us = False
        self.hotkeys_ok = False
        self.popup = None
        self.last_result = None
        self.updating = False
        self.upd_progress = 0.0
        self._keep = []

        self.status_vars = {k: tk.StringVar(value="Hazır — başlatılmayı bekliyor")
                            for k in self.engines}
        self.count_vars = {k: tk.StringVar(value="0") for k in self.engines}
        self.last_vars = {k: tk.StringVar(value="—") for k in self.engines}
        self.status_labels = {k: [] for k in self.engines}
        self.start_btns = {k: [] for k in self.engines}
        self.stop_btns = {k: [] for k in self.engines}
        self.summary_var = tk.StringVar(value="● Modüller kapalı")
        self.home_last_var = tk.StringVar(value="Henüz analiz yapılmadı")
        self.pages = {}
        self.nav_buttons = {}
        self._page = None
        self._page_anim = False
        self._pending_page = None
        self.glow_x = -60
        self.count_tokens = {}
        self._live_running = False
        self._live_stop = None
        self._live_lock = threading.Lock()
        self._live_frame = None
        self._live_shown = None
        self._live_last = None
        self._ov = None
        self.tray = None
        self.status_dots = {}
        self.remote_update = None
        self._keep.extend([self.summary_var, self.home_last_var])
        self.test_full_var = self.new_var("bool", False)

        try:
            root.attributes("-alpha", 0.0)  # açılış belirme animasyonu
        except tk.TclError:
            pass
        self._progress(50, "Arayüz hazırlanıyor…")
        self.build_ui()
        self._progress(80, "Kısayollar kuruluyor…")
        self.setup_hotkeys()
        self._progress(92, "Son kontroller yapılıyor…")
        self.log(f"{APP_NAME} V{VERSION_TEXT} açıldı. Hazır.")
        if load_state == "ok":
            self.log("Kayıtlı ayarlar yüklendi.")
        elif load_state.startswith("error"):
            self.log("Ayar dosyası okunamadı, varsayılanlar kullanılıyor.")
        if not HAS_KEYBOARD:
            self.log("Uyarı: 'keyboard' paketi yok; F6/F7 kısayolları kapalı. "
                     "(py -m pip install keyboard)")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(100, self.pump)
        self.fade_in()
        self.animate_chrome()
        if self.cfg.update_check_on_start:
            self.check_updates(manual=False)
        if self.cfg.tray_mode:
            self.start_tray()

    # ------------------------- değişken yardımcıları ---------------------
    def new_var(self, kind, value):
        var = {"str": tk.StringVar, "bool": tk.BooleanVar}[kind](value=value)
        self._keep.append(var)
        return var

    def bind_number(self, var, attr, lo, hi):
        def cb(*_):
            try:
                value = float(var.get().replace(",", "."))
            except ValueError:
                return
            if lo <= value <= hi:
                setattr(self.cfg, attr, value)
        var.trace_add("write", cb)

    def num_row(self, parent, row, label, attr, lo, hi, width=10, as_int=False):
        cur = getattr(self.cfg, attr)
        var = self.new_var("str", str(int(cur) if as_int else cur))
        self.bind_number(var, attr, lo, hi)
        mk_label(parent, label, 10, False, TEXT2).grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 16))
        mk_entry(parent, var, width).grid(row=row, column=1, sticky="w")

    def text_row(self, parent, row, label, attr, width=44):
        var = self.new_var("str", getattr(self.cfg, attr))
        var.trace_add("write", lambda *_: setattr(self.cfg, attr, var.get()))
        mk_label(parent, label, 10, False, TEXT2).grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 16))
        mk_entry(parent, var, width).grid(row=row, column=1, sticky="we")

    def check_row(self, parent, row, text, attr, pady=(4, 0)):
        var = self.new_var("bool", getattr(self.cfg, attr))
        var.trace_add("write", lambda *_: setattr(self.cfg, attr, bool(var.get())))
        mk_check(parent, text, var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=pady)

    # ------------------------- arayüz kurulumu ---------------------------
    def build_ui(self):
        root = self.root
        root.title(f"{APP_NAME}_V{VERSION_TEXT}")
        root.geometry("1140x860")
        root.minsize(1020, 760)
        root.configure(bg=BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=INPUT, background=CARD2,
                        foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", INPUT)],
                  foreground=[("readonly", TEXT)], selectbackground=[("readonly", INPUT)])

        sidebar = tk.Frame(root, bg=SIDEBAR, width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo = tk.Frame(sidebar, bg=SIDEBAR, padx=22, pady=24)
        logo.pack(fill="x")
        mk_label(logo, "TURAN", 22, True, TEXT).pack(anchor="w")
        mk_label(logo, "OtoYardım", 15, True, ACCENT_H).pack(anchor="w")
        mk_label(logo, f"V{VERSION_TEXT}", 9, True, ACCENT2).pack(anchor="w", pady=(2, 0))
        self.glow = tk.Canvas(logo, height=3, bg=SIDEBAR, highlightthickness=0, bd=0)
        self.glow.pack(fill="x", pady=(12, 0))
        self.glow_rect = self.glow.create_rectangle(0, 0, 0, 0, fill=ACCENT, outline="")

        nav_items = [
            ("home", "⌂  Ana Sayfa"),
            ("gelen", "▣  Gelen-Kayıtlar"),
            ("char", "☑  Karakter Onay"),
            ("ticket", "✉  Ticket Yanıt"),
            ("test", "◎  Tarama Testi"),
            ("notes", "★  Yenilikler"),
            ("settings", "⚙  Ayarlar"),
            ("logs", "≡  Kayıtlar"),
        ]
        for key, text in nav_items:
            b = tk.Button(
                sidebar, text="   " + text, anchor="w", bg=SIDEBAR, fg=MUTED,
                activebackground=CARD2, activeforeground=TEXT, relief="flat",
                bd=0, font=("Segoe UI", 11, "bold"), padx=14, pady=11,
                cursor="hand2", highlightthickness=0,
                command=lambda k=key: self.nav_click(k)
            )
            self.nav_buttons[key] = b
            b.bind("<Enter>", lambda e, k=key: self.nav_hover(k, True))
            b.bind("<Leave>", lambda e, k=key: self.nav_hover(k, False))

        bottom = tk.Frame(sidebar, bg=SIDEBAR, padx=16, pady=16)
        bottom.pack(side="bottom", fill="x")
        dot_row = tk.Frame(bottom, bg=SIDEBAR)
        dot_row.pack(anchor="w", pady=(0, 10))
        self.summary_dot = tk.Canvas(dot_row, width=10, height=10, bg=SIDEBAR,
                                     highlightthickness=0)
        self.summary_dot.pack(side="left", padx=(0, 6))
        self.dot_id = self.summary_dot.create_oval(1, 1, 9, 9, fill=MUTED, outline="")
        self.summary_label = mk_label(dot_row, "", 9, True, MUTED,
                                      textvariable=self.summary_var, justify="left",
                                      wraplength=170)
        self.summary_label.pack(side="left")
        mk_button(bottom, "Ayarları Kaydet", self.save_settings_clicked, "ghost",
                  size=9, pady=8).pack(fill="x", pady=(0, 8))
        mk_button(bottom, "TÜMÜNÜ DURDUR (F7)", self.stop_all, "red",
                  size=9, pady=9).pack(fill="x")
        mk_label(bottom, f"{APP_NAME}  •  V{VERSION_TEXT}", 8, False, MUTED
                 ).pack(anchor="w", pady=(10, 0))

        self.content = tk.Frame(root, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

        for key in ("home", "gelen", "char", "ticket", "test", "notes", "settings",
                    "logs", "update"):
            self.pages[key] = tk.Frame(self.content, bg=BG, padx=30, pady=24)

        # Kayıt alanı diğer sayfalardan önce var olmalı (log çağrıları için)
        self.build_logs(self.pages["logs"])
        self.build_home(self.pages["home"])
        self.build_gelen(self.pages["gelen"])
        self.build_char(self.pages["char"])
        self.build_ticket(self.pages["ticket"])
        self.build_test(self.pages["test"])
        self.build_notes(self.pages["notes"])
        self.build_settings(self.pages["settings"])
        self.build_update(self.pages["update"])
        self.refresh_update_banner()
        self.show_page("home")
        self.refresh_states()

    # ------------------------- güncelleme kilidi -------------------------
    def is_updated(self):
        return self.cfg.applied_version == APP_VERSION

    def require_update(self, silent=False):
        """Güncellenmemişse uygulamayı kullandırmaz."""
        if self.is_updated():
            return True
        if not silent:
            messagebox.showwarning(
                "Güncelleme gerekli",
                f"Uygulamayı kullanmak için önce V{VERSION_TEXT} sürümüne güncellemelisin.\n\n"
                "Ana Sayfa'daki “UYGULAMAYI GÜNCELLE” butonuna bas.")
        self.show_page("home")
        return False

    def nav_click(self, key):
        if key in LOCKED_PAGES and not self.require_update():
            return
        self.show_page(key)

    def refresh_nav(self):
        """Yan menüyü yeniler. Gelen-Kayıtlar sekmesi sadece güncelleyince görünür."""
        for key, btn in self.nav_buttons.items():
            btn.pack_forget()
        for key, btn in self.nav_buttons.items():
            if key == "gelen" and not self.is_updated():
                continue
            btn.pack(fill="x", padx=10, pady=2)

    def show_page(self, name):
        if name in LOCKED_PAGES and not self.is_updated():
            name = "home"
        for key, btn in self.nav_buttons.items():
            if key == name:
                btn.configure(bg=ACCENT, fg="white")
            else:
                btn.configure(bg=SIDEBAR, fg=MUTED)
        if self._page_anim:
            self._pending_page = name
            return
        old = self._page
        if name == old:
            return
        self._page = name
        new = self.pages[name]
        if old is None:
            for page in self.pages.values():
                page.place_forget()
            new.place(relx=0, rely=0, relwidth=1, relheight=1)
            return
        order = list(self.pages)
        direction = 1 if order.index(name) > order.index(old) else -1
        self._page_anim = True
        self._slide_pages(self.pages[old], new, direction, 0)

    def _slide_pages(self, old_frame, new_frame, direction, step, steps=12):
        t = (step + 1) / steps
        e = 1 - (1 - t) ** 3  # ease-out
        try:
            old_frame.place(relx=-direction * e, rely=0, relwidth=1, relheight=1)
            new_frame.place(relx=direction * (1 - e), rely=0, relwidth=1, relheight=1)
            new_frame.lift()
        except tk.TclError:
            self._page_anim = False
            return
        if step + 1 < steps:
            self.root.after(16, self._slide_pages, old_frame, new_frame,
                            direction, step + 1, steps)
            return
        old_frame.place_forget()
        new_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._page_anim = False
        pending, self._pending_page = self._pending_page, None
        if pending and pending != self._page:
            self.show_page(pending)

    # ----------------------------- Ana Sayfa -----------------------------
    def build_home(self, p):
        hero = mk_card(p, 22, 22)
        hero.pack(fill="x")
        GradientBar(hero, [ACCENT, ACCENT2, ACCENT3], 6).place(x=0, y=0, relwidth=1)
        left = tk.Frame(hero, bg=CARD)
        left.pack(side="left", fill="x", expand=True)
        mk_label(left, "TuranOtoYardım", 26, True, TEXT).pack(anchor="w")
        mk_label(left, "Discord için akıllı yardımcı", 10, False, MUTED
                 ).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(hero, bg=CARD)
        right.pack(side="right")
        mk_label(right, f"V{VERSION_TEXT}", 12, True, ACCENT_H).pack(anchor="e")
        self.upd_label = mk_label(right, "", 9, True, MUTED)
        self.upd_label.pack(anchor="e", pady=(2, 0))
        slot = tk.Frame(right, bg=CARD)
        slot.pack(anchor="e", pady=(8, 0))
        self.upd_button = mk_button(slot, "⬇  UYGULAMAYI GÜNCELLE", self.on_update_click,
                                    "accent", 10, pady=9)
        self.notes_button = mk_button(slot, "Güncelleme notları",
                                      lambda: self.show_page("notes"),
                                      "ghost", 9, pady=7)
        self.upd_slot = slot

        intro = mk_card(p, 20, 16)
        intro.pack(fill="x", pady=(14, 12))
        mk_label(intro, "Bildirim kaçırmak artık sorun değil", 13, True, TEXT
                 ).pack(anchor="w")
        txt = mk_label(
            intro,
            "TuranOtoYardım ekranını senin yerine izler: Gelen-Kayıtlar bildirimi "
            "gelince üzerine tıklayıp kanala gider, karakter adını okuyup kendisi "
            "araştırır; ticket bildiriminde hazır yanıtını gönderir. Sana sadece "
            "\"Onaylayabilirsiniz\" ya da \"Reddet\" önerisini gösterir. "
            "Karar her zaman sende kalır.",
            10, False, SUBTEXT, justify="left")
        txt.pack(anchor="w", pady=(8, 0), fill="x")
        auto_wrap(txt, intro, 40)
        self.lock_note = mk_label(
            intro, "⚠  Uygulama kilitli: önce sağ üstteki “UYGULAMAYI GÜNCELLE” "
                   "butonuna bas. Güncellemeden Gelen-Kayıtlar, Karakter Onay, Ticket "
                   "ve Tarama Testi kullanılamaz.", 10, True, WARN, justify="left")
        auto_wrap(self.lock_note, intro, 40)

        feats = tk.Frame(p, bg=BG)
        feats.pack(fill="x", pady=(0, 12))
        features = [
            ("Gelen-Kayıtlar Takibi",
             "Sağ alttaki bildirim gelince tıklar ve direkt kanala gider.", ACCENT),
            ("Karakter Analizi",
             "Karakter adını okur, takipçi ve Los Angeles teması kontrolü yapar; Türk isimse "
             "Booster uyarısı verir.",
             ACCENT2),
            ("Ticket Yanıtı",
             "Ticket bildirimini bulur, tıklar ve hazır yanıtı gönderir.", ACCENT3),
            ("Güvenli Kontrol",
             "F6 başlat/durdur, F7 acil durdur. Fareyi sol üst köşeye götürmek de "
             "her şeyi durdurur.", GREEN),
        ]
        last = len(features) - 1
        for i, (title, desc, color) in enumerate(features):
            feats.grid_columnconfigure(i, weight=1, uniform="feat")
            c = mk_card(feats, 14, 14, accent=color)
            c.grid(row=0, column=i, sticky="nsew",
                   padx=(0 if i == 0 else 5, 0 if i == last else 5))
            mk_label(c, title, 11, True, ACCENT_H).pack(anchor="w")
            d = mk_label(c, desc, 9, False, SUBTEXT, justify="left")
            d.pack(anchor="w", pady=(6, 0), fill="x")
            auto_wrap(d, c, 36)

        actions = tk.Frame(p, bg=BG)
        actions.pack(fill="x", pady=(0, 12))
        mk_button(actions, "▶  HEPSİNİ BAŞLAT  (F6)",
                  lambda: self.start_engines(list(self.engines)),
                  "green", size=11, pady=12).pack(
            side="left", fill="x", expand=True, padx=(0, 6))
        mk_button(actions, "■  HEPSİNİ DURDUR  (F7)", self.stop_all,
                  "red", size=11, pady=12).pack(
            side="left", fill="x", expand=True, padx=(6, 0))

        status = mk_card(p, 20, 14)
        status.pack(fill="x")
        mk_label(status, "MODÜL DURUMU", 9, True, MUTED).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        status.grid_columnconfigure(1, weight=1)
        for r, key in enumerate(("char", "ticket"), start=1):
            mk_label(status, self.engines[key].title, 10, True, TEXT).grid(
                row=r, column=0, sticky="w", pady=4, padx=(0, 18))
            lbl = mk_label(status, "", 10, True, MUTED,
                           textvariable=self.status_vars[key], anchor="w")
            lbl.grid(row=r, column=1, sticky="w")
            self.status_labels[key].append(lbl)
            box = tk.Frame(status, bg=CARD)
            box.grid(row=r, column=2, sticky="e")
            mk_label(box, "Algılanan: ", 9, False, MUTED).pack(side="left")
            mk_label(box, "", 10, True, TEXT,
                     textvariable=self.count_vars[key]).pack(side="left")
        mk_label(status, "Son analiz", 10, True, TEXT).grid(
            row=3, column=0, sticky="w", pady=4, padx=(0, 18))
        self.home_last_label = mk_label(status, "", 10, True, MUTED,
                                        textvariable=self.home_last_var, anchor="w")
        self.home_last_label.grid(row=3, column=1, columnspan=2, sticky="w")

    # ---------------------- modül sayfaları (ortak) ----------------------
    def module_title(self, p, title, subtitle):
        mk_label(p, title, 20, True, TEXT).pack(anchor="w")
        sub = mk_label(p, subtitle, 10, False, MUTED, justify="left")
        sub.pack(anchor="w", pady=(2, 0), fill="x")
        auto_wrap(sub, p, 60)

    def module_status_card(self, parent, key):
        card = mk_card(parent, 20, 14, accent=ACCENT)
        card.pack(fill="x", pady=(14, 10))
        head = tk.Frame(card, bg=CARD)
        head.pack(anchor="w")
        dot = tk.Canvas(head, width=10, height=10, bg=CARD, highlightthickness=0)
        dot.pack(side="left", padx=(0, 6))
        oid = dot.create_oval(1, 1, 9, 9, fill=MUTED, outline="")
        self.status_dots.setdefault(key, []).append((dot, oid))
        mk_label(head, "SİSTEM DURUMU", 9, True, MUTED).pack(side="left")
        lbl = mk_label(card, "", 12, True, MUTED,
                       textvariable=self.status_vars[key], anchor="w",
                       justify="left")
        lbl.pack(anchor="w", pady=(4, 10), fill="x")
        self.status_labels[key].append(lbl)

        row = tk.Frame(card, bg=CARD)
        row.pack(fill="x")
        for text, var in (("ALGILANAN", self.count_vars[key]),
                          ("SON İŞLEM", self.last_vars[key])):
            box = tk.Frame(row, bg=CARD2, padx=14, pady=8)
            box.pack(side="left", padx=(0, 10))
            mk_label(box, text, 8, True, MUTED).pack(anchor="w")
            mk_label(box, "", 12, True, TEXT, textvariable=var).pack(
                anchor="w", pady=(2, 0))
        stop = mk_button(row, "■  DURDUR",
                         lambda k=key: self.engines[k].stop(), "red", 10, pady=10)
        stop.pack(side="right", padx=(8, 0))
        start = mk_button(row, "▶  BAŞLAT",
                          lambda k=key: self.start_engines([k]), "green", 10, pady=10)
        start.pack(side="right")
        self.start_btns[key].append(start)
        self.stop_btns[key].append(stop)

    # ---------------------------- Karakter Onay --------------------------
    def build_gelen(self, p):
        self.module_title(
            p, "Gelen-Kayıtlar",
            "Sağ alttaki Gelen-Kayıtlar bildirimi gelince otomatik tıklar, kanala gider "
            "ve karakter onay analizini yapar. Başlat'a basman yeterli.")
        self.module_status_card(p, "char")

        card = mk_card(p, 20, 14, accent=ACCENT2)
        card.pack(fill="x", pady=(0, 10))
        card.grid_columnconfigure(1, weight=1)
        mk_label(card, "BİLDİRİM İZLEME", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.check_row(card, 1, "Gelen-Kayıtlar bildirimini izle (gelince tıkla, kanala git)",
                       "channel_watch")
        self.text_row(card, 2, "Bildirimde aranacak ifadeler (virgülle)", "channel_phrases")
        note = mk_label(
            card, "Bildirim yalnızca ekranın sağ-alt bölgesinde aranır; soldaki kanal "
                  "listesindeki yazı bildirim sanılmaz. Okuma süresi ve analiz kuralları: "
                  "Karakter Onay > Kurallar & Ayarlar.",
            9, False, MUTED, justify="left")
        note.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        auto_wrap(note, card, 44)

        last = mk_card(p, 20, 14, accent=ACCENT3)
        last.pack(fill="x")
        mk_label(last, "SON KARAKTER ANALİZİ", 9, True, MUTED).pack(anchor="w")
        self.gelen_last_label = mk_label(last, "", 13, True, MUTED,
                                         textvariable=self.home_last_var,
                                         anchor="w", justify="left")
        self.gelen_last_label.pack(anchor="w", fill="x", pady=(6, 10))
        row = tk.Frame(last, bg=CARD)
        row.pack(anchor="w")
        mk_button(row, "Ayrıntılı sonuç", lambda: self.nav_click("char"), "ghost", 10,
                  pady=7).pack(side="left")
        mk_button(row, "Kuralları düzenle", self._open_char_rules, "ghost", 10,
                  pady=7).pack(side="left", padx=(8, 0))

    def _open_char_rules(self):
        if self.require_update():
            self.show_page("char")
            self.show_char_tab("rules")

    def build_char(self, p):
        self.module_title(
            p, "Karakter Onay",
            "Gelen-Kayıtlar bildirimini bulur, tıklayıp kanala gider, karakter adını "
            "okuyup araştırır ve sana öneriyi gösterir. Onay/ret tuşuna asla basmaz.")

        tabs = tk.Frame(p, bg=BG)
        tabs.pack(fill="x", pady=(12, 0))
        self.char_tab_btns = {}
        for key, text in (("main", "Durum & Sonuç"), ("rules", "Kurallar & Ayarlar")):
            b = tk.Button(
                tabs, text=text, relief="flat", bd=0, cursor="hand2",
                font=("Segoe UI", 10, "bold"), padx=16, pady=7,
                highlightthickness=0, command=lambda k=key: self.show_char_tab(k)
            )
            b.pack(side="left", padx=(0, 6))
            self.char_tab_btns[key] = b

        body = tk.Frame(p, bg=BG)
        body.pack(fill="both", expand=True)
        self.char_tabs = {"main": tk.Frame(body, bg=BG), "rules": tk.Frame(body, bg=BG)}
        self.build_char_main(self.char_tabs["main"])
        self.build_char_rules(self.char_tabs["rules"])
        self.show_char_tab("main")

    def show_char_tab(self, name):
        for frame in self.char_tabs.values():
            frame.pack_forget()
        self.char_tabs[name].pack(fill="both", expand=True)
        for key, b in self.char_tab_btns.items():
            if key == name:
                b.configure(bg=ACCENT, fg="white", activebackground=ACCENT_H,
                            activeforeground="white")
            else:
                b.configure(bg=CARD2, fg=MUTED, activebackground=GHOST_H,
                            activeforeground=TEXT)

    def build_char_main(self, parent):
        self.module_status_card(parent, "char")

        res = mk_card(parent, 20, 14, accent=ACCENT)
        res.pack(fill="x", pady=(0, 10))
        mk_label(res, "SON KARAKTER ANALİZİ", 9, True, MUTED).pack(anchor="w")
        self.res_headline = mk_label(res, "Henüz analiz yapılmadı", 16, True, MUTED,
                                     anchor="w", justify="left")
        self.res_headline.pack(anchor="w", fill="x", pady=(6, 4))
        self.res_detail = mk_label(res, "Bildirim gelince sonuç burada görünür.",
                                   10, False, SUBTEXT, justify="left", anchor="w")
        self.res_detail.pack(anchor="w", fill="x")
        auto_wrap(self.res_detail, res, 44)

        man = mk_card(parent, 20, 14)
        man.pack(fill="x")
        mk_label(man, "MANUEL ANALİZ", 9, True, MUTED).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        self.manual_var = self.new_var("str", "")
        mk_entry(man, self.manual_var, 30).grid(row=1, column=0, sticky="w",
                                                padx=(0, 10), ipady=4)
        mk_button(man, "Analiz Et", self.manual_analysis, "accent", 10,
                  pady=7).grid(row=1, column=1, padx=(0, 8))
        mk_button(man, "Ekrandan oku ve analiz et", self.analyze_screen_now,
                  "ghost", 10, pady=7).grid(row=1, column=2)

    def build_char_rules(self, parent):
        scan = mk_card(parent, 20, 14, accent=ACCENT)
        scan.pack(fill="x", pady=(14, 10))
        scan.grid_columnconfigure(1, weight=1)
        mk_label(scan, "TARAMA", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.num_row(scan, 1, "Kontrol aralığı (sn)  [0.8 – 60]", "char_interval", 0.8, 60)
        self.num_row(scan, 2, "Tıklama sonrası bekleme (sn)  [5 – 300]",
                     "char_cooldown", 5, 300, as_int=True)
        self.check_row(scan, 3, "Eşleşme bulununca mesajın üzerine otomatik tıkla",
                       "char_click", pady=(8, 0))

        rules = mk_card(parent, 20, 14, accent=ACCENT)
        rules.pack(fill="x")
        rules.grid_columnconfigure(1, weight=1)
        mk_label(rules, "ANALİZ KURALLARI", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.check_row(rules, 1, "Tıkladıktan sonra karakter adını oku ve analiz et",
                       "analysis_enabled")
        self.num_row(rules, 2, "Okuma öncesi bekleme (sn)  [1 – 15]", "analysis_delay", 1, 15)
        self.num_row(rules, 3, "Takipçi limiti  [1.000 – 100.000.000]",
                     "follower_limit", 1000, 100000000, width=14, as_int=True)
        self.check_row(rules, 4, "İnternette araştır (Vikipedi + arama sonuçları)",
                       "web_research")
        self.check_row(rules, 5, "İsim + soyisim birlikte olmalı (LA teması)",
                       "theme_two_words")
        self.check_row(rules, 6, "İsimde rakam olmamalı", "theme_no_digits")
        self.text_row(rules, 7, "Yasaklı kelimeler (virgülle)", "banned_words")
        self.text_row(rules, 8, "Ünlü isim listesi (virgülle)", "famous_names")
        self.check_row(rules, 9, "Türk isim bulunursa uyar: “Booster mı?” "
                                 "(Türk isim sadece Booster'a serbest)", "turkish_check")
        self.text_row(rules, 10, "Türk isim / soyisim listesi (virgülle)", "turkish_names")

    # ----------------------------- Ticket Yanıt --------------------------
    def build_ticket(self, p):
        self.module_title(
            p, "Ticket Yanıt",
            "Sağ alttaki ticket bildirimini bulur, tıklar, açılan kanalda mesaj "
            "kutusuna hazır yanıtı yazıp gönderir.")
        self.module_status_card(p, "ticket")

        card = mk_card(p, 20, 14, accent=ACCENT)
        card.pack(fill="x")
        card.grid_columnconfigure(1, weight=1)
        mk_label(card, "YANIT VE ZAMANLAMA", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        v_reply = self.new_var("str", self.cfg.reply_text)

        def reply_cb(*_):
            text = v_reply.get().strip()
            if text:
                self.cfg.reply_text = text
        v_reply.trace_add("write", reply_cb)
        mk_label(card, "Gönderilecek yanıt", 10, False, TEXT2).grid(
            row=1, column=0, sticky="w", pady=6, padx=(0, 16))
        mk_entry(card, v_reply, 26).grid(row=1, column=1, sticky="w")

        self.num_row(card, 2, "Kontrol aralığı (sn)  [0.5 – 30]", "ticket_interval", 0.5, 30)
        self.num_row(card, 3, "Yanıt sonrası bekleme (sn)  [5 – 300]",
                     "ticket_cooldown", 5, 300, as_int=True)
        self.num_row(card, 4, "Tıklama sonrası bekleme (sn)  [0.5 – 15]",
                     "ticket_click_delay", 0.5, 15)
        self.num_row(card, 5, "Gönderme gecikmesi (sn)  [0.2 – 10]",
                     "ticket_send_delay", 0.2, 10)

        mk_button(card, "Test: yanıtı yaz", self.test_reply, "ghost",
                  size=10, pady=8).grid(row=6, column=0, sticky="w", pady=(10, 0))
        note = mk_label(
            card,
            "Önce açık bir test ticket'ında dene; yanlış kanala yazmasın. Yanıtta "
            "Türkçe karakter kullanacaksan 'keyboard' paketi kurulu olmalı.",
            9, False, MUTED, justify="left")
        note.grid(row=7, column=0, columnspan=2, sticky="we", pady=(8, 0))
        auto_wrap(note, card, 44)
        self.build_rules(p)

    # --------------------------- animasyonlar -----------------------------
    def fade_in(self, step=0, steps=16):
        try:
            self.root.attributes("-alpha", min(1.0, (step + 1) / steps))
        except tk.TclError:
            return
        if step + 1 < steps:
            self.root.after(18, self.fade_in, step + 1, steps)

    def animate_chrome(self):
        """Başlık çizgisi ve durum noktası: modül çalışırken hareket eder."""
        active = any(e.running for e in self.engines.values())
        try:
            if active:
                width = max(self.glow.winfo_width(), 200)
                self.glow_x = self.glow_x + 4 if self.glow_x < width else -60
                self.glow.coords(self.glow_rect, self.glow_x, 0, self.glow_x + 60, 3)
                bright = (time.time() % 1.3) < 0.65
                self.summary_dot.itemconfig(self.dot_id, fill=OK if bright else GREEN)
            else:
                self.glow.coords(self.glow_rect, 0, 0, 0, 0)
                self.summary_dot.itemconfig(self.dot_id, fill=MUTED)
        except tk.TclError:
            return
        self.root.after(30 if active else 200, self.animate_chrome)

    def start_count(self, key, target):
        token = self.count_tokens.get(key, 0) + 1
        self.count_tokens[key] = token
        try:
            start = int(self.count_vars[key].get())
        except ValueError:
            start = 0
        self._count_step(key, start, target, token, 0)

    def _count_step(self, key, start, end, token, step, steps=10):
        if self.count_tokens.get(key) != token:
            return  # daha yeni bir sayım başladı
        value = round(start + (end - start) * (step + 1) / steps)
        self.count_vars[key].set(str(value))
        if step + 1 < steps:
            self.root.after(30, self._count_step, key, start, end, token, step + 1, steps)

    def play_reply_sound(self):
        play_sound_async(self.cfg.sound_ticket)

    def pick_reply(self, word):
        """Bulunan kelimeye göre kural yanıtını seçer; eşleşme yoksa genel yanıt."""
        found = normalize_text(word)
        for rule in self.cfg.reply_rules:
            keyword = normalize_text(str(rule.get("keyword", "")))
            text = str(rule.get("reply", "")).strip()
            if keyword and text and keyword in found:
                return text
        return self.cfg.reply_text

    def nav_hover(self, key, on):
        if key == self._page:
            return
        self.nav_buttons[key].configure(bg=CARD2 if on else SIDEBAR,
                                        fg=TEXT if on else MUTED)

    def build_rules(self, p):
        card = mk_card(p, 20, 14, accent=ACCENT)
        card.pack(fill="x", pady=(10, 0))
        mk_label(card, "ANAHTAR KELİME YANITLARI", 9, True, MUTED).pack(anchor="w")
        note = mk_label(card, "Bildirimdeki kelime anahtarı içeriyorsa o yanıt gönderilir. "
                              "Eşleşme yoksa genel yanıt kullanılır.",
                        9, False, MUTED, justify="left")
        note.pack(anchor="w", fill="x", pady=(4, 8))
        auto_wrap(note, card, 44)
        self.rules_box = tk.Frame(card, bg=CARD)
        self.rules_box.pack(fill="x")
        mk_button(card, "+  Kural ekle", self.add_rule, "ghost", 10,
                  pady=8).pack(anchor="w", pady=(10, 0))
        self.refresh_rules()

    def refresh_rules(self):
        for widget in self.rules_box.winfo_children():
            widget.destroy()
        for i, rule in enumerate(self.cfg.reply_rules):
            row = tk.Frame(self.rules_box, bg=CARD)
            row.pack(fill="x", pady=3)
            kv = self.new_var("str", str(rule.get("keyword", "")))
            rv = self.new_var("str", str(rule.get("reply", "")))
            kv.trace_add("write", lambda *_, idx=i, v=kv: self._set_rule(idx, "keyword", v.get()))
            rv.trace_add("write", lambda *_, idx=i, v=rv: self._set_rule(idx, "reply", v.get()))
            mk_label(row, "Kelime", 9, False, MUTED).pack(side="left")
            mk_entry(row, kv, 12).pack(side="left", padx=(6, 14), ipady=3)
            mk_label(row, "Yanıt", 9, False, MUTED).pack(side="left")
            mk_entry(row, rv, 26).pack(side="left", padx=(6, 14), ipady=3)
            mk_button(row, "Sil", lambda idx=i: self.delete_rule(idx), "red", 9,
                      pady=5).pack(side="left")

    def _set_rule(self, idx, field, value):
        if idx < len(self.cfg.reply_rules):
            self.cfg.reply_rules[idx][field] = value

    def add_rule(self):
        self.cfg.reply_rules.append({"keyword": "", "reply": ""})
        self.refresh_rules()

    def delete_rule(self, idx):
        if idx < len(self.cfg.reply_rules):
            del self.cfg.reply_rules[idx]
        self.refresh_rules()

    # ------------------------------ Tarama Testi -------------------------
    def build_test(self, p):
        self.module_title(
            p, "Tarama Testi",
            "Ekran taramasının ne gördüğünü gösterir: Tesseract çalışıyor mu, ticket ve "
            "karakter başvurusu metinleri okunuyor mu? Canlı testte ekran saniyede "
            "5 kez yakalanır ve kelimeler kutu içine alınır.")

        tess = mk_card(p, 20, 14, accent=ACCENT)
        tess.pack(fill="x", pady=(14, 10))
        mk_label(tess, "TESSERACT", 9, True, MUTED).pack(anchor="w")
        self.test_tess_var = self.new_var("str", "Henüz kontrol edilmedi")
        mk_label(tess, "", 11, True, SUBTEXT, textvariable=self.test_tess_var,
                 anchor="w", justify="left").pack(anchor="w", pady=(4, 8))
        mk_button(tess, "Tesseract'ı kontrol et", self.test_tesseract, "ghost",
                  10, pady=8).pack(anchor="w")

        scan = mk_card(p, 20, 14, accent=ACCENT)
        scan.pack(fill="x")
        mk_label(scan, "ÖNİZLEME", 9, True, MUTED).pack(anchor="w")
        self.test_canvas = tk.Canvas(scan, width=560, height=260, bg="#000000",
                                     highlightthickness=1, highlightbackground=BORDER)
        self.test_canvas.pack(anchor="w", pady=(8, 8))
        self.test_info_var = self.new_var("str", "Henüz tarama yapılmadı.")
        mk_label(scan, "", 10, False, SUBTEXT, textvariable=self.test_info_var,
                 anchor="w", justify="left").pack(anchor="w")
        mk_check(scan, "Tüm ekranı tara (karakter başvurusu için; daha yavaş)",
                 self.test_full_var).pack(anchor="w", pady=(10, 0))

        row = tk.Frame(scan, bg=CARD)
        row.pack(fill="x", pady=(10, 0))
        mk_button(row, "▶  Tek kare tara", self.test_single, "accent", 10,
                  pady=9).pack(side="left")
        self.test_start_btn = mk_button(row, "▶  Canlı test (5 kare/sn)",
                                        self.test_live_start, "green", 10, pady=9)
        self.test_start_btn.pack(side="left", padx=(10, 0))
        self.test_stop_btn = mk_button(row, "■  Canlı testi durdur",
                                       self.test_live_stop, "red", 10, pady=9)
        self.test_stop_btn.pack(side="left", padx=(10, 0))
        self.test_stop_btn.configure(state="disabled")

        res = mk_card(p, 20, 14, accent=ACCENT)
        res.pack(fill="both", expand=True, pady=(10, 0))
        mk_label(res, "BULUNAN KELİMELER", 9, True, MUTED).pack(anchor="w")
        self.test_list = tk.Text(res, height=7, bg=INPUT, fg=TEXT, relief="flat",
                                 font=("Consolas", 10), highlightthickness=0,
                                 wrap="none", state="disabled")
        self.test_list.pack(fill="both", expand=True, pady=(6, 0))
        self.test_list.tag_configure("ok", foreground=OK)
        self.test_list.tag_configure("low", foreground=ERR)

    def test_tesseract(self):
        if self.ensure_tesseract():
            self.test_tess_var.set(f"Sürüm {self.tess_version}   •   OCR dili: {self.ocr_lang}")
        else:
            self.test_tess_var.set("Tesseract bulunamadı — Ayarlar sayfasından yolu kontrol et")

    def capture_analysis(self, full):
        """Ekranı yakalar, OCR yapar. Ticket kelimeleri sağ-alt bölgede aranır."""
        t0 = time.time()
        shot = pyautogui.screenshot()
        t1 = time.time()
        width, height = shot.size
        rl, rt = int(width * 0.52), int(height * 0.38)
        if full:
            origin, crop = (0, 0), shot
        else:
            origin, crop = (rl, rt), shot.crop((rl, rt, width, height))
        data = pytesseract.image_to_data(
            crop, lang=self.ocr_lang, config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT)
        t2 = time.time()

        words, ticket = [], []
        for i, raw in enumerate(data["text"]):
            text = (raw or "").strip()
            if not text:
                continue
            try:
                conf = float(data["conf"][i])
            except (ValueError, TypeError):
                conf = -1.0
            x, y = int(data["left"][i]), int(data["top"][i])
            w, h = int(data["width"][i]), int(data["height"][i])
            words.append((text, conf, (x, y, w, h)))
            cx, cy = origin[0] + x + w // 2, origin[1] + y + h // 2
            if cx >= rl and cy >= rt and _is_ticket_text(text, conf):
                ticket.append(text)

        eng = self.engines["char"]
        char = eng.find_target(data)
        chan = None
        phrases = eng.channel_phrases()
        if self.cfg.channel_watch and phrases:
            chan = eng.find_phrase(data, phrases, min_x=rl, min_y=rt,
                                   ox=origin[0], oy=origin[1], fuzzy=True)
        return {
            "crop": crop, "words": words, "ticket": ticket,
            "char": char[2] if char else None,
            "channel": chan[2] if chan else None,
            "cap_ms": (t1 - t0) * 1000, "ocr_ms": (t2 - t1) * 1000,
            "ts": t2, "ok": True,
        }

    def _info_text(self, frame, fps=None):
        text = f"Yakalama {frame['cap_ms']:.0f} ms  •  OCR {frame['ocr_ms']:.0f} ms"
        if fps:
            text += f"  •  ~{fps:.1f} kare/sn"
        return text

    def draw_frame(self, canvas, frame, w, h):
        crop = frame["crop"]
        scale = min(w / crop.width, h / crop.height)
        img = crop.resize((max(1, int(crop.width * scale)), max(1, int(crop.height * scale))),
                          getattr(Image, "Resampling", Image).LANCZOS)
        photo = ImageTk.PhotoImage(img)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=photo)
        canvas.photo = photo  # referansı tut, yoksa görüntü silinir
        for text, conf, (x, y, bw, bh) in frame["words"]:
            if conf < 0:
                continue
            if _is_ticket_text(text, conf):
                color = OK
            elif conf < TICKET_MIN_CONFIDENCE:
                color = ERR
            else:
                color = ACCENT_H
            canvas.create_rectangle(x * scale, y * scale, (x + bw) * scale,
                                    (y + bh) * scale, outline=color, width=2)

    def fill_test_list(self, frame):
        box = self.test_list
        box.configure(state="normal")
        box.delete("1.0", "end")
        if not frame["words"]:
            box.insert("end", "Hiç kelime okunamadı.\n")
        for text, conf, _ in sorted(frame["words"], key=lambda w: -w[1]):
            cs = "-" if conf < 0 else f"{conf:.0f}"
            if _is_ticket_text(text, conf):
                tag, suffix = "ok", "   ✓ ticket"
            elif 0 <= conf < TICKET_MIN_CONFIDENCE:
                tag, suffix = "low", "   düşük güven"
            else:
                tag, suffix = None, ""
            line = f"{text:<18} {cs:>4}{suffix}\n"
            if tag:
                box.insert("end", line, tag)
            else:
                box.insert("end", line)
        box.configure(state="disabled")

    def show_frame(self, frame, fps=None):
        if not frame.get("ok"):
            msg = f"Hata: {frame.get('error', '?')}"
            self.test_info_var.set(msg)
            if self._ov is not None:
                self._ov_info.configure(text=msg, fg=ERR)
            return
        info = self._info_text(frame, fps)
        self.test_info_var.set(info)
        self.draw_frame(self.test_canvas, frame, 560, 260)
        self.fill_test_list(frame)
        if self._ov is not None:
            self._ov_info.configure(text=info, fg=MUTED)
            self.draw_frame(self._ov_canvas, frame, OV_W, OV_H)
            if frame["ticket"] or frame["char"] or frame.get("channel"):
                parts = []
                if frame["ticket"]:
                    parts.append("TİCKET: " + ", ".join(frame["ticket"][:3]))
                if frame.get("channel"):
                    parts.append("GELEN-KAYITLAR BİLDİRİMİ")
                if frame["char"]:
                    parts.append("KARAKTER BAŞVURUSU")
                self._ov_badge.configure(text="✓ " + "  •  ".join(parts), fg=OK)
            else:
                self._ov_badge.configure(text="Aranıyor…", fg=MUTED)

    def test_single(self):
        if not self.require_update():
            return
        if not self.ensure_tesseract():
            return
        self.test_info_var.set("3 saniye sonra taranacak; pencere küçülüyor…")
        self.minimize_window()
        self.root.after(3000, self._test_single_capture)

    def _test_single_capture(self):
        try:
            frame = self.capture_analysis(bool(self.test_full_var.get()))
            self.show_frame(frame)
        except Exception as exc:
            self.test_info_var.set(f"Tarama hatası: {exc}")
        finally:
            self.root.deiconify()
            self.root.lift()

    def _open_overlay(self):
        win = tk.Toplevel(self.root)
        win.title("Canlı tarama")
        win.configure(bg=BG)
        win.resizable(False, False)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass
        head = tk.Frame(win, bg=BG, padx=12, pady=10)
        head.pack(fill="x")
        self._ov_info = mk_label(head, "Başlatılıyor…", 9, True, MUTED)
        self._ov_info.pack(side="left")
        self._ov_badge = mk_label(head, "", 10, True, MUTED)
        self._ov_badge.pack(side="right")
        self._ov_canvas = tk.Canvas(win, width=OV_W, height=OV_H, bg="#000000",
                                    highlightthickness=0)
        self._ov_canvas.pack(padx=12)
        foot = tk.Frame(win, bg=BG, padx=12, pady=10)
        foot.pack(fill="x")
        mk_button(foot, "■  Durdur", self.test_live_stop, "red", 10, pady=8).pack(side="right")
        win.protocol("WM_DELETE_WINDOW", self.test_live_stop)
        win.geometry("+20+20")
        self._ov = win

    def test_live_start(self):
        if not self.require_update():
            return
        if self._live_running:
            return
        if not self.ensure_tesseract():
            return
        self._live_running = True
        self._live_stop = threading.Event()
        self._live_lock = threading.Lock()
        self._live_frame = None
        self._live_shown = None
        self._live_last = None
        full = bool(self.test_full_var.get())  # Tk değişkeni thread'de okunmaz
        self._open_overlay()
        threading.Thread(target=self._live_worker, args=(self._live_stop, full),
                         daemon=True).start()
        self.test_info_var.set("Canlı test çalışıyor…")
        self.refresh_test_buttons()
        self.root.after(120, self._live_pump)

    def _live_worker(self, stop, full):
        interval = 1.0 / TEST_FPS
        while not stop.is_set():
            t0 = time.time()
            try:
                frame = self.capture_analysis(full)
            except Exception as exc:
                frame = {"ok": False, "error": str(exc), "ts": time.time()}
            with self._live_lock:
                self._live_frame = frame
            stop.wait(max(0.0, interval - (time.time() - t0)))

    def _live_pump(self):
        if not self._live_running:
            return
        try:
            with self._live_lock:
                frame = self._live_frame
            if frame is not None and frame is not self._live_shown:
                self._live_shown = frame
                fps = 0.0
                if self._live_last and frame.get("ts", 0) > self._live_last:
                    fps = 1.0 / (frame["ts"] - self._live_last)
                self._live_last = frame.get("ts")
                self.show_frame(frame, fps)
            self.root.after(120, self._live_pump)
        except tk.TclError:
            pass

    def test_live_stop(self):
        if not self._live_running and self._ov is None:
            return
        self._live_running = False
        if self._live_stop is not None:
            self._live_stop.set()
        ov, self._ov = self._ov, None
        if ov is not None:
            try:
                ov.destroy()
            except tk.TclError:
                pass
        self.test_info_var.set("Canlı test durduruldu.")
        self.refresh_test_buttons()

    def refresh_test_buttons(self):
        running = self._live_running
        self.test_start_btn.configure(state="disabled" if running else "normal")
        self.test_stop_btn.configure(state="normal" if running else "disabled")

    # ------------------------------ Yenilikler ---------------------------
    def build_notes(self, p):
        mk_label(p, "Yenilikler", 20, True, TEXT).pack(anchor="w")
        mk_label(p, "Sürüm geçmişi ve güncelleme notları", 10, False, MUTED
                 ).pack(anchor="w", pady=(2, 0))
        card = mk_card(p, 14, 14, accent=ACCENT)
        card.pack(fill="both", expand=True, pady=(14, 0))
        self.notes_text = self.make_notes_text(card)
        self.fill_notes(self.notes_text, CHANGELOG)

    def make_notes_text(self, parent):
        t = tk.Text(
            parent, bg=CARD, fg=TEXT, relief="flat", wrap="word", bd=0,
            font=("Segoe UI", 10), highlightthickness=0, padx=8, pady=6,
            cursor="arrow"
        )
        scroll = tk.Scrollbar(parent, command=t.yview)
        t.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        t.tag_configure("h1", font=("Segoe UI", 13, "bold"), foreground=ACCENT_H,
                        spacing1=6)
        t.tag_configure("date", font=("Segoe UI", 9), foreground=MUTED, spacing3=4)
        t.tag_configure("li", font=("Segoe UI", 10), foreground=TEXT, lmargin1=10,
                        lmargin2=28, spacing3=3)
        return t

    def fill_notes(self, widget, entries):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for e in entries:
            ver = e["version"] + (f" {e['stage']}" if e.get("stage") else "")
            widget.insert("end", f"V{ver}  —  {e['title']}\n", "h1")
            widget.insert("end", f"{e['date']}\n", "date")
            for note in e["notes"]:
                widget.insert("end", f"•  {note}\n", "li")
            widget.insert("end", "\n")
        widget.configure(state="disabled")

    # ------------------------------ Güncelleme ---------------------------
    def build_update(self, p):
        self.upd_title = self.new_var("str", "")
        self.upd_stage = self.new_var("str", "")
        self.upd_percent = self.new_var("str", "%0")
        mk_label(p, "", 22, True, TEXT, textvariable=self.upd_title).pack(anchor="w")

        self.upd_progress_frame = tk.Frame(p, bg=BG)
        mk_label(self.upd_progress_frame, "", 11, False, SUBTEXT,
                 textvariable=self.upd_stage).pack(anchor="w", pady=(18, 10))
        self.upd_canvas = tk.Canvas(self.upd_progress_frame, height=18, bg=BG,
                                    highlightthickness=0)
        self.upd_canvas.pack(fill="x")
        mk_label(self.upd_progress_frame, "", 28, True, ACCENT_H,
                 textvariable=self.upd_percent).pack(anchor="center", pady=(18, 0))

        self.upd_done_frame = tk.Frame(p, bg=BG)
        mk_label(self.upd_done_frame, "Bu sürümle gelen yenilikler:", 11, True,
                 SUBTEXT).pack(anchor="w", pady=(14, 8))
        card = mk_card(self.upd_done_frame, 14, 14, accent=GREEN)
        card.pack(fill="both", expand=True)
        self.upd_notes = self.make_notes_text(card)
        mk_button(self.upd_done_frame, "Başlayalım  →",
                  lambda: self.show_page("home"), "green", 11, pady=11
                  ).pack(fill="x", pady=(12, 0))

    def refresh_update_banner(self):
        self.upd_button.pack_forget()
        self.notes_button.pack_forget()
        self.refresh_nav()
        if self.is_updated():
            self.lock_note.pack_forget()
        else:
            self.lock_note.pack(anchor="w", fill="x", pady=(10, 0))
        if self.remote_update:
            self.upd_label.configure(
                text=f"Yeni sürüm hazır: V{self.remote_update['version']}", fg=WARN)
            self.upd_button.pack()
        elif self.cfg.applied_version != APP_VERSION:
            self.upd_label.configure(text=f"Güncelleme gerekli: V{VERSION_TEXT}", fg=WARN)
            self.upd_button.pack()
        else:
            self.upd_label.configure(text="✔  Uygulama güncel", fg=OK)
            self.notes_button.pack()

    def on_update_click(self):
        if self.remote_update:
            webbrowser.open(self.remote_update["url"])
        else:
            self.start_update()

    def check_updates_clicked(self):
        self.check_updates(manual=True)

    def check_updates(self, manual=False):
        url = self.cfg.update_url.strip()
        if not url:
            self.update_status_var.set("Güncelleme adresi ayarlanmadı.")
            if manual:
                self.log("Güncelleme adresi boş. Ayarlar > Güncelleme bölümüne gir.")
            return
        if not url.startswith("https://"):
            self.update_status_var.set("Adres https:// ile başlamalı.")
            return
        self.update_status_var.set("Kontrol ediliyor…")
        threading.Thread(target=self._update_worker, args=(url,), daemon=True).start()

    def _update_worker(self, url):
        try:
            data = json.loads(http_get(url, timeout=8))
            version = str(data.get("version", "")).strip()
            link = str(data.get("url", "")).strip()
            notes = str(data.get("notes", "")).strip()
            if not version or not link.startswith("https://"):
                raise ValueError("sürüm bilgisi eksik")
            newer = parse_version(version) > parse_version(APP_VERSION)
            info = {"version": version, "url": link, "notes": notes} if newer else None
            self.events.put(("update", info))
        except Exception as exc:
            self.events.put(("update_err", str(exc)))

    def start_update(self):
        if self.updating:
            return
        self.updating = True
        self.upd_progress = 0.0
        self.upd_done_frame.pack_forget()
        self.upd_progress_frame.pack(fill="x")
        self.upd_title.set(f"V{VERSION_TEXT} güncelleniyor…")
        self.upd_percent.set("%0")
        self.show_page("update")
        self.root.after(80, self.tick_update)

    def draw_progress(self):
        c = self.upd_canvas
        c.delete("all")
        w = max(c.winfo_width(), 200)
        h = 18
        c.create_rectangle(0, 0, w, h, fill=CARD2, outline="")
        fill_w = int(w * self.upd_progress / 100)
        c.create_rectangle(0, 0, fill_w, h, fill=ACCENT, outline="")
        if fill_w > 6:
            c.create_rectangle(max(0, fill_w - 40), 0, fill_w, h, fill=ACCENT_H, outline="")

    def tick_update(self):
        self.upd_progress = min(100.0, self.upd_progress + random.uniform(0.6, 2.0))
        p = self.upd_progress
        self.upd_stage.set([t for th, t in UPDATE_STAGES if p >= th][-1])
        self.upd_percent.set(f"%{int(p)}")
        self.draw_progress()
        if p >= 100:
            self.root.after(500, self.finish_update)
        else:
            self.root.after(45, self.tick_update)

    def finish_update(self):
        self.cfg.applied_version = APP_VERSION
        self.save_settings(silent=True)
        self.fill_notes(self.upd_notes, CHANGELOG[:1])
        self.upd_progress_frame.pack_forget()
        self.upd_done_frame.pack(fill="both", expand=True)
        self.upd_title.set(f"Güncelleme tamamlandı  ✔  V{VERSION_TEXT}")
        self.updating = False
        self.refresh_update_banner()
        self.log(f"Uygulama V{VERSION_TEXT} sürümüne güncellendi.")

    # ------------------------------ Ayarlar ------------------------------
    def build_settings(self, p):
        mk_label(p, "Ayarlar", 20, True, TEXT).pack(anchor="w")
        mk_label(p, "Genel ayarlar ve sistem kontrolleri", 10, False, MUTED
                 ).pack(anchor="w", pady=(2, 0))

        card = mk_card(p, 20, 14, accent=ACCENT)
        card.pack(fill="x", pady=(14, 10))
        card.grid_columnconfigure(0, weight=1)
        mk_label(card, "TESSERACT OCR", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.tess_var = self.new_var("str", pytesseract.pytesseract.tesseract_cmd)
        mk_entry(card, self.tess_var, 52).grid(row=1, column=0, sticky="we",
                                               padx=(0, 10), ipady=3)
        mk_button(card, "Uygula ve Test Et", self.apply_tesseract, "accent",
                  size=10, pady=7).grid(row=1, column=1)
        mk_button(card, "Otomatik bul", self.auto_find_tesseract, "ghost",
                  size=10, pady=7).grid(row=2, column=1, sticky="w", pady=(8, 0))

        card2 = mk_card(p, 20, 14, accent=ACCENT)
        card2.pack(fill="x", pady=(0, 10))
        mk_label(card2, "GENEL", 9, True, MUTED).pack(anchor="w", pady=(0, 6))
        v_min = self.new_var("bool", self.cfg.minimize_on_start)
        v_min.trace_add("write", lambda *_: setattr(
            self.cfg, "minimize_on_start", bool(v_min.get())))
        mk_check(card2, "Başlatınca pencereyi küçült (önerilir; bot kendi "
                        "penceresini okumasın)", v_min).pack(anchor="w")
        v_tray = self.new_var("bool", self.cfg.tray_mode)

        def on_tray(*_):
            self.cfg.tray_mode = bool(v_tray.get())
            if self.cfg.tray_mode:
                if not self.start_tray():
                    self.log("Sistem tepsisi için 'pystray' paketi gerekli "
                             "(py -m pip install pystray).")
                    v_tray.set(False)
                    self.cfg.tray_mode = False
            else:
                self.stop_tray()
        v_tray.trace_add("write", on_tray)
        mk_check(card2, "Pencere küçülünce sistem tepsisine gönder (pystray gerekli)",
                 v_tray).pack(anchor="w", pady=(6, 0))
        trow = tk.Frame(card2, bg=CARD)
        trow.pack(anchor="w", pady=(12, 0))
        mk_label(trow, "Tema", 10, False, TEXT2).pack(side="left", padx=(0, 12))
        v_theme = self.new_var("str", self.cfg.theme if self.cfg.theme in THEMES else "Canlı")
        v_theme.trace_add("write", lambda *_: setattr(self.cfg, "theme", v_theme.get()))
        ttk.Combobox(trow, textvariable=v_theme, values=THEME_NAMES, state="readonly",
                     width=14).pack(side="left")
        mk_button(trow, "Uygula (yeniden başlat)", self.restart_app, "ghost", 9,
                  pady=5).pack(side="left", padx=(10, 0))
        self.hotkey_label = mk_label(card2, "", 10, False, TEXT2, justify="left")
        self.hotkey_label.pack(anchor="w", pady=(10, 0))
        mk_label(card2, "Acil durdurma: fareyi ekranın sol üst köşesine götür.",
                 10, False, TEXT2).pack(anchor="w", pady=(6, 0))

        card_u = mk_card(p, 20, 14, accent=ACCENT)
        card_u.pack(fill="x", pady=(0, 10))
        card_u.grid_columnconfigure(0, weight=1)
        mk_label(card_u, "GÜNCELLEME", 9, True, MUTED).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.text_row(card_u, 1, "Sürüm adresi (https, JSON)", "update_url", width=52)
        self.check_row(card_u, 2, "Açılışta güncelleme kontrolü yap", "update_check_on_start")
        self.update_status_var = self.new_var("str", "Henüz kontrol edilmedi")
        mk_label(card_u, "", 10, False, SUBTEXT, textvariable=self.update_status_var,
                 anchor="w", justify="left").grid(row=3, column=0, sticky="w", pady=(8, 0))
        mk_button(card_u, "Şimdi kontrol et", self.check_updates_clicked, "ghost", 10,
                  pady=7).grid(row=3, column=1, sticky="e", pady=(8, 0))

        card_s = mk_card(p, 20, 14, accent=ACCENT)
        card_s.pack(fill="x", pady=(0, 10))
        card_s.grid_columnconfigure(1, weight=1)
        mk_label(card_s, "SES BİLDİRİMLERİ", 9, True, MUTED).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        self.sound_row(card_s, 1, "Ticket yanıtı sesi", "sound_ticket")
        self.sound_row(card_s, 2, "Karakter analizi sesi", "sound_char")

        card3 = mk_card(p, 20, 14, accent=GREEN)
        card3.pack(fill="x")
        mk_label(card3, "AYARLARI KAYDET", 9, True, MUTED).pack(anchor="w")
        path_label = mk_label(card3, f"Dosya: {SETTINGS_PATH}", 9, False, SUBTEXT,
                              justify="left")
        path_label.pack(anchor="w", fill="x", pady=(6, 10))
        auto_wrap(path_label, card3, 44)
        mk_button(card3, "💾  Ayarları Kaydet", self.save_settings_clicked, "green",
                  size=11, pady=10).pack(anchor="w")

    def sound_row(self, parent, row, label, attr):
        var = self.new_var("str", getattr(self.cfg, attr))
        var.trace_add("write", lambda *_: setattr(self.cfg, attr, var.get()))
        mk_label(parent, label, 10, False, TEXT2).grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 16))
        ttk.Combobox(parent, textvariable=var, values=list(SOUND_PRESETS),
                     state="readonly", width=18).grid(row=row, column=1, sticky="w")
        mk_button(parent, "Dinle", lambda: play_sound_async(var.get()), "ghost", 9,
                  pady=5).grid(row=row, column=2, padx=(10, 0))

    def auto_find_tesseract(self):
        path = find_tesseract()
        if not path:
            messagebox.showwarning(
                "Tesseract bulunamadı",
                "Standart konumlarda ve PATH içinde tesseract.exe bulunamadı.\n"
                "Yolu elle girip 'Uygula ve Test Et' de.")
            return
        self.tess_var.set(path)
        self.apply_tesseract()

    def save_settings(self, silent=False):
        try:
            self.cfg.save()
            if not silent:
                self.log("Ayarlar kaydedildi.")
            return True
        except Exception as exc:
            self.log(f"Ayarlar kaydedilemedi: {exc}")
            if not silent:
                messagebox.showerror("Ayarlar", f"Ayarlar kaydedilemedi:\n{exc}")
            return False

    def restart_app(self):
        """Ayarları kaydedip uygulamayı yeniden açar (tema değişikliği için)."""
        if not self.save_settings(silent=True):
            return
        try:
            if getattr(sys, "frozen", False):
                cmd = [sys.executable] + sys.argv[1:]
            else:
                cmd = [sys.executable, os.path.abspath(sys.argv[0])] + sys.argv[1:]
            subprocess.Popen(cmd)
        except Exception as exc:
            messagebox.showerror("Yeniden başlat", f"Uygulama yeniden açılamadı:\n{exc}")
            return
        self.close()

    def save_settings_clicked(self):
        if self.save_settings():
            messagebox.showinfo("Ayarlar", "Ayarlar kaydedildi ✔")

    # ------------------------------ Kayıtlar -----------------------------
    def build_logs(self, p):
        top = tk.Frame(p, bg=BG)
        top.pack(fill="x")
        mk_label(top, "Kayıtlar", 20, True, TEXT).pack(side="left")
        mk_button(top, "Temizle", self.clear_logs, "ghost", size=9, pady=6
                  ).pack(side="right")
        frame = mk_card(p, 12, 12, accent=ACCENT)
        frame.pack(fill="both", expand=True, pady=(14, 0))
        self.log_text = tk.Text(
            frame, bg=INPUT, fg=LOGFG, insertbackground=TEXT,
            relief="flat", wrap="word", font=("Consolas", 10),
            state="disabled", highlightthickness=0
        )
        scroll = tk.Scrollbar(frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

    def log(self, message):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{stamp}] {message}\n")
        lines = int(self.log_text.index("end-1c").split(".")[0])
        if lines > 600:
            self.log_text.delete("1.0", f"{lines - 500}.0")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_logs(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # ------------------------- durum / kontrol ---------------------------
    def set_status(self, key, text, level="info"):
        self.status_vars[key].set(text)
        color = LEVEL_COLORS.get(level, TEXT)
        for lbl in self.status_labels[key]:
            lbl.configure(fg=color)
        for dot, oid in self.status_dots.get(key, []):
            dot.itemconfig(oid, fill=LEVEL_COLORS.get(level, MUTED))

    def refresh_states(self):
        active = [e for e in self.engines.values() if e.running]
        for key, eng in self.engines.items():
            for b in self.start_btns[key]:
                b.configure(state="disabled" if eng.running else "normal")
            for b in self.stop_btns[key]:
                b.configure(state="normal" if eng.running else "disabled")
        if active:
            names = ", ".join(e.title for e in active)
            self.summary_var.set(f"● Aktif: {names}")
            self.summary_label.configure(fg=OK)
        else:
            self.summary_var.set("● Modüller kapalı")
            self.summary_label.configure(fg=MUTED)
            if self.minimized_by_us:
                self.minimized_by_us = False
                self.root.deiconify()
                self.root.lift()
        self.hotkey_label.configure(
            text="Kısayollar: F6 = başlat/durdur, F7 = acil durdur  ("
                 + ("aktif" if self.hotkeys_ok else "KAPALI — keyboard paketi gerekli")
                 + ")")

    def ensure_tesseract(self):
        try:
            self.tess_version = str(pytesseract.get_tesseract_version())
        except Exception as exc:
            self.root.deiconify()
            messagebox.showerror(
                "Tesseract bulunamadı",
                "Tesseract açılamadı. Ayarlar sayfasından yolu kontrol et:\n"
                + str(pytesseract.pytesseract.tesseract_cmd)
                + "\n\nHata: " + str(exc)
            )
            self.show_page("settings")
            return False
        try:
            langs = set(pytesseract.get_languages(config=""))
        except Exception:
            langs = {"tur", "eng"}
        wanted = [l for l in ("tur", "eng") if l in langs]
        if "tur" not in langs:
            self.log("Uyarı: Tesseract'ta 'tur' dil verisi yok; yalnızca İngilizce "
                     "ile taranacak (doğruluk düşebilir).")
        self.ocr_lang = "+".join(wanted) if wanted else (sorted(langs)[0] if langs else "eng")
        return True

    def apply_tesseract(self):
        path = self.tess_var.get().strip().strip('"')
        if path:
            pytesseract.pytesseract.tesseract_cmd = path
            self.cfg.tesseract_path = path
        if self.ensure_tesseract():
            messagebox.showinfo(
                "Tesseract hazır",
                f"Sürüm: {self.tess_version}\nOCR dili: {self.ocr_lang}")

    def start_engines(self, keys):
        if not self.require_update():
            return
        if not self.ensure_tesseract():
            return
        started = False
        for key in keys:
            eng = self.engines[key]
            if not eng.running:
                eng.start()
                started = True
        if started and self.cfg.minimize_on_start and self.root.state() == "normal":
            self.minimize_window()
            self.minimized_by_us = True
        self.refresh_states()

    def stop_all(self):
        self.test_live_stop()
        for eng in self.engines.values():
            eng.stop()
        self.refresh_states()

    def toggle_all(self):
        if any(e.running for e in self.engines.values()):
            self.stop_all()
        else:
            self.start_engines(list(self.engines))

    def test_reply(self):
        if not self.require_update():
            return
        if not messagebox.askokcancel(
            "Yanıt testi",
            "Tamam'a basınca pencere küçülür ve 4 saniye sonra mesaj kutusuna "
            f"'{self.cfg.reply_text}' yazılıp gönderilir.\n\n"
            "Bu sürede Discord'da test ticket kanalını aç."
        ):
            return
        self.minimize_window()

        def work():
            try:
                time.sleep(4)
                if self.gate.lock.acquire(timeout=3):
                    try:
                        self.engines["ticket"].send_reply()
                        self.gate.last_any = time.time()
                    finally:
                        self.gate.lock.release()
                self.events.put(("log", "ticket", "Test yanıtı gönderildi."))
            except Exception as exc:
                self.events.put(("log", "ticket", f"Test hatası: {exc}"))
            finally:
                self.events.put(("restore",))

        threading.Thread(target=work, daemon=True).start()

    # --------------------------- karakter analizi ------------------------
    def manual_analysis(self):
        if not self.require_update():
            return
        name = self.manual_var.get().strip()
        if not name:
            messagebox.showinfo("Manuel analiz", "Önce analiz edilecek karakter adını yaz.")
            return
        self.start_analysis(name, None, "manuel")

    def analyze_screen_now(self):
        if not self.require_update():
            return
        if not self.ensure_tesseract():
            return
        if not messagebox.askokcancel(
            "Ekrandan oku",
            "Tamam'a basınca pencere küçülür. 4 saniye içinde Discord'da "
            "karakter başvurusu mesajının ekranda görünür olduğundan emin ol."
        ):
            return
        self.minimize_window()

        def work():
            try:
                time.sleep(4)
                found = self.engines["char"].read_application()
                if found:
                    self.events.put(("analyze", found[0], found[1]))
                else:
                    self.events.put(("verdict", unreadable_result()))
            except Exception as exc:
                self.events.put(("log", "char", f"Okuma hatası: {exc}"))
            finally:
                self.events.put(("restore",))

        threading.Thread(target=work, daemon=True).start()

    def start_analysis(self, name, age, source=""):
        name = re.sub(r"\s+", " ", name).strip()
        if not name:
            return
        display = name.title()
        self.log(f"Karakter analizi başladı: {display}" + (f" ({source})" if source else ""))
        self.res_headline.configure(text="Araştırılıyor…", fg=WARN)
        self.res_detail.configure(text=f"Karakter: {display}\nİnternet araştırması yapılıyor, "
                                       "birkaç saniye sürebilir.")
        threading.Thread(target=self._analysis_worker, args=(display, age),
                         daemon=True).start()

    def _analysis_worker(self, name, age):
        try:
            info = research_name(name, self.cfg)
            result = build_verdict(name, age, info, self.cfg)
            for err in info.get("errors", []):
                self.events.put(("log", "char", f"Araştırma uyarısı — {err}"))
        except Exception as exc:
            self.events.put(("log", "char", f"Analiz hatası: {exc}"))
            result = unreadable_result()
        self.events.put(("verdict", result))

    def apply_verdict(self, r):
        self.last_result = r
        color = VERDICT_COLORS[r["verdict"]]
        self.res_headline.configure(text=r["headline"], fg=color)
        self.res_detail.configure(text="\n".join(r["lines"]))
        self.home_last_var.set(f"{r['headline']}" + (f"  —  {r['name']}" if r["name"] else ""))
        self.home_last_label.configure(fg=color)
        self.gelen_last_label.configure(fg=color)
        self.log(f"Analiz sonucu: {r['headline']}" + (f" ({r['name']})" if r["name"] else ""))
        self.show_popup(r)

    # ------------------------------ Sistem tepsisi -----------------------
    def make_tray_image(self):
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((4, 4, 60, 60), fill=ACCENT)
        draw.text((24, 20), "T", fill="white")
        return img

    def start_tray(self):
        """Tepsi ikonunu başlatır. pystray yoksa False döner."""
        if not HAS_TRAY:
            return False
        if self.tray is not None:
            return True
        menu = pystray.Menu(
            pystray.MenuItem("Göster", lambda i, it: self.events.put(("tray", "show")), default=True),
            pystray.MenuItem("Başlat / Durdur (F6)", lambda i, it: self.events.put(("tray", "toggle"))),
            pystray.MenuItem("Çıkış", lambda i, it: self.events.put(("tray", "quit"))),
        )
        self.tray = pystray.Icon("TuranOtoYardim", self.make_tray_image(),
                                 f"{APP_NAME} V{VERSION_TEXT}", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()
        return True

    def stop_tray(self):
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = None

    def minimize_window(self):
        """Tepsi modu açıksa pencereyi tepsiye gönderir, değilse küçültür."""
        if self.cfg.tray_mode and self.start_tray():
            self.root.withdraw()
        else:
            self.root.iconify()

    def show_window(self):
        self.root.deiconify()
        self.root.lift()

    def close_popup(self):
        if self.popup is not None:
            try:
                self.popup.destroy()
            except tk.TclError:
                pass
            self.popup = None

    def show_popup(self, r):
        self.close_popup()
        v = r["verdict"]
        base = POPUP_COLORS[v]
        win = tk.Toplevel(self.root)
        win.title(f"{APP_NAME} • Karakter Analizi")
        win.configure(bg=BG)
        win.resizable(False, False)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass

        banner = tk.Frame(win, bg=base, padx=24, pady=22)
        banner.pack(fill="x")
        icon = {"approve": "✔", "reject": "✖", "check": "!"}[v]
        mk_label(banner, icon, 34, True, "white", bg=base).pack(side="left", padx=(0, 16))
        mk_label(banner, r["headline"], 17, True, "white", bg=base,
                 justify="left", wraplength=430).pack(side="left", fill="x", expand=True)

        body = tk.Frame(win, bg=CARD, padx=24, pady=16)
        body.pack(fill="both", expand=True)
        for line in r["lines"]:
            mk_label(body, "•  " + line, 10, False, TEXT2, justify="left",
                     wraplength=500, anchor="w").pack(anchor="w", fill="x", pady=2)
        mk_label(body, "Karar sizde: bot onay/ret tuşuna basmaz.", 9, False, MUTED
                 ).pack(anchor="w", pady=(10, 0))

        btns = tk.Frame(win, bg=CARD, padx=24, pady=14)
        btns.pack(fill="x")
        mk_button(btns, "Tamam", self.close_popup, "accent", 10, pady=8).pack(side="left")
        if r["name"]:
            url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(
                '"' + r["name"] + '" instagram followers')
            mk_button(btns, "Google'da Ara", lambda: webbrowser.open(url), "ghost",
                      10, pady=8).pack(side="left", padx=(8, 0))

        win.update_idletasks()
        w = max(580, win.winfo_reqwidth())
        h = win.winfo_reqheight()
        x = max(0, (win.winfo_screenwidth() - w) // 2)
        win.geometry(f"{w}x{h}+{x}+40")
        win.protocol("WM_DELETE_WINDOW", self.close_popup)
        self.popup = win
        play_sound_async(self.cfg.sound_char)

        def ensure_visible():
            try:
                if win.winfo_exists() and win.state() != "normal":
                    win.deiconify()
                    win.lift()
            except tk.TclError:
                pass
        win.after(300, ensure_visible)

    # --------------------------- kısayollar ------------------------------
    def setup_hotkeys(self):
        if not HAS_KEYBOARD:
            return
        try:
            keyboard.add_hotkey("F6", lambda: self.events.put(("hotkey", "toggle")))
            keyboard.add_hotkey("F7", lambda: self.events.put(("hotkey", "stop")))
            self.hotkeys_ok = True
        except Exception as exc:
            self.log(f"Kısayollar kurulamadı: {exc}")
        self.refresh_states()

    # ----------------------- kendi pencerelerimizi tanı ------------------
    @staticmethod
    def _rect(widget):
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        return (x - 8, y - 40, x + widget.winfo_width() + 8, y + widget.winfo_height() + 8)

    def update_own_rect(self):
        rects = []
        try:
            if self.root.state() == "normal":
                rects.append(self._rect(self.root))
            if self.popup is not None and self.popup.winfo_exists() \
                    and self.popup.state() == "normal":
                rects.append(self._rect(self.popup))
        except tk.TclError:
            pass
        ov = getattr(self, "_ov", None)
        if ov is not None:
            try:
                if ov.state() == "normal":
                    rects.append(self._rect(ov))
            except tk.TclError:
                pass
        self.own_rects = rects

    def in_own_window(self, x, y):
        return any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in self.own_rects)

    # --------------------------- olay döngüsü ----------------------------
    def pump(self):
        try:
            while True:
                self.handle(self.events.get_nowait())
        except queue.Empty:
            pass
        except Exception as exc:  # Arayüz asla çökmesin
            try:
                self.log(f"Arayüz hatası: {exc}")
            except Exception:
                pass
        self.update_own_rect()
        self.root.after(100, self.pump)

    def handle(self, ev):
        kind = ev[0]
        if kind == "log":
            _, key, msg = ev
            self.log(f"[{self.engines[key].title}] {msg}")
        elif kind == "status":
            _, key, msg, level = ev
            self.set_status(key, msg, level)
        elif kind == "count":
            _, key, n, stamp = ev
            self.start_count(key, n)
            self.last_vars[key].set(stamp)
        elif kind == "state":
            _, key, running = ev
            if not running:
                self.set_status(key, "Durduruldu — hazır", "idle")
            self.refresh_states()
        elif kind == "failsafe":
            _, key = ev
            self.stop_all()
            self.set_status(key, "Acil durdurma etkinleşti (fare sol üst köşede)", "err")
            self.log("Acil durdurma etkinleştirildi (fare sol üst köşede).")
        elif kind == "hotkey":
            if ev[1] == "toggle":
                self.toggle_all()
            else:
                self.stop_all()
        elif kind == "analyze":
            _, name, age = ev[0], ev[1], ev[2]
            self.start_analysis(name, age, "ekrandan")
        elif kind == "verdict":
            self.apply_verdict(ev[1])
        elif kind == "update":
            info = ev[1]
            self.remote_update = info
            if info:
                self.update_status_var.set(f"Yeni sürüm var: V{info['version']}")
                self.log(f"Yeni sürüm bulundu: V{info['version']}")
            else:
                self.update_status_var.set(f"Uygulama güncel ✔  (V{VERSION_TEXT})")
            self.refresh_update_banner()
        elif kind == "update_err":
            self.update_status_var.set(f"Kontrol edilemedi: {ev[1]}")
            self.log(f"Güncelleme kontrolü başarısız: {ev[1]}")
        elif kind == "tray":
            action = ev[1]
            if action == "show":
                self.show_window()
            elif action == "toggle":
                self.toggle_all()
            elif action == "quit":
                self.close()
        elif kind == "restore":
            if not any(e.running for e in self.engines.values()):
                self.root.deiconify()
                self.root.lift()

    def close(self):
        self.stop_all()
        self.stop_tray()
        self.save_settings(silent=True)
        if HAS_KEYBOARD:
            try:
                keyboard.unhook_all_hotkeys()
            except Exception:
                pass
        self.root.destroy()


class Splash:
    """Açılış ekranı: gerçek yükleme adımlarıyla ilerleyen yüzde barı."""
    W, H = 480, 230

    def __init__(self, root):
        self.root = root
        self.shown = 0.0
        self.target = 0.0
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.configure(bg=BG)
        try:
            self.win.attributes("-topmost", True)
        except tk.TclError:
            pass
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        self.win.geometry(f"{self.W}x{self.H}+{(sw - self.W) // 2}+{(sh - self.H) // 2}")

        frame = tk.Frame(self.win, bg=BG, padx=36, pady=28)
        frame.pack(fill="both", expand=True)
        mk_label(frame, "TURAN", 22, True, TEXT).pack(anchor="w")
        mk_label(frame, "OtoYardım", 14, True, ACCENT_H).pack(anchor="w")
        self.stage_var = tk.StringVar(value="Başlatılıyor…")
        mk_label(frame, "", 10, False, SUBTEXT, textvariable=self.stage_var).pack(
            anchor="w", pady=(16, 8))
        self.bar = tk.Canvas(frame, width=self.W - 72, height=12, bg=CARD2,
                             highlightthickness=0)
        self.bar.pack(fill="x")
        self.bar_fill = self.bar.create_rectangle(0, 0, 0, 12, fill=ACCENT, outline="")
        self.pct_var = tk.StringVar(value="%0")
        mk_label(frame, "", 11, True, ACCENT_H, textvariable=self.pct_var).pack(
            anchor="e", pady=(8, 0))
        self.win.update()

    def set(self, pct, text=None):
        if text:
            self.stage_var.set(text)
        self.target = max(self.target, float(pct))
        while self.shown < self.target - 0.5:
            self.shown += max(0.6, (self.target - self.shown) / 3)
            self.shown = min(self.shown, self.target)
            self._draw()
            self.win.update()
            time.sleep(0.015)

    def _draw(self):
        width = self.bar.winfo_width() or (self.W - 72)
        self.bar.coords(self.bar_fill, 0, 0, width * self.shown / 100, 12)
        self.pct_var.set(f"%{int(self.shown)}")

    def close(self):
        self.set(100, "Hazır")
        time.sleep(0.25)
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        self.root.deiconify()


if __name__ == "__main__":
    _boot = Config()
    _boot.load()
    apply_theme(_boot.theme)  # temayı arayüz kurulmadan önce uygula
    tk_root = tk.Tk()
    tk_root.withdraw()  # açılış bitene kadar ana pencere gizli kalsın
    splash = Splash(tk_root)
    try:
        App(tk_root, progress=splash.set)
    finally:
        splash.close()
    tk_root.mainloop()
