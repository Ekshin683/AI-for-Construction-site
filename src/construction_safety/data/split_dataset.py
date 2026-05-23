from __future__ import annotations

import json
import random
import shutil
from pathlib import Path


def split_flat_dataset(source_dir: Path, destination_dir: Path, seed: int = 42) -> dict:
    image_files = sorted(source_dir.glob("*.jpg"))
    label_files = {label_file.stem: label_file for label_file in source_dir.glob("*.txt")}
    paired_files = [(image_file, label_files[image_file.stem]) for image_file in image_files if image_file.stem in label_files]

    rng = random.Random(seed)
    rng.shuffle(paired_files)

    train_end = int(len(paired_files) * 0.8)
    val_end = int(len(paired_files) * 0.9)
    splits = {
        "train": paired_files[:train_end],
        "val": paired_files[train_end:val_end],
        "test": paired_files[val_end:],
    }

    for split_name, files in splits.items():
        image_dir = destination_dir / "images" / split_name
        label_dir = destination_dir / "labels" / split_name
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)

        for image_file, label_file in files:
            shutil.copy2(image_file, image_dir / image_file.name)
            shutil.copy2(label_file, label_dir / label_file.name)

    summary = {split_name: len(files) for split_name, files in splits.items()}
    (destination_dir / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
