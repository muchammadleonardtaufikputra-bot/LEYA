"""gui/lion.py — LEYA Singa Gelap mascot.

One lion, two homes: the HUD centre (gui/hud.py, full body inside the
golden rings) and the chat bubble logo (gui/bubble.py, head and mane,
readable at bubble size).

Since v4 the lion is an illustration asset extracted to
gui/assets/lion.png (alpha cutout: flood-filled dark background removed,
feathered edge) — three rounds of QPainter redraws never read as the
same character. v5 swaps in Leon's chosen high-resolution chibi lion
(1555x1555 asset, ~1500px lion) because the v4 crop was only ~620px and
looked blurry enlarged. The image breathes, sways and glows with the
voice state; it cannot blink, so the image path does not pretend to. If
the asset file is missing, the v3 QPainter lion below (_draw_lion_code)
is the fallback — same signature, same state parameters, so callers
never know which lion they got.

Coordinates are in units of R, the HUD ring radius; the mane tips reach
about 0.72R from the centre either way.
"""
from __future__ import annotations

import math
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF, QRadialGradient,
)

from gui.style import blend, with_alpha
from gui.theme import C, qcol


def _mix(a: QColor, b: QColor, k: float) -> QColor:
    k = max(0.0, min(1.0, k))
    return QColor(
        int(a.red() + (b.red() - a.red()) * k),
        int(a.green() + (b.green() - a.green()) * k),
        int(a.blue() + (b.blue() - a.blue()) * k),
    )


# ---------------------------------------------------------------------------
# The high-resolution lion asset (v5). Loaded once, cached; None means the
# asset is missing and draw_lion falls back to the QPainter lion below.
# ---------------------------------------------------------------------------
_LION_ASSET = Path(__file__).resolve().parent / "assets" / "lion.png"
_lion_pm: QPixmap | None = None
_lion_pm_tried = False


def _lion_pixmap() -> QPixmap | None:
    global _lion_pm, _lion_pm_tried
    if not _lion_pm_tried:
        _lion_pm_tried = True
        pm = QPixmap(str(_LION_ASSET))
        _lion_pm = None if pm.isNull() else pm
    return _lion_pm


