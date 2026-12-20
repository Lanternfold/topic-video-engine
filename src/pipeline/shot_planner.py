"""Shot planner producing structured, machine-readable shot plans from creative briefs."""

from abc import ABC, abstractmethod
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Union

from src.pipeline.manifest import AssetManifest


class ShotPlannerBase(ABC):
    """Abstract interface for creative shot planning."""

    @abstractmethod
    def plan(self, brief: Dict[str, Any], manifest: Optional[AssetManifest] = None) -> Dict[str, Any]:
        """Generate a structured shot plan from a research-backed creative brief."""
        pass


class DeterministicShotPlanner(ShotPlannerBase):
    """Local-first, deterministic shot planner that converts a research-backed brief

    into an evidence-aware, timed shot sequence without requiring external API calls.
    """

    MOTION_PRESETS = ["push_in", "pan_right", "push_in", "pan_left", "push_in"]

    def plan(self, brief: Dict[str, Any], manifest: Optional[AssetManifest] = None) -> Dict[str, Any]:
        title = brief.get("title", "Untitled Topic Video")
        topic = brief.get("topic", "")
        profile = brief.get("base_profile", "investigative_forensic")
        approval = brief.get("approval", {})
        approval_status = approval.get("status", "pending_review")

        narration_cfg = brief.get("narration", {})
        narration_scenes = narration_cfg.get("scenes", [])
        evidence_list = brief.get("evidence", [])
        focal_points = brief.get("scene_focal_points", [])

        if not narration_scenes:
            raise ValueError("Creative brief contains no narration scenes in brief['narration']['scenes']")

        total_duration = 0.0
        shots: List[Dict[str, Any]] = []

        # Find available asset IDs if manifest is provided
        available_assets = list(manifest.assets.keys()) if manifest else []
        last_asset_id: Optional[str] = None

        for idx, scene in enumerate(narration_scenes):
            scene_id = scene.get("id", f"scene_{idx+1}")
            duration = float(scene.get("duration", 6.0))
            script = scene.get("script", "").strip()
            word_count = int(scene.get("word_count", len(script.split())))

            visual_beats = scene.get("visual_beats")
            if visual_beats:
                for beat_idx, beat in enumerate(visual_beats):
                    b_id = beat.get("id", f"{scene_id}_beat_{beat_idx+1}")
                    b_duration = float(beat.get("duration", 2.5))
                    b_start = round(total_duration, 3)
                    b_end = round(b_start + b_duration, 3)
                    total_duration = b_end

                    b_motion = beat.get("motion_preset", self.MOTION_PRESETS[len(shots) % len(self.MOTION_PRESETS)])
                    b_strength = beat.get("motion_strength", 0.05 if brief.get("motion_intensity") in ("subtle", "measured") else 0.08)
                    b_focal = beat.get("focal_point", f"{scene_id} Beat {beat_idx+1}: {script[:30]}...")

                    b_asset_id = beat.get("asset_id")
                    if b_asset_id:
                        asset_reqs = [{
                            "role": "background",
                            "asset_id": b_asset_id,
                            "required_authenticity": beat.get("required_authenticity", [
                                "authentic_historical_document",
                                "editorial_illustration",
                                "historical_reconstruction",
                            ]),
                        }]
                        last_asset_id = b_asset_id
                    else:
                        asset_reqs = self._determine_asset_requirements(
                            len(shots), script, available_assets, previous_asset_id=last_asset_id
                        )
                        if asset_reqs:
                            last_asset_id = asset_reqs[0].get("asset_id")

                    on_screen_text = beat.get("on_screen_text") or self._build_on_screen_text(idx, scene, brief, script)
                    b_passage = beat.get("supported_passage", script)
                    evidence_refs = beat.get("evidence_references") or self._link_evidence(idx, b_passage, evidence_list)

                    shot = {
                        "id": f"shot_{len(shots)+1:02d}_{b_id}",
                        "scene_id": scene_id,
                        "scene_index": idx,
                        "beat_index": beat_idx,
                        "scene_type": beat.get("scene_type", "dossier"),
                        "timing": {
                            "start_time": b_start,
                            "end_time": b_end,
                            "duration": b_duration,
                            "start_frame": round(b_start * 30),
                            "end_frame": round(b_end * 30),
                        },
                        "visual_intent": {
                            "focal_point": b_focal,
                            "motion_preset": b_motion,
                            "motion_strength": b_strength,
                            "scrim_alpha": beat.get("scrim_alpha", 135 if len(shots) % 2 == 0 else 145),
                        },
                        "asset_requirements": asset_reqs,
                        "on_screen_text": on_screen_text,
                        "narration": {
                            "script": b_passage,
                            "parent_script": script,
                            "supported_passage": b_passage,
                            "word_count": len(b_passage.split()),
                            "target_duration": b_duration,
                        },
                        "transitions": {
                            "in": "cut",
                            "out": "cut",
                            "style": beat.get("transition_style", "Clean clinical cut"),
                        },
                        "evidence_references": evidence_refs,
                    }
                    shots.append(shot)
                continue

            start_time = round(total_duration, 2)
            end_time = round(start_time + duration, 2)
            total_duration = end_time

            # Focal point
            focal_point = focal_points[idx] if idx < len(focal_points) else f"Key Beat {idx+1}: {script[:40]}..."

            # Visual motion
            motion_preset = self.MOTION_PRESETS[idx % len(self.MOTION_PRESETS)]
            motion_strength = 0.05 if brief.get("motion_intensity") in ("subtle", "measured") else 0.08

            # Evidence linking
            evidence_refs = self._link_evidence(idx, script, evidence_list)

            # Asset requirement resolution based on scene content and manifest
            asset_reqs = self._determine_asset_requirements(
                idx, script, available_assets, previous_asset_id=last_asset_id
            )
            if asset_reqs:
                last_asset_id = asset_reqs[0].get("asset_id")

            # Editorial on-screen text
            on_screen_text = self._build_on_screen_text(idx, scene, brief, script)

            shot = {
                "id": f"shot_{idx+1:02d}_{scene_id}",
                "scene_id": scene_id,
                "scene_index": idx,
                "scene_type": "dossier",
                "timing": {
                    "start_time": start_time,
                    "end_time": end_time,
                    "duration": duration,
                },
                "visual_intent": {
                    "focal_point": focal_point,
                    "motion_preset": motion_preset,
                    "motion_strength": motion_strength,
                    "scrim_alpha": 135 if idx % 2 == 0 else 145,
                },
                "asset_requirements": asset_reqs,
                "on_screen_text": on_screen_text,
                "narration": {
                    "script": script,
                    "word_count": word_count,
                    "target_duration": duration,
                },
                "transitions": {
                    "in": "cut",
                    "out": "cut",
                    "style": brief.get("transitions", "Clean editorial cut"),
                },
                "evidence_references": evidence_refs,
            }
            shots.append(shot)

        return {
            "version": "1.0.0",
            "title": title,
            "topic": topic,
            "profile": profile,
            "approval_status": approval_status,
            "total_duration": round(total_duration, 2),
            "shot_count": len(shots),
            "shots": shots,
        }

    def _link_evidence(
        self,
        scene_idx: int,
        script: str,
        evidence_list: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Map evidence claims to the shot based on keyword matching or narrative chronology."""
        matched: List[Dict[str, Any]] = []

        keywords_map = {
            "twenty-two million": [0, 1],
            "22 million": [0, 1],
            "bigelow": [1],
            "aawsap": [0, 1, 2],
            "thirty-eight": [2],
            "38": [2],
            "physics papers": [2],
            "zero verified proof": [4, 5],
            "sunset": [5],
            "exotic physics": [2, 6],
            "unverified": [4, 5, 6],
        }

        script_lower = script.lower()
        claimed_indices = set()
        for kw, indices in keywords_map.items():
            if kw in script_lower:
                claimed_indices.update(indices)

        # Fallback to narrative 1:1 mapping if no keywords hit
        if not claimed_indices and evidence_list:
            claimed_indices.add(min(scene_idx, len(evidence_list) - 1))

        for idx in sorted(claimed_indices):
            if idx < len(evidence_list):
                ev = evidence_list[idx]
                matched.append({
                    "evidence_index": idx,
                    "claim": ev.get("claim", ""),
                    "source_url": ev.get("source_url", ""),
                    "note": ev.get("note", ""),
                    "verification_status": ev.get("verification_status", "unverified"),
                })

        return matched

    def _determine_asset_requirements(
        self,
        scene_idx: int,
        script: str,
        available_assets: List[str],
        previous_asset_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Determine explicit asset requirements with strict authenticity expectations and no accidental recurrence."""
        script_lower = script.lower()
        reqs: List[Dict[str, Any]] = []

        # Chronological and narrative-first mapping:
        # Scene 0 is the opening hook: establish the physical setting (Utah high desert ranch)
        if scene_idx == 0:
            if "utah_desert_ranch_plate" in available_assets:
                reqs.append({
                    "role": "background",
                    "asset_id": "utah_desert_ranch_plate",
                    "required_authenticity": ["historical_reconstruction", "editorial_illustration"],
                })
            elif "uintah_basin_editorial_landscape" in available_assets:
                reqs.append({
                    "role": "background",
                    "asset_id": "uintah_basin_editorial_landscape",
                    "required_authenticity": ["editorial_illustration", "historical_reconstruction"],
                })
        # Authentic government document: 38 DIRD physics papers
        elif ("thirty-eight" in script_lower or "physics papers" in script_lower or "38" in script_lower) and "authentic_dia_dird_13_cover" in available_assets:
            reqs.append({
                "role": "background",
                "asset_id": "authentic_dia_dird_13_cover",
                "required_authenticity": ["authentic_historical_document"],
            })
        # Primary DIA contract award & establishment (use \b boundary to prevent "contractor" false-matching)
        elif (re.search(r"\bcontract\b", script_lower) or "2008" in script_lower or "2009" in script_lower or "bigelow" in script_lower or scene_idx == 1) and "dia_foia_document_excerpt" in available_assets:
            reqs.append({
                "role": "background",
                "asset_id": "dia_foia_document_excerpt",
                "required_authenticity": ["authentic_historical_document"],
            })
        # Payoff / scientific monitoring / absence of proof
        elif ("zero verified proof" in script_lower or "monitoring" in script_lower or "inconclusive" in script_lower or "sunset" in script_lower):
            if "authentic_dia_dird_18_cover" in available_assets and previous_asset_id != "authentic_dia_dird_18_cover":
                reqs.append({
                    "role": "background",
                    "asset_id": "authentic_dia_dird_18_cover",
                    "required_authenticity": ["authentic_historical_document"],
                })
            elif "uintah_basin_editorial_landscape" in available_assets and previous_asset_id != "uintah_basin_editorial_landscape":
                reqs.append({
                    "role": "background",
                    "asset_id": "uintah_basin_editorial_landscape",
                    "required_authenticity": ["editorial_illustration", "historical_reconstruction"],
                })
        elif ("ranch" in script_lower or "landscape" in script_lower or "unverified" in script_lower) and "uintah_basin_editorial_landscape" in available_assets:
            reqs.append({
                "role": "background",
                "asset_id": "uintah_basin_editorial_landscape",
                "required_authenticity": ["editorial_illustration", "historical_reconstruction"],
            })
        elif "utah_desert_ranch_plate" in available_assets and previous_asset_id != "utah_desert_ranch_plate":
            reqs.append({
                "role": "background",
                "asset_id": "utah_desert_ranch_plate",
                "required_authenticity": ["historical_reconstruction", "editorial_illustration"],
            })
        elif available_assets:
            # Fallback to an available asset avoiding direct consecutive repeat
            filtered = [a for a in available_assets if a != previous_asset_id]
            fallback_pool = filtered if filtered else available_assets
            asset_id = fallback_pool[scene_idx % len(fallback_pool)]
            reqs.append({
                "role": "background",
                "asset_id": asset_id,
                "required_authenticity": ["authentic_historical_document", "editorial_illustration", "historical_reconstruction"],
            })

        # Final safety check against accidental consecutive asset reuse
        if reqs and previous_asset_id and reqs[0]["asset_id"] == previous_asset_id:
            alternates = [a for a in available_assets if a != previous_asset_id]
            if alternates:
                reqs[0]["asset_id"] = alternates[0]

        return reqs

    def _build_on_screen_text(
        self,
        idx: int,
        scene: Dict[str, Any],
        brief: Dict[str, Any],
        script: str
    ) -> Dict[str, Any]:
        """Construct restrained, high-impact editorial on-screen typography."""
        script_lower = script.lower()

        # Scene 1: Hook
        if idx == 0:
            return {
                "headline": "THE PENTAGON'S $22,000,000 MYSTERY",
                "supporting_text": "Uintah Basin, Utah // Defense Intelligence Agency",
                "tag": "INVESTIGATIVE CASE FILE",
                "metric": "$22,000,000",
                "metric_label": "TOTAL AAWSAP PROGRAM FUNDING (FY2008–FY2010)",
            }
        # Scene 2: Program Context / Sole-Source Award
        elif idx == 1:
            return {
                "headline": "Contract Awarded to Ranch Owner",
                "supporting_text": "Contract HHM402-08-C-0072 // BAASS Sole Respondent",
                "tag": "PRIMARY DIA FOIA RECORD",
                "metric": "2008–2009",
                "metric_label": "PROGRAM SOLICITATION & ESTABLISHMENT",
            }
        # Scene 3: 38 Studies & Unofficial Deployments
        elif idx == 2:
            return {
                "headline": "38 Theoretical Physics Studies",
                "supporting_text": "Warp Drive • Dark Energy • Extra Dimensions",
                "tag": "AUTHENTIC DIA RESEARCH RECORD",
                "metric": "38 STUDIES",
                "metric_label": "DELIVERED TO DEFENSE INTELLIGENCE AGENCY",
            }
        # Scene 4: Absence of Empirical Proof / Sunset
        elif idx == 3:
            return {
                "headline": "Zero Verified Physical Proof",
                "supporting_text": "Department of Defense Sunset Program Funding in 2012",
                "tag": "PENTAGON HISTORICAL FINDING",
                "quote": "Years of monitoring obtained no conclusive physical evidence.",
                "quote_author": "Dr. Colm Kelleher (Lead Scientific Investigator)",
            }
        # Scene 5: Resolution
        else:
            return {
                "headline": "Exotic Physics vs Unverified Claims",
                "supporting_text": "The Government Paper Trail Is Real // Paranormal Claims Remain Unverified",
                "tag": "INVESTIGATIVE CONCLUSION",
                "personal_signature": "Official records confirm exotic physics research; the paranormal claims remain entirely unverified.",
            }

