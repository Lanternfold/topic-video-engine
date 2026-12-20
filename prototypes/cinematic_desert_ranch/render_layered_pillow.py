#!/usr/bin/env python3
"""Layered Pillow implementation of the 5-second cinematic desert ranch experiment.

This standalone prototype evaluates how the existing Python/Pillow/FFmpeg stack
performs when upgraded to:
1. Multi-plane compositing (background plate transforms independently from overlays).
2. Dynamic gradient scrims (retaining focal subject clarity in the center).
3. Mobile safe-area typography with strict collision prevention.
4. Smooth camera push-in and vertical drift.
"""

import math
import os
import sys
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.renderer.ffmpeg_writer import FFmpegWriter
from src.scenes.fonts import get_font
from src.scenes.base import wrap_text


def create_gradient_scrim(width: int, height: int) -> Image.Image:
    """Create a vertical gradient scrim mask that protects text legibility at top and bottom

    while leaving the center 50% completely unobstructed.
    """
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scrim)

    # Top gradient (0 -> 400px): alpha 200 -> 0
    top_h = 420
    for y in range(top_h):
        t = y / top_h
        # Smooth cosine falloff
        alpha = int(200 * (1.0 - math.sin(t * math.pi / 2)))
        draw.line([(0, y), (width, y)], fill=(6, 9, 14, alpha))

    # Bottom gradient (height - 500 -> height): alpha 0 -> 235
    bot_h = 560
    start_y = height - bot_h
    for i in range(bot_h):
        y = start_y + i
        t = i / bot_h
        alpha = int(235 * math.sin(t * math.pi / 2))
        draw.line([(0, y), (width, y)], fill=(6, 9, 14, alpha))

    return scrim


