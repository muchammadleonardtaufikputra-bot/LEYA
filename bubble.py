#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FATIR Bubble — gelembung mengambang buat Jarvis LEYA (FATIR).

Bubble kecil (kayak chat head Messenger) yang selalu nempel di atas SEMUA
aplikasi Windows: Chrome, game, Word, apa pun. Jadi FATIR bisa dipanggil
tanpa pindah window.

Yang bisa dilakukan bubble ini:
  - Klik kiri  : tampilkan HUD FATIR ke depan (kalau main.py belum jalan,
                  bubble akan menjalankannya dulu). Kalau HUD lagi di depan,
                  klik akan meminimalkan HUD (toggle, kayak chat head).
  - Drag        : geser bubble ke mana saja. Posisi tersimpan otomatis.
  - Klik kanan  : menu — Tampilkan HUD / Sembunyikan HUD / Mute (F4) /
                  Ukuran bubble / Keluar.
  - Titik status: hijau = proses HUD jalan, abu-abu = HUD belum jalan.

Yang TIDAK bisa dilakukan bubble ini (jujur aja):
  - Bubble TIDAK tahu FATIR lagi "listening" atau ngomong. LEYA
    memang punya server dashboard (/api/wake, /api/command), tapi server
    itu mati secara default (baru nyala kalau tombol Remote Control
    dipencet), dan tiap panggilannya butuh token login yang kedaluwarsa.
    Jadi tidak ada kanal kontrol yang stabil buat bubble — bubble ini
    murni peluncur + tampil/sembunyi HUD, bukan remote control.
  - Klik bubble TIDAK otomatis menyalakan mic. Mic tetap dikontrol HUD
    (Gemini Live / tombol mute F4 di HUD).
  - Di game fullscreen tertentu, Windows tidak mengizinkan window lain
    merebut fokus — bubble tetap kelihatan, tapi klik mungkin tidak
    bisa memunculkan HUD sampai gamenya di-alt-tab dulu.

Cara pakai: taruh file ini SEJAJAR dengan main.py di folder LEYA,
lalu jalankan:  py -3.13 bubble.py
Atau jalankan fatir.bat (menjalankan main.py + bubble.py bersamaan).

Hanya butuh PyQt6 + Python standar (ctypes, json, subprocess). Tidak
membaca api_keys.json, tidak menyentuh API key apa pun.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PyQt6.QtWidgets import QApplication, QMenu, QWidget

# ---------------------------------------------------------------------------
# Warna — disamakan dengan tema HUD LEYA (gui/theme.py)
# ---------------------------------------------------------------------------
ACCENT = "#00d4ff"   # cyan utama HUD (C.PRI)
GREEN = "#00ff88"    # hijau status "jalan" (C.GREEN)
AMBER = "#ffb547"    # kuning (C.AMB)
GREY = "#5a6b72"     # abu-abu "belum jalan"
BG_DARK = "#00060a"  # latar HUD (C.BG)

LEYA_DIR = Path(__file__).resolve().parent
MAIN_PY = LEYA_DIR / "main.py"
CONFIG_FILE = LEYA_DIR / "bubble_config.json"

# Judul window HUD: "FATIR — LEYA" (nama asisten + versi).
HUD_TITLE_KEYS = ("FATIR", "LEYA", "JARVIS")

STATUS_CHECK_MS = 3000   # cek proses HUD tiap 3 detik
PULSE_MS = 120           # animasi denyut cincin


# ---------------------------------------------------------------------------
# Logika murni (tidak butuh Qt — bisa dites tanpa PyQt6)
# ---------------------------------------------------------------------------
def default_config() -> dict:
    """Isi default bubble_config.json."""
    return {
        "x": None,          # None = otomatis pojok kanan bawah
        "y": None,
        "size": 72,         # diameter bubble (px)
        "opacity": 0.9,     # 0.0 - 1.0
        "accent": ACCENT,
    }


