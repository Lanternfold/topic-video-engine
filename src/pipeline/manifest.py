"""Asset manifest loader, validator, and integrity verification."""

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class AssetManifestError(Exception):
    """Raised when an asset manifest is missing or invalid."""
    pass


class AssetRecord:
    """Represents a validated asset in the manifest."""

    def __init__(
        self,
        asset_id: str,
        path: str,
        description: str,
        provenance: str,
        licensing: Dict[str, Any],
        authenticity: str,
        disclosure_label: str,
        sha256: str,
        size_bytes: int,
        tags: Optional[List[str]] = None,
        base_dir: Optional[Path] = None,
    ):
        self.id = asset_id
        self.raw_path = path
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.resolved_path = (self.base_dir / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
        self.description = description
        self.provenance = provenance
        self.licensing = licensing
        self.authenticity = authenticity
        self.disclosure_label = disclosure_label
        self.sha256 = sha256
        self.size_bytes = size_bytes
        self.tags = tags or []

    def verify_file_integrity(self) -> Tuple_Check:
        """Verify that the asset exists on disk and its SHA-256 matches."""
        if not self.resolved_path.is_file():
            return False, f"Asset file missing on disk: {self.resolved_path}"
        actual_hash = hashlib.sha256(self.resolved_path.read_bytes()).hexdigest()
        if self.sha256 and actual_hash.lower() != self.sha256.lower():
            return False, f"Checksum mismatch for asset '{self.id}': expected {self.sha256[:12]}..., got {actual_hash[:12]}..."
        return True, "OK"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "path": str(self.raw_path),
            "resolved_path": str(self.resolved_path),
            "description": self.description,
            "provenance": self.provenance,
            "licensing": self.licensing,
            "authenticity": self.authenticity,
            "disclosure_label": self.disclosure_label,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "tags": self.tags,
        }


Tuple_Check = tuple[bool, str]


class AssetManifest:
    """Explicit asset manifest for topic-video-engine."""

    VALID_AUTHENTICITY_TYPES = {
        "authentic_historical_document",
        "historical_reconstruction",
        "editorial_illustration",
        "sensor_telemetry",
        "synthetic_data",
    }

    def __init__(self, manifest_path: Union[str, Path], base_dir: Optional[Path] = None):
        self.manifest_path = Path(manifest_path).resolve()
        self.base_dir = Path(base_dir).resolve() if base_dir else self.manifest_path.parent.parent
        self.assets: Dict[str, AssetRecord] = {}
        self._load()

    def _load(self) -> None:
        if not self.manifest_path.is_file():
            raise AssetManifestError(f"Asset manifest file not found: {self.manifest_path}")

        try:
            with open(self.manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise AssetManifestError(f"Failed to parse asset manifest '{self.manifest_path}': {e}") from e

        assets_dict = data.get("assets", {})
        if not isinstance(assets_dict, dict):
            raise AssetManifestError("Asset manifest 'assets' section must be a dictionary")

        for asset_id, item in assets_dict.items():
            if not isinstance(item, dict):
                raise AssetManifestError(f"Asset '{asset_id}' entry must be an object")

            for required in ("path", "authenticity", "disclosure_label", "provenance", "licensing"):
                if required not in item or not item[required]:
                    raise AssetManifestError(f"Asset '{asset_id}' is missing required field '{required}'")

            auth = item.get("authenticity")
            if auth not in self.VALID_AUTHENTICITY_TYPES:
                raise AssetManifestError(
                    f"Asset '{asset_id}' authenticity '{auth}' is invalid. "
                    f"Must be one of: {', '.join(sorted(self.VALID_AUTHENTICITY_TYPES))}"
                )

            self.assets[asset_id] = AssetRecord(
                asset_id=asset_id,
                path=item.get("path", ""),
                description=item.get("description", ""),
                provenance=item.get("provenance", ""),
                licensing=item.get("licensing", {}),
                authenticity=auth,
                disclosure_label=item.get("disclosure_label", ""),
                sha256=item.get("sha256", ""),
                size_bytes=int(item.get("size_bytes", 0)),
                tags=item.get("tags", []),
                base_dir=self.base_dir,
            )

    def verify_integrity(self, strict: bool = True) -> List[str]:
        """Check all registered assets on disk and return any failure errors."""
        errors = []
        for asset in self.assets.values():
            ok, msg = asset.verify_file_integrity()
            if not ok:
                errors.append(msg)
        if strict and errors:
            raise AssetManifestError("Asset manifest failed integrity checks:\n  - " + "\n  - ".join(errors))
        return errors

    def get_asset(self, asset_id: str) -> Optional[AssetRecord]:
        return self.assets.get(asset_id)

    def __len__(self) -> int:
        return len(self.assets)

    def __contains__(self, asset_id: str) -> bool:
        return asset_id in self.assets

