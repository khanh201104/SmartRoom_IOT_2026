"""
Tien ich ve anh minh chung dang Terminal / Bang kiem thu do phan giai cao (TV 3)
Tai su dung cho ca 4 Milestone (Docker, doi mat khau, Wireshark tshark, API/Postman, 4 kich ban bat loi, do tin cay).
"""

import os
from PIL import Image, ImageDraw, ImageFont

FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_B = r"C:\Windows\Fonts\consolab.ttf"
FONT_UI = r"C:\Windows\Fonts\segoeui.ttf"
FONT_UI_B = r"C:\Windows\Fonts\segoeuib.ttf"


def _font(path: str, size: int):
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_terminal_evidence(
    out_path: str,
    title: str,
    subtitle: str,
    lines: list[tuple[str, str]],
    badge_text: str = "PASS",
    badge_ok: bool = True,
):
    """
    lines: danh sach tuple (tag, text)
      tag in {"cmd", "ok", "warn", "err", "info", "dim", "sep"}
    """
    W = 1480
    pad_x = 46
    top_hdr = 128
    line_h = 30
    pad_bot = 48
    H = max(560, top_hdr + len(lines) * line_h + pad_bot)

    img = Image.new("RGB", (W, H), "#0B1120")
    draw = ImageDraw.Draw(img)

    # Top title bar
    draw.rounded_rectangle([24, 20, W - 24, 108], radius=14, fill="#1E293B", outline="#334155", width=2)
    # macOS-style window dots
    for idx, col in enumerate(["#EF4444", "#F59E0B", "#10B981"]):
        cx = 52 + idx * 24
        draw.ellipse([cx - 7, 41, cx + 7, 55], fill=col)

    f_title = _font(FONT_UI_B, 22)
    f_sub = _font(FONT_UI, 16)
    f_badge = _font(FONT_UI_B, 18)
    f_mono = _font(FONT_MONO, 17)
    f_mono_b = _font(FONT_MONO_B, 17)

    draw.text((134, 32), title, font=f_title, fill="#F8FAFC")
    draw.text((134, 66), subtitle, font=f_sub, fill="#94A3B8")

    # Right status badge
    bw = draw.textbbox((0, 0), badge_text, font=f_badge)[2] + 38
    b_fill = "#065F46" if badge_ok else "#991B1B"
    b_out = "#10B981" if badge_ok else "#EF4444"
    draw.rounded_rectangle([W - 44 - bw, 40, W - 44, 86], radius=10, fill=b_fill, outline=b_out, width=2)
    tb = draw.textbbox((0, 0), badge_text, font=f_badge)
    draw.text((W - 44 - bw + (bw - (tb[2] - tb[0])) // 2, 50), badge_text, font=f_badge, fill="#FFFFFF")

    # Body container
    draw.rounded_rectangle([24, 122, W - 24, H - 20], radius=14, fill="#0F172A", outline="#1E293B", width=2)

    palette = {
        "cmd": ("#38BDF8", f_mono_b),
        "ok": ("#34D399", f_mono_b),
        "warn": ("#FBBF24", f_mono),
        "err": ("#F87171", f_mono_b),
        "info": ("#E2E8F0", f_mono),
        "dim": ("#94A3B8", f_mono),
    }

    y = 142
    for tag, txt in lines:
        if tag == "sep":
            draw.line([(pad_x, y + 12), (W - pad_x, y + 12)], fill="#1E293B", width=2)
        else:
            col, font = palette.get(tag, ("#E2E8F0", f_mono))
            # Clip overly long lines gracefully
            max_chars = 128
            disp = txt if len(txt) <= max_chars else txt[:max_chars - 3] + "..."
            draw.text((pad_x, y), disp, font=font, fill=col)
        y += line_h

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG", optimize=True)
    print(f"Saved evidence PNG: {out_path} ({W}x{H})")
