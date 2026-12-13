import tkinter as tk
from tkinter import messagebox

from .config import ConfigStore
from .core.validators import ValidationError
from .ui.app import TuranApp


def main() -> None:
    store = ConfigStore()
    try:
        config = store.load()
    except (OSError, ValidationError) as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Turan Oto Yardım yapılandırması", str(exc), parent=root)
        root.destroy()
        raise SystemExit(1) from exc

    root = tk.Tk()
    TuranApp(root, store, config)
    root.mainloop()
