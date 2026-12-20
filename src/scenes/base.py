"""Base scene class and drawing primitives for Topic Video Engine."""

from abc import ABC, abstractmethod
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps, ImageStat

from src.scenes.fonts import get_font

_BACKGROUND_IMAGE_CACHE: Dict[Tuple[str, int, int, int, str], Image.Image] = {}


def create_gradient_scrim(
    width: int,
    height: int,
    bg_color: Tuple[int, int, int] = (10, 13, 20),
    top_h: int = 420,
    bot_h: int = 560,
    top_alpha: int = 190,
    bot_alpha: int = 220,
) -> Image.Image:
    """Create a vertical gradient scrim mask protecting legibility at top and bottom

    while leaving the center 50% unobstructed.
    """
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scrim)
    for y in range(top_h):
        t = y / max(1, top_h)
        alpha = int(top_alpha * (1.0 - math.sin(t * math.pi / 2)))
        draw.line([(0, y), (width, y)], fill=(*bg_color, alpha))
    start_y = height - bot_h
    for i in range(bot_h):
        y = start_y + i
        t = i / max(1, bot_h)
        alpha = int(bot_alpha * (t ** 1.5))
        draw.line([(0, y), (width, y)], fill=(*bg_color, min(255, alpha)))
    return scrim


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert hex color string (#rgb, #rrggbb) to RGB tuple."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join([c * 2 for c in h])
    elif len(h) != 6:
        return (255, 255, 255)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> List[str]:
    """Wrap text to fit within max_width using font metrics."""
    if not text:
        return []
    words = text.split(" ")
    lines: List[str] = []
    current_line = words[0]

    for word in words[1:]:
        test_line = f"{current_line} {word}"
        bbox = draw.textbbox((0, 0), test_line, font=font)
        w = bbox[2] - bbox[0]
        if w <= max_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)
    return lines


