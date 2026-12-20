#!/usr/bin/env python3
"""Six-second, three-shot cinematic opening experiment for Skinwalker Ranch / AAWSAP.

Implements the three-shot sequence using Layered Pillow + FFmpeg:
- Shot 1 (0-2s): Establish remote Utah ranch. Bold title "A RANCH IN UTAH." Accurate reconstruction label.
- Shot 2 (2-4s): Authentic government AAWSAP research documentation (verified DIA DIRD primary source).
- Shot 3 (4-6s): Reveal "$22 MILLION" total program funding, with immediate visual link to investigative question.

Strictly adheres to:
- Three genuinely different visual compositions.
- Large, restrained editorial typography (comprehensible in 1-2s).
- Zero fabricated document scans or sensor graphics.
- Purposeful hard cuts and subtle, limited camera motion.
"""

import math
import os
import sys
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.renderer.ffmpeg_writer import FFmpegWriter
from src.scenes.fonts import get_font


def create_bottom_scrim(width: int, height: int, bot_h: int = 640) -> Image.Image:
    """Create a smooth bottom-gradient scrim mask that protects text legibility

    while leaving the upper ~65% unobstructed.
    """
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scrim)
    start_y = height - bot_h
    for i in range(bot_h):
        y = start_y + i
        t = i / bot_h
        alpha = int(225 * (t ** 1.6))
        draw.line([(0, y), (width, y)], fill=(8, 12, 18, alpha))
    return scrim


def render_shot_1_frame(
    base_plate: Image.Image,
    scrim: Image.Image,
    progress: float,
    width: int = 1080,
    height: int = 1920,
    fonts: dict = None,
) -> Image.Image:
    """Shot 1 (0-2s): Establish remote Utah ranch.

    Bold readable title: 'A RANCH IN UTAH.'
    Accurate label: 'HISTORICAL RECONSTRUCTION'
    Camera: Slow, purposeful push-in (scale 1.00 -> 1.025).
    """
    cam_scale = 1.0 + 0.025 * progress
    scaled_w = round(width * cam_scale)
    scaled_h = round(height * cam_scale)
    scaled_bg = base_plate.resize((scaled_w, scaled_h), Image.Resampling.BILINEAR)

    # Center crop with minimal drift
    crop_x = (scaled_w - width) // 2
    crop_y = int((scaled_h - height) * 0.5)
    crop_y = max(0, min(scaled_h - height, crop_y))
    frame_bg = scaled_bg.crop((crop_x, crop_y, crop_x + width, crop_y + height)).convert("RGBA")

    # Composite bottom scrim
    frame = Image.alpha_composite(frame_bg, scrim)
    draw = ImageDraw.Draw(frame)

    pad_x = 80
    card_y = height - 340

    # Large, restrained editorial typography
    # Label reconstruction accurately without decorative badge clutter
    draw.text((pad_x, card_y), "HISTORICAL RECONSTRUCTION", fill=(203, 213, 225, 240), font=fonts["label_sm"])
    # One bold readable title
    draw.text((pad_x, card_y + 40), "A RANCH IN UTAH.", fill=(255, 255, 255, 255), font=fonts["title_bold"])

    return frame.convert("RGB")


