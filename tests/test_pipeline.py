"""Unit and integration tests for the Topic -> Video draft production pipeline."""

import json
from pathlib import Path
import tempfile
import unittest

from src.pipeline.assembler import SpecAssembler, generate_caption_track
from src.pipeline.asset_resolver import AssetResolutionError, AssetResolver
from src.pipeline.manifest import AssetManifest, AssetManifestError
from src.pipeline.produce_draft import produce_draft
from src.pipeline.quality_report import QualityAuditor
from src.pipeline.shot_planner import DeterministicShotPlanner


class TestAssetManifestAndResolver(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        # Create dummy assets
        self.doc_file = self.root / "authentic_record.png"
        self.doc_file.write_bytes(b"AUTHENTIC_RECORD_BYTES_12345")

        self.reconstruct_file = self.root / "reconstruction.jpg"
        self.reconstruct_file.write_bytes(b"RECONSTRUCTION_BYTES_67890")

        import hashlib
        self.doc_hash = hashlib.sha256(self.doc_file.read_bytes()).hexdigest()
        self.recon_hash = hashlib.sha256(self.reconstruct_file.read_bytes()).hexdigest()

        # Valid manifest dict
        self.manifest_data = {
            "assets": {
                "authentic_record": {
                    "path": str(self.doc_file.name),
                    "description": "Declassified primary FOIA document",
                    "provenance": "Government FOIA Office",
                    "licensing": {"type": "public_domain_usg"},
                    "authenticity": "authentic_historical_document",
                    "disclosure_label": "AUTHENTIC FOIA RECORD",
                    "sha256": self.doc_hash,
                    "size_bytes": len(self.doc_file.read_bytes()),
                },
                "reconstruction_plate": {
                    "path": str(self.reconstruct_file.name),
                    "description": "Visual reconstruction of desert homestead",
                    "provenance": "Studio editorial study",
                    "licensing": {"type": "editorial_licensed"},
                    "authenticity": "historical_reconstruction",
                    "disclosure_label": "HISTORICAL RECONSTRUCTION",
                    "sha256": self.recon_hash,
                    "size_bytes": len(self.reconstruct_file.read_bytes()),
                },
            }
        }
        self.manifest_path = self.root / "manifest.json"
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(self.manifest_data, f)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_manifest_loads_and_verifies_integrity(self):
        manifest = AssetManifest(self.manifest_path, base_dir=self.root)
        self.assertEqual(len(manifest), 2)
        errors = manifest.verify_integrity(strict=False)
        self.assertEqual(errors, [])
        self.assertIn("authentic_record", manifest)

    def test_manifest_rejects_corrupted_checksum(self):
        corrupted_data = dict(self.manifest_data)
        corrupted_data["assets"]["authentic_record"]["sha256"] = "badhash0000000000000000000000000000000000000000000000000000000000"
        bad_manifest = self.root / "bad_manifest.json"
        bad_manifest.write_text(json.dumps(corrupted_data), encoding="utf-8")

        manifest = AssetManifest(bad_manifest, base_dir=self.root)
        with self.assertRaises(AssetManifestError):
            manifest.verify_integrity(strict=True)

    def test_manifest_rejects_invalid_authenticity_type(self):
        invalid_data = dict(self.manifest_data)
        invalid_data["assets"]["authentic_record"]["authenticity"] = "fabricated_ai_scan"
        bad_manifest = self.root / "invalid_manifest.json"
        bad_manifest.write_text(json.dumps(invalid_data), encoding="utf-8")

        with self.assertRaises(AssetManifestError):
            AssetManifest(bad_manifest, base_dir=self.root)

    def test_resolver_resolves_valid_requirement(self):
        manifest = AssetManifest(self.manifest_path, base_dir=self.root)
        resolver = AssetResolver(manifest=manifest, strict=True)

        req = {
            "role": "background",
            "asset_id": "authentic_record",
            "required_authenticity": ["authentic_historical_document"],
        }
        resolved = resolver.resolve_requirement(req, shot_id="shot_01")
        self.assertEqual(resolved.asset_id, "authentic_record")
        self.assertEqual(resolved.authenticity, "authentic_historical_document")
        self.assertEqual(resolved.disclosure_label, "AUTHENTIC FOIA RECORD")

    def test_resolver_strictly_rejects_authenticity_mismatch(self):
        """Prevent fabricating evidence: reconstruction cannot satisfy an authentic document requirement."""
        manifest = AssetManifest(self.manifest_path, base_dir=self.root)
        resolver = AssetResolver(manifest=manifest, strict=True)

        # Shot asks for authentic historical document, but gives reconstruction plate
        req = {
            "role": "background",
            "asset_id": "reconstruction_plate",
            "required_authenticity": ["authentic_historical_document"],
        }
        with self.assertRaises(AssetResolutionError) as ctx:
            resolver.resolve_requirement(req, shot_id="shot_strict")
        self.assertIn("does not satisfy required authenticity", str(ctx.exception))

    def test_resolver_rejects_unmanifested_asset(self):
        manifest = AssetManifest(self.manifest_path, base_dir=self.root)
        resolver = AssetResolver(manifest=manifest, strict=True)

        req = {"role": "background", "asset_id": "nonexistent_alien_photo"}
        with self.assertRaises(AssetResolutionError) as ctx:
            resolver.resolve_requirement(req, shot_id="shot_ghost")
        self.assertIn("not registered in the manifest", str(ctx.exception))


class TestShotPlannerAndAssembler(unittest.TestCase):

    def setUp(self):
        self.brief = {
            "title": "Test Topic Story",
            "topic": "Investigative Research Test",
            "base_profile": "investigative_forensic",
            "visual_mood": "Forensic, clinical documentary dossier",
            "pacing": "Deliberate",
            "transitions": "Clean cuts",
            "rationale": "Testing automated workflow",
            "approval": {"status": "pending_review", "approved_by": None},
            "narration": {
                "scenes": [
                    {
                        "id": "beat_1",
                        "duration": 5.0,
                        "script": "The government launched a research project. So why investigate a ranch?",
                    },
                    {
                        "id": "beat_2",
                        "duration": 4.0,
                        "script": "The contract produced thirty-eight theoretical physics papers.",
                    },
                ]
            },
            "evidence": [
                {
                    "claim": "The program was funded for research.",
                    "source_url": "https://example.gov/doc",
                    "retrieved_at": "2026-11-05",
                    "note": "Official record",
                    "verification_status": "verified",
                }
            ],
            "scene_focal_points": [
                "Government Research Program vs Ranch Inquiry",
                "38 Theoretical Physics Studies",
            ],
        }

    def test_deterministic_shot_planner_outputs_structured_plan(self):
        planner = DeterministicShotPlanner()
        shot_plan = planner.plan(self.brief)

        self.assertEqual(shot_plan["version"], "1.0.0")
        self.assertEqual(shot_plan["title"], "Test Topic Story")
        self.assertEqual(shot_plan["shot_count"], 2)
        self.assertEqual(shot_plan["total_duration"], 9.0)

        shot1 = shot_plan["shots"][0]
        self.assertEqual(shot1["id"], "shot_01_beat_1")
        self.assertEqual(shot1["timing"]["duration"], 5.0)
        self.assertIn("headline", shot1["on_screen_text"])
        self.assertIn("focal_point", shot1["visual_intent"])
        self.assertIn("motion_preset", shot1["visual_intent"])
        self.assertEqual(shot1["transitions"]["in"], "cut")

    def test_caption_track_generator(self):
        script = "The quick brown fox jumps over the lazy dog."
        captions = generate_caption_track(script, duration=5.0, max_words_per_chunk=3)
        self.assertGreater(len(captions), 1)
        for c in captions:
            self.assertIn("start", c)
            self.assertIn("end", c)
            self.assertIn("text", c)
            self.assertLess(c["start"], c["end"])
            self.assertLessEqual(c["end"], 5.0)

    def test_spec_assembler_creates_valid_composition(self):
        planner = DeterministicShotPlanner()
        shot_plan = planner.plan(self.brief)

        from src.pipeline.asset_resolver import ResolvedAsset
        resolved_assets = {
            "shot_01_beat_1": [
                ResolvedAsset(
                    role="background",
                    asset_id="dummy_bg",
                    file_path=Path("assets/dummy.png"),
                    relative_path="assets/dummy.png",
                    authenticity="editorial_illustration",
                    disclosure_label="EDITORIAL ILLUSTRATION",
                    provenance="Studio",
                    licensing={},
                    sha256="abc",
                )
            ]
        }

        assembler = SpecAssembler()
        spec = assembler.assemble(
            shot_plan=shot_plan,
            resolved_assets=resolved_assets,
            brief_reference="brief.json",
            profile_id="investigative_forensic",
        )

        self.assertEqual(spec["title"], "Test Topic Story")
        self.assertEqual(spec["profile"], "investigative_forensic")
        self.assertTrue(spec["preview_mode"])  # because status is pending_review
        self.assertEqual(len(spec["scenes"]), 2)

        scene1 = spec["scenes"][0]
        self.assertEqual(scene1["duration"], 5.0)
        self.assertEqual(scene1["background_image"], "assets/dummy.png")
        self.assertIn("EDITORIAL ILLUSTRATION", scene1["footnote"])
        self.assertGreater(len(scene1["captions"]), 0)


class TestQualityAuditorAndOrchestration(unittest.TestCase):

    def test_quality_auditor_reports_unapproved_status_and_evidence(self):
        brief = {
            "title": "Audit Test",
            "topic": "Quality Audit Topic",
            "approval": {"status": "pending_review", "approved_by": None},
            "evidence": [
                {
                    "claim": "Verified Claim A",
                    "source_url": "https://example.gov",
                    "note": "Gov record",
                    "verification_status": "verified",
                },
                {
                    "claim": "Unverified Eyewitness Claim B",
                    "source_url": "https://example.com/memoir",
                    "note": "Memoir",
                    "verification_status": "unverified",
                },
            ],
            "narration": {
                "scenes": [{"id": "s1", "duration": 5.0, "script": "Testing speech words here."}]
            },
        }

        planner = DeterministicShotPlanner()
        shot_plan = planner.plan(brief)

        auditor = QualityAuditor()
        report = auditor.audit(
            brief=brief,
            shot_plan=shot_plan,
            resolved_assets={},
            is_preview=True,
        )

        self.assertFalse(report["approval_gate"]["gate_passed"])
        self.assertEqual(report["approval_gate"]["status"], "pending_review")
        self.assertFalse(report["ready_for_final_publish"])
        self.assertEqual(report["evidence_audit"]["verified_claims_count"], 1)
        self.assertEqual(report["evidence_audit"]["unverified_claims_flagged"], 1)
        self.assertIn("human_review_checklist", report)
        self.assertGreater(len(report["human_review_checklist"]), 3)

    def test_regression_first_frame_opening_hook_not_38_studies_document(self):
        """Regression test for Issue 1: Ensure 'contractor' in script does not match DIA contract letter for opening hook."""
        manifest = AssetManifest(Path("config/assets_manifest.json"))
        brief = {
            "title": "Skinwalker Ranch Opening Hook Test",
            "topic": "AAWSAP",
            "narration": {
                "scenes": [
                    {
                        "id": "scene_1_hook",
                        "duration": 10.5,
                        "script": "The Pentagon funded a twenty-two million dollar research program. So why was its contractor investigating a ranch famous for paranormal activity?",
                    },
                    {
                        "id": "scene_2_context",
                        "duration": 9.5,
                        "script": "Awarded in 2008 and established in 2009, the DIA program went to Robert Bigelow, owner of Skinwalker Ranch.",
                    },
                ]
            },
        }
        planner = DeterministicShotPlanner()
        plan = planner.plan(brief, manifest=manifest)
        shot_1_asset = plan["shots"][0]["asset_requirements"][0]["asset_id"]
        shot_2_asset = plan["shots"][1]["asset_requirements"][0]["asset_id"]

        # Shot 1 MUST be the ranch plate / opening visual, NOT the dia_foia_document_excerpt
        self.assertEqual(shot_1_asset, "utah_desert_ranch_plate")
        # Shot 2 is the actual DIA contract award context
        self.assertEqual(shot_2_asset, "dia_foia_document_excerpt")
        # Accidental asset reuse MUST not occur
        self.assertNotEqual(shot_1_asset, shot_2_asset)

    def test_regression_no_consecutive_duplicate_assets_across_full_plan(self):
        """Regression test for Issue 2: Ensure consecutive shots never share identical assets."""
        manifest = AssetManifest(Path("config/assets_manifest.json"))
        from src.renderer.validator import load_creative_brief
        brief = load_creative_brief(Path("prototypes/paranormal_case_file/creative_brief.json"))
        planner = DeterministicShotPlanner()
        plan = planner.plan(brief, manifest=manifest)

        prev_asset = None
        for s in plan["shots"]:
            curr_asset = s["asset_requirements"][0]["asset_id"]
            self.assertNotEqual(
                curr_asset,
                prev_asset,
                f"Consecutive asset reuse detected on shot '{s['id']}': repeated '{curr_asset}'"
            )
            prev_asset = curr_asset

    def test_regression_quality_auditor_detects_missing_audio_stream(self):
        """Regression test for Issue 4: Auditor must flag MP4 container lacking audio stream."""
        brief = {
            "title": "Audio Stream Regression Test",
            "topic": "Audio Audit",
            "approval": {"status": "pending_review"},
            "narration": {
                "scenes": [{"id": "s1", "duration": 5.0, "script": "Narration text here."}]
            },
        }
        planner = DeterministicShotPlanner()
        plan = planner.plan(brief)

        # Create a dummy silent MP4 or mock without audio stream
        # Using output/skinwalker_ranch__the_pentagon_s__22m_mystery_draft_preview.mp4 if present (it has 0 audio streams)
        draft_mp4 = Path("output/skinwalker_ranch__the_pentagon_s__22m_mystery_draft_preview.mp4")
        if draft_mp4.is_file():
            auditor = QualityAuditor()
            report = auditor.audit(
                brief=brief,
                shot_plan=plan,
                resolved_assets={},
                rendered_mp4_path=draft_mp4,
                is_preview=True,
            )
            self.assertFalse(report["audio_audit"]["audio_stream_verified_in_mp4"])
            self.assertEqual(report["audio_audit"]["status"], "FAIL")
            self.assertFalse(report["ready_for_final_publish"])

    def test_diagnostic_preview_multi_beat_structure_and_timing(self):
        """Verify that multi-beat narrative scenes produce approximately 5 distinct visual beats totaling 13.5s."""
        manifest = AssetManifest(Path("config/assets_manifest.json"))
        from src.renderer.validator import load_creative_brief
        brief = load_creative_brief(Path("prototypes/paranormal_case_file/creative_brief.json"))
        
        # Test produce_draft in contact-sheet mode or inspect planned spec
        plan_path = Path("output/skinwalker_ranch__the_pentagon_s__22m_mystery__diagnostic_preview__shot_plan.json")
        spec_path = Path("output/skinwalker_ranch__the_pentagon_s__22m_mystery__diagnostic_preview__narrated_spec.json")
        
        self.assertTrue(plan_path.is_file())
        self.assertTrue(spec_path.is_file())
        
        with open(plan_path, "r", encoding="utf-8") as f:
            plan = json.load(f)
        with open(spec_path, "r", encoding="utf-8") as f:
            spec = json.load(f)
            
        self.assertEqual(plan["shot_count"], 5)
        self.assertAlmostEqual(plan["total_duration"], 13.5, places=1)
        self.assertEqual(len(spec["scenes"]), 5)
        
        # Ensure single continuous audio track across cuts
        self.assertEqual(len(spec["audio"]["tracks"]), 1)
        self.assertEqual(spec["audio"]["tracks"][0]["start"], 0.0)
        self.assertGreater(spec["audio"]["tracks"][0]["duration"], 9.0)
        
        # Ensure each beat has aligned captions and distinct visual intent
        prev_asset = None
        for beat in spec["scenes"]:
            self.assertIn("captions", beat)
            self.assertIn("headline", beat)
            curr_asset = beat.get("background_image")
            self.assertNotEqual(curr_asset, prev_asset)
            prev_asset = curr_asset


if __name__ == "__main__":
    unittest.main()

