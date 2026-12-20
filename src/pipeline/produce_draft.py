"""Single-command runner to execute the automated Topic -> Video draft production workflow."""

import argparse
import asyncio
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Optional

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.pipeline.assembler import SpecAssembler
from src.pipeline.asset_resolver import AssetResolver
from src.pipeline.manifest import AssetManifest
from src.pipeline.quality_report import QualityAuditor
from src.pipeline.shot_planner import DeterministicShotPlanner
from src.renderer.narration import prepare_narrated_spec
from src.renderer.render import generate_contact_sheet, render_video
from src.renderer.validator import load_creative_brief, validate_creative_brief


def produce_draft(
    brief_path: Path,
    manifest_path: Path = Path("config/assets_manifest.json"),
    output_dir: Path = Path("output"),
    profile_id: Optional[str] = None,
    allow_unapproved: bool = True,
    render_mp4: bool = True,
    verbose: bool = True,
    diagnostic_preview: bool = False,
    diagnostic_shots: int = 2,
    diagnostic_max_duration: float = 13.5,
    voice: str = "en-US-AriaNeural",
    generate_narration: bool = True,
) -> dict:
    """Execute the end-to-end Topic -> Video draft production workflow."""
    start_time = time.time()
    brief_path = Path(brief_path).resolve()
    manifest_path = Path(manifest_path).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if verbose:
        print("================================================================================")
        print("         LANTERNFOLD TOPIC-VIDEO PRODUCTION ENGINE // DRAFT RUNNER")
        print("================================================================================")
        print(f"[*] Creative Brief: {brief_path.name}")
        print(f"[*] Asset Manifest: {manifest_path.name}")
        print(f"[*] Output Directory: {output_dir}")

    # 1. Load & Verify Manifest
    manifest = AssetManifest(manifest_path)
    integrity_errors = manifest.verify_integrity(strict=False)
    if integrity_errors:
        print("[!] Warning: Manifest integrity issues detected:")
        for err in integrity_errors:
            print(f"    - {err}")
    elif verbose:
        print(f"[*] Manifest verified: {len(manifest)} registered assets intact with SHA-256 validation.")

    # 2. Load & Validate Creative Brief
    brief_data = load_creative_brief(brief_path)
    brief_errors = validate_creative_brief(brief_data, require_approval=not allow_unapproved)
    if brief_errors:
        if not allow_unapproved:
            raise ValueError("Creative brief failed approval validation:\n  - " + "\n  - ".join(brief_errors))
        elif verbose:
            print("[!] Creative Brief Note: Running in draft mode (approval status: "
                  f"'{brief_data.get('approval', {}).get('status')}')")

    is_preview = (brief_data.get("approval", {}).get("status") != "approved")

    # Diagnostic preview preparation: 1 narrative hook scene with 5 distinct timed visual beats (13.5s total)
    if diagnostic_preview:
        brief_data = copy.deepcopy(brief_data)
        brief_data["title"] = "Skinwalker Ranch: The Pentagon's $22M Mystery (Diagnostic Preview)"
        full_hook_script = "The Pentagon funded a twenty-two million dollar research program. So why was its contractor investigating a ranch famous for paranormal activity?"
        brief_data["narration"]["scenes"] = [
            {
                "id": "scene_1_hook",
                "duration": 13.5,
                "word_count": len(full_hook_script.split()),
                "script": full_hook_script,
                "visual_beats": [
                    {
                        "id": "beat_1_dia_case_file",
                        "duration": 1.333,
                        "asset_id": "dia_foia_document_excerpt",
                        "required_authenticity": ["authentic_historical_document"],
                        "motion_preset": "push_in",
                        "motion_strength": 0.04,
                        "scrim_alpha": 130,
                        "focal_point": "Beat 1: Defense Intelligence Agency Case File Docket",
                        "supported_passage": "The Pentagon funded",
                        "on_screen_text": {
                            "tag": "CASE FILE",
                            "headline": "Defense Intelligence Agency",
                            "supporting_text": "AAWSAP Program Docket",
                            "footnote": "Source: DIA FOIA Case #00159-2018",
                        },
                    },
                    {
                        "id": "beat_2_pentagon_budget",
                        "duration": 3.067,
                        "asset_id": "authentic_dia_dird_13_cover",
                        "required_authenticity": ["authentic_historical_document"],
                        "motion_preset": "push_in",
                        "motion_strength": 0.05,
                        "scrim_alpha": 140,
                        "focal_point": "Beat 2: $22M Theoretical Physics Appropriation (DIA AAWSAP)",
                        "supported_passage": "a twenty-two million dollar research program",
                        "on_screen_text": {
                            "tag": "PROGRAM BUDGET",
                            "metric": "$22,000,000",
                            "metric_label": "AAWSAP Research Appropriation (FY08–FY10)",
                            "headline": "Theoretical Physics Mandate",
                            "supporting_text": "Foreign Threat & Propulsion Studies",
                            "footnote": "Source: DoD AARO Historical Report (2024)",
                        },
                    },
                    {
                        "id": "beat_3_contractor_award",
                        "duration": 2.100,
                        "asset_id": "dia_foia_document_excerpt",
                        "required_authenticity": ["authentic_historical_document"],
                        "motion_preset": "pan_right",
                        "motion_strength": 0.04,
                        "scrim_alpha": 145,
                        "focal_point": "Beat 3: Contract Awarded to BAASS (Sole Respondent)",
                        "supported_passage": "So why was its contractor",
                        "on_screen_text": {
                            "tag": "CONTRACT DOCKET",
                            "headline": "Contract Awarded to BAASS",
                            "supporting_text": "Contract HHM402-08-C-0072 // Sole Respondent",
                            "footnote": "Source: Primary DIA FOIA Record",
                        },
                    },
                    {
                        "id": "beat_4_ranch_investigation",
                        "duration": 1.300,
                        "asset_id": "utah_desert_ranch_plate",
                        "required_authenticity": ["historical_reconstruction", "editorial_illustration"],
                        "motion_preset": "push_in",
                        "motion_strength": 0.05,
                        "scrim_alpha": 135,
                        "focal_point": "Beat 4: Skinwalker Ranch Field Site (Utah High Desert)",
                        "supported_passage": "investigating a ranch",
                        "on_screen_text": {
                            "tag": "FIELD SITE",
                            "headline": "Skinwalker Ranch Deployments",
                            "supporting_text": "Uintah Basin, Utah Homestead",
                            "footnote": "Source: Regional Topography Study",
                        },
                    },
                    {
                        "id": "beat_5_paranormal_inquiry",
                        "duration": 5.700,
                        "asset_id": "uintah_basin_editorial_landscape",
                        "required_authenticity": ["editorial_illustration", "historical_reconstruction"],
                        "motion_preset": "pan_left",
                        "motion_strength": 0.05,
                        "scrim_alpha": 145,
                        "focal_point": "Beat 5: The Inquiry: Paranormal Claims vs Defense Mandate",
                        "supported_passage": "famous for paranormal activity?",
                        "on_screen_text": {
                            "tag": "THE INQUIRY",
                            "headline": "Paranormal Claims vs Agency Mandate",
                            "supporting_text": "Contractor Scope Not Authorized by DIA",
                            "footnote": "Source: DoD AARO Historical Report (2024)",
                        },
                    },
                ],
            }
        ]
        brief_data["scene_focal_points"] = [
            "Beat 1: DIA Case File Docket",
            "Beat 2: $22M Theoretical Physics Appropriation",
            "Beat 3: BAASS Contract Award",
            "Beat 4: Skinwalker Ranch Deployments",
            "Beat 5: Paranormal Claims vs Agency Mandate",
        ]
        if verbose:
            print(f"[*] Configured diagnostic preview: 1 narrative scene with 5 distinct visual beats (13.5s total runtime)")

    # 3. Deterministic Shot Planning
    planner = DeterministicShotPlanner()
    shot_plan = planner.plan(brief_data, manifest=manifest)
    slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in brief_data.get("title", "draft").lower())
    shot_plan_path = output_dir / f"{slug}_shot_plan.json"
    with open(shot_plan_path, "w", encoding="utf-8") as f:
        json.dump(shot_plan, f, indent=2)

    if verbose:
        print(f"[*] Planned {shot_plan['shot_count']} shots ({shot_plan['total_duration']}s runtime) -> {shot_plan_path.name}")

    # 4. Strict Asset Resolution
    resolver = AssetResolver(manifest=manifest, strict=True)
    resolved_assets = resolver.resolve_shot_plan(shot_plan)
    if verbose:
        total_assets = sum(len(a) for a in resolved_assets.values())
        print(f"[*] Resolved {total_assets} shot assets with verified authenticity & provenance.")

    # 5. Assemble Spec
    assembler = SpecAssembler()
    mp4_filename = f"{slug}_draft_preview.mp4"
    spec_data = assembler.assemble(
        shot_plan=shot_plan,
        resolved_assets=resolved_assets,
        brief_reference=brief_path,
        profile_id=profile_id,
        output_filename=mp4_filename,
        is_preview=is_preview,
    )
    spec_path = output_dir / f"{slug}_spec.json"
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec_data, f, indent=2)

    if verbose:
        print(f"[*] Assembled renderer specification -> {spec_path.name}")

    # 5b. Generate Speech Audio & Word-Aligned Captions
    active_spec_path = spec_path
    if generate_narration:
        narrated_spec_path = output_dir / f"{slug}_narrated_spec.json"
        try:
            asyncio.run(
                prepare_narrated_spec(
                    spec_path,
                    narrated_spec_path,
                    voice=voice,
                    overwrite_captions=True,
                )
            )
            active_spec_path = narrated_spec_path
            if verbose:
                print(f"[*] Synthesized narration speech & aligned captions -> {narrated_spec_path.name}")
        except Exception as e:
            if verbose:
                print(f"[!] Warning: Narration generation error: {e}")
            raise

    # 6. Contact Sheet Generation
    contact_sheet_path = output_dir / f"{slug}_contact_sheet.png"
    generate_contact_sheet(
        spec_path=active_spec_path,
        output_path=contact_sheet_path,
        brief_override=brief_path,
        is_preview=is_preview,
    )
    if verbose:
        print(f"[*] Generated review contact sheet -> {contact_sheet_path.name}")

    # 7. Render Playable Draft Video
    rendered_mp4_path = None
    if render_mp4:
        rendered_mp4_path = output_dir / mp4_filename
        render_video(
            spec_path=active_spec_path,
            output_path=rendered_mp4_path,
            brief_override=brief_path,
            require_approval=not allow_unapproved,
            verbose=verbose,
            is_preview=is_preview,
        )

        # Mandatory physical audio stream check via ffprobe
        ffprobe_bin = shutil.which("ffprobe")
        if ffprobe_bin:
            probe_cmd = [
                ffprobe_bin, "-v", "error",
                "-show_entries", "stream=codec_type,codec_name",
                "-of", "json", str(rendered_mp4_path),
            ]
            p_res = subprocess.run(probe_cmd, capture_output=True, text=True, check=False)
            if p_res.returncode == 0:
                p_data = json.loads(p_res.stdout)
                audio_streams = [s for s in p_data.get("streams", []) if s.get("codec_type") == "audio"]
                if generate_narration and not audio_streams:
                    raise RuntimeError(f"Render verification failed: {rendered_mp4_path.name} contains NO AUDIO STREAM.")
                elif audio_streams and verbose:
                    print(f"[*] Verified active audio stream ({audio_streams[0].get('codec_name')}) in {rendered_mp4_path.name}")

    # 8. Quality Audit & Report
    auditor = QualityAuditor()
    report = auditor.audit(
        brief=brief_data,
        shot_plan=shot_plan,
        resolved_assets=resolved_assets,
        rendered_mp4_path=rendered_mp4_path,
        contact_sheet_path=contact_sheet_path,
        is_preview=is_preview,
    )
    report_path = output_dir / f"{slug}_quality_report.json"
    auditor.write_report(report, report_path)

    elapsed = time.time() - start_time
    if verbose:
        print(f"[*] Generated quality audit report -> {report_path.name}")
        print("--------------------------------------------------------------------------------")
        print(f"[*] Draft production completed in {elapsed:.1f}s")
        print(f"    - MP4: {rendered_mp4_path}")
        print(f"    - Contact Sheet: {contact_sheet_path}")
        print(f"    - Quality Report: {report_path}")
        print("================================================================================")

    return {
        "shot_plan_path": shot_plan_path,
        "spec_path": spec_path,
        "contact_sheet_path": contact_sheet_path,
        "mp4_path": rendered_mp4_path,
        "report_path": report_path,
        "report": report,
    }