class BaseScene(ABC):
    """Abstract base scene renderer."""

    def __init__(self, profile: Dict[str, Any], width: int = 1080, height: int = 1920):
        self.profile = profile
        self.width = width
        self.height = height
        self.colors = profile.get("colors", {})
        self.typography = profile.get("typography", {})
        self.layout = profile.get("layout", {})
        self.components = profile.get("components", {})

        # Resolve primary fonts
        families = self.typography.get("font_families", ["Menlo", "Courier"])
        sans_families = self.typography.get("sans_font_families", ["Helvetica Neue", "Arial", "sans-serif"])

        self.font_title = get_font(families, self.typography.get("title_size", 56))
        self.font_headline = get_font(families, self.typography.get("headline_size", 42))
        self.font_subtitle = get_font(families, self.typography.get("subtitle_size", 26))
        self.font_body = get_font(families, self.typography.get("body_size", 22))
        self.font_code = get_font(["Menlo", "SF Pro Mono", "Monaco", "Courier New"], self.typography.get("code_size", 22))
        self.font_caption = get_font(sans_families if "sans_font_families" in self.typography else families, self.typography.get("caption_size", 18))
        self.font_badge = get_font(sans_families if "sans_font_families" in self.typography else families, self.typography.get("badge_size", 16))
        self.font_metric = get_font(families, self.typography.get("metric_size", 80))

        # Layout parameters with mobile safe area awareness (Reels & Shorts platform overlays)
        safe_area = self.layout.get("mobile_safe_area") or self.profile.get("_creative_brief", {}).get("mobile_safe_area") or {}
        self.safe_top = safe_area.get("top", 120)
        self.safe_bottom = safe_area.get("bottom", 160)
        self.safe_sides = safe_area.get("sides", 72)

        self.pad_x = max(self.layout.get("padding_x", 120), self.safe_sides)
        self.pad_y = max(self.layout.get("padding_y", 80), self.safe_top)
        self.card_pad = self.layout.get("card_padding", 36)
        self.border_radius = self.layout.get("border_radius", 8)
        self.line_spacing = self.layout.get("line_spacing", 10)

    def get_semantic_color(self, role: str, fallback_hex: Optional[str] = None) -> Tuple[int, int, int]:
        """Resolve semantic role color (defect, discovery, validation, warning, etc.)."""
        semantic_map = self.colors.get("semantic_roles", {})
        if not semantic_map and "_creative_brief" in self.profile:
            palette = self.profile["_creative_brief"].get("palette", {})
            semantic_map = palette.get("semantic_roles", {})

        if role in semantic_map:
            return hex_to_rgb(semantic_map[role])
        if role in self.colors:
            return hex_to_rgb(self.colors[role])
        if fallback_hex:
            return hex_to_rgb(fallback_hex)
        return hex_to_rgb(self.colors.get("accent", "#FF5C35"))

    def draw_personal_signature(self, draw: ImageDraw.ImageDraw, signature_text: str, y_pos: Optional[int] = None) -> int:
        """Render understated creator personal signature (~5% subtle fingerprint)."""
        if not signature_text:
            return y_pos or (self.height - self.safe_bottom)

        curr_y = y_pos if y_pos is not None else (self.height - self.safe_bottom - 50)
        max_w = self.width - 2 * self.pad_x

        accent_color = hex_to_rgb(self.colors.get("accent_secondary", self.colors.get("accent", "#FFD447")))
        card_bg = hex_to_rgb(self.colors.get("card_bg", "#FFFFFF"))
        card_border = hex_to_rgb(self.colors.get("card_border", "#D8CFBE"))
        text_color = hex_to_rgb(self.colors.get("secondary", "#3D4050"))

        lines = wrap_text(signature_text, self.font_caption, max_w - 60, draw)
        lh = 24
        box_h = len(lines) * lh + 20

        # Draw subtle callout capsule
        draw.rounded_rectangle(
            [self.pad_x, curr_y, self.width - self.pad_x, curr_y + box_h],
            radius=4,
            fill=card_bg,
            outline=card_border,
            width=1
        )
        # Left subtle accent bar
        draw.rectangle(
            [self.pad_x, curr_y, self.pad_x + 5, curr_y + box_h],
            fill=accent_color
        )

        draw.text((self.pad_x + 16, curr_y + 10), "◆", fill=accent_color, font=self.font_caption)

        line_y = curr_y + 10
        for line in lines:
            draw.text((self.pad_x + 36, line_y), line, fill=text_color, font=self.font_caption)
            line_y += lh

        return curr_y + box_h

    def create_canvas(
        self,
        background_image: Optional[str] = None,
        scrim_alpha: int = 160,
        scrim_type: str = "gradient",
    ) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
        """Create a blank canvas or load/cache a background image with exposure preservation and contrast scrim."""
        bg_color = hex_to_rgb(self.colors.get("background", "#0d1117"))
        if background_image:
            img_path = Path(background_image)
            if img_path.is_file():
                cache_key = (str(img_path.resolve()), self.width, self.height, scrim_alpha, scrim_type)
                if cache_key in _BACKGROUND_IMAGE_CACHE:
                    base_img = _BACKGROUND_IMAGE_CACHE[cache_key].copy()
                    return base_img, ImageDraw.Draw(base_img)

                loaded = Image.open(img_path).convert("RGBA")

                # Exposure preservation: detect under-exposed assets (mean luminance < 30)
                gray = loaded.convert("L")
                stat = ImageStat.Stat(gray)
                if stat.mean[0] < 30:
                    rgb = loaded.convert("RGB")
                    boosted = ImageOps.autocontrast(rgb, cutoff=0.5)
                    enhancer = ImageEnhance.Brightness(boosted)
                    boosted = enhancer.enhance(1.25)
                    loaded = boosted.convert("RGBA")

                lw, lh = loaded.size
                scale = max(self.width / lw, self.height / lh)
                nw = max(self.width, round(lw * scale))
                nh = max(self.height, round(lh * scale))
                resized = loaded.resize((nw, nh), Image.Resampling.LANCZOS)
                crop_x = (nw - self.width) // 2
                crop_y = (nh - self.height) // 2
                cropped = resized.crop((crop_x, crop_y, crop_x + self.width, crop_y + self.height))

                if scrim_type == "gradient":
                    scrim = create_gradient_scrim(self.width, self.height, bg_color=bg_color)
                    cropped = Image.alpha_composite(cropped, scrim)
                elif scrim_alpha > 0:
                    capped_alpha = min(120, max(0, scrim_alpha))
                    scrim = Image.new("RGBA", (self.width, self.height), (*bg_color, capped_alpha))
                    cropped = Image.alpha_composite(cropped, scrim)

                final_img = cropped.convert("RGB")
                _BACKGROUND_IMAGE_CACHE[cache_key] = final_img
                base_img = final_img.copy()
                return base_img, ImageDraw.Draw(base_img)

        img = Image.new("RGB", (self.width, self.height), bg_color)
        draw = ImageDraw.Draw(img)
        return img, draw

    def ensure_header_legibility(
        self,
        img: Image.Image,
        headline: str,
        tag: Optional[str] = None,
        supporting_text: Optional[str] = None,
        threshold: float = 95.0,
    ) -> bool:
        """Darken the header band when the background behind it is too bright.

        Bright plates (document scans, overexposed photos) defeat the gradient
        scrim, leaving light header text unreadable. Measures the band the
        header will occupy and, when its mean luminance exceeds the threshold,
        blends it towards the card background. Returns True when it darkened.
        """
        probe = Image.new("RGB", (self.width, self.height))
        y1 = self.draw_header(ImageDraw.Draw(probe), headline=headline, tag=tag, supporting_text=supporting_text)
        y0 = 0
        y1 = min(self.height, y1 + 28)
        if y1 <= y0:
            return False
        if ImageStat.Stat(img.crop((0, self.pad_y, self.width, y1)).convert("L")).mean[0] <= threshold:
            return False
        feather = min(90, self.height - y1)
        box = (0, y0, self.width, y1 + feather)
        band = img.crop(box)
        panel_color = hex_to_rgb(self.colors.get("card_bg", self.colors.get("background", "#0d1117")))
        panel = Image.new(band.mode, band.size, panel_color if band.mode == "RGB" else (*panel_color, 255))
        # Opaque enough for the header, fading out over `feather` px below it.
        mask = Image.new("L", band.size, 236)
        solid = y1 - y0
        for i in range(feather):
            mask.paste(int(236 * (1 - (i + 1) / (feather + 1))), (0, solid + i, self.width, solid + i + 1))
        img.paste(Image.composite(panel, band, mask), box)
        return True

    def draw_header(
        self,
        draw: ImageDraw.ImageDraw,
        headline: str,
        tag: Optional[str] = None,
        supporting_text: Optional[str] = None,
        top_offset: Optional[int] = None
    ) -> int:
        """Render standard top header with profile-specific aesthetic flair (dots vs rules).

        Returns the Y position immediately following the header.
        """
        curr_y = top_offset if top_offset is not None else self.pad_y
        header_style = self.layout.get("header_style", "terminal_dots")
        accent_color = hex_to_rgb(self.colors.get("accent", "#38bdf8"))
        foreground_color = hex_to_rgb(self.colors.get("foreground", "#e6edf3"))
        secondary_color = hex_to_rgb(self.colors.get("secondary", "#8b949e"))
        card_border_color = hex_to_rgb(self.colors.get("card_border", "#30363d"))

        # Header aesthetic variation
        if header_style == "terminal_dots":
            # Developer style: Terminal dots + tag
            # Three dots
            dot_radius = 6
            dot_spacing = 18
            dot_colors = [(239, 68, 68), (234, 179, 8), (34, 197, 94)]  # red, yellow, green
            for i, col in enumerate(dot_colors):
                cx = self.pad_x + i * dot_spacing
                cy = curr_y + 8
                draw.ellipse([cx - dot_radius, cy - dot_radius, cx + dot_radius, cy + dot_radius], fill=col)

            badge_x = self.pad_x + 3 * dot_spacing + 16
            if tag:
                badge_bg = hex_to_rgb(self.colors.get("badge_bg", "#1f2937"))
                badge_text_color = hex_to_rgb(self.colors.get("badge_text", "#38bdf8"))
                tb = draw.textbbox((badge_x, curr_y), tag, font=self.font_badge)
                # Draw rounded badge
                draw.rounded_rectangle(
                    [badge_x - 10, curr_y - 2, tb[2] + 10, tb[3] + 2],
                    radius=4,
                    fill=badge_bg,
                    outline=card_border_color,
                    width=1
                )
                draw.text((badge_x, curr_y), tag, fill=badge_text_color, font=self.font_badge)

            curr_y += 36

        elif header_style == "editorial_rule":
            # Editorial style: Eyebrow category + horizontal masthead rule
            if tag:
                draw.text((self.pad_x, curr_y), tag.upper(), fill=accent_color, font=self.font_badge)
                tb = draw.textbbox((self.pad_x, curr_y), tag.upper(), font=self.font_badge)
                curr_y = tb[3] + 10

            # Editorial horizontal rule line
            draw.line([(self.pad_x, curr_y), (self.width - self.pad_x, curr_y)], fill=accent_color, width=3)
            curr_y += 18

        elif header_style == "forensic_bracket":
            # Forensic style: Clean diagnostic bracket prefix + technical rule
            bracket_text = f"[ {tag.upper() if tag else 'DOSSIER'} ]"
            draw.text((self.pad_x, curr_y), bracket_text, fill=accent_color, font=self.font_badge)
            tb = draw.textbbox((self.pad_x, curr_y), bracket_text, font=self.font_badge)
            
            rule_y = tb[3] + 12
            draw.line([(self.pad_x, rule_y), (self.width - self.pad_x, rule_y)], fill=card_border_color, width=2)
            curr_y = rule_y + 18

        elif header_style == "cinematic_hud":
            # Cinematic style: Luminous status pill + glowing hairline
            if tag:
                pill_x = self.pad_x
                # Luminous dot
                dot_r = 5
                draw.ellipse([pill_x, curr_y + 6 - dot_r, pill_x + 2 * dot_r, curr_y + 6 + dot_r], fill=accent_color)
                draw.text((pill_x + 18, curr_y), tag.upper(), fill=foreground_color, font=self.font_badge)
                tb = draw.textbbox((pill_x + 18, curr_y), tag.upper(), font=self.font_badge)
                curr_y = tb[3] + 14

            # Subtle glow rule
            draw.line([(self.pad_x, curr_y), (self.pad_x + 240, curr_y)], fill=accent_color, width=2)
            draw.line([(self.pad_x + 240, curr_y), (self.width - self.pad_x, curr_y)], fill=card_border_color, width=1)
            curr_y += 20

        # Draw Headline
        max_w = self.width - 2 * self.pad_x
        headline_lines = wrap_text(headline, self.font_headline, max_w, draw)
        for line in headline_lines:
            draw.text((self.pad_x, curr_y), line, fill=foreground_color, font=self.font_headline)
            tb = draw.textbbox((self.pad_x, curr_y), line, font=self.font_headline)
            curr_y = tb[3] + self.line_spacing

        # Draw Supporting Subtitle
        if supporting_text:
            curr_y += 6
            sub_lines = wrap_text(supporting_text, self.font_subtitle, max_w, draw)
            for line in sub_lines:
                draw.text((self.pad_x, curr_y), line, fill=secondary_color, font=self.font_subtitle)
                tb = draw.textbbox((self.pad_x, curr_y), line, font=self.font_subtitle)
                curr_y = tb[3] + self.line_spacing

        return curr_y + 24

    def draw_footnote(self, draw: ImageDraw.ImageDraw, footnote: str):
        """Render footnote or attribution along bottom padding."""
        if not footnote:
            return
        caption_color = hex_to_rgb(self.colors.get("secondary", "#94a3b8"))
        accent_color = hex_to_rgb(self.colors.get("accent", "#38bdf8"))
        max_w = self.width - 2 * self.pad_x - 30
        lines = wrap_text(footnote, self.font_caption, max_w, draw)
        if not lines:
            return
        line_h = 28
        total_h = len(lines) * line_h
        fy = self.height - max(self.pad_y, getattr(self, "safe_bottom", 160)) - total_h - 10

        # Small accent indicator dot or tick
        draw.rectangle([self.pad_x, fy + 4, self.pad_x + 6, fy + 18], fill=accent_color)
        curr_y = fy
        for line in lines:
            draw.text((self.pad_x + 16, curr_y), line, fill=caption_color, font=self.font_caption)
            curr_y += line_h

    @abstractmethod
    def render(self, scene_data: Dict[str, Any]) -> Image.Image:
        """Render the scene to a PIL Image."""
        pass
