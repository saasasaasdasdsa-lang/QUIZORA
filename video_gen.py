import os
import re
import tempfile
import textwrap
from io import BytesIO
from typing import Optional

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, features as pil_features

WIDTH = 720
HEIGHT = 448  # Divisible by 16 for clean MP4/H264 playback on all Telegram apps
FPS_QUESTION = 12
FRAMES_QUESTION = 28
FPS_RESULT = 14
FRAMES_RESULT = 32

HAS_RAQM = False
try:
    HAS_RAQM = bool(pil_features.check("raqm"))
except Exception:
    HAS_RAQM = False


def _find_font(paths: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in paths:
        if os.path.exists(path):
            try:
                if HAS_RAQM:
                    return ImageFont.truetype(path, size=size, layout_engine=ImageFont.Layout.RAQM)
                return ImageFont.truetype(path, size=size)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


LATIN_BOLD_PATHS = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

LATIN_REG_PATHS = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]

UNICODE_BOLD_PATHS = [
    r"C:\Windows\Fonts\NirmalaB.ttf",
    r"C:\Windows\Fonts\Nirmala.ttc",
    r"C:\Windows\Fonts\vrindab.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf",
] + LATIN_BOLD_PATHS

UNICODE_REG_PATHS = [
    r"C:\Windows\Fonts\Nirmala.ttc",
    r"C:\Windows\Fonts\Nirmala.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf",
] + LATIN_REG_PATHS


def _has_non_ascii(text: str) -> bool:
    return any(ord(ch) > 127 for ch in text)


def _get_font(size: int, bold: bool = True, unicode_needed: bool = False):
    if unicode_needed:
        return _find_font(UNICODE_BOLD_PATHS if bold else UNICODE_REG_PATHS, size)
    return _find_font(LATIN_BOLD_PATHS if bold else LATIN_REG_PATHS, size)


def _pil_clean(text: str) -> str:
    """Keep Basic Latin + Malayalam + common punctuation so PIL never prints tofu boxes."""
    cleaned = []
    for ch in str(text):
        code = ord(ch)
        if (
            32 <= code <= 126
            or 0x0D00 <= code <= 0x0D7F  # Malayalam Unicode block
            or ch in ("•", "—", "–", "’", "‘", "“", "”", "₹", "°")
        ):
            cleaned.append(ch)
    out = re.sub(r"\s+", " ", "".join(cleaned)).strip()
    return out or "QUIZORA"


