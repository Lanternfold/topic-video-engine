#!/usr/bin/env python3
# Apply the first approval/evidence hardening slice from the repository root.
# Usage: python apply_approval_evidence_gates.py
# The script checks all anchors before writing and creates .bak backups.

from pathlib import Path
ROOT = Path.cwd()

changes = {
    "src/renderer/validator.py": [
        (
'''                v_stat = item.get("verification_status")
                if v_stat and v_stat not in ("verified", "unverified", "contested"):
                    errors.append(f"Evidence item {idx} verification_status '{v_stat}' is invalid")''',
'''                v_stat = item.get("verification_status")
                if not v_stat:
                    errors.append(f"Evidence item {idx} is missing 'verification_status'")
                elif v_stat not in ("verified", "unverified", "contested"):
                    errors.append(f"Evidence item {idx} verification_status '{v_stat}' is invalid")'''
        ),
        (
'''    if brief_source:
        try:
            brief_data = load_creative_brief(brief_source)
            brief_errors = validate_creative_brief(brief_data, require_approval=require_approval)
            errors.extend(brief_errors)
        except ValidationError as e:
            errors.append(str(e))

    # Scenes validation''',
'''    if brief_source:
        try:
            brief_data = load_creative_brief(brief_source)
            brief_errors = validate_creative_brief(brief_data, require_approval=require_approval)
            errors.extend(brief_errors)
        except ValidationError as e:
            errors.append(str(e))
    elif require_approval:
        errors.append(
            "A creative brief is required for final rendering. "
            "Create the brief, review it, and record human approval before export."
        )

    # Scenes validation'''
        ),
    ],
    "config/schemas/content-spec.example.json": [
        (
'''  "required": ["title", "profile", "scenes"],''',
'''  "required": ["title", "profile", "creative_brief", "scenes"],'''
        ),
        (
'''      "description": "Optional creative brief object or path to creative brief JSON file",''',
'''      "description": "Required for final rendering. Must be reviewed and approved by a human before export; preview validation may explicitly waive approval.",'''
        ),
    ],
    "tests/test_validation.py": [
        (
'''        errors = validate_spec(valid_spec)
        self.assertEqual(errors, [])

    def test_missing_required_fields(self):''',
'''        # This test exercises structural validation only, not final-export approval.
        errors = validate_spec(valid_spec, require_approval=False)
        self.assertEqual(errors, [])

    def test_final_validation_rejects_missing_creative_brief(self):
        spec = {
            "title": "Missing Brief",
            "profile": "developer_workflow",
            "scenes": [
                {"type": "title", "duration": 1.0, "headline": "Preview"}
            ],
        }
        errors = validate_spec(spec, require_approval=True)
        self.assertTrue(any("creative brief is required" in e.lower() for e in errors))

        # Preview/structural validation can explicitly bypass the final-export gate.
        preview_errors = validate_spec(spec, require_approval=False)
        self.assertFalse(any("creative brief is required" in e.lower() for e in preview_errors))

    def test_missing_required_fields(self):'''
        ),
        (
'''        errs = validate_creative_brief(bad_ev)
        self.assertTrue(any("verification_status" in e for e in errs))

    def test_contrast_ratio_calculation(self):''',
'''        errs = validate_creative_brief(bad_ev)
        self.assertTrue(any("verification_status" in e for e in errs))

        missing_status = dict(valid_upgraded_brief)
        missing_status["evidence"] = [{
            "source_url": "https://example.com",
            "retrieved_at": "2026-10-18",
            "note": "test",
        }]
        errs = validate_creative_brief(missing_status)
        self.assertTrue(any("missing 'verification_status'" in e for e in errs))

    def test_contrast_ratio_calculation(self):'''
        ),
    ],
    "tests/test_render.py": [
        (
'''    def test_render_rejects_unapproved_creative_brief(self):''',
'''    def test_render_rejects_missing_creative_brief(self):
        spec = {
            "title": "No Brief",
            "profile": "developer_workflow",
            "output": {"width": 1080, "height": 1920, "fps": 30},
            "scenes": [{"type": "title", "headline": "Unreviewed", "duration": 1.0}],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            import json
            json.dump(spec, f)
            spec_path = Path(f.name)
        try:
            with self.assertRaises(ValidationError) as ctx:
                render_video(spec_path=spec_path, require_approval=True, verbose=False)
            self.assertIn("creative brief is required", str(ctx.exception).lower())
        finally:
            if spec_path.is_file():
                spec_path.unlink()

    def test_render_rejects_unapproved_creative_brief(self):'''
        ),
    ],
    "prototypes/developer_workflow/sample.json": [
        (
'''"note": "Documentation reference for --splits and timing durations cache"''',
'''"note": "Documentation reference for --splits and timing durations cache",
        "verification_status": "unverified"'''
        ),
        (
'''"note": "Matrix job execution pattern for parallel GitHub Actions runners"''',
'''"note": "Matrix job execution pattern for parallel GitHub Actions runners",
        "verification_status": "unverified"'''
        ),
    ],
    "prototypes/editorial_data_story/sample.json": [
        (
'''"note": "Enterprise cloud waste estimate methodology and aggregate spending benchmarks"''',
'''"note": "Enterprise cloud waste estimate methodology and aggregate spending benchmarks",
        "verification_status": "unverified"'''
        ),
        (
'''"note": "Cross-sector survey data on unallocated capacity and weekend idle utilization"''',
'''"note": "Cross-sector survey data on unallocated capacity and weekend idle utilization",
        "verification_status": "unverified"'''
        ),
    ],
    "prototypes/kinetic_editorial/sample.json": [
        (
'''"verification_status": "verified"''',
'''"verification_status": "unverified"'''
        ),
        (
'''"notes": "Verified evidence citations against Jepsen and USENIX reports. Contrast meets WCAG AA (11.8:1). Palette and safe areas compliant."''',
'''"notes": "Creative direction approved. Evidence citations and exact numerical claims still require independent claim-level verification before publication. Contrast and safe areas should be rechecked against the final render."'''
        ),
    ],
}

# Validate every anchor first so a stale checkout cannot be partially modified.
updates = {}
for relative_path, replacements in changes.items():
    path = ROOT / relative_path
    if not path.is_file():
        raise SystemExit(f"Missing expected file: {relative_path}")
    content = path.read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in content:
            raise SystemExit(f"Expected source snippet not found in {relative_path}; no files changed.")
        content = content.replace(old, new)
    updates[path] = content

for path, content in updates.items():
    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    path.write_text(content, encoding="utf-8")
    print(f"Updated {path.relative_to(ROOT)} (backup: {backup.name})")

print("\\nChanges applied. Run: python -m unittest discover -v")