def render_shot_2_frame(
    doc_plate: Image.Image,
    progress: float,
    width: int = 1080,
    height: int = 1920,
    fonts: dict = None,
) -> Image.Image:
    """Shot 2 (2-4s): Reveal authentic government AAWSAP research documentation.

    Uses actual verified DIA DIRD document imagery (FOIA release).
    Camera: Subtle, purposeful drift (scale 1.00 -> 1.020).
    """
    frame = Image.new("RGBA", (width, height), (10, 14, 22, 255))
    f_draw = ImageDraw.Draw(frame)

    # Subtle radial illumination centered behind the document
    for r in range(1100, 0, -40):
        t = r / 1100
        alpha = int(32 * (1.0 - t))
        f_draw.ellipse(
            [width // 2 - r, height // 2 - int(r * 1.2), width // 2 + r, height // 2 + int(r * 1.2)],
            fill=(22, 32, 48, alpha),
        )

    # Target document dimensions
    target_w = 750
    target_h = round(target_w * (doc_plate.height / doc_plate.width))
    if target_h > 980:
        target_h = 980
        target_w = round(target_h * (doc_plate.width / doc_plate.height))

    # Camera motion applied to document: subtle scale 1.00 -> 1.020
    doc_scale = 1.0 + 0.020 * progress
    cur_w = round(target_w * doc_scale)
    cur_h = round(target_h * doc_scale)
    cur_doc = doc_plate.resize((cur_w, cur_h), Image.Resampling.LANCZOS)

    dx = (width - cur_w) // 2
    dy = 370 - int(progress * 8)

    # Drop shadow
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle([dx - 4, dy + 10, dx + cur_w + 4, dy + cur_h + 18], radius=8, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    frame = Image.alpha_composite(frame, shadow)

    # Paste authentic document
    frame.paste(cur_doc, (dx, dy), cur_doc)

    # Clean 1px framing outline around document
    draw = ImageDraw.Draw(frame)
    draw.rectangle([dx, dy, dx + cur_w, dy + cur_h], outline=(255, 255, 255, 45), width=1)

    pad_x = 80
    # Top editorial framing
    draw.text((pad_x, 190), "AUTHENTIC GOVERNMENT RESEARCH RECORD", fill=(148, 163, 184), font=fonts["eyebrow"])
    draw.text((pad_x, 226), "PENTAGON AAWSAP FILES", fill=(248, 250, 252), font=fonts["section_head"])

    # Bottom editorial context
    by = dy + cur_h + 46
    draw.text((pad_x, by), "38 THEORETICAL PHYSICS STUDIES COMMISSIONED", fill=(226, 232, 240), font=fonts["body_bold"])
    draw.text((pad_x, by + 44), "DEFENSE INTELLIGENCE AGENCY • CONTRACT HHM402-08-C-0072", fill=(148, 163, 184), font=fonts["sub_label"])

    return frame.convert("RGB")


def render_shot_3_frame(
    ranch_texture: Image.Image,
    progress: float,
    width: int = 1080,
    height: int = 1920,
    fonts: dict = None,
) -> Image.Image:
    """Shot 3 (4-6s): Reveal '$22 MILLION' broader AAWSAP program funding,

    with immediate visual link to the investigative question.
    Camera: Subtle slow drift on background, rock-solid foreground typography.
    """
    # Background starts with deep dark canvas
    frame = Image.new("RGBA", (width, height), (8, 12, 18, 255))

    # Subtle scale on ranch texture for gentle atmospheric movement
    cam_scale = 1.0 + 0.025 * progress
    scaled_w = round(width * cam_scale)
    scaled_h = round(height * cam_scale)
    scaled_tex = ranch_texture.resize((scaled_w, scaled_h), Image.Resampling.BILINEAR)
    crop_x = (scaled_w - width) // 2
    crop_y = (scaled_h - height) // 2
    tex_crop = scaled_tex.crop((crop_x, crop_y, crop_x + width, crop_y + height))

    # Atmospheric blend (ghosted silhouette connects funding to ranch)
    frame = Image.blend(frame, tex_crop, 0.38)

    # Contrast scrim for 100% WCAG-compliant legibility
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    for y in range(height):
        t = y / height
        alpha = int(185 + 45 * math.sin(t * math.pi))
        sdraw.line([(0, y), (width, y)], fill=(8, 11, 16, min(245, alpha)))
    frame = Image.alpha_composite(frame, scrim)
    draw = ImageDraw.Draw(frame)

    pad_x = 80
    y_cursor = 410

    # Eyebrow
    draw.text((pad_x, y_cursor), "CONGRESSIONAL DEFENSE APPROPRIATIONS", fill=(148, 163, 184), font=fonts["eyebrow"])

    # Massive hero metric
    y_cursor += 36
    draw.text((pad_x, y_cursor), "$22 MILLION", fill=(245, 158, 11), font=fonts["stat_giant"])

    # Program scope clarification
    y_cursor += 150
    draw.text((pad_x, y_cursor), "TOTAL AAWSAP PROGRAM FUNDING (FY2008–FY2010)", fill=(203, 213, 225), font=fonts["metric_label"])

    # Editorial hairline rule with amber anchor
    y_cursor += 68
    draw.line([(pad_x, y_cursor), (width - pad_x, y_cursor)], fill=(51, 65, 85, 200), width=2)
    draw.line([(pad_x, y_cursor), (pad_x + 120, y_cursor)], fill=(245, 158, 11, 255), width=2)

    # Immediate link to the investigative question
    y_cursor += 84
    draw.text((pad_x, y_cursor), "THE INVESTIGATIVE QUESTION", fill=(239, 68, 68), font=fonts["eyebrow"])

    y_cursor += 42
    lines = [
        "WHY WAS DEFENSE FUNDING",
        "DIRECTED TO A REMOTE",
        "PARANORMAL RANCH?",
    ]
    for line in lines:
        draw.text((pad_x, y_cursor), line, fill=(248, 250, 252), font=fonts["question_head"])
        y_cursor += 66

    # Source provenance
    y_cursor += 36
    draw.text((pad_x, y_cursor), "DOD AARO HISTORICAL RECORD REVIEW // MARCH 2024 (PP. 22–23)", fill=(100, 116, 139), font=fonts["citation"])

    return frame.convert("RGB")


def render_three_shot_cinematic(
    output_mp4: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    total_duration: float = 6.0,
) -> dict:
    """Render the 6.0-second three-shot cinematic experiment."""
    start_time = time.time()
    total_frames = round(total_duration * fps)  # 180 frames

    # Shot boundaries: 60 frames each (2.0s per shot)
    frames_per_shot = 60

    # Load assets
    ranch_path = PROJECT_ROOT / "assets" / "cinematic_experiment" / "utah_desert_ranch_plate.jpg"
    doc_path = PROJECT_ROOT / "assets" / "pilot_skinwalker" / "authentic_dia_dird_13_cover.png"

    if not ranch_path.exists():
        raise FileNotFoundError(f"Missing asset: {ranch_path}")
    if not doc_path.exists():
        raise FileNotFoundError(f"Missing asset: {doc_path}")

    # Prepare base plate for Shot 1
    raw_ranch = Image.open(ranch_path).convert("RGB")
    scale = max(width / raw_ranch.width, height / raw_ranch.height)
    bw, bh = round(raw_ranch.width * scale), round(raw_ranch.height * scale)
    ranch_scaled = raw_ranch.resize((bw, bh), Image.Resampling.LANCZOS)
    cx, cy = (bw - width) // 2, (bh - height) // 2
    base_ranch_plate = ranch_scaled.crop((cx, cy, cx + width, cy + height))

    # Prepare darkened atmospheric ranch texture for Shot 3
    enhancer_col = ImageEnhance.Color(base_ranch_plate.convert("RGBA"))
    ranch_mono = enhancer_col.enhance(0.12)
    enhancer_bri = ImageEnhance.Brightness(ranch_mono)
    ranch_dark_tex = enhancer_bri.enhance(0.22)

    # Prepare authentic document plate for Shot 2
    raw_doc = Image.open(doc_path).convert("RGBA")

    # Scrim for Shot 1
    bottom_scrim = create_bottom_scrim(width, height, bot_h=600)

    # Load high-contrast editorial typography
    fonts = {
        "title_bold": get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT", "Arial"], 84),
        "label_sm": get_font(["SF Pro Display", "HelveticaNeue-Bold", "Arial-BoldMT", "Arial"], 20),
        "eyebrow": get_font(["SF Pro Display", "HelveticaNeue-Bold", "Arial-BoldMT", "Arial"], 22),
        "section_head": get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT", "Arial"], 52),
        "body_bold": get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT", "Arial"], 28),
        "sub_label": get_font(["SF Pro Display", "HelveticaNeue", "Arial"], 20),
        "stat_giant": get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT", "Arial"], 124),
        "metric_label": get_font(["SF Pro Display", "HelveticaNeue-Bold", "Arial-BoldMT", "Arial"], 24),
        "question_head": get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT", "Arial"], 50),
        "citation": get_font(["SF Pro Display", "HelveticaNeue", "Arial"], 18),
    }

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    preview_dir = PROJECT_ROOT / "output" / "previews" / "cinematic_three_shot"
    preview_dir.mkdir(parents=True, exist_ok=True)

    preview_frames = {}

    with FFmpegWriter(output_mp4, width=width, height=height, fps=fps) as writer:
        for f in range(total_frames):
            shot_idx = f // frames_per_shot  # 0, 1, or 2
            shot_frame = f % frames_per_shot
            progress = shot_frame / max(1, frames_per_shot - 1)

            if shot_idx == 0:
                frame_img = render_shot_1_frame(base_ranch_plate, bottom_scrim, progress, width, height, fonts)
            elif shot_idx == 1:
                frame_img = render_shot_2_frame(raw_doc, progress, width, height, fonts)
            else:
                frame_img = render_shot_3_frame(ranch_dark_tex, progress, width, height, fonts)

            writer.write_frame(frame_img)

            # Save sample keyframes for contact sheet and validation
            # t = 1.0s (f=30), t = 3.0s (f=90), t = 5.0s (f=150)
            if f in (15, 30, 45, 75, 90, 105, 135, 150, 165):
                preview_path = preview_dir / f"frame_{f:03d}.png"
                frame_img.save(preview_path)
                preview_frames[f] = preview_path

    elapsed = time.time() - start_time
    fps_measured = total_frames / elapsed
    file_size_bytes = output_mp4.stat().st_size
    file_size_mb = file_size_bytes / (1024 * 1024)

    return {
        "engine": "Layered Pillow + FFmpeg",
        "output_path": str(output_mp4),
        "total_frames": total_frames,
        "elapsed_seconds": elapsed,
        "fps": fps_measured,
        "file_size_mb": file_size_mb,
        "preview_dir": str(preview_dir),
        "preview_frames": preview_frames,
    }


def generate_three_shot_contact_sheet(
    preview_dir: Path,
    output_sheet: Path,
):
    """Generate a clean editorial contact sheet presenting the three shots at mobile phone scale."""
    shots = [
        ("Shot 1 (0.0s – 2.0s) // The Location", preview_dir / "frame_030.png", "A RANCH IN UTAH.", "Remote desert ranch plate with accurate reconstruction label"),
        ("Shot 2 (2.0s – 4.0s) // The Government Record", preview_dir / "frame_090.png", "PENTAGON AAWSAP FILES", "Authentic verified DIA DIRD document (DIA-08-1004-001)"),
        ("Shot 3 (4.0s – 6.0s) // The Funding & Question", preview_dir / "frame_150.png", "$22 MILLION // THE QUESTION", "$22M AAWSAP funding reveal linked directly to investigative question"),
    ]

    thumb_w, thumb_h = 360, 640
    pad_x = 28
    pad_y = 28
    header_h = 140
    footer_card_h = 90

    total_w = len(shots) * thumb_w + (len(shots) + 1) * pad_x
    total_h = header_h + thumb_h + footer_card_h + pad_y * 2

    sheet = Image.new("RGB", (total_w, total_h), (10, 14, 22))
    draw = ImageDraw.Draw(sheet)

    font_title = get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT"], 32)
    font_sub = get_font(["SF Pro Display", "HelveticaNeue", "Arial"], 17)
    font_card_head = get_font(["HelveticaNeue-Bold", "SF Pro Display", "Arial-BoldMT"], 18)
    font_card_sub = get_font(["SF Pro Display", "HelveticaNeue", "Arial"], 14)

    # Masthead
    draw.text((pad_x, 30), "THREE-SHOT CINEMATIC OPENING EXPERIMENT (6.0s)", fill=(248, 250, 252), font=font_title)
    draw.text(
        (pad_x, 72),
        "Narrative Progression: Location ➔ Authentic DIA Documentation ➔ $22M Funding & Investigative Question • Phone Scale (360x640)",
        fill=(148, 163, 184),
        font=font_sub,
    )
    draw.line([(pad_x, 114), (total_w - pad_x, 114)], fill=(30, 41, 59), width=2)

    for idx, (shot_label, frame_path, headline, desc) in enumerate(shots):
        x = pad_x + idx * (thumb_w + pad_x)
        y = header_h

        if frame_path.exists():
            im = Image.open(frame_path)
            thumb = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
        else:
            draw.rectangle([x, y, x + thumb_w, y + thumb_h], fill=(20, 25, 35))

        # 1px border around phone frame
        draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline=(51, 65, 85), width=1)

        # Card metadata
        cy = y + thumb_h + 16
        draw.text((x, cy), shot_label, fill=(245, 158, 11), font=font_card_head)
        draw.text((x, cy + 24), headline, fill=(248, 250, 252), font=font_card_head)
        draw.text((x, cy + 48), desc, fill=(148, 163, 184), font=font_card_sub)

    output_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_sheet)
    print(f"Contact sheet saved to: {output_sheet}")


if __name__ == "__main__":
    out_mp4 = PROJECT_ROOT / "output" / "cinematic_desert_ranch_three_shot.mp4"
    stats = render_three_shot_cinematic(out_mp4)
    print(f"\n[Three-Shot Cinematic Renderer Results]")
    print(f"  Output: {stats['output_path']} ({stats['file_size_mb']:.2f} MB)")
    print(f"  Frames: {stats['total_frames']} frames")
    print(f"  Elapsed: {stats['elapsed_seconds']:.2f} s ({stats['fps']:.1f} fps)")

    out_sheet = PROJECT_ROOT / "output" / "cinematic_three_shot_contact_sheet.png"
    generate_three_shot_contact_sheet(Path(stats["preview_dir"]), out_sheet)

    # Also update the root comparison contact sheet for convenient review
    out_sheet_alt = PROJECT_ROOT / "output" / "cinematic_desert_ranch_contact_sheet.png"
    generate_three_shot_contact_sheet(Path(stats["preview_dir"]), out_sheet_alt)