def _draw_lion_image(p: QPainter, cx: float, cy: float, R: float, *,
                     t: float, amp: float, speaking: bool, muted: bool,
                     eye_glow: float, body: bool) -> bool:
    """Paint assets/lion.png centred near (cx, cy) at scale R.

    The caller's R already carries the breathing scale and boot-in; here
    we add the gentle sway and the state glow behind the lion. No blink —
    a still image cannot blink and faking it would look broken.
    Returns False when the asset is unavailable (caller falls back).
    """
    pm = _lion_pixmap()
    if pm is None:
        return False

    amb = qcol(C.AMB)
    acc2 = qcol(C.ACC2)
    # -- glow behind the lion, breathing with the voice state ------------
    glow_k = 0.35 + 0.65 * min(1.0, eye_glow)
    if speaking:
        glow_k = min(1.25, glow_k + amp * 0.9)
    if muted:
        glow_k *= 0.35
    glow = QRadialGradient(cx, cy, R * 0.88)
    glow.setColorAt(0.0, with_alpha(acc2, 0.26 * glow_k))
    glow.setColorAt(0.55, with_alpha(amb, 0.10 * glow_k))
    glow.setColorAt(1.0, with_alpha(amb, 0.0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(glow))
    p.drawEllipse(QPointF(cx, cy), R * 0.88, R * 0.88)

    # The v5 high-resolution lion occupies ~90% of the square asset's
    # width and ~97% of its height. body=True sizes the whole lion into
    # the rings (mane/feet reach ~0.72R); body=False zooms onto the head
    # and mane so the bubble logo reads at small size, with the face
    # centred after the bubble caller's downward offset.
    if body:
        size = R * 1.48
        ox, oy = 0.0, 0.0
    else:
        size = R * 1.86
        ox, oy = 0.0, 0.0

    sway = math.sin(t * 0.8)
    p.save()
    p.translate(cx + sway * R * 0.012, cy)
    p.rotate(sway * 1.1)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    if muted:
        p.setOpacity(0.72)
    p.drawPixmap(QRectF(-size / 2 + ox, -size / 2 + oy, size, size),
                 pm, QRectF(pm.rect()))
    p.restore()
    return True


def draw_lion(p: QPainter, cx: float, cy: float, R: float, *,
              t: float = 0.0, amp: float = 0.0, speaking: bool = False,
              muted: bool = False, blink: bool = False,
              eye_glow: float = 0.5, body: bool = True,
              detail: float = 1.0) -> None:
    """Draw the lion centred near (cx, cy) at scale R.

    Prefers the illustration asset; falls back to the QPainter lion when
    the asset is missing. t drives the sway; amp/speaking/muted/eye_glow
    carry the voice state exactly as the HUD computed it. blink and
    detail only apply to the fallback drawing. body=False is the
    head-and-mane logo version for the bubble.
    """
    if _draw_lion_image(p, cx, cy, R, t=t, amp=amp, speaking=speaking,
                        muted=muted, eye_glow=eye_glow, body=body):
        return
    _draw_lion_code(p, cx, cy, R, t=t, amp=amp, speaking=speaking,
                    muted=muted, blink=blink, eye_glow=eye_glow,
                    body=body, detail=detail)


def _draw_lion_code(p: QPainter, cx: float, cy: float, R: float, *,
              t: float = 0.0, amp: float = 0.0, speaking: bool = False,
              muted: bool = False, blink: bool = False,
              eye_glow: float = 0.5, body: bool = True,
              detail: float = 1.0) -> None:
    """Fallback: the v3 QPainter lion, used only if assets/lion.png is
    missing. Kept intact — it is still the same character, just drawn."""
    # -- palette: the lion stays golden whatever accent the user picks.
    # AMB/ACC2/ACC are the fixed ambers; everything else is mixed from them.
    amb = qcol(C.AMB)          # #ffb547 warm gold
    acc2 = qcol(C.ACC2)        # #ffcc00 bright gold
    acc = qcol(C.ACC)          # #ff6b00 deep orange
    white = qcol(C.WHITE)
    bronze = blend(C.AMB, 0.42)                    # mane crevice shadow
    mane_cols = [blend(C.AMB, 0.40), blend(C.AMB, 0.52), blend(C.AMB, 0.63),
                 blend(C.AMB, 0.74), _mix(amb, acc2, 0.25)]
    mane_tip = _mix(amb, white, 0.30)             # pale gold tips
    strand_dark = blend(C.AMB, 0.38)
    strand_hi = _mix(acc2, white, 0.55)
    face_hi = _mix(amb, white, 0.50)               # cream forehead
    face_col = _mix(amb, white, 0.30)              # tan face
    face_shade = _mix(amb, bronze, 0.45)
    muzzle_col = _mix(amb, white, 0.58)
    brow_col = _mix(amb, white, 0.50)
    ear_inner = blend(C.AMB, 0.40)
    dark = blend(C.AMB, 0.18)                      # outlines, nose, pupils
    collar_col = blend(C.AMB, 0.16)
    fang_col = _mix(white, amb, 0.15)

    sway = math.sin(t * 0.8) * 0.025
    hx, hy = cx, cy - R * 0.05                     # head centre
    mx, my = hx, hy - R * 0.03                     # mane centre

    def pt(x: float, y: float) -> QPointF:
        return QPointF(hx + x * R, hy + y * R)

    # -- ambient glow + soft shadow behind the lion ----------------------
    glow = QRadialGradient(cx, cy, R * 0.85)
    glow.setColorAt(0.0, with_alpha(acc2, 0.20 if not muted else 0.08))
    glow.setColorAt(0.55, with_alpha(amb, 0.07 if not muted else 0.03))
    glow.setColorAt(1.0, with_alpha(amb, 0.0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(glow))
    p.drawEllipse(QPointF(cx, cy), R * 0.85, R * 0.85)

    # -- mane tuft primitive ---------------------------------------------
    def tuft(a: float, base_r: float, tip_r: float, half_w: float,
             sweep: float, col_base: QColor, col_tip: QColor,
             outline_a: float = 0.17) -> QPainterPath:
        """One flame tuft: cubic teardrop from base_r to tip_r along angle
        a, tip swept sideways, filled with a base->tip gradient."""
        a1, a2 = a - half_w, a + half_w
        p1 = QPointF(mx + math.cos(a1) * base_r, my + math.sin(a1) * base_r)
        p2 = QPointF(mx + math.cos(a2) * base_r, my + math.sin(a2) * base_r)
        ystretch = 1.09 if math.sin(a) < 0 else 1.02
        tip = QPointF(mx + math.cos(a + sweep) * tip_r,
                      my + math.sin(a + sweep) * tip_r * ystretch)
        # control points bow outward then hook toward the tip — the flame S
        c1 = QPointF(mx + math.cos(a1 + sweep * 0.25) * tip_r * 0.80,
                     my + math.sin(a1 + sweep * 0.25) * tip_r * 0.80)
        c2 = QPointF(mx + math.cos(a + sweep * 0.85) * tip_r * 0.94,
                     my + math.sin(a + sweep * 0.85) * tip_r * 0.94)
        c3 = QPointF(mx + math.cos(a2 + sweep * 0.55) * tip_r * 0.84,
                     my + math.sin(a2 + sweep * 0.55) * tip_r * 0.84)
        c4 = QPointF(mx + math.cos(a2) * base_r * 1.25,
                     my + math.sin(a2) * base_r * 1.25)
        path = QPainterPath()
        path.moveTo(p1)
        path.cubicTo(c1, c2, tip)
        path.cubicTo(c3, c4, p2)
        path.closeSubpath()
        grad = QLinearGradient(
            QPointF(mx + math.cos(a) * base_r, my + math.sin(a) * base_r), tip)
        grad.setColorAt(0.0, _mix(col_base, bronze, 0.60))
        grad.setColorAt(0.38, col_base)
        grad.setColorAt(0.75, _mix(col_base, col_tip, 0.65))
        grad.setColorAt(1.0, col_tip)
        p.setPen(QPen(with_alpha(dark, outline_a), max(0.8, R * 0.005)))
        p.setBrush(QBrush(grad))
        p.drawPath(path)
        return path

    def strand(a: float, r0: float, r1: float, sweep: float,
               col: QColor, alpha: float, width: float) -> None:
        """A fur strand stroke following a tuft's curve."""
        s = QPointF(mx + math.cos(a) * r0, my + math.sin(a) * r0)
        e = QPointF(mx + math.cos(a + sweep) * r1, my + math.sin(a + sweep) * r1)
        c = QPointF(mx + math.cos(a + sweep * 0.4) * (r0 + r1) * 0.52,
                    my + math.sin(a + sweep * 0.4) * (r0 + r1) * 0.52)
        path = QPainterPath()
        path.moveTo(s)
        path.quadTo(c, e)
        pen = QPen(with_alpha(col, alpha), max(0.7, R * width))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

    def mane_layer(n: int, base_r: float, tip_r: float, half_w: float,
                   col: QColor, tip_col: QColor, phase: float,
                   sway_dir: float, strands: int) -> None:
        for i in range(n):
            a = math.radians(i * 360.0 / n + phase) + sway * sway_dir
            jitter = 0.85 + 0.23 * abs(math.sin(i * 12.9898 + phase * 1.7))
            # length profile: tall flames on top, long flowing sides,
            # shorter under the chin so collar and body show
            prof = 1.0 + 0.09 * (-math.sin(a)) - 0.05 * max(0.0, math.sin(a)) ** 2
            tip = R * tip_r * jitter * prof
            sweep = 0.20 * math.cos(a) + 0.05 + 0.06 * math.sin(i * 7.31 + phase)
            hw = half_w * (0.82 + 0.36 * abs(math.sin(i * 5.77 + phase * 2.3)))
            tuft(a, R * base_r, tip, hw, sweep, col, tip_col)
            if strands and detail > 0.3:
                for k in range(strands):
                    off = (k - (strands - 1) / 2.0) * hw * 0.7 + hw * 0.18
                    strand(a + off, R * (base_r + 0.07), tip * 0.82,
                           sweep * 0.9, strand_dark, 0.30, 0.005)
                if i % 3 == 0:
                    strand(a - hw * 0.55, R * (base_r + 0.10), tip * 0.74,
                           sweep * 0.9, strand_hi, 0.38, 0.004)
                strand(a + hw * 0.92, R * (base_r + 0.04), tip * 0.86,
                       sweep * 0.95, strand_dark, 0.42, 0.007)

    # -- body behind the mane's lower edge (drawn first, mane overlaps) --
    if body:
        # hind paws peeking out at the bottom sides
        for sgn in (-1, 1):
            px, py = hx + sgn * R * 0.205, hy + R * 0.665
            grad = QRadialGradient(px - R * 0.02, py - R * 0.03, R * 0.11)
            grad.setColorAt(0.0, face_hi)
            grad.setColorAt(1.0, face_shade)
            p.setPen(QPen(with_alpha(dark, 0.55), max(1.0, R * 0.008)))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(px, py), R * 0.085, R * 0.058)
            p.setPen(QPen(with_alpha(dark, 0.5), max(0.9, R * 0.007)))
            for dx in (-0.034, 0.0, 0.034):
                p.drawLine(QPointF(px + R * dx, py - R * 0.040),
                           QPointF(px + R * dx, py - R * 0.004))
        # torso
        torso = QPainterPath()
        torso.moveTo(pt(-0.155, 0.30))
        torso.cubicTo(pt(-0.185, 0.46), pt(-0.165, 0.60), pt(-0.09, 0.655))
        torso.cubicTo(pt(-0.03, 0.685), pt(0.03, 0.685), pt(0.09, 0.655))
        torso.cubicTo(pt(0.165, 0.60), pt(0.185, 0.46), pt(0.155, 0.30))
        torso.closeSubpath()
        grad = QLinearGradient(pt(0, 0.28), pt(0, 0.70))
        grad.setColorAt(0.0, face_col)
        grad.setColorAt(1.0, face_shade)
        p.setPen(QPen(with_alpha(dark, 0.45), max(1.0, R * 0.008)))
        p.setBrush(QBrush(grad))
        p.drawPath(torso)
        # belly light
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(with_alpha(muzzle_col, 0.75)))
        p.drawEllipse(pt(0, 0.545), R * 0.095, R * 0.115)

    # -- mane: silhouette base, then five flame layers -------------------
    base_grad = QRadialGradient(mx, my - R * 0.10, R * 0.68)
    base_grad.setColorAt(0.0, mane_cols[2])
    base_grad.setColorAt(0.7, mane_cols[1])
    base_grad.setColorAt(1.0, bronze)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(base_grad))
    p.drawEllipse(QPointF(mx, my), R * 0.545, R * 0.565)

    mane_layer(26, 0.34, 0.765, 0.165, mane_cols[0], mane_cols[2], 0.0, -1, 0)
    mane_layer(24, 0.325, 0.72, 0.175, mane_cols[1], mane_cols[3], 7.0, 1, 1)
    mane_layer(22, 0.31, 0.675, 0.185, mane_cols[2], mane_cols[4], 15.0, -1, 2)

    mane_layer(20, 0.295, 0.625, 0.195, mane_cols[3], mane_tip, 23.0, 1, 2)
    mane_layer(18, 0.28, 0.57, 0.205, mane_cols[4], mane_tip, 31.0, -1, 2)

    # -- ears, last mane layer overlaps their base like the illustration --
    for sgn in (-1, 1):
        ex, ey = hx + sgn * R * 0.338, hy - R * 0.332
        grad = QRadialGradient(ex - sgn * R * 0.02, ey - R * 0.03, R * 0.12)
        grad.setColorAt(0.0, mane_tip)
        grad.setColorAt(0.65, mane_cols[3])
        grad.setColorAt(1.0, mane_cols[2])
        p.setPen(QPen(with_alpha(dark, 0.38), max(1.0, R * 0.008)))
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(ex, ey), R * 0.098, R * 0.098)
        grad2 = QRadialGradient(ex, ey, R * 0.06)
        grad2.setColorAt(0.0, blend(C.AMB, 0.74))
        grad2.setColorAt(1.0, blend(C.AMB, 0.55))
        p.setPen(QPen(with_alpha(dark, 0.45), max(0.8, R * 0.006)))
        p.setBrush(QBrush(grad2))
        p.drawEllipse(QPointF(ex, ey + R * 0.016), R * 0.044, R * 0.044)
        if detail > 0.3:
            p.setPen(QPen(with_alpha(strand_dark, 0.55), max(0.8, R * 0.006)))
            for dx in (-0.028, 0.0, 0.028):
                p.drawLine(QPointF(ex + R * dx, ey + R * 0.030),
                           QPointF(ex + R * dx * 1.4, ey - R * 0.018))

    # inner shadow where the mane meets the face — depth cue
    sh = QRadialGradient(hx, hy, R * 0.40)
    sh.setColorAt(0.72, with_alpha(bronze, 0.0))
    sh.setColorAt(0.92, with_alpha(bronze, 0.38))
    sh.setColorAt(1.0, with_alpha(bronze, 0.0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(sh))
    p.drawEllipse(QPointF(hx, hy), R * 0.40, R * 0.40)

    # -- chest fur + front legs over the torso, under the chin -----------
    if body:
        chest = QPainterPath()
        chest.moveTo(pt(-0.16, 0.315))
        for i, (x, y) in enumerate(((-0.11, 0.42), (-0.065, 0.355),
                                    (-0.02, 0.455), (0.025, 0.365),
                                    (0.07, 0.44), (0.115, 0.36), (0.16, 0.40))):
            chest.lineTo(pt(x, y))
        chest.lineTo(pt(0.16, 0.315))
        chest.closeSubpath()
        grad = QLinearGradient(pt(0, 0.30), pt(0, 0.47))
        grad.setColorAt(0.0, mane_cols[3])
        grad.setColorAt(1.0, mane_cols[1])
        p.setPen(QPen(with_alpha(dark, 0.35), max(0.9, R * 0.007)))
        p.setBrush(QBrush(grad))
        p.drawPath(chest)
        # front legs hanging, paws with toe lines
        for sgn in (-1, 1):
            leg = QPainterPath()
            lx0 = sgn * 0.105
            leg.moveTo(pt(lx0 - 0.046, 0.435))
            leg.cubicTo(pt(lx0 - 0.052, 0.505), pt(lx0 - 0.048, 0.555),
                        pt(lx0 - 0.028, 0.585))
            leg.cubicTo(pt(lx0 - 0.012, 0.605), pt(lx0 + 0.036, 0.605),
                        pt(lx0 + 0.045, 0.582))
            leg.cubicTo(pt(lx0 + 0.052, 0.515), pt(lx0 + 0.050, 0.465),
                        pt(lx0 + 0.046, 0.435))
            leg.closeSubpath()
            grad = QLinearGradient(pt(lx0, 0.40), pt(lx0, 0.60))
            grad.setColorAt(0.0, face_shade)
            grad.setColorAt(1.0, face_col)
            p.setPen(QPen(with_alpha(dark, 0.55), max(1.0, R * 0.008)))
            p.setBrush(QBrush(grad))
            p.drawPath(leg)
            p.setPen(QPen(with_alpha(dark, 0.55), max(0.9, R * 0.007)))
            for dx in (-0.026, 0.004, 0.032):
                p.drawLine(pt(lx0 + dx, 0.548), pt(lx0 + dx, 0.582))

    # -- face (scaled down: the mane must dominate, like the illustration)
    p.save()
    p.translate(hx, hy)
    p.scale(0.88, 0.88)
    p.translate(-hx, -hy)
    face = QPainterPath()
    face.moveTo(pt(0, -0.315))
    face.cubicTo(pt(0.185, -0.315), pt(0.295, -0.20), pt(0.305, -0.02))
    face.cubicTo(pt(0.310, 0.13), pt(0.255, 0.26), pt(0.145, 0.325))
    face.cubicTo(pt(0.07, 0.355), pt(-0.07, 0.355), pt(-0.145, 0.325))
    face.cubicTo(pt(-0.255, 0.26), pt(-0.310, 0.13), pt(-0.305, -0.02))
    face.cubicTo(pt(-0.295, -0.20), pt(-0.185, -0.315), pt(0, -0.315))
    face.closeSubpath()
    fgrad = QRadialGradient(hx, hy - R * 0.16, R * 0.46)
    fgrad.setColorAt(0.0, face_hi)
    fgrad.setColorAt(0.55, face_col)
    fgrad.setColorAt(1.0, face_shade)
    p.setPen(QPen(with_alpha(dark, 0.55), max(1.2, R * 0.009)))
    p.setBrush(QBrush(fgrad))
    p.drawPath(face)

    # cheek fur tufts + chin beard, mane-coloured, over the face edge
    for sgn in (-1, 1):
        for (y0, ln) in ((0.06, 0.10), (0.16, 0.085)):
            a = math.atan2(y0, sgn * 0.30)
            tuft_cx, tuft_cy = mx, my
            # small spike from the cheek edge outward-down
            bx, by = hx + sgn * R * 0.285, hy + R * y0
            tip = QPointF(bx + sgn * R * ln, by + R * ln * 0.75)
            path = QPainterPath()
            path.moveTo(QPointF(bx, by - R * 0.045))
            path.quadTo(QPointF(bx + sgn * R * ln * 0.55, by - R * 0.01), tip)
            path.quadTo(QPointF(bx + sgn * R * ln * 0.30, by + R * 0.045),
                        QPointF(bx - sgn * R * 0.01, by + R * 0.06))
            path.closeSubpath()
            grad = QLinearGradient(QPointF(bx, by), tip)
            grad.setColorAt(0.0, mane_cols[3])
            grad.setColorAt(1.0, mane_tip)
            p.setPen(QPen(with_alpha(dark, 0.35), max(0.8, R * 0.006)))
            p.setBrush(QBrush(grad))
            p.drawPath(path)
    beard = QPainterPath()
    beard.moveTo(pt(-0.055, 0.335))
    beard.quadTo(pt(-0.02, 0.40), pt(0.0, 0.435))
    beard.quadTo(pt(0.02, 0.40), pt(0.055, 0.335))
    beard.quadTo(pt(0.0, 0.365), pt(-0.055, 0.335))
    beard.closeSubpath()
    p.setPen(QPen(with_alpha(dark, 0.35), max(0.8, R * 0.006)))
    p.setBrush(QBrush(mane_cols[3]))
    p.drawPath(beard)

    # forehead centre tufts hanging from the mane (the illustration's parting)
    for dx, ln, lean in ((-0.13, 0.065, -0.45), (-0.065, 0.082, -0.2),
                         (0.0, 0.095, 0.05), (0.065, 0.082, 0.28),
                         (0.13, 0.065, 0.5)):
        bx, by = hx + dx * R, hy - R * 0.315
        tip = QPointF(bx + lean * ln * R, by + ln * R)
        path = QPainterPath()
        path.moveTo(QPointF(bx - R * 0.052, by - R * 0.02))
        path.quadTo(QPointF(bx - R * 0.02, by + ln * R * 0.55), tip)
        path.quadTo(QPointF(bx + R * 0.035, by + ln * R * 0.45),
                    QPointF(bx + R * 0.052, by - R * 0.02))
        path.closeSubpath()
        grad = QLinearGradient(QPointF(bx, by - R * 0.05), tip)
        grad.setColorAt(0.0, mane_cols[4])
        grad.setColorAt(1.0, mane_tip)
        p.setPen(QPen(with_alpha(dark, 0.35), max(0.8, R * 0.006)))
        p.setBrush(QBrush(grad))
        p.drawPath(path)

    # muzzle — cream, softly shaded, two lobes
    for sgn in (-1, 1):
        mgrad = QRadialGradient(hx + sgn * R * 0.07, hy + R * 0.13, R * 0.15)
        mgrad.setColorAt(0.0, muzzle_col)
        mgrad.setColorAt(1.0, with_alpha(muzzle_col, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(mgrad))
        p.drawEllipse(pt(sgn * 0.075, 0.155), R * 0.125, R * 0.105)
    # nose bridge shading
    p.setPen(QPen(with_alpha(face_shade, 0.8), max(1.0, R * 0.010)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for sgn in (-1, 1):
        bridge = QPainterPath()
        bridge.moveTo(pt(sgn * 0.030, -0.005))
        bridge.quadTo(pt(sgn * 0.042, 0.045), pt(sgn * 0.040, 0.085))
        p.drawPath(bridge)

    # -- tech collar under the chin ---------------------------------------
    collar_c = (hx, hy + R * 0.015)
    band = QRectF(collar_c[0] - R * 0.325, collar_c[1] - R * 0.325,
                  R * 0.65, R * 0.65)
    pen = QPen(collar_col, R * 0.044)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(band, int(216 * 16), int(108 * 16))
    for rr, wd, al in ((0.349, 0.010, 0.95), (0.301, 0.007, 0.7)):
        trim = QRectF(collar_c[0] - R * rr, collar_c[1] - R * rr,
                      R * rr * 2, R * rr * 2)
        p.setPen(QPen(with_alpha(mane_tip, al), max(1.0, R * wd)))
        p.drawArc(trim, int(216 * 16), int(108 * 16))
    # studs + glowing centre plate
    for deg in (232, 254, 286, 308):
        a = math.radians(deg)
        sx = collar_c[0] + math.cos(a) * R * 0.325
        sy = collar_c[1] - math.sin(a) * R * 0.325
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(acc2))
        p.drawEllipse(QPointF(sx, sy), R * 0.0135, R * 0.0135)
        p.setBrush(QBrush(with_alpha(white, 0.85)))
        p.drawEllipse(QPointF(sx - R * 0.004, sy - R * 0.004),
                      R * 0.005, R * 0.005)
    gx, gy = collar_c[0], collar_c[1] + R * 0.325
    gem_glow = QRadialGradient(gx, gy, R * 0.075)
    gem_glow.setColorAt(0.0, with_alpha(acc2, 0.55 if not muted else 0.15))
    gem_glow.setColorAt(1.0, with_alpha(acc2, 0.0))
    p.setBrush(QBrush(gem_glow))
    p.drawEllipse(QPointF(gx, gy), R * 0.075, R * 0.075)
    plate = QPolygonF([pt(-0.045, 0.315), pt(0.045, 0.315), pt(0.032, 0.375),
                       pt(0.0, 0.395), pt(-0.032, 0.375)])
    p.setPen(QPen(with_alpha(mane_tip, 0.9), max(1.0, R * 0.008)))
    p.setBrush(QBrush(collar_col))
    p.drawPolygon(plate)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(acc2 if not muted else blend(C.AMB, 0.5)))
    p.drawEllipse(pt(0, 0.348), R * 0.016, R * 0.016)

    # -- eyes + brows -------------------------------------------------------
    for sgn in (-1, 1):
        ex, ey = hx + sgn * R * 0.138, hy - R * 0.045
        eg = QRadialGradient(ex, ey, R * 0.155)
        eg.setColorAt(0.0, with_alpha(acc, min(1.0, eye_glow) * 0.85))
        eg.setColorAt(0.45, with_alpha(acc2, min(1.0, eye_glow) * 0.35))
        eg.setColorAt(1.0, with_alpha(acc2, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(eg))
        p.drawEllipse(QPointF(ex, ey), R * 0.155, R * 0.155)
        if blink:
            pen = QPen(dark, max(2.0, R * 0.016))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            lid = QPainterPath()
            lid.moveTo(QPointF(ex - sgn * R * 0.066, ey + R * 0.012))
            lid.quadTo(QPointF(ex, ey + R * 0.030),
                       QPointF(ex + sgn * R * 0.066, ey - R * 0.012))
            p.drawPath(lid)
        else:
            p.save()
            p.translate(ex, ey)
            p.rotate(-sgn * 11)
            ew, eh = R * 0.068, R * 0.047
            almond = QPainterPath()
            almond.moveTo(QPointF(-ew, 0))
            almond.quadTo(QPointF(-ew * 0.25, -eh * 1.30), QPointF(ew * 0.55, -eh * 0.72))
            almond.quadTo(QPointF(ew * 0.9, -eh * 0.35), QPointF(ew, 0))
            almond.quadTo(QPointF(ew * 0.3, eh * 1.05), QPointF(-ew * 0.45, eh * 0.8))
            almond.quadTo(QPointF(-ew * 0.9, eh * 0.45), QPointF(-ew, 0))
            almond.closeSubpath()
            iris = QRadialGradient(0, -eh * 0.25, ew * 1.25)
            iris.setColorAt(0.0, _mix(acc2, white, 0.45))
            iris.setColorAt(0.35, acc2)
            iris.setColorAt(0.72, _mix(acc, acc2, 0.45))
            iris.setColorAt(1.0, blend(C.ACC, 0.55))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(iris))
            p.drawPath(almond)
            p.setClipPath(almond)
            # dark rim + slit pupil + catchlights
            rim = QRadialGradient(0, 0, ew * 1.05)
            rim.setColorAt(0.78, with_alpha(dark, 0.0))
            rim.setColorAt(1.0, with_alpha(dark, 0.75))
            p.setBrush(QBrush(rim))
            p.drawEllipse(QPointF(0, 0), ew * 1.05, ew * 1.05)
            p.setBrush(QBrush(dark))
            p.drawEllipse(QPointF(0, 0), R * 0.0155, R * 0.036)
            p.setBrush(QBrush(with_alpha(white, 0.95)))
            p.drawEllipse(QPointF(-R * 0.021, -R * 0.019), R * 0.0135, R * 0.0135)
            p.setBrush(QBrush(with_alpha(white, 0.65)))
            p.drawEllipse(QPointF(R * 0.020, R * 0.016), R * 0.007, R * 0.007)
            p.setClipping(False)
            # heavy upper lid / eyeliner
            lid = QPainterPath()
            lid.moveTo(QPointF(-ew * 1.08, R * 0.006))
            lid.quadTo(QPointF(-ew * 0.25, -eh * 1.55), QPointF(ew * 0.6, -eh * 0.95))
            lid.quadTo(QPointF(ew * 0.95, -eh * 0.5), QPointF(ew * 1.10, -R * 0.002))
            pen = QPen(dark, max(2.2, R * 0.019))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(lid)
            # thin lower lid
            low = QPainterPath()
            low.moveTo(QPointF(-ew * 0.85, eh * 0.55))
            low.quadTo(QPointF(0, eh * 1.25), QPointF(ew * 0.85, eh * 0.4))
            pen = QPen(with_alpha(dark, 0.55), max(1.0, R * 0.008))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(low)
            p.restore()
            # wing flicking up from the outer corner
            pen = QPen(dark, max(1.8, R * 0.015))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            wing = QPainterPath()
            wing.moveTo(QPointF(ex + sgn * R * 0.066, ey - R * 0.016))
            wing.quadTo(QPointF(ex + sgn * R * 0.092, ey - R * 0.034),
                        QPointF(ex + sgn * R * 0.112, ey - R * 0.052))
            p.drawPath(wing)
        # brow — thick pale wedge slanted down toward the nose, dark outline
        brow = QPainterPath()
        brow.moveTo(pt(sgn * 0.026, -0.096))
        brow.cubicTo(pt(sgn * 0.10, -0.140), pt(sgn * 0.19, -0.182),
                     pt(sgn * 0.252, -0.215))
        brow.cubicTo(pt(sgn * 0.20, -0.148), pt(sgn * 0.11, -0.108),
                     pt(sgn * 0.038, -0.078))
        brow.closeSubpath()
        p.save()
        p.translate(0, R * 0.012)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(with_alpha(dark, 0.35)))
        p.drawPath(brow)
        p.restore()
        bgrad = QLinearGradient(pt(sgn * 0.03, -0.10), pt(sgn * 0.25, -0.21))
        bgrad.setColorAt(0.0, brow_col)
        bgrad.setColorAt(1.0, _mix(brow_col, mane_tip, 0.6))
        p.setPen(QPen(with_alpha(dark, 0.8), max(1.1, R * 0.009)))
        p.setBrush(QBrush(bgrad))
        p.drawPath(brow)
        if detail > 0.3:
            p.setPen(QPen(with_alpha(strand_dark, 0.4), max(0.8, R * 0.006)))
            for k in range(3):
                fx = 0.07 + k * 0.055
                p.drawLine(pt(sgn * fx, -0.118 - k * 0.020),
                           pt(sgn * (fx + 0.035), -0.132 - k * 0.020))

    # -- nose + mouth -------------------------------------------------------
    nose = QPainterPath()
    nose.moveTo(pt(-0.048, 0.078))
    nose.quadTo(pt(0, 0.058), pt(0.048, 0.078))
    nose.quadTo(pt(0.040, 0.118), pt(0, 0.135))
    nose.quadTo(pt(-0.040, 0.118), pt(-0.048, 0.078))
    nose.closeSubpath()
    ngrad = QLinearGradient(pt(0, 0.055), pt(0, 0.14))
    ngrad.setColorAt(0.0, blend(C.AMB, 0.34))
    ngrad.setColorAt(1.0, dark)
    p.setPen(QPen(with_alpha(dark, 0.7), max(0.9, R * 0.007)))
    p.setBrush(QBrush(ngrad))
    p.drawPath(nose)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(with_alpha(white, 0.35)))
    p.drawEllipse(pt(-0.017, 0.082), R * 0.016, R * 0.008)
    for sgn in (-1, 1):  # nostrils
        p.setBrush(QBrush(with_alpha(dark, 0.8)))
        p.drawEllipse(pt(sgn * 0.024, 0.102), R * 0.008, R * 0.006)
    pen = QPen(with_alpha(dark, 0.85), max(1.2, R * 0.010))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(pt(0, 0.135), pt(0, 0.165))

    if speaking and amp > 0.04:
        oh = R * 0.052 * (0.35 + min(1.0, amp * 1.8))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(dark))
        p.drawEllipse(pt(0, 0.205), R * 0.052, oh)
        p.setBrush(QBrush(blend(C.RED, 0.55)))
        p.drawEllipse(QPointF(hx, hy + R * 0.205 + oh * 0.40),
                      R * 0.032, oh * 0.42)
        fang = QPolygonF([
            pt(0.026, 0.205 - oh / R * 0.85), pt(0.050, 0.205 - oh / R * 0.68),
            pt(0.038, 0.205 - oh / R * 0.05)])
        p.setBrush(QBrush(fang_col))
        p.drawPolygon(fang)
    else:
        # smirk with one fang showing (drawn under the mouth line)
        fang = QPolygonF([pt(0.046, 0.178), pt(0.080, 0.164), pt(0.061, 0.232)])
        p.setPen(QPen(with_alpha(dark, 0.5), max(0.8, R * 0.007)))
        p.setBrush(QBrush(fang_col))
        p.drawPolygon(fang)
        mouth = QPainterPath()
        mouth.moveTo(pt(-0.082, 0.188))
        mouth.quadTo(pt(-0.034, 0.228), pt(0, 0.172))
        mouth.quadTo(pt(0.052, 0.212), pt(0.100, 0.148))
        pen = QPen(dark, max(2.0, R * 0.0145))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(mouth)

    # whiskers, curved, over the cheeks
    pen = QPen(with_alpha(dark, 0.5), max(1.0, R * 0.0075))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    for sgn in (-1, 1):
        for (y0, y1, bend) in ((0.125, 0.075, -0.02), (0.17, 0.17, 0.0),
                               (0.215, 0.265, 0.02)):
            wpath = QPainterPath()
            wpath.moveTo(pt(sgn * 0.115, y0))
            wpath.quadTo(pt(sgn * 0.21, (y0 + y1) / 2 + bend),
                         pt(sgn * 0.315, y1))
            p.drawPath(wpath)
    p.restore()
