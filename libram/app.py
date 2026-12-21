"""Tkinter UI for Libram. All crypto goes through libram.crypto."""

from __future__ import annotations

import gc
import os
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from . import crypto
from .storage import NoteStore, NotesDirError

APP_NAME = "Libram"
MIN_PASSWORD_LEN = 8
NO_RECOVERY_WARNING = (
    "There is NO password recovery. If you forget this password, "
    "the note is lost forever."
)
IS_MAC = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"
MOD = "Command" if IS_MAC else "Control"
MOD_LABEL = "Cmd" if IS_MAC else "Ctrl"


def resource_path(relative: str) -> Path:
    """Path to a bundled resource, both from source and in a PyInstaller build."""
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parent.parent
    return root / relative


def _windows_setup() -> None:
    """Runtime-only Windows tweaks. Nothing here touches the registry or disk."""
    import ctypes

    try:  # crisp text on high-DPI screens
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:  # own taskbar group, so the taskbar shows our icon rather than Python's
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Libram.Libram")
    except Exception:
        pass


def _autolock_minutes_from_env() -> float:
    try:
        return max(0.1, float(os.environ.get("LIBRAM_AUTOLOCK_MINUTES", "5")))
    except ValueError:
        return 5.0

# Palette: high-contrast white and near-black (solid, technical), a dark sidebar and
# status bar, and one clay accent borrowed from the logo's padlock.
# Contrast ratios (WCAG): INK on BG 17:1, MUTED on BG 7.7:1, LIGHT on DARK 15:1,
# SIDE_MUTED on DARK 8:1, INK on ACCENT 6.3:1.
BG = "#ffffff"        # dialogs, editor
PANEL = "#f1f1ee"     # secondary buttons, empty-editor panel
DARK = "#1c1c1b"      # sidebar, status bar
LIGHT = "#f4f4f1"     # text on DARK
SIDE_MUTED = "#b4b4ad"
INK = "#141413"
MUTED = "#52524c"
LINE = "#8d8d86"      # visible borders
ACCENT = "#d97757"    # clay: selection, focus
PRIMARY = "#141413"
PRIMARY_HOVER = "#3a3a37"
PRIMARY_DOWN = "#000000"
DANGER = "#b3261e"

# Standard fonts per platform (first installed one wins), so the look carries over
# when Libram runs on Linux or macOS.
_SANS_CHOICES = ("Segoe UI", "Ubuntu", "SF Pro Text", "Helvetica Neue", "Cantarell", "Noto Sans", "DejaVu Sans")
_MONO_CHOICES = ("Consolas", "Ubuntu Mono", "Menlo", "Cascadia Mono", "Noto Sans Mono", "DejaVu Sans Mono")
SANS = "TkDefaultFont"
MONO = "TkFixedFont"


def _pick_font(choices, fallback):
    have = {f.lower() for f in tkfont.families()}
    return next((c for c in choices if c.lower() in have), fallback)


