"""Dossier and primary evidence scene renderer for Topic Video Engine."""

from typing import Any, Dict
from PIL import Image

from src.scenes.base import BaseScene, hex_to_rgb, wrap_text
from src.scenes.fonts import get_font


class DossierScene(BaseScene):
    """Renders documentary evidence cards, authentic document excerpts, and telemetry dockets."""

    def render(self, scene_data: Dict[str, Any]) -> Image.Image:
        bg_image = scene_data.get("background_image")
        scrim_alpha = int(scene_data.get("scrim_alpha", 150))
        img, draw = self.create_canvas(background_image=bg_image, scrim_alpha=scrim_alpha)

        headline = scene_data.get("headline", "")
        supporting_text = scene_data.get("supporting_text", "")
        tag = scene_data.get("tag", "INVESTIGATIVE DOSSIER")
        footnote = scene_data.get("footnote", "")

        accent_color = hex_to_rgb(self.colors.get("accent", "#ef4444"))
        foreground_color = hex_to_rgb(self.colors.get("foreground", "#e2e8f0"))
        secondary_color = hex_to_rgb(self.colors.get("secondary", "#94a3b8"))
        card_bg = hex_to_rgb(self.colors.get("card_bg", "#0f172a"))
        card_border = hex_to_rgb(self.colors.get("card_border", "#1e293b"))
        number_color = hex_to_rgb(self.colors.get("accent_secondary", "#f59e0b"))

        self.ensure_header_legibility(img, headline, tag=tag, supporting_text=supporting_text)

        # Render standard header with forensic bracket flair
        curr_y = self.draw_header(
            draw=draw,
            headline=headline,
            tag=tag,
            supporting_text=supporting_text,
        )

        max_w = self.width - 2 * self.pad_x
        # Usable vertical bounds between header and bottom safe area/captions
        bottom_limit = self.height - max(self.pad_y, getattr(self, "safe_bottom", 180)) - 140

        # Optional High-Impact Metric Callout Box
        metric = scene_data.get("metric")
        if metric:
            metric_label = scene_data.get("metric_label", "")
            card_pad = max(40, self.card_pad)

            # Compute box height based on metric and label
            font_metric = self.font_metric
            font_label = self.font_subtitle
            m_bbox = draw.textbbox((0, 0), str(metric), font=font_metric)
            m_h = m_bbox[3] - m_bbox[1]
            l_lines = wrap_text(metric_label, font_label, max_w - 2 * card_pad - 20, draw)
            l_h = len(l_lines) * 46

            box_h = m_h + l_h + card_pad * 2 + 24
            box_x0 = self.pad_x

            # Vertically center the metric card in the prime viewing region rather than clustering at the top
            available_vertical = max(0, bottom_limit - curr_y - box_h)
            box_y0 = int(curr_y + available_vertical * 0.42)
            box_x1 = box_x0 + max_w
            box_y1 = box_y0 + box_h

            # Translucent shadow for maximum separation from background
            draw.rectangle(
                [box_x0 + 4, box_y0 + 6, box_x1 + 4, box_y1 + 6],
                fill=(0, 0, 0),
            )

            # Draw outer container
            draw.rectangle(
                [box_x0, box_y0, box_x1, box_y1],
                fill=card_bg,
                outline=card_border,
                width=2,
            )

            # Left accent stripe
            draw.rectangle(
                [box_x0, box_y0, box_x0 + 8, box_y1],
                fill=accent_color,
            )

            # Corner brackets
            blen = 28
            draw.line([(box_x0, box_y0), (box_x0 + blen, box_y0)], fill=number_color, width=3)
            draw.line([(box_x0, box_y0), (box_x0, box_y0 + blen)], fill=number_color, width=3)
            draw.line([(box_x1, box_y0), (box_x1 - blen, box_y0)], fill=number_color, width=3)
            draw.line([(box_x1, box_y0), (box_x1, box_y0 + blen)], fill=number_color, width=3)
            draw.line([(box_x0, box_y1), (box_x0 + blen, box_y1)], fill=number_color, width=3)
            draw.line([(box_x0, box_y1), (box_x0, box_y1 - blen)], fill=number_color, width=3)
            draw.line([(box_x1, box_y1), (box_x1 - blen, box_y1)], fill=number_color, width=3)
            draw.line([(box_x1, box_y1), (box_x1, box_y1 - blen)], fill=number_color, width=3)

            # Render metric number
            text_x = box_x0 + card_pad + 12
            draw.text((text_x, box_y0 + card_pad), str(metric), fill=number_color, font=font_metric)

            # Render metric label
            label_y = box_y0 + card_pad + m_h + 16
            for line in l_lines:
                draw.text((text_x, label_y), line, fill=foreground_color, font=font_label)
                label_y += 46

            curr_y = box_y1 + 28

        # Optional Quotation / Document Excerpt Card
        quote_text = scene_data.get("quote")
        if quote_text:
            quote_author = scene_data.get("quote_author", "")
            font_quote = get_font(["Georgia", "Charter", "Palatino", "Arial"], self.typography.get("subtitle_size", 34))
            card_pad = max(36, self.card_pad)

            lines = wrap_text(f'"{quote_text}"', font_quote, max_w - 2 * card_pad - 20, draw)
            q_h = len(lines) * 48 + 80
            box_x0 = self.pad_x

            # Vertically center the quote card in the optical sweet spot
            available_vertical = max(0, bottom_limit - curr_y - q_h)
            box_y0 = int(curr_y + available_vertical * 0.40)
            box_x1 = box_x0 + max_w
            box_y1 = box_y0 + q_h

            draw.rectangle([box_x0 + 4, box_y0 + 6, box_x1 + 4, box_y1 + 6], fill=(0, 0, 0))
            draw.rectangle([box_x0, box_y0, box_x1, box_y1], fill=card_bg, outline=card_border, width=2)
            draw.rectangle([box_x0, box_y0, box_x0 + 8, box_y1], fill=number_color)

            line_y = box_y0 + card_pad
            for line in lines:
                draw.text((box_x0 + card_pad + 12, line_y), line, fill=foreground_color, font=font_quote)
                line_y += 48

            if quote_author:
                draw.text((box_x0 + card_pad + 12, line_y + 14), f"— {quote_author}", fill=secondary_color, font=self.font_caption)

            curr_y = box_y1 + 24

        # Footnote & Personal Signature
        self.draw_footnote(draw, footnote)

        sig = scene_data.get("personal_signature")
        if sig:
            sig_y = int(curr_y + (bottom_limit - curr_y - 120) * 0.40) if not metric and not quote_text else None
            self.draw_personal_signature(draw, sig, y_pos=sig_y)

        return img

