"""Topic -> Video automated draft production pipeline."""

from src.pipeline.assembler import SpecAssembler, generate_caption_track
from src.pipeline.asset_resolver import AssetResolutionError, AssetResolver, ResolvedAsset
from src.pipeline.manifest import AssetManifest, AssetManifestError, AssetRecord
from src.pipeline.produce_draft import produce_draft
from src.pipeline.quality_report import QualityAuditor
from src.pipeline.shot_planner import DeterministicShotPlanner, ShotPlannerBase

__all__ = [
    "AssetManifest",
    "AssetManifestError",
    "AssetRecord",
    "AssetResolutionError",
    "AssetResolver",
    "ResolvedAsset",
    "DeterministicShotPlanner",
    "ShotPlannerBase",
    "SpecAssembler",
    "generate_caption_track",
    "QualityAuditor",
    "produce_draft",
]

