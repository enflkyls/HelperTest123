import logging
import os
import tkinter as tk
import threading
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Dict

from ..bridge.server import BridgeServer
from ..bridge.service import BridgeService
from ..character.famous_person import research_person
from ..character.rules import check_name_rules
from ..character.turkish_characters import has_turkish_characters
from ..config import AppConfig, ConfigStore
from ..core.storage import StateStore
from ..core.validators import ValidationError, is_discord_id

try:
    import keyboard
except ImportError:
    keyboard = None

try:
    import pystray
    from PIL import Image, ImageDraw
except ImportError:
    pystray = None
    Image = None
    ImageDraw = None


def create_logger() -> logging.Logger:
    logger = logging.getLogger("turanoto")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    base = Path(os.environ.get("APPDATA") or Path.home()) / "TuranOtoYardim"
    base.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(base / "turanoto.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger


class TuranApp:
    def __init__(self, root: tk.Tk, config_store: ConfigStore, config: AppConfig):
        self.root = root
        self.config_store = config_store
        self.config = config
        self.logger = create_logger()
        state_path = config_store.path.with_name("state.sqlite3")
        self.state = StateStore(state_path)
        self.activity: tk.Listbox
        self.feature_vars: Dict[str, tk.BooleanVar] = {}
        self.fields: Dict[str, tk.StringVar] = {}
        self.tray = None
        self.hotkey_handles = []
        self.logger.info("Uygulama başlatıldı.")

        self.root.title("Turan Oto Yardım")
        self.root.geometry("940x760")
        self.root.minsize(820, 650)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._build_ui()

        self.service = BridgeService(
            self.config, self.state, self.logger, on_activity=self._queue_activity
        )
        self.bridge = BridgeServer(self.config, self.service, self.logger)
        self.setup_hotkeys()
        try:
            self.bridge.start()
            self.status_var.set(f"Yerel bağlantı açık: 127.0.0.1:{config.bridge_port}")
        except OSError as exc:
            self.status_var.set("Yerel bağlantı açılamadı; portu veya diğer uygulamaları kontrol edin.")
            self.logger.error("Yerel bağlantı başlatılamadı (%s).", type(exc).__name__)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Turan Oto Yardım", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="Destek bileti yanıtı yalnızca aşağıdaki kurallar sağlanırsa gönderilir. "
                 "Karakter adı ve sunucu takviyesi sonuçları bilgilendirme içindir; "
                 "onay veya ret kararı her zaman size aittir.",
            wraplength=880,
        ).pack(anchor="w", pady=(4, 14))

        self.status_var = tk.StringVar(value="Yerel bağlantı başlatılıyor...")
        ttk.Label(outer, textvariable=self.status_var).pack(anchor="w", pady=(0, 10))
        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Button(controls, text="Başlat / Duraklat (F6)",
                   command=self.toggle_automation).pack(side="left")
        ttk.Button(controls, text="Tümünü durdur (F7)",
                   command=self.stop_automation).pack(side="left", padx=8)
        ttk.Button(controls, text="Sistem tepsisine gizle",
                   command=self.hide_to_tray).pack(side="right")
        tabs = ttk.Notebook(outer)
        tabs.pack(fill="both", expand=True)
        config_tab = ttk.Frame(tabs, padding=14)
        review_tab = ttk.Frame(tabs, padding=14)
        test_tab = ttk.Frame(tabs, padding=14)
        activity_tab = ttk.Frame(tabs, padding=14)
        tabs.add(config_tab, text="Yapılandırma")
        tabs.add(review_tab, text="Manuel kontrol")
        tabs.add(test_tab, text="Bağlantı testi")
        tabs.add(activity_tab, text="Kayıtlar")
        self._build_config_tab(config_tab)
        self._build_review_tab(review_tab)
        self._build_test_tab(test_tab)
        self._build_activity_tab(activity_tab)

    def _field(self, parent, row: int, label: str, key: str, value: str, *, secret=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 12))
        variable = tk.StringVar(value=value)
        self.fields[key] = variable
        entry = ttk.Entry(parent, textvariable=variable, show="*" if secret else "")
        entry.grid(row=row, column=1, sticky="ew", pady=5)
        return entry

    def _build_config_tab(self, parent: ttk.Frame) -> None:
        canvas = tk.Canvas(parent, highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        content = ttk.Frame(canvas, padding=(0, 0, 8, 0))
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        def update_scrollregion(event):
            del event
            canvas.configure(scrollregion=canvas.bbox("all"))

        content.bind("<Configure>", update_scrollregion)
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window_id, width=event.width),
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        parent = content
        parent.columnconfigure(1, weight=1)
        cfg = self.config
        row = 0
        for label, key, value in (
            ("Sunucu ID", "guild_id", cfg.guild_id),
            ("Destek bileti kategori ID", "ticket_category_id", cfg.ticket_category_id),
            ("Yetkili rol ID", "required_role_id", cfg.required_role_id),
            ("Sunucu takviyesi rol ID", "booster_role_id", cfg.booster_role_id),
            ("Bildirim kanalı ID", "notification_channel_id", cfg.notification_channel_id),
            ("Karakter başvuru kanalı ID", "character_channel_id", cfg.character_channel_id),
        ):
            self._field(parent, row, label, key, value)
            row += 1

        ttk.Label(
            parent,
            text="Bildirim kanalı ID'si: karakter adı, Türkçe harf, sunucu takviyesi "
                 "ve kişi araştırması sonuçlarının gönderileceği metin kanalıdır. "
                 "Buyrun yanıtı bu kanala değil, destek bileti kanalına gönderilir.",
            wraplength=820,
            justify="left",
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(5, 2))
        row += 1
        ttk.Label(
            parent,
            text="Karakter başvuru kanalı ID'si: eklentinin normal mesajlarda ve "
                 "Discord gömülü mesajlarında “Karakter Adı” arayacağı kanaldır. "
                 "ID almak için Geliştirici Modu'nu açıp kanala sağ tıklayın ve "
                 "“Kanal Kimliğini Kopyala” seçeneğini kullanın.",
            wraplength=820,
            justify="left",
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(2, 8))
        row += 1

        self._field(parent, row, "Yerel bağlantı portu", "bridge_port", str(cfg.bridge_port))
        row += 1
        self._field(parent, row, "Gizli anahtar (Vencord ayarına kopyalayın)",
                    "bridge_token", cfg.bridge_token, secret=True)
        row += 1
        ttk.Button(parent, text="Gizli anahtarı kopyala", command=self.copy_token).grid(
            row=row, column=1, sticky="w", pady=(0, 8)
        )
        row += 1

        self._field(
            parent,
            row,
            "İstisna kullanıcı ID'leri (virgülle)",
            "excluded_user_ids",
            ", ".join(cfg.buyrun.excluded_user_ids),
        )
        row += 1
        ttk.Label(parent, text="Buyrun mesajı").grid(
            row=row, column=0, sticky="nw", pady=5, padx=(0, 12)
        )
        self.fields["buyrun_message"] = tk.StringVar(value=cfg.buyrun.message)
        message = tk.Text(parent, height=3, wrap="word")
        message.insert("1.0", cfg.buyrun.message)
        message.grid(row=row, column=1, sticky="ew", pady=5)
        self.message_text = message
        row += 1

        feature_frame = ttk.LabelFrame(parent, text="Özellik ayarları", padding=8)
        feature_frame.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        features = vars(cfg.features)
        labels = {
            "ticket_automation": "Destek bileti takibi",
            "buyrun_message": "Buyrun otomatik yanıtı",
            "character_rule_check": "Ad biçimi ve diğer kuralları bildir",
            "turkish_character_check": "Türkçe karakter bildirimi",
            "famous_person_check": "Ünlü kişi ve takipçi araştırması",
            "booster_check": "Sunucu takviyesi bildirimi",
        }
        for index, (key, label) in enumerate(labels.items()):
            variable = tk.BooleanVar(value=features[key])
            self.feature_vars[key] = variable
            ttk.Checkbutton(feature_frame, text=label, variable=variable).grid(
                row=index // 2, column=index % 2, sticky="w", padx=8, pady=3
            )
        self.buyrun_enabled_var = tk.BooleanVar(value=cfg.buyrun.enabled)
        ttk.Checkbutton(
            feature_frame,
            text="Destek bileti açılışında özel buyrun kuralını etkinleştir",
            variable=self.buyrun_enabled_var,
        ).grid(row=3, column=0, columnspan=2, sticky="w", padx=8, pady=3)
        self.ticket_setup_var = tk.StringVar()
        ttk.Label(
            feature_frame,
            textvariable=self.ticket_setup_var,
            wraplength=800,
            justify="left",
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=(5, 2))
        for key in ("guild_id", "ticket_category_id", "required_role_id"):
            self.fields[key].trace_add("write", self._refresh_ticket_setup_status)
        for variable in self.feature_vars.values():
            variable.trace_add("write", self._refresh_ticket_setup_status)
        self.buyrun_enabled_var.trace_add("write", self._refresh_ticket_setup_status)
        self._refresh_ticket_setup_status()
        self.character_setup_var = tk.StringVar()
        ttk.Label(
            feature_frame,
            textvariable=self.character_setup_var,
            wraplength=800,
            justify="left",
        ).grid(row=5, column=0, columnspan=2, sticky="w", padx=8, pady=(2, 5))
        for key in ("character_channel_id", "notification_channel_id"):
            self.fields[key].trace_add("write", self._refresh_character_setup_status)
        for key in ("character_rule_check", "turkish_character_check"):
            self.feature_vars[key].trace_add("write", self._refresh_character_setup_status)
        self._refresh_character_setup_status()
        row += 1

        ttk.Label(
            parent,
            text="Karakter uyarıları için karakter başvuru kanalı ve bildirim kanalı "
                 "ID'lerini girin; ad biçimi ve Türkçe karakter kontrollerinin "
                 "anahtarlarını da açın.",
            wraplength=820,
            justify="left",
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, 8))
        row += 1

        rules = ttk.LabelFrame(parent, text="Karakter adı kuralları (yalnızca bildirir)", padding=8)
        rules.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        rules.columnconfigure(0, weight=1)
        self.two_name_parts_var = tk.BooleanVar(
            value=cfg.character_rules.require_two_name_parts
        )
        self.disallow_digits_var = tk.BooleanVar(value=cfg.character_rules.disallow_digits)
        ttk.Checkbutton(
            rules, text="İsim ve soyisim birlikte yazılmalı", variable=self.two_name_parts_var
        ).grid(row=0, column=0, sticky="w", padx=8, pady=3)
        ttk.Checkbutton(
            rules, text="İsimde rakam bulunmasın", variable=self.disallow_digits_var
        ).grid(row=1, column=0, sticky="w", padx=8, pady=3)
        self._field(
            rules, 2, "Yasaklı kelimeler (virgülle ayırın)",
            "banned_words", ", ".join(cfg.character_rules.banned_words)
        )
        row += 1

        famous = ttk.LabelFrame(parent, text="Instagram takipçi araştırması (isteğe bağlı)", padding=8)
        famous.grid(row=row, column=0, columnspan=2, sticky="ew")
        famous.columnconfigure(1, weight=1)
        self._field(
            famous, 0, "Takipçi eşiği", "follower_threshold",
            str(cfg.famous_person.follower_threshold)
        )
        self._field(
            famous, 1, "İşletme hesabı ID", "instagram_business_account_id",
            cfg.famous_person.instagram_business_account_id
        )
        self._field(
            famous, 2, "Erişim anahtarı", "instagram_access_token",
            cfg.famous_person.instagram_access_token, secret=True
        )
        self._field(
            famous, 3, "API sürümü (Meta'dan kontrol edin)", "instagram_api_version",
            cfg.famous_person.instagram_api_version
        )
        row += 1

        buttons = ttk.Frame(parent)
        buttons.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(buttons, text="Ayarları kaydet", command=self.save_config).pack(side="left")
        ttk.Button(buttons, text="Gizli anahtarı yenile", command=self.rotate_token).pack(
            side="left", padx=8
        )
        ttk.Label(
            parent,
            text="Buyrun için “Destek bileti takibi”, “Buyrun otomatik yanıtı” ve "
                 "“Destek bileti açılışında özel buyrun kuralı” seçeneklerinin üçünü de "
                 "açın. Ayrıca yetkili rolü yeni biletin mesajında etiketlenmeli; o role "
                 "sahip biri daha önce yazdıysa yanıt gönderilmez. Eksik geçmişte işlem yapılmaz.",
            wraplength=820,
        ).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def _refresh_ticket_setup_status(self, *_args) -> None:
        del _args
        missing = []
        for key, label in (
            ("guild_id", "sunucu ID'si"),
            ("ticket_category_id", "destek bileti kategori ID'si"),
            ("required_role_id", "yetkili rol ID'si"),
        ):
            if not self.fields[key].get().strip():
                missing.append(label)
        for key, label in (
            ("ticket_automation", "destek bileti takibi"),
            ("buyrun_message", "buyrun otomatik yanıtı"),
        ):
            if not self.feature_vars[key].get():
                missing.append(f"“{label}” anahtarı")
        if not self.buyrun_enabled_var.get():
            missing.append("bilet açılışına özel buyrun kuralı")
        if missing:
            self.ticket_setup_var.set("Buyrun hazır değil. Eksik: " + ", ".join(missing) + ".")
        else:
            self.ticket_setup_var.set(
                "Buyrun ayarları tamam. Yanıt yalnızca yeni bilette yetkili rolü "
                "etiketlenmişse ve yetkili henüz yazmamışsa gönderilir."
            )

    def _refresh_character_setup_status(self, *_args) -> None:
        del _args
        missing = []
        for key, label in (
            ("character_channel_id", "karakter başvuru kanalı ID'si"),
            ("notification_channel_id", "bildirim kanalı ID'si"),
        ):
            if not self.fields[key].get().strip():
                missing.append(label)
        if not self.feature_vars["character_rule_check"].get():
            missing.append("ad biçimi kontrolü")
        if not self.feature_vars["turkish_character_check"].get():
            missing.append("Türkçe karakter kontrolü")
        if missing:
            self.character_setup_var.set(
                "Karakter adı uyarıları hazır değil. Eksik: " + ", ".join(missing) + "."
            )
        else:
            self.character_setup_var.set(
                "Karakter adı kontrolleri ayarlandı. Normal ve gömülü mesajlar "
                "belirttiğiniz başvuru kanalında incelenir; uyarılar bildirim kanalına gider."
            )

    def _build_review_tab(self, parent: ttk.Frame) -> None:
        ttk.Label(
            parent,
            text="Bu alan otomatik onay veya ret kararı vermez; yalnızca bilgilendirici sonuçları gösterir.",
            wraplength=820,
        ).pack(anchor="w")
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(16, 8))
        ttk.Label(row, text="Karakter adı").pack(side="left")
        self.review_name = tk.StringVar()
        ttk.Entry(row, textvariable=self.review_name, width=38).pack(side="left", padx=8)
        ttk.Button(row, text="Bilgilendirici kontrol", command=self.manual_check).pack(side="left")
        self.review_result = tk.Text(parent, height=18, wrap="word", state="disabled")
        self.review_result.pack(fill="both", expand=True, pady=(8, 0))

    def _build_activity_tab(self, parent: ttk.Frame) -> None:
        self.activity = tk.Listbox(parent, height=20)
        self.activity.pack(fill="both", expand=True)
        ttk.Button(parent, text="Kayıt listesini temizle",
                   command=lambda: self.activity.delete(0, "end")).pack(anchor="e", pady=(8, 0))

    def _build_test_tab(self, parent: ttk.Frame) -> None:
        ttk.Label(
            parent,
            text="Vencord eklentisi ile Python uygulaması arasındaki yerel bağlantıyı "
                 "ve gizli anahtarı sınar.",
        ).pack(anchor="w")
        self.test_result = tk.StringVar(value="Henüz sınanmadı.")
        ttk.Label(parent, textvariable=self.test_result, wraplength=800).pack(
            anchor="w", pady=12
        )
        ttk.Button(parent, text="Bağlantıyı sına", command=self.test_bridge).pack(anchor="w")

    def _read_config_form(self) -> AppConfig:
        data = self.config.to_dict()
        for key in (
            "guild_id", "ticket_category_id", "required_role_id", "booster_role_id",
            "notification_channel_id", "character_channel_id",
        ):
            data[key] = self.fields[key].get().strip()
        data["bridge_port"] = int(self.fields["bridge_port"].get().strip())
        data["bridge_token"] = self.fields["bridge_token"].get().strip()
        data["buyrun"] = dict(data["buyrun"])
        data["buyrun"]["enabled"] = bool(self.buyrun_enabled_var.get())
        data["buyrun"]["message"] = self.message_text.get("1.0", "end-1c")
        raw_excluded = self.fields["excluded_user_ids"].get()
        excluded = [item.strip() for item in raw_excluded.split(",") if item.strip()]
        if any(not is_discord_id(item) for item in excluded):
            raise ValidationError("İstisna listesinde geçersiz kullanıcı ID'si bulunuyor.")
        data["buyrun"]["excluded_user_ids"] = excluded
        for key, variable in self.feature_vars.items():
            data["features"][key] = bool(variable.get())
        data["character_rules"] = dict(data["character_rules"])
        data["character_rules"]["require_two_name_parts"] = bool(
            self.two_name_parts_var.get()
        )
        data["character_rules"]["disallow_digits"] = bool(self.disallow_digits_var.get())
        data["character_rules"]["banned_words"] = [
            word.strip()
            for word in self.fields["banned_words"].get().split(",")
            if word.strip()
        ]
        data["famous_person"] = dict(data["famous_person"])
        data["famous_person"]["follower_threshold"] = int(
            self.fields["follower_threshold"].get().strip()
        )
        data["famous_person"]["instagram_business_account_id"] = (
            self.fields["instagram_business_account_id"].get().strip()
        )
        data["famous_person"]["instagram_access_token"] = (
            self.fields["instagram_access_token"].get().strip()
        )
        data["famous_person"]["instagram_api_version"] = (
            self.fields["instagram_api_version"].get().strip()
        )
        return AppConfig.from_dict(data)

    def save_config(self) -> None:
        try:
            updated = self._read_config_form()
            restart_bridge = (
                updated.bridge_port != self.config.bridge_port
                or updated.bridge_token != self.config.bridge_token
            )
            if restart_bridge:
                self.bridge.stop()
            self.config.__dict__.update(updated.__dict__)
            self.config_store.save(self.config)
            if restart_bridge:
                self.bridge.start()
            self.status_var.set(
                f"Ayarlar kaydedildi. Yerel bağlantı portu: {self.config.bridge_port}"
            )
            self._append_activity("Ayarlar kaydedildi.")
        except (ValueError, ValidationError, OSError) as exc:
            messagebox.showerror("Ayarlar", str(exc), parent=self.root)

    def copy_token(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.fields["bridge_token"].get())
        self.status_var.set("Gizli anahtar panoya kopyalandı; kimseyle paylaşmayın.")

    def rotate_token(self) -> None:
        from secrets import token_urlsafe

        self.fields["bridge_token"].set(token_urlsafe(32))
        self.save_config()

    def manual_check(self) -> None:
        name = self.review_name.get().strip()
        if not name or len(name) > 60:
            messagebox.showwarning(
                "Manuel kontrol", "2-60 karakter uzunluğunda bir ad girin.", parent=self.root
            )
            return
        self.review_result.configure(state="normal")
        self.review_result.delete("1.0", "end")
        self.review_result.insert("1.0", "Kontrol ediliyor...")
        self.review_result.configure(state="disabled")
        threading.Thread(target=self._manual_check_worker, args=(name,), daemon=True).start()

    def _manual_check_worker(self, name: str) -> None:
        results = []
        if self.config.features.character_rule_check:
            results.extend(check_name_rules(name, self.config.character_rules))
        if self.config.features.turkish_character_check and has_turkish_characters(name):
            results.append("Türkçe karakter var, kontrol et.")
        if self.config.features.famous_person_check:
            research = research_person(name, self.config.famous_person, self.logger)
            if research["status"] == "verified":
                results.append(
                    f"Instagram Graph API hesabı: @{research['account']} "
                    f"({research['followers']:,} takipçi)."
                )
            elif research["status"] in ("ambiguous", "unavailable"):
                results.append("Ünlü kişi/takipçi kontrol edilemedi; manuel kontrol gerekli.")
            else:
                results.append("Kesin kişi eşleşmesi bulunamadı; otomatik sonuç çıkarılmadı.")
        if not results:
            results.append("Bilgilendirici kontrol tamamlandı; otomatik karar verilmedi.")
        self.root.after(0, self._show_manual_result, results)

    def _show_manual_result(self, results) -> None:
        self.review_result.configure(state="normal")
        self.review_result.delete("1.0", "end")
        self.review_result.insert("1.0", "\n".join(results))
        self.review_result.configure(state="disabled")

    def test_bridge(self) -> None:
        self.test_result.set("Bağlantı sınanıyor...")
        threading.Thread(target=self._test_bridge_worker, daemon=True).start()

    def _test_bridge_worker(self) -> None:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.config.bridge_port}/ping",
            headers={"X-Turan-Token": self.config.bridge_token},
        )
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                if response.status != 200:
                    raise OSError("Beklenmeyen yanıt")
            text = "Yerel bağlantı ve gizli anahtar doğrulandı."
        except (OSError, TimeoutError):
            text = "Bağlantı kurulamadı; uygulamanın açık olduğunu, portu ve gizli anahtarı kontrol edin."
        self.root.after(0, self.test_result.set, text)

    def toggle_automation(self) -> None:
        self.service.enabled = not self.service.enabled
        text = "Otomasyon etkin." if self.service.enabled else "Otomasyon duraklatıldı."
        self.logger.info(text)
        self.status_var.set(text)

    def stop_automation(self) -> None:
        self.service.enabled = False
        self.logger.info("Tüm otomasyon duraklatıldı.")
        self.status_var.set("Tüm otomasyon duraklatıldı.")

    def setup_hotkeys(self) -> None:
        if keyboard is None:
            return
        try:
            self.hotkey_handles = [
                keyboard.add_hotkey("F6", lambda: self.root.after(0, self.toggle_automation)),
                keyboard.add_hotkey("F7", lambda: self.root.after(0, self.stop_automation)),
            ]
        except (OSError, RuntimeError) as exc:
            self.logger.warning("Kısayol tuşları kullanılamıyor (%s).", type(exc).__name__)

    def _make_tray_image(self):
        image = Image.new("RGB", (64, 64), "#5865F2")
        ImageDraw.Draw(image).text((23, 21), "T", fill="white")
        return image

    def start_tray(self) -> bool:
        if pystray is None or self.tray is not None:
            return self.tray is not None

        def show_from_tray(icon, item):
            del icon, item
            self.root.after(0, self.show_window)

        def toggle_from_tray(icon, item):
            del icon, item
            self.root.after(0, self.toggle_automation)

        def exit_from_tray(icon, item):
            del icon, item
            self.root.after(0, self.close)

        menu = pystray.Menu(
            pystray.MenuItem("Pencereyi göster", show_from_tray),
            pystray.MenuItem("Başlat / duraklat (F6)",
                             toggle_from_tray),
            pystray.MenuItem("Çıkış", exit_from_tray),
        )
        self.tray = pystray.Icon(
            "TuranOtoYardim", self._make_tray_image(), "Turan Oto Yardim", menu
        )
        threading.Thread(target=self.tray.run, daemon=True).start()
        return True

    def hide_to_tray(self) -> None:
        if self.start_tray():
            self.root.withdraw()
        else:
            self.status_var.set("Sistem tepsisi için gerekli ek paketleri kurun.")

    def show_window(self) -> None:
        self.root.deiconify()
        self.root.lift()

    def _queue_activity(self, message: str) -> None:
        self.root.after(0, self._append_activity, message)

    def _append_activity(self, message: str) -> None:
        self.activity.insert("end", message)
        while self.activity.size() > 500:
            self.activity.delete(0)
        self.activity.see("end")

    def close(self) -> None:
        self.bridge.stop()
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        if keyboard is not None:
            for handle in self.hotkey_handles:
                try:
                    keyboard.remove_hotkey(handle)
                except (KeyError, ValueError):
                    self.logger.warning("Kısayol tuşu zaten kaldırılmış.")
            self.hotkey_handles.clear()
        self.root.destroy()
