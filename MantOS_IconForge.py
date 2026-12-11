# -*- coding: utf-8 -*-
"""
MantOS IconForge
Multi-Resolution Windows .ICO & Complete Web Favicon Studio
Supports single and batch export from PNG, JPG, WebP, BMP, and TIFF.
"""
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass
try:
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MantOS.IconForge.1.0")
except Exception:
    pass

import os
import io
import sys
import json
import struct
import queue
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageOps
ctk = None

__version__ = "1.0.0"
__company__ = "MantOS"

if getattr(sys, "frozen", False):
    _APP_DIR = os.path.dirname(sys.executable)
    _RES_DIR = getattr(sys, "_MEIPASS", _APP_DIR)
else:
    _APP_DIR = os.path.dirname(os.path.abspath(__file__))
    _RES_DIR = _APP_DIR

_DEFAULT_OUT_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "MantOS IconForge")
_ALL_SIZES = (16, 24, 32, 48, 64, 128, 256)
_DEFAULT_SIZES = (16, 32, 48, 256)
_FAVICON_PNGS = (
    ("favicon-16x16.png", 16),
    ("favicon-32x32.png", 32),
    ("favicon-48x48.png", 48),
    ("mstile-150x150.png", 150),
    ("apple-touch-icon.png", 180),
    ("android-chrome-192x192.png", 192),
    ("android-chrome-512x512.png", 512),
)
_FAVICON_ICO_SIZES = (16, 32, 48)

# Fluent Dark Studio Palette
_BG_APP = "#070D19"
_BG_SURFACE = "#0F172A"
_BG_CARD = "#111C33"
_BG_INPUT = "#0B1222"
_BORDER = "#1E293B"
_BORDER_ACCENT = "#334155"
_TEXT_PRIMARY = "#F8FAFC"
_TEXT_SECONDARY = "#94A3B8"
_TEXT_MUTED = "#64748B"
_ACCENT_BLUE = "#2563EB"
_ACCENT_BLUE_HOVER = "#3B82F6"
_ACCENT_CYAN = "#38BDF8"
_ACCENT_GREEN = "#059669"
_ACCENT_GREEN_HOVER = "#10B981"


def _open_folder(path):
    try:
        os.makedirs(path, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _find_icon_path():
    for bd in (_RES_DIR, _APP_DIR, os.path.dirname(os.path.abspath(__file__))):
        if bd:
            cand = os.path.join(bd, "assets", "icons", "my_icon.ico")
            if os.path.isfile(cand):
                return cand
    return ""


def _apply_dwm_dark_titlebar(win):
    if os.name != "nt":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        dark = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), ctypes.sizeof(dark))
        caption_bgr = ctypes.c_int(0x00190D07)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption_bgr), ctypes.sizeof(caption_bgr))
        border_bgr = ctypes.c_int(0x003B291E)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_bgr), ctypes.sizeof(border_bgr))
    except Exception:
        pass


def _apply_mantos_icon(win):
    try:
        ico_path = _find_icon_path()
        if not ico_path:
            return
        try:
            win.iconbitmap(ico_path)
        except Exception:
            pass
        try:
            from PIL import ImageTk
            ico = Image.open(ico_path)
            best = ico
            for frame in range(10):
                try:
                    ico.seek(frame)
                    if ico.size[0] > best.size[0]:
                        best = ico.copy()
                except EOFError:
                    break
            p_lg = ImageTk.PhotoImage(best.convert("RGBA").resize((256, 256), Image.LANCZOS))
            p_sm = ImageTk.PhotoImage(best.convert("RGBA").resize((32, 32), Image.LANCZOS))
            win._mantos_icons = (p_lg, p_sm)
            win.wm_iconphoto(isinstance(win, tk.Tk), p_lg, p_sm)
        except Exception:
            pass
    except Exception:
        pass


