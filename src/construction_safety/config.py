from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data"
    generated_dir: Path = PROJECT_ROOT / "data" / "generated"
    dataset_dir: Path = PROJECT_ROOT / "data" / "generated" / "dataset"
    database_path: Path = PROJECT_ROOT / "data" / "generated" / "construction_safety.sqlite3"
    model_path: Path = PROJECT_ROOT / "runs" / "detect" / "train" / "weights" / "best.pt"


settings = Settings()
