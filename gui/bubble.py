"""gui/bubble.py — FATIR Bubble, chat-head yang terintegrasi ke HUD.

Bubble kecil (kayak chat head Messenger) yang muncul saat HUD diminimize
dan hilang lagi saat HUD kembali utuh. Satu aplikasi, satu proses — tidak
ada lagi bubble.py terpisah yang harus dijalankan sendiri.

Alurnya (diatur MainWindow di gui/window.py):
  - Jalankan `py -3.13 main.py` seperti biasa -> HUD utuh tampil, bubble
    TIDAK tampil.
  - Klik minimize (_) di HUD -> HUD disembunyikan, bubble muncul di atas
    semua aplikasi (Chrome, game, Word, apa pun).
  - Klik bubble -> HUD kembali utuh ke depan, bubble menghilang.
  - Klik X di HUD -> seluruh aplikasi keluar, termasuk bubble.

Yang bisa dilakukan bubble ini:
  - Klik kiri  : HUD kembali utuh ke depan.
  - Drag        : geser bubble ke mana saja. Posisi tersimpan otomatis.
  - Klik kanan  : menu — Tampilkan HUD / Mute-Unmute (F4) /
                  Ukuran bubble / Keluar (tutup aplikasi).
  - Titik status: hijau = mic hidup, kuning = mic di-mute (F4).

Yang TIDAK bisa dilakukan bubble ini (jujur aja):
  - Klik bubble TIDAK otomatis menyalakan mic. Mic tetap dikontrol HUD
    (Gemini Live / tombol mute F4 di HUD).
  - Di game fullscreen tertentu, Windows tidak mengizinkan window lain
    merebut fokus — bubble tetap kelihatan, tapi HUD mungkin baru muncul
    setelah gamenya di-alt-tab dulu.
  - Kalau bubble hilang dari layar (misal kena Win+D lalu tidak balik),
    tekan Win+D sekali lagi, atau tutup lewat Task Manager lalu jalankan
    `py -3.13 main.py` lagi. Bubble adalah satu-satunya jalan kembali
    saat HUD tersembunyi — tidak ada tombol di taskbar.

Tidak membaca api_keys.json, tidak menyentuh API key apa pun. Warna dan
font mengikuti palet HUD (gui/theme.py C dan gui/style.py) supaya ikut
berubah kalau Leon ganti warna tema.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PyQt6.QtCore import QPoint, QPointF, Qt, QTimer
from PyQt6.QtGui import (QColor, QFont, QPainter, QPainterPath, QPen,
                           QRadialGradient)
from PyQt6.QtWidgets import QApplication, QMenu, QWidget

from gui.lion import draw_lion
from gui.style import px_font
from gui.theme import C

# Posisi/ukuran bubble disimpan di repo root, sejajar main.py — sama seperti
# bubble standalone v1, jadi config lama (kalau ada) tetap kepakai.
CONFIG_FILE = Path(__file__).resolve().parent.parent / "bubble_config.json"

STATUS_CHECK_MS = 1500   # cek status mute HUD tiap 1,5 detik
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
        "accent": None,     # None = ikut warna tema HUD (C.PRI)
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
        cfg["accent"] = None
    return cfg


# Alias — dipakai gui/window.py (nama impornya load_bubble_config).
load_bubble_config = load_config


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


def place_bubble(bubble) -> None:
    """Letakkan bubble di posisi tersimpan (atau pojok kanan bawah)."""
    cfg = bubble.cfg
    screen = QApplication.primaryScreen()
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


# ---------------------------------------------------------------------------
# Widget bubble
# ---------------------------------------------------------------------------
class FatirBubble(QWidget):
    """Chat-head FATIR. Dibuat MainWindow saat pertama diminimize; kliknya
    memanggil MainWindow.restore_from_bubble() — tanpa ctypes, tanpa proses
    kedua, karena bubble dan HUD hidup di satu aplikasi yang sama."""

    def __init__(self, main_window, cfg: dict):
        super().__init__()
        self._main = main_window   # MainWindow — jalan di Qt thread yang sama
        self.cfg = cfg
        self._drag_offset = None      # QPoint saat mulai drag
        self._dragging = False
        self._press_pos = None        # posisi klik (buat bedakan klik vs drag)
        self._muted = False           # status mic HUD (hijau = hidup)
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
            "LEYA — klik: tampilkan HUD\n"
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
    def _accent(self) -> QColor:
        """Warna bubble: dari config, atau ikut warna tema HUD (C.PRI)."""
        acc = self.cfg.get("accent")
        return QColor(acc if isinstance(acc, str) else C.PRI)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = self.width()
        cx = cy = size / 2.0
        r = size / 2.0 - 2

        accent = self._accent()

        # Lingkaran utama: gradasi radial gelap dari palet HUD.
        grad = QRadialGradient(cx - r * 0.3, cy - r * 0.35, r * 1.2)
        grad.setColorAt(0.0, QColor(C.BORDER))
        grad.setColorAt(0.6, QColor(C.BG))
        grad.setColorAt(1.0, QColor("#000000"))
        p.setBrush(grad)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPoint(int(cx), int(cy)), int(r), int(r))

        # Cincin luar — berdenyut pelan kalau mic hidup.
        alpha = 200
        if not self._muted:
            alpha = int(140 + 90 * (0.5 + 0.5 * math.sin(self._pulse)))
        ring = QColor(accent)
        ring.setAlpha(alpha)
        p.setPen(QPen(ring, 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPoint(int(cx), int(cy)), int(r - 2), int(r - 2))

        # Logo singa LEYA di tengah — karakter yang sama dengan singa HUD
        # (gui/lion.py), versi kepala+surai biar terbaca di ukuran bubble.
        p.save()
        clip = QPainterPath()
        clip.addEllipse(QPointF(cx, cy), r - 3, r - 3)
        p.setClipPath(clip)
        draw_lion(p, cx, cy + r * 0.10, r * 1.22, t=self._pulse * 0.35,
                  muted=self._muted,
                  eye_glow=0.15 if self._muted else 0.65,
                  body=False, detail=0.5)
        p.restore()

        # Titik status di kanan bawah: hijau = mic hidup, kuning = di-mute.
        dot_r = max(5, size // 9)
        dot_cx = cx + r * 0.62
        dot_cy = cy + r * 0.62
        dot = QColor(C.AMB if self._muted else C.GREEN)
        p.setPen(QPen(QColor("#000000"), 1.5))
        p.setBrush(dot)
        p.drawEllipse(QPoint(int(dot_cx), int(dot_cy)), dot_r, dot_r)

    def _on_pulse(self):
        self._pulse += 0.35
        self.update()

    # -- status ---------------------------------------------------------
    def refresh_status(self):
        """Baca status mute dari HUD (thread yang sama — aman dibaca langsung,
        polanya sama seperti JarvisUI.muted di ui.py)."""
        try:
            muted = bool(self._main._muted)
        except Exception:
            muted = False
        if muted != self._muted:
            self._muted = muted
            tip = (
                "LEYA — mic di-mute (F4), klik: tampilkan HUD\n"
                if muted else
                "LEYA — mic hidup, klik: tampilkan HUD\n"
            )
            self.setToolTip(tip + "drag: pindah bubble • klik kanan: menu")
        self.update()

    # -- aksi -----------------------------------------------------------
    def toggle_hud(self):
        """Klik bubble: HUD kembali utuh ke depan."""
        self._main.restore_from_bubble()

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
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ background-color: {C.PANEL}; color: {C.TEXT}; "
            f"border: 1px solid {C.PRI}; }}"
            f"QMenu::item:selected {{ background-color: {C.BORDER}; }}"
        )

        act_show = menu.addAction("Tampilkan HUD")
        act_show.triggered.connect(lambda _c: self.toggle_hud())
        act_mute = menu.addAction("Mute / Unmute (F4)")
        act_mute.triggered.connect(lambda _c: self._toggle_mute())
        menu.addSeparator()

        size_menu = menu.addMenu("Ukuran bubble")
        for label, px in (("Kecil (56)", 56), ("Sedang (72)", 72), ("Besar (96)", 96)):
            act = size_menu.addAction(label)
            act.triggered.connect(lambda _c, s=px: self._set_size(s))

        menu.addSeparator()
        act_quit = menu.addAction("Keluar (tutup aplikasi)")
        act_quit.triggered.connect(lambda _c: self._quit())

        menu.exec(event.globalPos())

    def _toggle_mute(self):
        """Mute langsung ke MainWindow — tanpa kirim tombol F4, karena
        bubble dan HUD satu aplikasi (thread Qt yang sama)."""
        try:
            self._main._toggle_mute()
        except Exception:
            pass
        self.refresh_status()

    def _set_size(self, px: int):
        self.cfg["size"] = px
        self.setFixedSize(px, px)
        save_config(self.cfg)
        self.update()

    def _quit(self):
        """Tutup seluruh aplikasi: app.exec() kembali, main.py menjalankan
        jarvis.finish() lalu keluar seperti menutup HUD biasa."""
        self._save_position()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def closeEvent(self, _event):
        self._save_position()