def apply_theme(root: tk.Misc) -> None:
    """Apply the Libram look to ttk and the classic tk widgets."""
    global SANS, MONO
    SANS = _pick_font(_SANS_CHOICES, tkfont.nametofont("TkDefaultFont").actual("family"))
    MONO = _pick_font(_MONO_CHOICES, tkfont.nametofont("TkFixedFont").actual("family"))
    root.configure(background=BG)
    base = tkfont.nametofont("TkDefaultFont")
    base.configure(family=SANS, size=10, weight="normal")
    tkfont.nametofont("TkTextFont").configure(family=SANS, size=10, weight="normal")
    tkfont.nametofont("TkFixedFont").configure(family=MONO, weight="normal")
    st = ttk.Style(root)
    st.theme_use("clam")  # the only built-in theme that honours custom colours everywhere
    st.configure(".", background=BG, foreground=INK, font=base, bordercolor=LINE,
                 lightcolor=BG, darkcolor=BG, focuscolor=BG, troughcolor=BG)
    st.configure("TFrame", background=BG)
    st.configure("TLabel", background=BG, foreground=INK)
    st.configure("Heading.TLabel", font=(SANS, 14), foreground=INK)
    st.configure("Muted.TLabel", foreground=MUTED, font=(SANS, 10))
    st.configure("Danger.TLabel", foreground=DANGER)
    st.configure("Side.TFrame", background=DARK)
    st.configure("Side.TLabel", background=DARK, foreground=LIGHT, font=(SANS, 14))
    st.configure("SideMuted.TLabel", background=DARK, foreground=SIDE_MUTED, font=(SANS, 10))
    st.configure("Status.TLabel", background=DARK, foreground=SIDE_MUTED, font=(SANS, 10))
    st.configure("TButton", background=PANEL, foreground=INK, bordercolor=LINE,
                 lightcolor=PANEL, darkcolor=PANEL, padding=(18, 7), relief="flat")
    st.map("TButton", background=[("active", "#e2e2de"), ("pressed", "#d4d4cf")],
           bordercolor=[("focus", ACCENT)], lightcolor=[("active", "#e2e2de")],
           darkcolor=[("active", "#e2e2de")])
    st.configure("Accent.TButton", background=PRIMARY, foreground="#ffffff", bordercolor=PRIMARY,
                 lightcolor=PRIMARY, darkcolor=PRIMARY)
    st.map("Accent.TButton", background=[("pressed", PRIMARY_DOWN), ("active", PRIMARY_HOVER)],
           bordercolor=[("focus", ACCENT), ("pressed", PRIMARY_DOWN), ("active", PRIMARY_HOVER)],
           lightcolor=[("pressed", PRIMARY_DOWN), ("active", PRIMARY_HOVER)],
           darkcolor=[("pressed", PRIMARY_DOWN), ("active", PRIMARY_HOVER)])
    st.configure("TEntry", fieldbackground=BG, foreground=INK, bordercolor=LINE,
                 lightcolor=LINE, darkcolor=LINE, insertcolor=INK, padding=6)
    st.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
           darkcolor=[("focus", ACCENT)])
    st.configure("TPanedwindow", background=BG)
    st.configure("Sash", sashthickness=1, background=LINE)
    st.configure("Vertical.TScrollbar", background=LINE, troughcolor=PANEL, bordercolor=PANEL,
                 lightcolor=LINE, darkcolor=LINE, arrowcolor=INK, relief="flat")
    st.map("Vertical.TScrollbar", background=[("active", MUTED)])
    # Classic tk widgets (menus stay native on Windows). Default = light list in dialogs;
    # the sidebar overrides these with the dark variant.
    root.option_add("*Listbox.background", BG)
    root.option_add("*Listbox.foreground", INK)
    root.option_add("*Listbox.selectBackground", ACCENT)
    root.option_add("*Listbox.selectForeground", INK)
    root.option_add("*Listbox.highlightThickness", 1)
    root.option_add("*Listbox.highlightBackground", LINE)
    root.option_add("*Listbox.highlightColor", ACCENT)
    root.option_add("*Listbox.borderWidth", 0)
    root.option_add("*Listbox.relief", "flat")
    root.option_add("*Listbox.font", (SANS, 11))


def center_on_parent(win: tk.Toplevel, parent: tk.Misc) -> None:
    """Place a (still hidden) dialog in the middle of its parent window.

    Falls back to the middle of the screen if the parent isn't visible, and is
    clamped so the dialog never lands off-screen.
    """
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    try:
        parent.update_idletasks()
        visible = bool(parent.winfo_viewable())
    except tk.TclError:
        visible = False
    if visible:
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
    else:
        x, y = (sw - w) // 2, (sh - h) // 2
    x = max(0, min(x, sw - w))
    y = max(0, min(y, sh - h))
    win.geometry(f"+{x}+{y}")