def _prepare_square_rgba(src_img, fit_mode="fit"):
    img = ImageOps.exif_transpose(src_img).convert("RGBA")
    w, h = img.size
    if w == h:
        return img
    if fit_mode == "stretch":
        side = max(w, h)
        return img.resize((side, side), Image.LANCZOS)
    if fit_mode == "crop":
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        return img.crop((left, top, left + side, top + side))
    side = max(w, h)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(img, ((side - w) // 2, (side - h) // 2), img)
    return canvas


def _pack_ico_bytes(square_img, sizes):
    if not sizes:
        raise ValueError("Select at least one ICO resolution.")
    ordered = sorted(set(int(s) for s in sizes))
    entries = []
    for size in ordered:
        resized = square_img.resize((size, size), Image.LANCZOS)
        buf = io.BytesIO()
        resized.save(buf, "PNG")
        entries.append((size, buf.getvalue()))

    out = io.BytesIO()
    n = len(entries)
    out.write(struct.pack("<HHH", 0, 1, n))
    offset = 6 + n * 16
    for s, data in entries:
        dim = 0 if s >= 256 else s
        out.write(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    for _, data in entries:
        out.write(data)
    return out.getvalue()


def build_ico_bytes(src_path, sizes=_DEFAULT_SIZES, fit_mode="fit"):
    with Image.open(src_path) as raw:
        square = _prepare_square_rgba(raw, fit_mode=fit_mode)
    return _pack_ico_bytes(square, sizes)


def build_favicon_pack(src_path, dest_dir, fit_mode="fit", app_name="MantOS Web App"):
    os.makedirs(dest_dir, exist_ok=True)
    with Image.open(src_path) as raw:
        square = _prepare_square_rgba(raw, fit_mode=fit_mode)

    created = []
    # 1. Classic multi-size favicon.ico (16, 32, 48)
    ico_path = os.path.join(dest_dir, "favicon.ico")
    with open(ico_path, "wb") as f:
        f.write(_pack_ico_bytes(square, _FAVICON_ICO_SIZES))
    created.append(ico_path)

    # 2. All standard PNG favicon sizes (browser, iOS Apple Touch, Android Chrome PWA, Edge tile)
    for fname, sz in _FAVICON_PNGS:
        out_png = os.path.join(dest_dir, fname)
        square.resize((sz, sz), Image.LANCZOS).save(out_png, "PNG")
        created.append(out_png)

    # 3. site.webmanifest
    manifest = {
        "name": app_name,
        "short_name": app_name,
        "icons": [
            {"src": "/android-chrome-192x192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/android-chrome-512x512.png", "sizes": "512x512", "type": "image/png"},
        ],
        "theme_color": "#070D19",
        "background_color": "#070D19",
        "display": "standalone",
    }
    manifest_path = os.path.join(dest_dir, "site.webmanifest")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    created.append(manifest_path)

    # 4. HTML head snippet
    html_snippet = (
        '<link rel="icon" href="/favicon.ico" sizes="any">\n'
        '<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">\n'
        '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">\n'
        '<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">\n'
        '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
        '<link rel="manifest" href="/site.webmanifest">\n'
        '<meta name="theme-color" content="#070D19">\n'
    )
    tags_path = os.path.join(dest_dir, "favicon-tags.txt")
    with open(tags_path, "w", encoding="utf-8") as f:
        f.write(html_snippet)
    created.append(tags_path)
    return created


def run_cli(args):
    use_favicon = "--favicon" in args
    site_name = ""
    pos = []
    i = 0
    while i < len(args):
        if args[i] == "--favicon":
            i += 1
        elif args[i] == "--name" and i + 1 < len(args):
            site_name = args[i + 1].strip()
            i += 2
        elif args[i].startswith("--"):
            i += 1
        else:
            pos.append(args[i])
            i += 1
    if len(pos) < 1:
        print("Usage: MantOS_IconForge.py --cli <input_image> [output_path] [--favicon] [--name \"Site Name\"]")
        return 1
    src = pos[0]
    if not os.path.isfile(src):
        print(f"[ERROR] Input image not found: {src}")
        return 1
    stem = os.path.splitext(os.path.basename(src))[0] or "icon"
    if use_favicon:
        out_dir = pos[1] if len(pos) >= 2 else os.path.join(_DEFAULT_OUT_DIR, f"{stem}_favicons")
        files = build_favicon_pack(src, out_dir, fit_mode="fit", app_name=site_name or stem)
        print(f"[OK] Favicon pack created ({len(files)} files) -> {out_dir}")
        return 0
    out_path = pos[1] if len(pos) >= 2 else os.path.join(_DEFAULT_OUT_DIR, f"{stem}.ico")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    data = build_ico_bytes(src, sizes=_DEFAULT_SIZES, fit_mode="fit")
    with open(out_path, "wb") as f:
        f.write(data)
    print(f"[OK] ICO created ({len(data)} bytes) with {list(_DEFAULT_SIZES)} -> {out_path}")
    return 0


class IconForgeApp:
    FIT_OPTIONS = {
        "Fit & Pad (Transparent)": "fit",
        "Center Square Crop": "crop",
        "Stretch Square": "stretch",
    }
    EXPORT_MODES = ("Windows .ICO", "Favicon Pack", "Both")

    def __init__(self):
        global ctk
        if ctk is None:
            import customtkinter as _ctk
            ctk = _ctk
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk(fg_color=_BG_APP)
        self.root.title(f"MantOS IconForge v{__version__}")

        self._files = []
        self._out_dir = _DEFAULT_OUT_DIR
        self._ui_queue = queue.Queue()
        self._is_converting = False
        self._preview_photo = None
        self._size_vars = {}
        self._size_checks = []

        self._build_ui()

        self.root.update_idletasks()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        req_w = self.root.winfo_reqwidth() + 8
        req_h = self.root.winfo_reqheight() + 8
        min_w = min(req_w, sw - 40)
        min_h = min(req_h, sh - 60)
        w = min(sw - 40, max(min_w, 940))
        h = min(sh - 60, max(min_h, 640))
        self.root.minsize(min_w, min_h)
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        _apply_mantos_icon(self.root)
        _apply_dwm_dark_titlebar(self.root)
        self.root.after(260, lambda: (_apply_mantos_icon(self.root), _apply_dwm_dark_titlebar(self.root)))

        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)
        self.root.after(60, self._poll_ui_queue)

    def _font(self, size, weight="normal"):
        return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)

    def _build_ui(self):
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        # ── Header ──────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self.root, fg_color=_BG_SURFACE, corner_radius=0,
                           border_width=1, border_color=_BORDER)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(hdr, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w", padx=(18, 10), pady=10)
        ctk.CTkLabel(
            title_box, text="MantOS IconForge", font=self._font(16, "bold"),
            text_color=_TEXT_PRIMARY, anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box, text="Windows .ICO & Web Favicon Studio",
            font=self._font(10), text_color=_TEXT_SECONDARY, anchor="w"
        ).pack(anchor="w")

        ctk.CTkLabel(
            hdr, text=f"v{__version__}", font=self._font(10, "bold"),
            fg_color="#1E3A8A", text_color="#93C5FD", corner_radius=7, padx=10, pady=4
        ).grid(row=0, column=1, sticky="e", padx=(0, 18), pady=10)

        # ── Main 2-Column Workspace ─────────────────────────────────────────
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.grid(row=1, column=0, sticky="nsew", padx=16, pady=(12, 8))
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=0)
        main.grid_rowconfigure(0, weight=1)

        # Left Panel: Input Queue & Preview
        left = ctk.CTkFrame(main, fg_color=_BG_CARD, corner_radius=12,
                            border_width=1, border_color=_BORDER)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)

        top_row = ctk.CTkFrame(left, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))
        top_row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            top_row, text="Source Images", font=self._font(13, "bold"),
            text_color=_TEXT_PRIMARY, anchor="w"
        ).grid(row=0, column=0, sticky="w")

        file_btns = ctk.CTkFrame(top_row, fg_color="transparent")
        file_btns.grid(row=0, column=1, sticky="e")
        ctk.CTkButton(
            file_btns, text="Browse", width=88, height=28, corner_radius=7,
            fg_color=_ACCENT_BLUE, hover_color=_ACCENT_BLUE_HOVER, text_color="#FFFFFF",
            font=self._font(11, "bold"), command=self._browse
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            file_btns, text="Clear", width=56, height=28, corner_radius=7,
            fg_color="#1E293B", hover_color=_BORDER_ACCENT, text_color=_TEXT_SECONDARY,
            font=self._font(11, "bold"), command=self._clear_files
        ).pack(side="left")

        list_wrap = ctk.CTkFrame(left, fg_color=_BG_INPUT, corner_radius=10,
                                 border_width=1, border_color=_BORDER_ACCENT)
        list_wrap.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 10))
        list_wrap.grid_columnconfigure(0, weight=1)
        list_wrap.grid_rowconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            list_wrap, bg=_BG_INPUT, fg=_TEXT_PRIMARY, font=("Segoe UI", 10),
            relief=tk.FLAT, selectbackground=_ACCENT_BLUE, selectforeground="#FFFFFF",
            borderwidth=0, highlightthickness=0, height=6
        )
        sb = ctk.CTkScrollbar(list_wrap, orientation="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        sb.grid(row=0, column=1, sticky="ns", padx=(4, 6), pady=8)
        self.listbox.bind("<<ListboxSelect>>", self._on_select_file)

        # Clean Compact Preview Strip
        prev_card = ctk.CTkFrame(left, fg_color=_BG_SURFACE, corner_radius=10,
                                 border_width=1, border_color=_BORDER)
        prev_card.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 14))
        prev_card.grid_columnconfigure(1, weight=1)

        self.lbl_thumb = ctk.CTkLabel(
            prev_card, text="Preview", width=68, height=68, corner_radius=8,
            fg_color=_BG_INPUT, text_color=_TEXT_MUTED, font=self._font(10)
        )
        self.lbl_thumb.grid(row=0, column=0, padx=10, pady=10)

        prev_info = ctk.CTkFrame(prev_card, fg_color="transparent")
        prev_info.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=10)
        prev_info.grid_columnconfigure(0, weight=1)
        self.lbl_prev_name = ctk.CTkLabel(
            prev_info, text="No image selected", font=self._font(12, "bold"),
            text_color=_TEXT_PRIMARY, anchor="w", wraplength=320
        )
        self.lbl_prev_name.grid(row=0, column=0, sticky="ew")
        self.lbl_prev_meta = ctk.CTkLabel(
            prev_info, text="PNG, JPG, WebP, BMP & TIFF",
            font=self._font(11), text_color=_TEXT_SECONDARY, anchor="w", justify="left", wraplength=320
        )
        self.lbl_prev_meta.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        # Right Panel: Tidy Form Settings
        right = ctk.CTkFrame(main, fg_color=_BG_CARD, corner_radius=12,
                             border_width=1, border_color=_BORDER)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right, text="Export Settings", font=self._font(13, "bold"),
            text_color=_TEXT_PRIMARY, anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        self.seg_export = ctk.CTkSegmentedButton(
            right, values=list(self.EXPORT_MODES), corner_radius=8, height=28,
            fg_color=_BG_INPUT, selected_color=_ACCENT_BLUE, selected_hover_color=_ACCENT_BLUE_HOVER,
            unselected_color=_BG_INPUT, unselected_hover_color="#1E293B",
            text_color=_TEXT_PRIMARY, font=self._font(11, "bold"),
            command=self._on_export_mode_change
        )
        self.seg_export.set("Both")
        self.seg_export.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 3))

        self.lbl_mode_note = ctk.CTkLabel(
            right, text="Exports .ico + full web favicon folder",
            font=self._font(10), text_color=_TEXT_MUTED, anchor="w"
        )
        self.lbl_mode_note.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))

        ctk.CTkLabel(
            right, text="ICO Resolutions", font=self._font(10, "bold"),
            text_color=_TEXT_SECONDARY, anchor="w"
        ).grid(row=3, column=0, sticky="w", padx=14)

        res_grid = ctk.CTkFrame(right, fg_color=_BG_SURFACE, corner_radius=9,
                                border_width=1, border_color=_BORDER)
        res_grid.grid(row=4, column=0, sticky="ew", padx=14, pady=(3, 10))
        for col in range(4):
            res_grid.grid_columnconfigure(col, weight=1)

        for idx, sz in enumerate(_ALL_SIZES):
            var = tk.BooleanVar(value=(sz in _DEFAULT_SIZES))
            self._size_vars[sz] = var
            cb = ctk.CTkCheckBox(
                res_grid, text=f"{sz}", variable=var, width=54,
                font=self._font(10), text_color=_TEXT_PRIMARY,
                fg_color=_ACCENT_BLUE, hover_color=_ACCENT_BLUE_HOVER,
                border_color=_BORDER_ACCENT, checkbox_width=16, checkbox_height=16
            )
            cb.grid(row=idx // 4, column=idx % 4, sticky="w", padx=8, pady=5)
            self._size_checks.append(cb)

        # Clean 2-column Form for Aspect Fit + Site Name
        form = ctk.CTkFrame(right, fg_color="transparent")
        form.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 10))
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Aspect Fit:", font=self._font(10, "bold"),
                     text_color=_TEXT_SECONDARY).grid(row=0, column=0, sticky="w", padx=(0, 10), pady=(0, 8))
        self.cmb_fit = ctk.CTkOptionMenu(
            form, values=list(self.FIT_OPTIONS.keys()), height=28, corner_radius=8,
            fg_color=_BG_INPUT, button_color="#1E293B", button_hover_color=_ACCENT_BLUE,
            text_color=_TEXT_PRIMARY, font=self._font(11)
        )
        self.cmb_fit.set("Fit & Pad (Transparent)")
        self.cmb_fit.grid(row=0, column=1, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(form, text="Site Name:", font=self._font(10, "bold"),
                     text_color=_TEXT_SECONDARY).grid(row=1, column=0, sticky="w", padx=(0, 10))
        self.entry_site_name = ctk.CTkEntry(
            form, placeholder_text="Optional (site.webmanifest)", height=28, corner_radius=8,
            fg_color=_BG_INPUT, border_color=_BORDER_ACCENT, text_color=_TEXT_PRIMARY,
            placeholder_text_color=_TEXT_MUTED, font=self._font(11)
        )
        self.entry_site_name.grid(row=1, column=1, sticky="ew")

        # Output Folder Card
        out_card = ctk.CTkFrame(right, fg_color=_BG_SURFACE, corner_radius=9,
                                border_width=1, border_color=_BORDER)
        out_card.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 14))
        out_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            out_card, text="Output Folder", font=self._font(10, "bold"),
            text_color=_TEXT_SECONDARY, anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(7, 2))
        self.lbl_outdir = ctk.CTkLabel(
            out_card, text=self._out_dir, font=self._font(10), text_color=_TEXT_PRIMARY,
            anchor="w", justify="left", wraplength=260
        )
        self.lbl_outdir.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))

        out_btns = ctk.CTkFrame(out_card, fg_color="transparent")
        out_btns.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
        out_btns.grid_columnconfigure(0, weight=1)
        out_btns.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(
            out_btns, text="Change", width=70, height=26, corner_radius=7,
            fg_color="#1E293B", hover_color=_BORDER_ACCENT, text_color=_TEXT_PRIMARY,
            font=self._font(10, "bold"), command=self._change_outdir
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            out_btns, text="Open Folder", width=85, height=26, corner_radius=7,
            fg_color="#1E293B", hover_color=_ACCENT_BLUE, text_color="#93C5FD",
            font=self._font(10, "bold"), command=lambda: _open_folder(self._out_dir)
        ).grid(row=0, column=1, sticky="ew")

        # ── Bottom Action Bar ───────────────────────────────────────────────
        bottom = ctk.CTkFrame(self.root, fg_color=_BG_CARD, corner_radius=12,
                              border_width=1, border_color=_BORDER)
        bottom.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 5))
        bottom.grid_columnconfigure(0, weight=1)

        self.progress = ctk.CTkProgressBar(bottom, height=5, corner_radius=3,
                                           fg_color=_BG_INPUT, progress_color=_ACCENT_CYAN)
        self.progress.grid(row=0, column=0, sticky="ew", padx=14, pady=(8, 4))
        self.progress.set(0)

        self.lbl_status = ctk.CTkLabel(
            bottom, text="Ready  •  Select one or more images to generate .ico / favicon packs.",
            font=self._font(11), text_color=_TEXT_SECONDARY, anchor="w"
        )
        self.lbl_status.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 6))

        btn_bar = ctk.CTkFrame(bottom, fg_color="transparent")
        btn_bar.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 10))
        btn_bar.grid_columnconfigure(0, weight=3)
        btn_bar.grid_columnconfigure(1, weight=1)
        btn_bar.grid_columnconfigure(2, weight=1)

        self.btn_convert = ctk.CTkButton(
            btn_bar, text="Build Icons & Favicons", width=150, height=34, corner_radius=8,
            fg_color="#1E293B", hover_color=_ACCENT_GREEN_HOVER, text_color=_TEXT_MUTED,
            font=self._font(12, "bold"), state="disabled", command=self._start_convert
        )
        self.btn_convert.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_bar, text="Help", width=70, height=34, corner_radius=8,
            fg_color="#1E3A8A", hover_color=_ACCENT_BLUE, text_color="#E2E8F0",
            font=self._font(12, "bold"), command=self._open_help
        ).grid(row=0, column=1, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_bar, text="Exit", width=70, height=34, corner_radius=8,
            fg_color="#1E293B", hover_color=_BORDER_ACCENT, text_color="#CBD5E1",
            font=self._font(12, "bold"), command=self.root.destroy
        ).grid(row=0, column=2, sticky="ew")

        # ── Footer ──────────────────────────────────────────────────────────
        ftr = ctk.CTkFrame(self.root, fg_color="transparent")
        ftr.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 6))
        ftr.grid_columnconfigure(0, weight=1)

        l_ftr = ctk.CTkLabel(ftr, text="© 2026 | A product by MantOS", font=self._font(10),
                             text_color="#60A5FA", cursor="hand2")
        l_ftr.grid(row=0, column=0, sticky="w")
        l_ftr.bind("<Button-1>", lambda _e: webbrowser.open("https://mantos.in/"))

        r_ftr = ctk.CTkLabel(ftr, text="Developed By - Mantra Riziya", font=self._font(10, "bold"),
                             text_color=_TEXT_SECONDARY, cursor="hand2")
        r_ftr.grid(row=0, column=1, sticky="e")
        r_ftr.bind("<Button-1>", lambda _e: webbrowser.open("https://github.com/mantrariziya"))

    def _on_export_mode_change(self, val):
        if val == "Windows .ICO":
            self.lbl_mode_note.configure(text="Exports single/batch Windows .ico files")
            self.btn_convert.configure(text="Build ICO Files")
            for cb in self._size_checks:
                cb.configure(state="normal")
            self.entry_site_name.configure(state="disabled")
        elif val == "Favicon Pack":
            self.lbl_mode_note.configure(text="Exports favicon.ico, PNGs, webmanifest & HTML")
            self.btn_convert.configure(text="Build Favicon Pack")
            for cb in self._size_checks:
                cb.configure(state="disabled")
            self.entry_site_name.configure(state="normal")
        else:
            self.lbl_mode_note.configure(text="Exports .ico + full web favicon folder")
            self.btn_convert.configure(text="Build Icons & Favicons")
            for cb in self._size_checks:
                cb.configure(state="normal")
            self.entry_site_name.configure(state="normal")

    def _open_help(self):
        hw = ctk.CTkToplevel(self.root, fg_color=_BG_APP)
        hw.title("Help - MantOS IconForge")
        hw.transient(self.root)
        hw.grab_set()
        hw.grid_columnconfigure(0, weight=1)
        hw.grid_rowconfigure(0, weight=1)
        _apply_mantos_icon(hw)
        _apply_dwm_dark_titlebar(hw)
        hw.after(260, lambda: (_apply_mantos_icon(hw), _apply_dwm_dark_titlebar(hw)))

        hcard = ctk.CTkFrame(hw, fg_color=_BG_CARD, corner_radius=12,
                             border_width=1, border_color=_BORDER)
        hcard.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        hcard.grid_columnconfigure(0, weight=1)
        hcard.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(hcard, text="MantOS IconForge - How to Use", font=self._font(15, "bold"),
                     text_color=_TEXT_PRIMARY, anchor="w").grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        ctk.CTkLabel(hcard, text="Windows .ICO & Complete Website Favicon Pack Generator", font=self._font(11),
                     text_color=_TEXT_SECONDARY, anchor="w").grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))

        hbox = ctk.CTkTextbox(
            hcard, corner_radius=10, fg_color=_BG_INPUT, text_color="#E2E8F0",
            border_width=1, border_color=_BORDER_ACCENT, font=self._font(12), wrap="word"
        )
        hbox.grid(row=2, column=0, sticky="nsew", padx=16)
        hbox.insert("1.0", (
            "MantOS IconForge - How to Use\n\n"
            "1. Click Browse Images to select one or more source images (PNG, JPG, WebP, BMP, or TIFF).\n"
            "2. Choose Export Target:\n"
            "   - Windows .ICO: Generates <name>.ico with your checked icon sizes (default: 16, 32, 48, 256 px).\n"
            "   - Favicon Pack: Generates a complete website folder containing:\n"
            "     * favicon.ico (16, 32, 48 px)\n"
            "     * favicon-16x16.png, favicon-32x32.png, favicon-48x48.png\n"
            "     * apple-touch-icon.png (180x180)\n"
            "     * android-chrome-192x192.png & android-chrome-512x512.png\n"
            "     * mstile-150x150.png\n"
            "     * site.webmanifest & favicon-tags.txt (ready-to-paste HTML links)\n"
            "   - Both: Generates both the Windows .ico and the complete Favicon Pack folder.\n"
            "3. Choose Non-Square Handling (Fit & Pad Transparent, Center Square Crop, or Stretch).\n"
            "4. Click Build to generate files into Pictures\\MantOS IconForge and open the output folder.\n\n"
            "CLI Mode:\n"
            "- MantOS - IconForge.exe --cli <input.png> [output.ico]\n"
            "- MantOS - IconForge.exe --cli <input.png> [output_dir] --favicon"
        ))
        hbox.configure(state="disabled")

        ctk.CTkButton(
            hcard, text="Close", width=100, height=34, corner_radius=8,
            fg_color=_ACCENT_BLUE, hover_color=_ACCENT_BLUE_HOVER, text_color="#FFFFFF",
            font=self._font(12, "bold"), command=hw.destroy
        ).grid(row=3, column=0, sticky="ew", padx=16, pady=(12, 14))

        hw.update_idletasks()
        psw, psh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        rw, rh = min(max(580, hw.winfo_reqwidth() + 16), psw - 60), min(max(440, hw.winfo_reqheight() + 16), psh - 60)
        hw.minsize(rw, rh)
        hw.geometry(f"{rw}x{rh}+{(psw - rw) // 2}+{(psh - rh) // 2}")

    def _poll_ui_queue(self):
        while True:
            try:
                cb = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                cb()
            except tk.TclError:
                pass
        self.root.after(60, self._poll_ui_queue)

    def _set_convert_enabled(self, enabled):
        if enabled:
            self.btn_convert.configure(state="normal", fg_color=_ACCENT_GREEN, text_color="#FFFFFF")
        else:
            self.btn_convert.configure(state="disabled", fg_color="#1E293B", text_color=_TEXT_MUTED)

    def _browse(self):
        files = filedialog.askopenfilenames(
            title="Select Source Images",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.tga"), ("All Files", "*.*")]
        )
        if not files:
            return
        self._files = list(files)
        self.listbox.delete(0, tk.END)
        for f in self._files:
            self.listbox.insert(tk.END, os.path.basename(f))
        self.listbox.selection_set(0)
        self._update_preview(self._files[0])
        self.progress.set(0)
        self._set_convert_enabled(True)
        self.lbl_status.configure(text=f"{len(self._files)} image(s) queued.", text_color="#CBD5E1")

    def _clear_files(self):
        self._files = []
        self.listbox.delete(0, tk.END)
        self._preview_photo = None
        self.lbl_thumb.configure(image=None, text="Preview")
        self.lbl_prev_name.configure(text="No image selected")
        self.lbl_prev_meta.configure(text="PNG, JPG, WebP, BMP & TIFF")
        self.progress.set(0)
        self._set_convert_enabled(False)
        self.lbl_status.configure(text="Ready  •  Select one or more images to generate .ico / favicon packs.", text_color=_TEXT_SECONDARY)

    def _on_select_file(self, _evt):
        sel = self.listbox.curselection()
        if sel and sel[0] < len(self._files):
            self._update_preview(self._files[sel[0]])

    def _update_preview(self, path):
        try:
            with Image.open(path) as img:
                w, h = img.size
                mode = img.mode
                sq = _prepare_square_rgba(img, fit_mode="fit")
                thumb = sq.resize((60, 60), Image.LANCZOS)
                self._preview_photo = ctk.CTkImage(light_image=thumb, dark_image=thumb, size=(60, 60))
                self.lbl_thumb.configure(image=self._preview_photo, text="")
                self.lbl_prev_name.configure(text=os.path.basename(path))
                self.lbl_prev_meta.configure(text=f"Source: {w} x {h} px  •  Mode: {mode}")
        except Exception as e:
            self.lbl_prev_name.configure(text=os.path.basename(path))
            self.lbl_prev_meta.configure(text=f"Preview unavailable: {e}")

    def _change_outdir(self):
        d = filedialog.askdirectory(
            title="Select Output Folder",
            initialdir=self._out_dir if os.path.isdir(self._out_dir) else os.path.expanduser("~")
        )
        if d:
            self._out_dir = d
            self.lbl_outdir.configure(text=d)

    def _start_convert(self):
        if self._is_converting or not self._files:
            return
        export_mode = self.seg_export.get()
        sizes = [sz for sz, var in self._size_vars.items() if var.get()]
        if export_mode in ("Windows .ICO", "Both") and not sizes:
            self.lbl_status.configure(text="Select at least one resolution checkbox for .ICO.", text_color="#F87171")
            return
        fit_mode = self.FIT_OPTIONS.get(self.cmb_fit.get(), "fit")
        site_name = self.entry_site_name.get().strip()
        files_snap = list(self._files)
        out_dir = self._out_dir
        self._is_converting = True
        self._set_convert_enabled(False)
        self.progress.set(0)
        threading.Thread(
            target=self._convert_worker,
            args=(files_snap, out_dir, sizes, fit_mode, export_mode, site_name),
            daemon=True,
        ).start()

    def _convert_worker(self, files, out_dir, sizes, fit_mode, export_mode, site_name):
        total = len(files)
        done = 0
        errors = []
        used_names = set()
        try:
            os.makedirs(out_dir, exist_ok=True)
            for idx, fpath in enumerate(files, start=1):
                stem = os.path.splitext(os.path.basename(fpath))[0] or "icon"
                cand = stem
                suffix = 2
                while cand.lower() in used_names:
                    cand = f"{stem}_{suffix}"
                    suffix += 1
                used_names.add(cand.lower())
                self._ui_queue.put(lambda n=os.path.basename(fpath), i=idx, t=total: self.lbl_status.configure(
                    text=f"Generating ({i}/{t}): {n}...", text_color="#60A5FA"
                ))
                try:
                    if export_mode in ("Windows .ICO", "Both"):
                        out_ico = os.path.join(out_dir, cand + ".ico")
                        data = build_ico_bytes(fpath, sizes=sizes, fit_mode=fit_mode)
                        with open(out_ico, "wb") as f:
                            f.write(data)
                    if export_mode in ("Favicon Pack", "Both"):
                        fav_dir = os.path.join(out_dir, f"{cand}_favicons")
                        build_favicon_pack(fpath, fav_dir, fit_mode=fit_mode, app_name=site_name or cand)
                    done += 1
                except Exception as e:
                    errors.append(f"{os.path.basename(fpath)}: {e}")
                frac = idx / total
                self._ui_queue.put(lambda v=frac: self.progress.set(v))

            if errors:
                msg = f"{done}/{total} built. Errors: " + "; ".join(errors[:3])
                self._ui_queue.put(lambda m=msg: self.lbl_status.configure(text=m, text_color="#F87171"))
            else:
                self._ui_queue.put(lambda d=done, o=out_dir, m=export_mode: self.lbl_status.configure(
                    text=f"[OK] {d} item(s) exported ({m}) -> {o}", text_color="#34D399"
                ))
                self._ui_queue.put(lambda o=out_dir: _open_folder(o))
        except Exception as e:
            self._ui_queue.put(lambda err=str(e): self.lbl_status.configure(text=f"Output error: {err}", text_color="#F87171"))
        finally:
            def _finish():
                self._is_converting = False
                self._set_convert_enabled(bool(self._files))
            self._ui_queue.put(_finish)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    if "--cli" in sys.argv:
        idx = sys.argv.index("--cli")
        sys.exit(run_cli(sys.argv[idx + 1:]))
    IconForgeApp().run()
