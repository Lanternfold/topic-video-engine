"""Strict asset resolver enforcing manifest registration, provenance, and authenticity."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

from src.pipeline.manifest import AssetManifest, AssetRecord


class AssetResolutionError(Exception):
    """Raised when an asset requirement cannot be resolved or violates authenticity policies."""
    pass


@dataclass
class ResolvedAsset:
    """Resolved asset metadata to be injected into rendering scenes."""
    role: str
    asset_id: str
    file_path: Path
    relative_path: str
    authenticity: str
    disclosure_label: str
    provenance: str
    licensing: Dict[str, Any]
    sha256: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "asset_id": self.asset_id,
            "file_path": str(self.file_path),
            "relative_path": self.relative_path,
            "authenticity": self.authenticity,
            "disclosure_label": self.disclosure_label,
            "provenance": self.provenance,
            "licensing": self.licensing,
            "sha256": self.sha256,
        }


class AssetResolver:
    """Resolves shot asset requirements against an explicit AssetManifest.

    Enforces strict evidence integrity:
    1. Unsupported or unmanifested assets are flagged as errors.
    2. Missing files fail validation immediately.
    3. Authenticity type mismatch fails immediately (e.g. reconstructions cannot be passed as authentic primary sources).
    4. Silent visual substitution is strictly prohibited.
    """

    def __init__(self, manifest: AssetManifest, strict: bool = True):
        self.manifest = manifest
        self.strict = strict

    def resolve_requirement(
        self,
        req: Dict[str, Any],
        shot_id: str = "shot",
    ) -> ResolvedAsset:
        """Resolve a single asset requirement dictionary."""
        asset_id = req.get("asset_id")
        role = req.get("role", "background")
        if not asset_id or not isinstance(asset_id, str):
            raise AssetResolutionError(f"Shot '{shot_id}' asset requirement is missing 'asset_id'")

        asset_record = self.manifest.get_asset(asset_id)
        if asset_record is None:
            raise AssetResolutionError(
                f"Shot '{shot_id}' requires asset '{asset_id}', but it is not registered in the manifest. "
                "Silent visual substitution or unverified sourcing is strictly prohibited."
            )

        # Integrity verification
        valid, msg = asset_record.verify_file_integrity()
        if not valid:
            raise AssetResolutionError(f"Shot '{shot_id}' asset '{asset_id}' integrity check failed: {msg}")

        # Authenticity verification
        required_auth = req.get("required_authenticity")
        if required_auth:
            if isinstance(required_auth, str):
                allowed_auth = {required_auth}
            elif isinstance(required_auth, (list, tuple, set)):
                allowed_auth = set(required_auth)
            else:
                raise AssetResolutionError(f"Invalid required_authenticity format in shot '{shot_id}'")

            if asset_record.authenticity not in allowed_auth:
                raise AssetResolutionError(
                    f"Shot '{shot_id}' requested asset '{asset_id}' with authenticity '{asset_record.authenticity}', "
                    f"which does not satisfy required authenticity {sorted(allowed_auth)}. "
                    "Fabricating evidence or presenting editorial reconstructions as authentic documents is prohibited."
                )

        return ResolvedAsset(
            role=role,
            asset_id=asset_record.id,
            file_path=asset_record.resolved_path,
            relative_path=asset_record.raw_path,
            authenticity=asset_record.authenticity,
            disclosure_label=asset_record.disclosure_label,
            provenance=asset_record.provenance,
            licensing=asset_record.licensing,
            sha256=asset_record.sha256,
        )

    def resolve_shot(self, shot: Dict[str, Any]) -> List[ResolvedAsset]:
        """Resolve all asset requirements for a single shot."""
        shot_id = shot.get("id", "unnamed_shot")
        requirements = shot.get("asset_requirements", [])
        if not isinstance(requirements, list):
            raise AssetResolutionError(f"Shot '{shot_id}' 'asset_requirements' must be a list")

        resolved_list: List[ResolvedAsset] = []
        for req in requirements:
            resolved_list.append(self.resolve_requirement(req, shot_id=shot_id))
        return resolved_list

    def resolve_shot_plan(self, shot_plan: Dict[str, Any]) -> Dict[str, List[ResolvedAsset]]:
        """Resolve all shots in a structured shot plan.

        Returns a dictionary mapping shot_id -> list of ResolvedAsset.
        """
        shots = shot_plan.get("shots", [])
        resolved_by_shot: Dict[str, List[ResolvedAsset]] = {}
        errors: List[str] = []

        for shot in shots:
            shot_id = shot.get("id", "shot")
            try:
                resolved_by_shot[shot_id] = self.resolve_shot(shot)
            except AssetResolutionError as e:
                errors.append(str(e))

        if errors:
            raise AssetResolutionError("Asset resolution failed for one or more shots:\n  - " + "\n  - ".join(errors))

        return resolved_by_shot