def main():
    parser = argparse.ArgumentParser(description="Produce an automated, evidence-backed Topic -> Video draft")
    parser.add_argument(
        "--brief", "-b",
        type=Path,
        default=Path("prototypes/paranormal_case_file/creative_brief.json"),
        help="Path to research-backed creative brief JSON",
    )
    parser.add_argument(
        "--manifest", "-m",
        type=Path,
        default=Path("config/assets_manifest.json"),
        help="Path to explicit asset manifest JSON",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=Path,
        default=Path("output"),
        help="Destination directory for output artifacts",
    )
    parser.add_argument(
        "--profile", "-p",
        type=str,
        default=None,
        help="Optional art direction profile override",
    )
    parser.add_argument(
        "--contact-sheet-only",
        action="store_true",
        help="Generate contact sheet only without rendering full MP4 video",
    )
    parser.add_argument(
        "--diagnostic-preview",
        action="store_true",
        help="Render a 10-15s diagnostic preview covering initial chronological shots with audio and captions",
    )
    args = parser.parse_args()

    produce_draft(
        brief_path=args.brief,
        manifest_path=args.manifest,
        output_dir=args.output_dir,
        profile_id=args.profile,
        allow_unapproved=True,
        render_mp4=not args.contact_sheet_only,
        verbose=True,
        diagnostic_preview=args.diagnostic_preview,
    )


if __name__ == "__main__":
    main()