def render_layered_cinematic_pillow(
    image_path: Path,
    output_path: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    duration: float = 5.0,
) -> dict:
    """Render the cinematic desert ranch scene using layered Pillow compositing."""
    start_time = time.time()
    total_frames = round(duration * fps)

    # Load high-res plate
    raw_plate = Image.open(image_path).convert("RGB")
    pw, ph = raw_plate.size

    # Scale plate to fill canvas with aspect preservation
    scale = max(width / pw, height / ph)
    base_w = round(pw * scale)
    base_h = round(ph * scale)
    base_plate = raw_plate.resize((base_w, base_h), Image.Resampling.LANCZOS)
    # Center crop to base canvas
    cx = (base_w - width) // 2
    cy = (base_h - height) // 2
    base_plate = base_plate.crop((cx, cy, cx + width, cy + height))

    scrim_overlay = create_gradient_scrim(width, height)

    # Load typography
    font_mono_bold = get_font(["Menlo-Bold", "CourierNewPS-BoldMT", "SF Pro Mono", "Arial-BoldMT", "Arial"], 18)
    font_badge = get_font(["Menlo-Bold", "CourierNewPS-BoldMT", "SF Pro Mono", "Arial-BoldMT", "Arial"], 14)
    font_telemetry = get_font(["Menlo", "CourierNewPSMT", "SF Pro Mono", "Arial"], 16)
    font_topic = get_font(["Menlo-Bold", "CourierNewPS-BoldMT", "SF Pro Mono", "Arial-BoldMT", "Arial"], 15)
    font_headline = get_font(["HelveticaNeue-Bold", "Arial-BoldMT", "SF Pro Display", "Arial"], 54)
    font_subtitle = get_font(["HelveticaNeue", "ArialMT", "SF Pro Text", "Arial"], 26)
    font_footnote = get_font(["Menlo", "CourierNewPSMT", "SF Pro Mono", "Arial"], 15)

    pad_x = 64
    safe_top = 130
    safe_bottom = 160
    max_w = width - 2 * pad_x

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with FFmpegWriter(output_path, width=width, height=height, fps=fps) as writer:
        for f in range(total_frames):
            progress = f / max(1, total_frames - 1)

            # 1. CAMERA MOVEMENT: Push-in scale 1.0 -> 1.06, subtle upward tilt drift
            cam_scale = 1.0 + 0.06 * progress
            cam_y_shift = -18 * progress

            scaled_w = round(width * cam_scale)
            scaled_h = round(height * cam_scale)
            scaled_bg = base_plate.resize((scaled_w, scaled_h), Image.Resampling.BILINEAR)

            # Crop around center with vertical drift
            crop_x = (scaled_w - width) // 2
            crop_y = int((scaled_h - height) * 0.45 - cam_y_shift)
            crop_y = max(0, min(scaled_h - height, crop_y))
            frame_bg = scaled_bg.crop((crop_x, crop_y, crop_x + width, crop_y + height)).convert("RGBA")

            # 2. COMPOSITE GRADIENT SCRIM (preserves center ranch clarity)
            frame_composite = Image.alpha_composite(frame_bg, scrim_overlay)
            draw = ImageDraw.Draw(frame_composite)

            # Entrance animation fades
            header_alpha = min(1.0, f / 15.0)
            card_alpha = 0.0 if f < 10 else min(1.0, (f - 10) / 20.0)
            card_y_offset = int((1.0 - card_alpha) * 20)

            # 3. FOREGROUND GRAPHICS & TYPOGRAPHY (Screen space, zero drag)
            if header_alpha > 0:
                h_col = (226, 232, 240, int(255 * header_alpha))
                red_col = (239, 68, 68, int(255 * header_alpha))
                muted_col = (148, 163, 184, int(255 * header_alpha))

                # Header dot + tag
                dot_r = 4
                dot_cy = safe_top + 10
                draw.ellipse([pad_x, dot_cy - dot_r, pad_x + 2 * dot_r, dot_cy + dot_r], fill=red_col)
                draw.text((pad_x + 16, safe_top), "INVESTIGATIVE CASE FILE // 01", fill=h_col, font=font_mono_bold)

                # Historical reconstruction badge (top right)
                badge_text = "HISTORICAL RECONSTRUCTION"
                tb = draw.textbbox((0, 0), badge_text, font=font_badge)
                bw = tb[2] - tb[0] + 16
                bh = tb[3] - tb[1] + 10
                bx0 = width - pad_x - bw
                by0 = safe_top - 2
                draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=3, fill=(239, 68, 68, int(38 * header_alpha)), outline=(239, 68, 68, int(102 * header_alpha)), width=1)
                draw.text((bx0 + 8, by0 + 4), badge_text, fill=(248, 113, 113, int(255 * header_alpha)), font=font_badge)

                # Hairline rule
                rule_y = safe_top + 34
                draw.line([(pad_x, rule_y), (width - pad_x, rule_y)], fill=(226, 232, 240, int(64 * header_alpha)), width=1)
                draw.line([(pad_x, rule_y - 3), (pad_x, rule_y + 4)], fill=red_col, width=2)
                draw.line([(width - pad_x, rule_y - 3), (width - pad_x, rule_y + 4)], fill=red_col, width=2)

                # Telemetry coordinates
                draw.text((pad_x, rule_y + 10), "UINTAH BASIN, UT // 40°15'31\"N 109°53'16\"W // ELEVATION 5,120 FT", fill=muted_col, font=font_telemetry)

            # Center ranch focal area is intentionally unobstructed

            # 4. BOTTOM CONTEXT ANCHOR (Safe bottom area)
            if card_alpha > 0:
                card_base_y = height - safe_bottom - 240 + card_y_offset
                amber_col = (245, 158, 11, int(255 * card_alpha))
                white_col = (248, 250, 252, int(255 * card_alpha))
                sub_col = (203, 213, 225, int(255 * card_alpha))
                footnote_col = (148, 163, 184, int(255 * card_alpha))
                red_solid = (239, 68, 68, int(255 * card_alpha))

                # Topic tag
                draw.text((pad_x, card_base_y), "DIA AAWSAP CONTRACT HHM402-08-C-0072", fill=amber_col, font=font_topic)

                # Headline
                curr_y = card_base_y + 28
                headline = "The 512-Acre Perimeter"
                # Text drop shadow for high readability
                draw.text((pad_x + 2, curr_y + 2), headline, fill=(0, 0, 0, int(180 * card_alpha)), font=font_headline)
                draw.text((pad_x, curr_y), headline, fill=white_col, font=font_headline)
                curr_y += 68

                # Subtitle (wrapped)
                sub_text = "Before defense contractors deployed sensor arrays into the Utah basin, the ranch was already an epicenter of unverified anomalous claims."
                lines = wrap_text(sub_text, font_subtitle, max_w - 60, draw)
                for line in lines:
                    draw.text((pad_x + 1, curr_y + 1), line, fill=(0, 0, 0, int(160 * card_alpha)), font=font_subtitle)
                    draw.text((pad_x, curr_y), line, fill=sub_col, font=font_subtitle)
                    curr_y += 36

                # Footnote separator rule & disclaimer
                curr_y += 10
                draw.line([(pad_x, curr_y), (width - pad_x, curr_y)], fill=(148, 163, 184, int(50 * card_alpha)), width=1)
                curr_y += 12
                draw.rectangle([pad_x, curr_y + 2, pad_x + 4, curr_y + 16], fill=red_solid)
                fn_text = "VISUAL RECONSTRUCTION BASED ON GEOGRAPHIC TOPOGRAPHY // DO NOT CONSTRUE AS CLASSIFIED FOOTAGE"
                draw.text((pad_x + 14, curr_y), fn_text, fill=footnote_col, font=font_footnote)

            final_rgb = frame_composite.convert("RGB")
            writer.write_frame(final_rgb)

    elapsed = time.time() - start_time
    fps_measured = total_frames / elapsed
    file_size_bytes = output_path.stat().st_size
    file_size_mb = file_size_bytes / (1024 * 1024)

    return {
        "engine": "Layered Pillow + FFmpeg",
        "output_path": str(output_path),
        "total_frames": total_frames,
        "elapsed_seconds": elapsed,
        "fps": fps_measured,
        "file_size_mb": file_size_mb,
    }


if __name__ == "__main__":
    img_p = Path("assets/cinematic_experiment/utah_desert_ranch_plate.jpg")
    out_p = Path("output/cinematic_desert_ranch_pillow.mp4")
    stats = render_layered_cinematic_pillow(img_p, out_p)
    print(f"\n[Pillow Layered Renderer Results]")
    print(f"  Output: {stats['output_path']} ({stats['file_size_mb']:.2f} MB)")
    print(f"  Frames: {stats['total_frames']} frames")
    print(f"  Elapsed: {stats['elapsed_seconds']:.2f} s ({stats['fps']:.1f} fps)")