class _Dialog(tk.Toplevel):
    """Modal dialog base: themed, built hidden, centred on the parent, then shown."""

    def __init__(self, parent, title):
        super().__init__(parent, background=BG)
        self.withdraw()
        self.transient(parent)
        self.title(title)
        self._parent = parent

    def _show_modal(self, focus=None):
        center_on_parent(self, self._parent)
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        (focus or self).focus_set()
        self._parent.wait_window(self)


class PasswordDialog(_Dialog):
    """Modal password prompt. Input is masked; optional confirmation field."""

    def __init__(self, parent, title, prompt, confirm=False, warning=None, min_length=0):
        super().__init__(parent, title)
        self.resizable(False, False)
        self.result: str | None = None
        self._confirm = confirm
        self._min_length = min_length

        frm = ttk.Frame(self, padding=20)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text=prompt, wraplength=380, style="Heading.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(frm, text="Password").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        self.e1 = ttk.Entry(frm, show="\u2022", width=34)
        self.e1.grid(row=1, column=1, sticky="ew", pady=4)
        self.e2 = None
        if confirm:
            ttk.Label(frm, text="Confirm").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 12))
            self.e2 = ttk.Entry(frm, show="\u2022", width=34)
            self.e2.grid(row=2, column=1, sticky="ew", pady=4)
        if warning:
            ttk.Label(frm, text=warning, style="Muted.TLabel", wraplength=380).grid(
                row=3, column=0, columnspan=2, sticky="w", pady=(10, 0)
            )
        self.err = ttk.Label(frm, text="", style="Danger.TLabel", wraplength=380)
        self.err.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

        btns = ttk.Frame(frm)
        btns.grid(row=5, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(btns, text="Cancel", command=self._cancel).pack(side="right")
        ttk.Button(btns, text="OK", style="Accent.TButton", command=self._ok).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._show_modal(self.e1)

    def _clear(self):
        self.e1.delete(0, "end")
        if self.e2 is not None:
            self.e2.delete(0, "end")

    def _ok(self):
        pw = self.e1.get()
        if not pw:
            self.err.config(text="Password must not be empty.")
            return
        if len(pw) < self._min_length:
            self.err.config(text=f"Use at least {self._min_length} characters.")
            return
        if self._confirm and pw != self.e2.get():
            self._clear()
            self.err.config(text="Passwords do not match. Please type them again.")
            self.e1.focus_set()
            return
        self.result = pw
        self._clear()
        self.destroy()

    def _cancel(self):
        self._clear()
        self.destroy()


class OpenDialog(_Dialog):
    """Modal list of note titles. Returns the chosen note id."""

    def __init__(self, parent, notes):
        super().__init__(parent, "Open note")
        self.result: str | None = None
        self._notes = notes

        frm = ttk.Frame(self, padding=20)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="Choose a note", style="Heading.TLabel").pack(anchor="w")
        self.lb = tk.Listbox(frm, width=48, height=14, activestyle="none")
        self.lb.pack(fill="both", expand=True, pady=(10, 12))
        for n in notes:
            self.lb.insert("end", n.title or "(untitled)")
        if notes:
            self.lb.selection_set(0)
        btns = ttk.Frame(frm)
        btns.pack(anchor="e")
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Open", style="Accent.TButton", command=self._ok).pack(side="right", padx=(0, 8))
        self.lb.bind("<Double-Button-1>", lambda e: self._ok())
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self._show_modal(self.lb)

    def _ok(self):
        sel = self.lb.curselection()
        if sel:
            self.result = self._notes[sel[0]].note_id
        self.destroy()


