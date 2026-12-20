"""Spec assembler converting resolved shot plans into renderer-compatible content specifications."""

import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Union

from src.pipeline.asset_resolver import ResolvedAsset


def generate_caption_track(
    script: str,
    duration: float,
    max_words_per_chunk: int = 4,
    lead_in: float = 0.3,
    tail_pad: float = 0.3,
) -> List[Dict[str, Any]]:
    """Deterministically partition narration script into timed, readable caption chunks.

    Operates without requiring network-dependent speech synthesis.
    """
    cleaned = re.sub(r"\s+", " ", script).strip()
    if not cleaned or duration <= 0:
        return []

    words = cleaned.split()
    total_words = len(words)
    if total_words == 0:
        return []

    # Usable speech duration
    usable_duration = max(1.0, duration - lead_in - tail_pad)
    time_per_word = usable_duration / total_words

    chunks: List[List[str]] = []
    current_chunk: List[str] = []

    for word in words:
        current_chunk.append(word)
        if len(current_chunk) >= max_words_per_chunk or word.endswith((".", "!", "?", ";", ":")):
            chunks.append(current_chunk)
            current_chunk = []

    if current_chunk:
        chunks.append(current_chunk)

    captions: List[Dict[str, Any]] = []
    word_cursor = 0

    for chunk in chunks:
        chunk_word_count = len(chunk)
        chunk_text = " ".join(chunk)

        start = lead_in + (word_cursor * time_per_word)
        end = start + (chunk_word_count * time_per_word)

        # Cap strictly inside scene duration
        start = round(max(0.0, min(start, duration - 0.2)), 2)
        end = round(max(start + 0.5, min(end, duration - 0.1)), 2)

        captions.append({
            "start": start,
            "end": end,
            "text": chunk_text,
        })
        word_cursor += chunk_word_count

    return captions


class SpecAssembler:
    """Converts a resolved shot plan into a renderer-compatible content specification."""

    def assemble(
        self,
        shot_plan: Dict[str, Any],
        resolved_assets: Dict[str, List[ResolvedAsset]],
        brief_reference: Union[str, Path, Dict[str, Any]],
        profile_id: Optional[str] = None,
        output_filename: Optional[str] = None,
        is_preview: Optional[bool] = None,
        audio_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        title = shot_plan.get("title", "Topic Video Draft")
        profile = profile_id or shot_plan.get("profile", "paranormal_case_file")
        approval_status = shot_plan.get("approval_status", "pending_review")

        if is_preview is None:
            is_preview = (approval_status != "approved")

        shots = shot_plan.get("shots", [])
        scenes: List[Dict[str, Any]] = []

        for shot in shots:
            shot_id = shot.get("id")
            timing = shot.get("timing", {})
            duration = float(timing.get("duration", 6.0))
            text_cfg = shot.get("on_screen_text", {})
            visual_intent = shot.get("visual_intent", {})
            evidence_refs = shot.get("evidence_references", [])

            # Resolve assets for this shot
            shot_asset_list = resolved_assets.get(shot_id, [])
            bg_asset = next((a for a in shot_asset_list if a.role == "background"), None)

            # Construct transparent footnote attribution
            if text_cfg.get("footnote"):
                footnote = text_cfg["footnote"]
            else:
                footnote_parts = []
                if bg_asset and bg_asset.disclosure_label:
                    footnote_parts.append(bg_asset.disclosure_label)
                if evidence_refs:
                    primary_ref = evidence_refs[0]
                    source_note = primary_ref.get("note") or primary_ref.get("source_url", "")
                    if source_note:
                        # Keep concise for mobile frame
                        concise_source = source_note.split("(")[0].strip() if "(" in source_note else source_note[:60]
                        footnote_parts.append(f"Ref: {concise_source}")
                footnote = " // ".join(footnote_parts) if footnote_parts else ""

            # Synchronized captions
            script = shot.get("narration", {}).get("script", "")
            caption_track = generate_caption_track(script, duration)

            scene_dict: Dict[str, Any] = {
                "id": shot_id,
                "scene_id": shot.get("scene_id"),
                "beat_index": shot.get("beat_index"),
                "type": shot.get("scene_type", "dossier"),
                "duration": duration,
                "headline": text_cfg.get("headline", ""),
                "supporting_text": text_cfg.get("supporting_text", ""),
                "tag": text_cfg.get("tag", "INVESTIGATIVE DOSSIER"),
                "scrim_alpha": visual_intent.get("scrim_alpha", 140),
                "motion": {
                    "preset": visual_intent.get("motion_preset", "static"),
                    "strength": visual_intent.get("motion_strength", 0.05),
                },
                "focal_point": visual_intent.get("focal_point", ""),
                "narration": script,
                "parent_narration": shot.get("narration", {}).get("parent_script"),
                "captions": caption_track,
            }

            if bg_asset:
                scene_dict["background_image"] = bg_asset.relative_path
            if footnote:
                scene_dict["footnote"] = footnote
            if "metric" in text_cfg:
                scene_dict["metric"] = text_cfg["metric"]
            if "metric_label" in text_cfg:
                scene_dict["metric_label"] = text_cfg["metric_label"]
            if "quote" in text_cfg:
                scene_dict["quote"] = text_cfg["quote"]
            if "quote_author" in text_cfg:
                scene_dict["quote_author"] = text_cfg["quote_author"]
            if "personal_signature" in text_cfg:
                scene_dict["personal_signature"] = text_cfg["personal_signature"]

            scenes.append(scene_dict)

        slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in title.lower())
        final_filename = output_filename or f"{slug}_draft_preview.mp4"

        spec: Dict[str, Any] = {
            "title": title,
            "profile": profile,
            "creative_brief": str(brief_reference) if isinstance(brief_reference, (str, Path)) else brief_reference,
            "preview_mode": is_preview,
            "output": {
                "width": 1080,
                "height": 1920,
                "fps": 30,
                "filename": final_filename,
            },
            "scenes": scenes,
        }

        if audio_config:
            spec["audio"] = audio_config

        return spec

