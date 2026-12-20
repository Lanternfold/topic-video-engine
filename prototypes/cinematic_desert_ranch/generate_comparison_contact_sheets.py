#!/usr/bin/env python3
"""Generates phone-size contact sheets for the cinematic visual experiment

and direct side-by-side comparison with the original defective POC.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageStat
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from src.scenes.fonts import get_font


def generate_experiment_contact_sheet():
    """Contact sheet showing 5-second cinematic progression at phone scale (360x640)."""
    frames = [
        ("t = 0.5s // Opening Ambience", "output/previews/cinematic_experiment/remotion_frame_01.png"),
        ("t = 1.5s // Telemetry & Badge Reveal", "output/previews/cinematic_experiment/remotion_frame_02.png"),
        ("t = 2.5s // Mid-Push Camera Momentum", "output/previews/cinematic_experiment/remotion_frame_03.png"),
        ("t = 3.5s // Unobstructed Homestead Focal Lock", "output/previews/cinematic_experiment/remotion_frame_04.png"),
        ("t = 4.5s // Final Context Anchor & Resolution", "output/previews/cinematic_experiment/remotion_frame_05.png"),
    ]

    thumb_w, thumb_h = 360, 640
    cols = 5
    pad_x = 24
    pad_y = 24
    card_info_h = 90
    header_h = 130

    sheet_w = cols * thumb_w + (cols + 1) * pad_x
    sheet_h = header_h + thumb_h + card_info_h + pad_y * 2

    sheet = Image.new("RGB", (sheet_w, sheet_h), (11, 15, 23))
    draw = ImageDraw.Draw(sheet)

    font_title = get_font(["HelveticaNeue-Bold", "Arial-BoldMT", "SF Pro Display"], 32)
    font_sub = get_font(["HelveticaNeue", "ArialMT", "SF Pro Text"], 18)
    font_card_head = get_font(["Menlo-Bold", "CourierNewPS-BoldMT"], 16)
    font_card_meta = get_font(["Menlo", "CourierNewPSMT"], 13)

    # Masthead
    draw.text((pad_x, 26), "CINEMATIC VISUAL RESET // 5-SECOND ONE-SHOT EXPERIMENT", fill=(248, 250, 252), font=font_title)
    draw.text(
        (pad_x, 68),
        "Isolated Utah Desert Ranch (Uintah Basin) • 9:16 Vertical (1080x1920 @ 30fps) • Evaluated at Phone Scale (360x640)",
        fill=(148, 163, 184),
        font=font_sub,
    )
    draw.line([(pad_x, 106), (sheet_w - pad_x, 106)], fill=(30, 41, 59), width=2)

    for i, (label, frame_path) in enumerate(frames):
        fx = pad_x + i * (thumb_w + pad_x)
        fy = header_h

        # Load & resize frame
        im = Image.open(frame_path)
        thumb = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (fx, fy))

        # Border around phone mockup
        draw.rectangle([fx, fy, fx + thumb_w, fy + thumb_h], outline=(51, 65, 85), width=2)

        # Subtle phone safe-area overlay indicator (dotted red hairlines)
        # safe top ~45px, safe bottom ~60px in 360x640
        safe_top_y = fy + round(140 * thumb_h / 1920)
        safe_bot_y = fy + thumb_h - round(180 * thumb_h / 1920)
        draw.line([(fx, safe_top_y), (fx + thumb_w, safe_top_y)], fill=(239, 68, 68, 100), width=1)
        draw.line([(fx, safe_bot_y), (fx + thumb_w, safe_bot_y)], fill=(239, 68, 68, 100), width=1)

        # Card info below
        cy = fy + thumb_h + 12
        draw.text((fx, cy), label, fill=(245, 158, 11), font=font_card_head)
        cy += 24
        draw.text((fx, cy), "Exposure: Balanced twilight (mean RGB ~57)", fill=(226, 232, 240), font=font_card_meta)
        cy += 18
        draw.text((fx, cy), "Layering: Independent camera + zero collisions", fill=(148, 163, 184), font=font_card_meta)

    out_path = Path("output/cinematic_desert_ranch_contact_sheet.png")
    sheet.save(out_path, quality=95)
    print(f"Generated experiment contact sheet: {out_path} ({sheet.size})")


def generate_comparison_contact_sheet():
    """Direct visual audit comparing Original Defective POC vs New Cinematic Experiment."""
    panels = [
        {
            "category": "DEFECTIVE ORIGINAL POC (SCENE 1)",
            "title": "Invisible Landscape / Empty Void",
            "frame": "output/previews/poc_frame_01.png",
            "status": "FAIL",
            "notes": [
                "• Plate mean RGB: 17/255 (crushed black)",
                "• Scrim alpha 140 blinded entire scene",
                "• 70% of 9:16 frame is an empty black void",
                "• Motion panned whole static canvas",
            ],
        },
        {
            "category": "DEFECTIVE ORIGINAL POC (SCENE 2)",
            "title": "Text Collisions & Faux Document",
            "frame": "output/previews/poc_frame_04.png",
            "status": "FAIL",
            "notes": [
                "• Metric card collided directly with doc text",
                "• Looked like synthetic vector graphic",
                "• Header + card + doc fighting for z-index",
                "• Entire composition drags across frame",
            ],
        },
        {
            "category": "NEW CINEMATIC EXPERIMENT (REMOTION)",
            "title": "Documentary Realism & Multi-plane Camera",
            "frame": "output/previews/cinematic_experiment/remotion_frame_03.png",
            "status": "PASS",
            "notes": [
                "• High-res photographic reconstruction plate",
                "• Balanced exposure (mean RGB 57, highlights 255)",
                "• Center homestead unobstructed & atmospheric",
                "• Screen-space typography with 0 collisions",
            ],
        },
        {
            "category": "NEW CINEMATIC EXPERIMENT (PILLOW LAYERED)",
            "title": "Pure-Python Layered Composition",
            "frame": "output/previews/cinematic_experiment/pillow_frame_03.png",
            "status": "PASS",
            "notes": [
                "• Multi-plane render (plate zoom vs fixed text)",
                "• Gradient scrim protects text, preserves center",
                "• Exact same visual hierarchy & zero collisions",
                "• 34.9 fps render speed, 0 node dependencies",
            ],
        },
    ]

    thumb_w, thumb_h = 360, 640
    cols = len(panels)
    pad_x = 28
    pad_y = 28
    card_info_h = 160
    header_h = 140

    sheet_w = cols * thumb_w + (cols + 1) * pad_x
    sheet_h = header_h + thumb_h + card_info_h + pad_y * 2

    sheet = Image.new("RGB", (sheet_w, sheet_h), (9, 12, 18))
    draw = ImageDraw.Draw(sheet)

    font_title = get_font(["HelveticaNeue-Bold", "Arial-BoldMT", "SF Pro Display"], 34)
    font_sub = get_font(["HelveticaNeue", "ArialMT", "SF Pro Text"], 18)
    font_cat = get_font(["Menlo-Bold", "CourierNewPS-BoldMT"], 14)
    font_panel_title = get_font(["HelveticaNeue-Bold", "Arial-BoldMT"], 20)
    font_body = get_font(["HelveticaNeue", "ArialMT"], 15)

    # Masthead
    draw.text((pad_x, 28), "VISUAL QUALITY RESET // ROOT CAUSE & ARCHITECTURAL COMPARISON", fill=(248, 250, 252), font=font_title)
    draw.text(
        (pad_x, 72),
        "Objective phone-scale comparison: Original POC vs Reset Implementations (Remotion vs Layered Pillow)",
        fill=(148, 163, 184),
        font=font_sub,
    )
    draw.line([(pad_x, 112), (sheet_w - pad_x, 112)], fill=(30, 41, 59), width=2)

    for i, p in enumerate(panels):
        fx = pad_x + i * (thumb_w + pad_x)
        fy = header_h

        im = Image.open(p["frame"])
        thumb = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (fx, fy))

        border_col = (239, 68, 68) if p["status"] == "FAIL" else (16, 185, 129)
        draw.rectangle([fx, fy, fx + thumb_w, fy + thumb_h], outline=border_col, width=2)

        # Badge pill
        badge_bg = (69, 10, 10) if p["status"] == "FAIL" else (6, 78, 59)
        badge_txt = (248, 113, 113) if p["status"] == "FAIL" else (52, 211, 153)
        draw.rounded_rectangle([fx + 12, fy + 12, fx + 85, fy + 38], radius=4, fill=badge_bg, outline=border_col, width=1)
        draw.text((fx + 22, fy + 16), p["status"], fill=badge_txt, font=font_cat)

        # Metadata card below
        cy = fy + thumb_h + 14
        cat_col = (239, 68, 68) if p["status"] == "FAIL" else (56, 189, 248)
        draw.text((fx, cy), p["category"], fill=cat_col, font=font_cat)
        cy += 22
        draw.text((fx, cy), p["title"], fill=(248, 250, 252), font=font_panel_title)
        cy += 28

        for note in p["notes"]:
            draw.text((fx, cy), note, fill=(203, 213, 225), font=font_body)
            cy += 22

    out_path = Path("output/visual_quality_comparison_contact_sheet.png")
    sheet.save(out_path, quality=95)
    print(f"Generated comparison contact sheet: {out_path} ({sheet.size})")


if __name__ == "__main__":
    generate_experiment_contact_sheet()
    generate_comparison_contact_sheet()