def _wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font,
    max_width: int,
    max_lines: int,
) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    for w in words:
        test = f"{current} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
                current = w
            else:
                lines.append(w)
                current = ""
            if len(lines) >= max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)

    if len(lines) == max_lines and len(" ".join(words)) > len(" ".join(lines)):
        last = lines[-1]
        while len(last) > 3:
            bbox = draw.textbbox((0, 0), last + "...", font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                break
            last = last[:-1]
        lines[-1] = last.rstrip() + "..."
    return lines


def _make_gradient_bg(top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0.0, 1.0, HEIGHT)[:, None]
    r = (top_rgb[0] * (1 - y) + bot_rgb[0] * y).astype(np.uint8)
    g = (top_rgb[1] * (1 - y) + bot_rgb[1] * y).astype(np.uint8)
    b = (top_rgb[2] * (1 - y) + bot_rgb[2] * y).astype(np.uint8)
    arr = np.repeat(np.stack([r, g, b], axis=2), WIDTH, axis=1)
    return Image.fromarray(arr, mode="RGB")


def _prepare_circular_avatar(
    avatar_bytes: Optional[bytes],
    name: str,
    size: int,
    ring_color: tuple[int, int, int],
) -> Image.Image:
    canvas = Image.new("RGBA", (size + 14, size + 14), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Outer glowing ring
    draw.ellipse((2, 2, size + 11, size + 11), fill=ring_color + (255,))
    draw.ellipse((5, 5, size + 8, size + 8), fill=(15, 23, 42, 255))

    avatar_img = None
    if avatar_bytes:
        try:
            raw = Image.open(BytesIO(avatar_bytes)).convert("RGB")
            avatar_img = ImageOps.fit(raw, (size, size), method=Image.Resampling.LANCZOS)
        except Exception:
            avatar_img = None

    if avatar_img is None:
        avatar_img = Image.new("RGB", (size, size), (37, 99, 235))
        adraw = ImageDraw.Draw(avatar_img)
        initial = (_pil_clean(name)[:1] or "Q").upper()
        fnt = _get_font(size // 2, bold=True)
        bbox = adraw.textbbox((0, 0), initial, font=fnt)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        adraw.text(
            ((size - tw) // 2, (size - th) // 2 - 6),
            initial,
            font=fnt,
            fill=(255, 255, 255),
        )

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    canvas.paste(avatar_img.convert("RGBA"), (7, 7), mask)
    return canvas


def _encode_frames_to_mp4(frames: list[Image.Image], fps: int) -> bytes:
    tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        writer = imageio.get_writer(
            tmp_path,
            fps=fps,
            codec="libx264",
            pixelformat="yuv420p",
            macro_block_size=16,
            ffmpeg_params=["-preset", "ultrafast", "-crf", "23", "-movflags", "+faststart"],
        )
        try:
            for im in frames:
                writer.append_data(np.asarray(im.convert("RGB")))
        finally:
            writer.close()

        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def make_question_video(
    q_number: int,
    question: str,
    options: list[str],
    lang_label: str = "GK QUIZ",
    points: int = 10,
) -> bytes:
    clean_q = _pil_clean(question)
    clean_opts = [_pil_clean(opt) for opt in options]
    unicode_q = _has_non_ascii(clean_q) or any(_has_non_ascii(o) for o in clean_opts)

    base = _make_gradient_bg((12, 20, 46), (17, 37, 78)).convert("RGBA")

    # Pre-draw static card layout onto base
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    # Outer frame & card
    od.rounded_rectangle((18, 16, WIDTH - 18, HEIGHT - 16), radius=20, fill=(17, 26, 54, 235), outline=(56, 189, 248, 220), width=3)

    # Top header pill
    od.rounded_rectangle((36, 30, 270, 68), radius=12, fill=(14, 165, 233, 255))
    f_badge = _get_font(20, bold=True)
    od.text((52, 37), "QUIZORA GK QUIZ", font=f_badge, fill=(255, 255, 255, 255))

    od.rounded_rectangle((284, 30, 470, 68), radius=12, fill=(30, 41, 59, 255), outline=(99, 102, 241, 200), width=2)
    od.text((302, 37), f"Q#{q_number}  |  { _pil_clean(lang_label) }", font=_get_font(18, bold=True), fill=(186, 230, 253, 255))

    od.rounded_rectangle((484, 30, WIDTH - 36, 68), radius=12, fill=(22, 163, 74, 245))
    od.text((512, 37), f"+{points} POINTS", font=_get_font(19, bold=True), fill=(255, 255, 255, 255))

    # Question box
    od.rounded_rectangle((36, 82, WIDTH - 36, 212), radius=16, fill=(26, 39, 77, 255), outline=(71, 85, 105, 200), width=2)
    q_font = _get_font(24 if len(clean_q) <= 85 else 21, bold=True, unicode_needed=unicode_q)
    q_lines = _wrap_lines(od, clean_q, q_font, WIDTH - 108, max_lines=3)
    y_q = 96 if len(q_lines) >= 3 else (112 if len(q_lines) == 2 else 128)
    for line in q_lines:
        od.text((54, y_q), line, font=q_font, fill=(248, 250, 252, 255))
        y_q += 34

    # 2x2 Option cards
    opt_colors = [
        (37, 99, 235),   # A - Blue
        (16, 185, 129),  # B - Green
        (239, 68, 68),   # C - Red
        (139, 92, 246),  # D - Purple
    ]
    letters = ["A", "B", "C", "D"]
    opt_font = _get_font(19, bold=True, unicode_needed=unicode_q)
    box_w = 316
    box_h = 66
    coords = [
        (36, 226),
        (368, 226),
        (36, 304),
        (368, 304),
    ]
    for idx in range(min(4, len(clean_opts))):
        bx, by = coords[idx]
        col = opt_colors[idx]
        od.rounded_rectangle((bx, by, bx + box_w, by + box_h), radius=14, fill=(30, 41, 74, 245), outline=col + (240,), width=2)
        od.rounded_rectangle((bx + 10, by + 13, bx + 48, by + 53), radius=10, fill=col + (255,))
        od.text((bx + 21, by + 19), letters[idx], font=_get_font(20, bold=True), fill=(255, 255, 255, 255))
        opt_lines = _wrap_lines(od, clean_opts[idx], opt_font, box_w - 70, max_lines=2)
        oy = by + (10 if len(opt_lines) == 2 else 20)
        for line in opt_lines:
            od.text((bx + 58, oy), line, font=opt_font, fill=(241, 245, 249, 255))
            oy += 22

    # Footer prompt
    od.text((38, 384), "TAP CORRECT OPTION BUTTON BELOW!", font=_get_font(16, bold=True), fill=(148, 163, 184, 255))
    od.text((495, 384), "AUTO GK • NON-REPEAT", font=_get_font(16, bold=True), fill=(56, 189, 248, 255))

    static_card = Image.alpha_composite(base, overlay)

    # Animate shimmer / progress bar across frames
    frames: list[Image.Image] = []
    for f in range(FRAMES_QUESTION):
        frame = static_card.copy()
        fd = ImageDraw.Draw(frame)

        t = f / max(1, FRAMES_QUESTION - 1)
        # Animated bottom progress bar
        bar_x1, bar_y1, bar_x2, bar_y2 = 36, 412, WIDTH - 36, 424
        fd.rounded_rectangle((bar_x1, bar_y1, bar_x2, bar_y2), radius=6, fill=(30, 41, 59, 255))
        fill_w = int((bar_x2 - bar_x1) * (0.20 + 0.80 * t))
        fd.rounded_rectangle((bar_x1, bar_y1, bar_x1 + fill_w, bar_y2), radius=6, fill=(56, 189, 248, 255))

        # Pulsing corner dots
        pulse = int(160 + 95 * abs(np.sin(t * np.pi * 2)))
        fd.ellipse((WIDTH - 58, 39, WIDTH - 44, 53), fill=(34, 197, 94, pulse))

        frames.append(frame)

    return _encode_frames_to_mp4(frames, FPS_QUESTION)


def make_answer_result_video(
    user_id: int,
    name: str,
    avatar_bytes: Optional[bytes],
    is_correct: bool,
    earned_pts: int,
    group_pts: int,
    total_pts: int,
    streak: int,
    rank_title: str,
) -> bytes:
    clean_name = _pil_clean(name)[:22]
    clean_rank = _pil_clean(rank_title)[:22]
    unicode_name = _has_non_ascii(clean_name)

    if is_correct:
        bg_top, bg_bot = (6, 46, 36), (11, 78, 56)
        accent = (34, 197, 94)
        gold = (250, 204, 21)
        ring_col = (250, 204, 21)
        header_text = "CORRECT ANSWER!  CONGRATS!"
        sub_banner_1 = f"+{earned_pts} POINTS ADDED TO YOUR PROFILE!"
        sub_banner_2 = "ADUTHA CHODHYAM UDAN READY AAKUM • KEEP PLAYING!"
    else:
        bg_top, bg_bot = (58, 14, 24), (86, 20, 32)
        accent = (239, 68, 68)
        gold = (251, 146, 60)
        ring_col = (239, 68, 68)
        header_text = "WRONG ANSWER!  GOOD LUCK NEXT TIME!"
        sub_banner_1 = "ADUTHA CHODHYATHINU KATHIRIKKUKA!"
        sub_banner_2 = "NEXT QUESTION WILL BE READY SOON..."

    base = _make_gradient_bg(bg_top, bg_bot).convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    # Outer card
    od.rounded_rectangle((20, 18, WIDTH - 20, HEIGHT - 18), radius=22, fill=(15, 23, 42, 225), outline=accent + (240,), width=3)

    # Top status banner
    od.rounded_rectangle((38, 34, WIDTH - 38, 84), radius=14, fill=accent + (245,))
    f_head = _get_font(25, bold=True)
    hb = od.textbbox((0, 0), header_text, font=f_head)
    od.text(((WIDTH - (hb[2] - hb[0])) // 2, 44), header_text, font=f_head, fill=(255, 255, 255, 255))

    # Circular Telegram DP on left
    avatar_size = 148
    avatar_card = _prepare_circular_avatar(avatar_bytes, clean_name, avatar_size, ring_col)
    overlay.paste(avatar_card, (44, 108), avatar_card)

    # User info panel on right of DP
    info_x = 224
    od.text((info_x, 110), clean_name, font=_get_font(30, bold=True, unicode_needed=unicode_name), fill=(248, 250, 252, 255))
    od.text((info_x, 152), f"USER ID: {user_id}", font=_get_font(20, bold=True), fill=(148, 163, 184, 255))

    od.rounded_rectangle((info_x, 186, info_x + 250, 220), radius=10, fill=(30, 41, 59, 255), outline=gold + (210,), width=2)
    od.text((info_x + 14, 193), f"RANK: {clean_rank}", font=_get_font(17, bold=True), fill=gold + (255,))

    # 3 Stat boxes
    stat_y1, stat_y2 = 234, 304
    boxes = [
        (info_x, info_x + 150, "TOTAL POINTS", f"{total_pts}", gold),
        (info_x + 162, info_x + 312, "GROUP PTS", f"{group_pts}", (56, 189, 248)),
        (info_x + 324, WIDTH - 42, "STREAK" if is_correct else "STATUS", f"{streak}" if is_correct else "RETRY", accent),
    ]
    for x1, x2, lbl, val, val_col in boxes:
        od.rounded_rectangle((x1, stat_y1, x2, stat_y2), radius=12, fill=(30, 41, 59, 245), outline=(71, 85, 105, 190), width=2)
        od.text((x1 + 12, stat_y1 + 8), lbl, font=_get_font(13, bold=True), fill=(148, 163, 184, 255))
        od.text((x1 + 12, stat_y1 + 30), val, font=_get_font(26, bold=True), fill=val_col + (255,))

    # Bottom motivational / Next Question notice box
    od.rounded_rectangle((38, 322, WIDTH - 38, 404), radius=14, fill=(30, 41, 59, 240), outline=gold + (220,), width=2)
    f_b1 = _get_font(21, bold=True)
    f_b2 = _get_font(16, bold=True)
    b1 = od.textbbox((0, 0), sub_banner_1, font=f_b1)
    b2 = od.textbbox((0, 0), sub_banner_2, font=f_b2)
    od.text(((WIDTH - (b1[2] - b1[0])) // 2, 332), sub_banner_1, font=f_b1, fill=gold + (255,))
    od.text(((WIDTH - (b2[2] - b2[0])) // 2, 366), sub_banner_2, font=f_b2, fill=(226, 232, 240, 255))

    static_card = Image.alpha_composite(base, overlay)

    # Animate celebration sparkles / progress bar
    rng = np.random.default_rng(user_id % 99999)
    num_particles = 18
    px = rng.integers(36, WIDTH - 36, size=num_particles)
    py_start = rng.integers(40, HEIGHT - 40, size=num_particles)
    psize = rng.integers(4, 9, size=num_particles)

    frames: list[Image.Image] = []
    for f in range(FRAMES_RESULT):
        frame = static_card.copy()
        fd = ImageDraw.Draw(frame)
        t = f / max(1, FRAMES_RESULT - 1)

        if is_correct:
            # Floating golden/green celebration particles
            for i in range(num_particles):
                cy = int((py_start[i] - f * 8) % HEIGHT)
                cx = int(px[i] + 10 * np.sin(t * np.pi * 2 + i))
                col = gold if i % 2 == 0 else accent
                fd.ellipse((cx, cy, cx + int(psize[i]), cy + int(psize[i])), fill=col + (190,))
        else:
            # Pulsing corner alert dots + countdown bar
            pulse = int(120 + 135 * abs(np.sin(t * np.pi * 3)))
            fd.ellipse((52, 50, 68, 66), fill=(255, 255, 255, pulse))
            fd.ellipse((WIDTH - 68, 50, WIDTH - 52, 66), fill=(255, 255, 255, pulse))

        # Animated bottom progress bar inside bottom box
        bar_w = int((WIDTH - 104) * t)
        fd.rounded_rectangle((52, 392, WIDTH - 52, 398), radius=3, fill=(15, 23, 42, 255))
        if bar_w > 6:
            fd.rounded_rectangle((52, 392, 52 + bar_w, 398), radius=3, fill=gold + (255,))

        frames.append(frame)

    return _encode_frames_to_mp4(frames, FPS_RESULT)
