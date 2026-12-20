"""Unit tests for scene rendering across both visual profiles in 9:16 vertical format."""

import unittest
from pathlib import Path
from PIL import Image

from src.renderer.validator import load_profile
from src.scenes.registry import get_scene_renderer


class TestSceneRendering(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.profiles = {
            "developer_workflow": load_profile("developer_workflow", Path("config/profiles")),
            "editorial_data_story": load_profile("editorial_data_story", Path("config/profiles")),
            "kinetic_editorial": load_profile("kinetic_editorial", Path("config/profiles")),
            "paranormal_case_file": load_profile("paranormal_case_file", Path("config/profiles")),
        }

    def _test_scene(self, scene_type: str, scene_data: dict):
        for profile_id, profile in self.profiles.items():
            renderer = get_scene_renderer(scene_type, profile=profile, width=1080, height=1920)
            img = renderer.render(scene_data)
            self.assertIsInstance(img, Image.Image, f"Failed for {scene_type} in {profile_id}")
            self.assertEqual(img.size, (1080, 1920), f"Size mismatch for {scene_type} in {profile_id}")
            self.assertEqual(img.mode, "RGB")

    def test_title_scene(self):
        self._test_scene(
            "title",
            {
                "headline": "Vertical Reel Title",
                "supporting_text": "A detailed explanation for testing title scenes in 9:16 vertical format",
                "tag": "COVER // 9:16 REEL",
                "footnote": "Footnote attribution test",
            },
        )

    def test_terminal_scene(self):
        self._test_scene(
            "terminal_workflow",
            {
                "headline": "Terminal Workflow Step",
                "supporting_text": "Running automated regression suite",
                "terminal": {
                    "command": "pytest --version",
                    "output": ["pytest 8.0.0", "✓ all checks passed"],
                },
                "footnote": "Captured from CI runner",
            },
        )

    def test_chart_scene(self):
        self._test_scene(
            "data_chart",
            {
                "headline": "Data Metrics Benchmark",
                "supporting_text": "Comparative analysis across configurations",
                "data_points": [
                    {"label": "Alpha", "value": 100, "unit": "ms"},
                    {"label": "Beta", "value": 50, "unit": "ms"},
                    {"label": "Gamma", "value": 25, "unit": "ms"},
                ],
                "footnote": "Source: Benchmark test suite",
            },
        )

    def test_stat_scene(self):
        self._test_scene(
            "stat_callout",
            {
                "headline": "Major Metric Highlight",
                "stat_value": "$100M",
                "stat_label": "Total Infrastructure Investment",
                "supporting_text": "Over 50% year-on-year growth observed",
                "footnote": "Annual Financial Report",
            },
        )

    def test_conclusion_scene(self):
        self._test_scene(
            "conclusion",
            {
                "headline": "Final Summary Takeaways",
                "supporting_text": "Critical points to implement",
                "bullet_points": [
                    "First recommendation for the team",
                    "Second architectural takeaway",
                    "Third long-term strategy",
                ],
            },
        )

    def test_scene_with_personal_signature_and_semantic_colors(self):
        # Conclusion with personal signature aside
        self._test_scene(
            "conclusion",
            {
                "headline": "Architectural Directives",
                "supporting_text": "Summary of lessons",
                "bullet_points": ["Rule 1", "Rule 2"],
                "personal_signature": "A cache is a promise. Stale reads are just promises with expiration dates.",
                "footnote": "Topic Video Engine"
            }
        )
        # Stat callout with semantic defect color
        self._test_scene(
            "stat_callout",
            {
                "headline": "Telemetry Defect Detection",
                "stat_value": "4.8s",
                "stat_label": "Duration of replication partition",
                "semantic": "defect",
                "personal_signature": "Notice how silent this error is.",
                "footnote": "Audit telemetry"
            }
        )
        # Chart with semantic items
        self._test_scene(
            "data_chart",
            {
                "headline": "Consistency Rates",
                "data_points": [
                    {"label": "Stale", "value": 72, "semantic": "defect"},
                    {"label": "Verified", "value": 98, "semantic": "validation"}
                ],
                "personal_signature": "Lease locks eliminate 90% of anomalies."
            }
        )

    def test_dossier_scene(self):
        self._test_scene(
            "dossier",
            {
                "headline": "Declassified Program Audit",
                "supporting_text": "Evaluating DIA AAWSAP Contract HHM402-08-C-0072",
                "tag": "CASE FILE // PRIMARY RECORD",
                "metric": "$22,000,000",
                "metric_label": "TOTAL PROGRAM APPROPRIATION (FY08-FY10)",
                "footnote": "Source: Defense Intelligence Agency FOIA Record",
            },
        )

    def test_dossier_scene_with_background_image(self):
        self._test_scene(
            "evidence_card",
            {
                "headline": "Regional Topography Context",
                "supporting_text": "Uintah Basin, Utah",
                "background_image": "assets/pilot_skinwalker/uintah_basin_editorial_landscape.png",
                "tag": "GEOGRAPHIC CONTEXT",
                "footnote": "Original Editorial Illustration",
            },
        )


if __name__ == "__main__":
    unittest.main()


class TestHeaderLegibility(unittest.TestCase):
    """Headers stay readable on bright plates such as scanned documents."""

    def _render_on(self, color):
        import tempfile
        from PIL import ImageStat
        profile = load_profile("paranormal_case_file", Path("config/profiles"))
        with tempfile.TemporaryDirectory() as tmp:
            plate = Path(tmp) / "plate.png"
            Image.new("RGB", (1080, 1920), color).save(plate)
            renderer = get_scene_renderer("dossier", profile=profile, width=1080, height=1920)
            img = renderer.render({
                "background_image": str(plate),
                "headline": "38 Theoretical Physics Studies",
                "supporting_text": "Warp drive, dark energy, extra dimensions",
                "tag": "AUTHENTIC GOVERNMENT RECORD",
            })
            band = img.crop((0, renderer.pad_y, 1080, renderer.pad_y + 160)).convert("L")
            return ImageStat.Stat(band).mean[0]

    def test_bright_plate_gets_dark_header_band(self):
        self.assertLess(self._render_on((250, 250, 250)), 90)

    def test_dark_plate_is_left_alone(self):
        # A dark plate is already legible; the guard must not change its exposure.
        self.assertLess(self._render_on((20, 20, 24)), 60)