def load_config(path: Path = CONFIG_FILE) -> dict:
    """Baca config; kalau rusak/hilang, pakai default (tidak pernah crash)."""
    cfg = default_config()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for key in cfg:
                if key in data:
                    cfg[key] = data[key]
    except (OSError, ValueError):
        pass
    # Amankan nilai di luar batas.
    try:
        cfg["size"] = max(48, min(128, int(cfg["size"])))
    except (TypeError, ValueError):
        cfg["size"] = 72
    try:
        cfg["opacity"] = max(0.3, min(1.0, float(cfg["opacity"])))
    except (TypeError, ValueError):
        cfg["opacity"] = 0.9
    if not isinstance(cfg.get("accent"), str) or not cfg["accent"].startswith("#"):
        cfg["accent"] = ACCENT
    return cfg


def save_config(cfg: dict, path: Path = CONFIG_FILE) -> bool:
    """Simpan config. Kembalikan False kalau gagal (misal folder read-only)."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        return True
    except OSError:
        return False


def clamp_position(x: int, y: int, size: int,
                   screen_w: int, screen_h: int, margin: int = 8) -> tuple[int, int]:
    """Jaga bubble tetap di dalam layar (biar tidak nyangkut di luar)."""
    x = max(margin, min(x, screen_w - size - margin))
    y = max(margin, min(y, screen_h - size - margin))
    return x, y


def default_position(screen_w: int, screen_h: int, size: int,
                     margin: int = 24) -> tuple[int, int]:
    """Posisi awal: pojok kanan bawah layar."""
    return (screen_w - size - margin, screen_h - size - margin)


def match_hud_title(title: str) -> bool:
    """Apakah judul window ini HUD FATIR? (pencocokan longgar)."""
    t = (title or "").upper()
    return any(k in t for k in HUD_TITLE_KEYS)


def hud_command_line_match(cmdline: str) -> bool:
    """Apakah baris perintah proses ini adalah main.py-nya LEYA?"""
    c = (cmdline or "").lower()
    return "main.py" in c and "leya" in c


def parse_process_lines(text: str) -> list[str]:
    """Pecah output PowerShell Get-CimInstance jadi daftar command line."""
    lines = []
    for line in (text or "").splitlines():
        line = line.strip()
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------------------
# Helper Windows (ctypes, stdlib saja — tanpa pywin32)
# Semua fungsi di sini aman dipanggil di OS lain: langsung return None/False.
# ---------------------------------------------------------------------------
def _user32():
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        return ctypes.windll.user32
    except Exception:
        return None


def find_hud_window():
    """Cari handle window HUD FATIR. Kembalikan None kalau tidak ketemu."""
    u32 = _user32()
    if u32 is None:
        return None
    import ctypes
    from ctypes import wintypes

    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _enum(hwnd, _lparam):
        if u32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(256)
            u32.GetWindowTextW(hwnd, buf, 256)
            if match_hud_title(buf.value):
                found.append(hwnd)
        return True

    try:
        u32.EnumWindows(_enum, 0)
    except Exception:
        return None
    return found[0] if found else None


def _allow_foreground(u32) -> None:
    """Trik standar: tekan-lepas Alt supaya SetForegroundWindow diizinkan."""
    import ctypes
    VK_MENU = 0x12
    KEYEVENTF_KEYUP = 0x0002
    try:
        u32.keybd_event(VK_MENU, 0, 0, 0)
        u32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass


def show_hud_window(hwnd) -> bool:
    """Munculkan HUD ke depan (restore kalau diminimize + foreground)."""
    u32 = _user32()
    if u32 is None or not hwnd:
        return False
    SW_RESTORE = 9
    try:
        if u32.IsIconic(hwnd):
            u32.ShowWindow(hwnd, SW_RESTORE)
        _allow_foreground(u32)
        u32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False


def hide_hud_window(hwnd) -> bool:
    """Minimize HUD (disembunyikan tapi proses tetap jalan)."""
    u32 = _user32()
    if u32 is None or not hwnd:
        return False
    SW_MINIMIZE = 6
    try:
        u32.ShowWindow(hwnd, SW_MINIMIZE)
        return True
    except Exception:
        return False


def is_hud_minimized(hwnd) -> bool:
    u32 = _user32()
    if u32 is None or not hwnd:
        return False
    try:
        return bool(u32.IsIconic(hwnd))
    except Exception:
        return False


def is_hud_foreground(hwnd) -> bool:
    u32 = _user32()
    if u32 is None or not hwnd:
        return False
    try:
        return u32.GetForegroundWindow() == hwnd
    except Exception:
        return False


def send_f4_to_hud(hwnd) -> bool:
    """Kirim tombol F4 ke HUD (F4 = MUTE di HUD LEYA).

    HUD harus dibawa ke depan dulu karena shortcut F4 milik window HUD.
    """
    u32 = _user32()
    if u32 is None or not hwnd:
        return False
    VK_F4 = 0x73
    KEYEVENTF_KEYUP = 0x0002
    try:
        show_hud_window(hwnd)
        time.sleep(0.15)
        u32.keybd_event(VK_F4, 0, 0, 0)
        u32.keybd_event(VK_F4, 0, KEYEVENTF_KEYUP, 0)
        return True
    except Exception:
        return False


def is_hud_process_running() -> bool:
    """Apakah ada proses python yang menjalankan main.py LEYA?

    Pakai PowerShell Get-CimInstance (tanpa psutil). Kalau gagal
    (misal PowerShell diblokir), anggap tidak jalan — bubble tetap bisa
    mencoba menjalankan main.py saat diklik.
    """
    if sys.platform != "win32":
        return False
    ps = (
        "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" "
        "| ForEach-Object { $_.CommandLine }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=10,
        )
        for line in parse_process_lines(out.stdout):
            if hud_command_line_match(line):
                return True
    except Exception:
        pass
    return False


def launch_hud() -> bool:
    """Jalankan main.py (pythonw biar tidak muncul jendela console).

    Kembalikan True kalau proses berhasil dibuat (bukan berarti HUD
    pasti tampil — kalau main.py error, cek jendela console/log).
    """
    if not MAIN_PY.exists():
        return False
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    cmd = [str(pythonw if pythonw.exists() else exe), str(MAIN_PY)]
    try:
        subprocess.Popen(
            cmd, cwd=str(LEYA_DIR),
            creationflags=subprocess.DETACHED_PROCESS
            | subprocess.CREATE_NEW_PROCESS_GROUP,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, close_fds=True,
        )
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Widget bubble
# ---------------------------------------------------------------------------
class FatirBubble(QWidget):
    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self._drag_offset = None      # QPoint saat mulai drag
        self._dragging = False
        self._press_pos = None        # posisi klik (buat bedakan klik vs drag)
        self._hud_running = False
        self._pulse = 0.0

        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowOpacity(float(cfg["opacity"]))
        self.setFixedSize(int(cfg["size"]), int(cfg["size"]))
        self.setToolTip(
            "FATIR — klik: tampilkan/sembunyikan HUD\n"
            "drag: pindah bubble • klik kanan: menu"
        )

        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._on_pulse)
        self._pulse_timer.start(PULSE_MS)

        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self.refresh_status)
        self._status_timer.start(STATUS_CHECK_MS)

        self.refresh_status()

    # -- gambar ---------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = self.width()
        cx = cy = size / 2.0
        r = size / 2.0 - 2

        accent = QColor(self.cfg.get("accent", ACCENT))

        # Lingkaran utama: gradasi radial cyan.
        grad = QRadialGradient(cx - r * 0.3, cy - r * 0.35, r * 1.2)
        grad.setColorAt(0.0, QColor("#0a3547"))
        grad.setColorAt(0.6, QColor(BG_DARK))
        grad.setColorAt(1.0, QColor("#000000"))
        p.setBrush(grad)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPoint(int(cx), int(cy)), int(r), int(r))

        # Cincin luar — berdenyut pelan kalau HUD jalan.
        alpha = 200
        if self._hud_running:
            alpha = int(140 + 90 * (0.5 + 0.5 * math.sin(self._pulse)))
        ring = QColor(accent)
        ring.setAlpha(alpha)
        p.setPen(QPen(ring, 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPoint(int(cx), int(cy)), int(r - 2), int(r - 2))

        # Huruf F (FATIR) di tengah.
        p.setPen(QColor(accent))
        font = QFont("Segoe UI", max(14, int(size * 0.38)), QFont.Weight.Bold)
        p.setFont(font)
        p.drawText(0, 0, size, size, Qt.AlignmentFlag.AlignCenter, "F")

        # Titik status di kanan bawah: hijau = HUD jalan, abu = belum.
        dot_r = max(5, size // 9)
        dot_cx = cx + r * 0.62
        dot_cy = cy + r * 0.62
        dot = QColor(GREEN if self._hud_running else GREY)
        p.setPen(QPen(QColor("#000000"), 1.5))
        p.setBrush(dot)
        p.drawEllipse(QPoint(int(dot_cx), int(dot_cy)), dot_r, dot_r)

    def _on_pulse(self):
        self._pulse += 0.35
        self.update()

    # -- status ---------------------------------------------------------
    def refresh_status(self):
        running = is_hud_process_running()
        if running != self._hud_running:
            self._hud_running = running
            tip = (
                "FATIR — HUD jalan, klik: tampilkan/sembunyikan\n"
                if running else
                "FATIR — HUD belum jalan, klik: jalankan HUD\n"
            )
            self.setToolTip(tip + "drag: pindah bubble • klik kanan: menu")
        self.update()

    # -- aksi HUD -------------------------------------------------------
    def toggle_hud(self):
        """Klik bubble: jalankan HUD kalau belum ada, kalau tidak toggle
        tampil/sembunyi."""
        hwnd = find_hud_window()
        if hwnd is None:
            if not is_hud_process_running():
                launch_hud()
            return
        if is_hud_minimized(hwnd) or not is_hud_foreground(hwnd):
            show_hud_window(hwnd)
        else:
            hide_hud_window(hwnd)

    # -- mouse: drag vs klik --------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.globalPosition().toPoint()
            self._drag_offset = event.globalPosition().toPoint() - self.pos()
            self._dragging = False

    def mouseMoveEvent(self, event):
        if self._drag_offset is None:
            return
        new_pos = event.globalPosition().toPoint() - self._drag_offset
        if (new_pos - self.pos()).manhattanLength() > 4:
            self._dragging = True
        if self._dragging:
            self.move(new_pos)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if not self._dragging and self._press_pos is not None:
            self.toggle_hud()
        elif self._dragging:
            self._save_position()
        self._drag_offset = None
        self._dragging = False
        self._press_pos = None

    def _save_position(self):
        pos = self.pos()
        self.cfg["x"] = int(pos.x())
        self.cfg["y"] = int(pos.y())
        save_config(self.cfg)

    # -- menu klik kanan -------------------------------------------------
    def contextMenuEvent(self, event):
        hwnd = find_hud_window()
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background-color: #010d14; color: #8ffcff; "
            "border: 1px solid #00d4ff; }"
            "QMenu::item:selected { background-color: #0d3347; }"
        )

        act_show = menu.addAction("Tampilkan HUD")
        act_show.triggered.connect(lambda: show_hud_window(hwnd) if hwnd else self.toggle_hud())
        act_hide = menu.addAction("Sembunyikan HUD")
        act_hide.triggered.connect(lambda: hide_hud_window(hwnd) if hwnd else None)
        act_mute = menu.addAction("Mute / Unmute (F4)")
        act_mute.triggered.connect(lambda: send_f4_to_hud(hwnd) if hwnd else None)
        menu.addSeparator()

        size_menu = menu.addMenu("Ukuran bubble")
        for label, px in (("Kecil (56)", 56), ("Sedang (72)", 72), ("Besar (96)", 96)):
            act = size_menu.addAction(label)
            act.triggered.connect(lambda _c, s=px: self._set_size(s))

        menu.addSeparator()
        act_quit = menu.addAction("Keluar (tutup bubble)")
        act_quit.triggered.connect(self._quit)

        menu.exec(event.globalPos())

    def _set_size(self, px: int):
        self.cfg["size"] = px
        self.setFixedSize(px, px)
        save_config(self.cfg)
        self.update()

    def _quit(self):
        self._save_position()
        QApplication.instance().quit()

    def closeEvent(self, _event):
        self._save_position()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("FATIR Bubble")

    cfg = load_config()
    bubble = FatirBubble(cfg)

    screen = app.primaryScreen()
    geo = screen.availableGeometry() if screen else None
    size = int(cfg["size"])
    if cfg.get("x") is not None and cfg.get("y") is not None and geo is not None:
        x, y = clamp_position(int(cfg["x"]), int(cfg["y"]), size,
                              geo.width(), geo.height())
    elif geo is not None:
        x, y = default_position(geo.width(), geo.height(), size)
    else:
        x, y = 100, 100
    bubble.move(x, y)
    bubble.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