class StringDialog(_Dialog):
    """Modal single-line text prompt (replaces simpledialog so it can be centred)."""

    def __init__(self, parent, title, prompt, initial=""):
        super().__init__(parent, title)
        self.resizable(False, False)
        self.result: str | None = None
        frm = ttk.Frame(self, padding=20)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text=prompt, style="Heading.TLabel", wraplength=380).pack(anchor="w", pady=(0, 12))
        self.entry = ttk.Entry(frm, width=44)
        self.entry.insert(0, initial)
        self.entry.select_range(0, "end")
        self.entry.pack(fill="x")
        btns = ttk.Frame(frm)
        btns.pack(anchor="e", pady=(14, 0))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="OK", style="Accent.TButton", command=self._ok).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self._show_modal(self.entry)

    def _ok(self):
        self.result = self.entry.get()
        self.destroy()


class LibramApp:
    def __init__(self, root: tk.Tk, store: NoteStore | None = None, autolock_minutes: float | None = None):
        self.root = root
        self.store = store or NoteStore()
        self.autolock_seconds = 60 * (autolock_minutes or _autolock_minutes_from_env())

        # State of the currently open note (all None when nothing is open).
        self.note_id: str | None = None
        self.note_title: str | None = None
        self.key: crypto.NoteKey | None = None
        self.last_activity = time.monotonic()
        self._dialog_depth = 0
        self._notes = []
        self._status_msg = ""

        self._build_ui()
        self._bind_shortcuts()
        self.refresh_list()
        self._set_editor_enabled(False)
        self._update_title()
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.root.after(1000, self._autolock_tick)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        apply_theme(self.root)
        self.root.title(APP_NAME)
        self.root.geometry("900x600")
        self.root.minsize(500, 300)

        menubar = tk.Menu(self.root)
        m_file = tk.Menu(menubar, tearoff=False)
        m_file.add_command(label="New Note…", accelerator=f"{MOD_LABEL}+N", command=self.new_note)
        m_file.add_command(label="Open…", accelerator=f"{MOD_LABEL}+O", command=self.open_dialog)
        m_file.add_command(label="Save", accelerator=f"{MOD_LABEL}+S", command=self.save_note)
        m_file.add_command(label="Close Note", accelerator=f"{MOD_LABEL}+W", command=self.close_note)
        m_file.add_separator()
        m_file.add_command(label="Exit", command=self.exit_app)
        menubar.add_cascade(label="File", menu=m_file)

        m_note = tk.Menu(menubar, tearoff=False)
        m_note.add_command(label="Rename…", command=self.rename_note)
        m_note.add_command(label="Change Password…", command=self.change_password)
        m_note.add_command(label="Delete Note…", command=self.delete_note)
        m_note.add_separator()
        m_note.add_command(label="Lock Now", accelerator=f"{MOD_LABEL}+L", command=lambda: self.lock("manual"))
        menubar.add_cascade(label="Note", menu=m_note)

        m_help = tk.Menu(menubar, tearoff=False)
        m_help.add_command(label="About Security…", command=self.show_security_info)
        menubar.add_cascade(label="Help", menu=m_help)
        self.root.config(menu=menubar)

        # Packed first so a tall editor can never push the status bar off-screen.
        self.status = ttk.Label(self.root, text="", anchor="w", padding=(16, 6), style="Status.TLabel")
        self.status.pack(fill="x", side="bottom")

        paned = ttk.PanedWindow(self.root, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.Frame(paned, padding=(16, 16, 12, 12), style="Side.TFrame")
        ttk.Label(left, text="Notes", style="Side.TLabel").pack(anchor="w")
        ttk.Label(left, text="Titles are not encrypted", style="SideMuted.TLabel").pack(anchor="w", pady=(0, 10))
        self.listbox = tk.Listbox(
            left, width=22, activestyle="none", exportselection=False, background=DARK,
            foreground=LIGHT, selectbackground=ACCENT, selectforeground=INK, highlightthickness=0,
        )
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<Double-Button-1>", lambda e: self.open_selected())
        self.listbox.bind("<Return>", lambda e: self.open_selected())
        paned.add(left, weight=1)

        right = ttk.Frame(paned, padding=(8, 16, 16, 12))
        editor_font = (MONO, 12 if MONO == "Ubuntu Mono" else 11)
        self.text = tk.Text(
            right, wrap="word", undo=True, font=editor_font, background=BG, foreground=INK,
            insertbackground=INK, selectbackground=ACCENT, selectforeground=INK,
            relief="flat", borderwidth=0, highlightthickness=1, highlightbackground=LINE,
            highlightcolor=ACCENT, padx=16, pady=14, spacing2=3, height=10, width=40,
        )
        sb = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        self.text.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.bind("<<Modified>>", lambda e: self._update_title())
        paned.add(right, weight=4)


    def _bind_shortcuts(self):
        shortcuts = {
            "n": self.new_note,
            "o": self.open_dialog,
            "s": self.save_note,
            "w": self.close_note,
            "l": lambda: self.lock("manual"),
        }
        for key, fn in shortcuts.items():
            handler = lambda e, fn=fn: (fn(), "break")[1]
            for k in (key, key.upper()):
                # Bind on the Text widget too, so its built-in Ctrl+O/Ctrl+N
                # emacs-style bindings don't fire first.
                self.root.bind(f"<{MOD}-{k}>", handler)
                self.text.bind(f"<{MOD}-{k}>", handler)
        for seq in ("<Key>", "<Button>", "<MouseWheel>", "<Motion>"):
            self.root.bind_all(seq, self._touch, add="+")

    def _set_editor_enabled(self, enabled: bool):
        if enabled:
            self.text.config(state="normal", background=BG, foreground=INK)
        else:
            self.text.config(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert(
                "1.0",
                "No note open.\n\n"
                f"{MOD_LABEL}+N  create a new encrypted note\n"
                f"{MOD_LABEL}+O  open a note (or double-click one on the left)\n\n"
                "Every note has its own password. " + NO_RECOVERY_WARNING,
            )
            self.text.edit_reset()
            self.text.edit_modified(False)
            self.text.config(state="disabled", background=PANEL, foreground=MUTED)

    def _update_title(self):
        if self.note_id is None:
            self.root.title(APP_NAME)
            self.status.config(text=self._status_msg or "No note open.")
            return
        dirty = "*" if self.text.edit_modified() else ""
        self.root.title(f"{dirty}{self.note_title or '(untitled)'} — {APP_NAME}")
        mins = self.autolock_seconds / 60
        self.status.config(text=f"Open: {self.note_title}   ·   auto-lock after {mins:g} min of inactivity")

    def _flash_status(self, msg: str):
        self._status_msg = msg if self.note_id is None else ""
        self.status.config(text=msg)

    def refresh_list(self):
        self._notes = self.store.list_notes()
        self.listbox.delete(0, "end")
        for n in self._notes:
            self.listbox.insert("end", n.title or "(untitled)")

    # --------------------------------------------------- dialog wrappers
    # (separate methods so tests can replace them)
    def _ask_password(self, title, prompt, confirm=False, warning=None, min_length=0):
        self._dialog_depth += 1
        try:
            return PasswordDialog(self.root, title, prompt, confirm, warning, min_length).result
        finally:
            self._dialog_depth -= 1
            self._touch()

    def _ask_string(self, title, prompt, initial=""):
        self._dialog_depth += 1
        try:
            return StringDialog(self.root, title, prompt, initial).result
        finally:
            self._dialog_depth -= 1
            self._touch()

    def _confirm(self, title, msg, kind="yesno"):
        self._dialog_depth += 1
        try:
            if kind == "yesnocancel":
                return messagebox.askyesnocancel(title, msg, parent=self.root)
            return messagebox.askyesno(title, msg, parent=self.root, icon="warning")
        finally:
            self._dialog_depth -= 1
            self._touch()

    def _error(self, title, msg):
        self._dialog_depth += 1
        try:
            messagebox.showerror(title, msg, parent=self.root)
        finally:
            self._dialog_depth -= 1

    def _busy(self, on: bool):
        self.root.config(cursor="watch" if on else "")
        self.root.update_idletasks()

    # ------------------------------------------------------ note actions
    def _show_note(self, note_id, title, text, key):
        self.note_id, self.note_title, self.key = note_id, title, key
        self._status_msg = ""
        self._set_editor_enabled(True)
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.edit_reset()  # no undo history back to "empty"
        self.text.edit_modified(False)
        self.text.mark_set("insert", "1.0")
        self.text.focus_set()
        self._touch()
        self._update_title()

    def _editor_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def _write(self, title=None):
        """Encrypt the editor contents with the in-memory key and save."""
        title = self.note_title if title is None else title
        blob = crypto.encrypt_note(title, self._editor_text(), self.key)
        self.store.save(self.note_id, blob)
        self.note_title = title
        self.text.edit_modified(False)
        self.refresh_list()
        self._update_title()

    def new_note(self):
        if not self.close_note():
            return
        title = self._ask_string("New note", "Title (stored unencrypted, shown in the note list):")
        if title is None:
            return
        title = title.strip() or "Untitled"
        pw = self._ask_password(
            "Set password",
            f"Choose a password for “{title}”.",
            confirm=True,
            warning=NO_RECOVERY_WARNING,
            min_length=MIN_PASSWORD_LEN,
        )
        if pw is None:
            return
        self._busy(True)
        try:
            key = crypto.derive_key(pw)
        finally:
            del pw
            self._busy(False)
        note_id = self.store.new_id()
        self.store.save(note_id, crypto.encrypt_note(title, "", key))
        self.refresh_list()
        self._show_note(note_id, title, "", key)

    def open_dialog(self):
        self.refresh_list()
        if not self._notes:
            self._flash_status("No notes yet. Use New Note to create one.")
            return
        self._dialog_depth += 1
        try:
            note_id = OpenDialog(self.root, self._notes).result
        finally:
            self._dialog_depth -= 1
        if note_id:
            self.open_note(note_id)

    def open_selected(self):
        sel = self.listbox.curselection()
        if sel:
            self.open_note(self._notes[sel[0]].note_id)

    def open_note(self, note_id: str):
        if note_id == self.note_id:
            return
        if not self.close_note():
            return
        try:
            blob = self.store.load(note_id)
            title = crypto.read_title(blob)
        except (OSError, crypto.FormatError) as exc:
            self._error("Cannot open note", f"This note file cannot be read:\n{exc}")
            return
        pw = self._ask_password("Unlock note", f"Enter the password for “{title}”.")
        if pw is None:
            return
        self._busy(True)
        try:
            title, text, key = crypto.decrypt_note(blob, pw)
        except crypto.DecryptionError:
            self._error(
                "Cannot open note",
                "Wrong password, or the note file is corrupted or was modified.\n\n"
                "Nothing was decrypted.",
            )
            return
        finally:
            del pw
            self._busy(False)
        self._show_note(note_id, title, text, key)
        del text

    def save_note(self):
        if self.note_id is None:
            return
        self._write()
        self._flash_status(f"Saved “{self.note_title}” (encrypted).")

    def close_note(self, ask=True) -> bool:
        """Close the open note and wipe it from the UI. Returns False if cancelled."""
        if self.note_id is None:
            return True
        if ask and self.text.edit_modified():
            ans = self._confirm(APP_NAME, f"Save changes to “{self.note_title}”?", kind="yesnocancel")
            if ans is None:
                return False
            if ans:
                self._write()
        self._wipe()
        return True

    def _wipe(self):
        # Python strings can't be zeroed in place; we drop every reference we
        # hold (editor buffer, undo stack, key) and let the GC reclaim them.
        self.note_id = self.note_title = None
        self.key = None
        self._status_msg = ""
        self._set_editor_enabled(False)
        gc.collect()
        self._update_title()

    def lock(self, reason="manual"):
        if self.note_id is None:
            return
        saved = False
        if self.text.edit_modified():
            self._write()  # encrypted autosave so no work is lost
            saved = True
        title = self.note_title
        self._wipe()
        why = "after inactivity" if reason == "inactivity" else ""
        extra = " Unsaved changes were saved (encrypted)." if saved else ""
        self._flash_status(f"Locked “{title}” {why}.{extra}".replace(" .", "."))

    def rename_note(self):
        if self.note_id is None:
            return
        new = self._ask_string("Rename note", "New title (stored unencrypted):", self.note_title or "")
        if new is None or not new.strip():
            return
        self._write(title=new.strip())

    def change_password(self):
        if self.note_id is None:
            self._flash_status("Open a note first to change its password.")
            return
        old = self._ask_password("Change password", f"Current password for “{self.note_title}”:")
        if old is None:
            return
        self._busy(True)
        try:
            ok = self.key.matches_password(old)
        finally:
            del old
            self._busy(False)
        if not ok:
            self._error("Change password", "The current password is wrong.")
            return
        new = self._ask_password(
            "Change password",
            "Choose a new password. The note will be re-encrypted with a new salt and key.",
            confirm=True,
            warning=NO_RECOVERY_WARNING,
            min_length=MIN_PASSWORD_LEN,
        )
        if new is None:
            return
        self._busy(True)
        try:
            self.key = crypto.derive_key(new)
        finally:
            del new
            self._busy(False)
        self._write()
        self._flash_status("Password changed; note re-encrypted.")

    def delete_note(self):
        if self.note_id is not None:
            note_id, title = self.note_id, self.note_title
        else:
            sel = self.listbox.curselection()
            if not sel:
                self._flash_status("Select or open a note to delete.")
                return
            note_id, title = self._notes[sel[0]].note_id, self._notes[sel[0]].title
        if not self._confirm("Delete note", f"Permanently delete “{title}”?\nThis cannot be undone."):
            return
        if note_id == self.note_id:
            self._wipe()
        self.store.delete(note_id)
        self.refresh_list()
        self._flash_status(f"Deleted “{title}”.")

    def show_security_info(self):
        messagebox.showinfo(
            "About Security",
            "Each note is encrypted with AES-256-GCM using a key derived from its own "
            "password with Argon2id and a unique random salt.\n\n"
            "Note titles are stored unencrypted so the note list can be shown.\n\n"
            + NO_RECOVERY_WARNING
            + "\n\nLibram cannot protect you from keyloggers, malware running as "
            "your user, or someone reading memory while a note is open."
            + f"\n\nNotes folder:\n{self.store.dir}",
            parent=self.root,
        )

    def exit_app(self):
        if self.close_note():
            self.root.destroy()

    # ------------------------------------------------------------ auto-lock
    def _touch(self, _event=None):
        self.last_activity = time.monotonic()

    def _autolock_tick(self):
        try:
            idle = time.monotonic() - self.last_activity
            if self.note_id is not None and self._dialog_depth == 0 and idle >= self.autolock_seconds:
                self.lock("inactivity")
        finally:
            self.root.after(1000, self._autolock_tick)


def main():
    if IS_WINDOWS:
        _windows_setup()
    root = tk.Tk()
    if IS_WINDOWS:
        try:
            root.iconbitmap(default=str(resource_path("assets/libram.ico")))
        except tk.TclError:
            pass  # missing icon is cosmetic
    try:
        store = NoteStore()
    except NotesDirError as exc:
        root.withdraw()
        messagebox.showerror(
            APP_NAME,
            f"Libram can't write to its notes folder:\n\n{exc.path}\n\n"
            "Move the Libram folder somewhere writable (for example Documents, "
            "or a USB stick that isn't read-only), or set the LIBRAM_DIR "
            "environment variable to a writable folder.",
        )
        root.destroy()
        sys.exit(1)
    LibramApp(root, store)
    root.mainloop()


if __name__ == "__main__":
    main()
