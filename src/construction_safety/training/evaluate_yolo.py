from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from construction_safety.config import settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate a trained YOLOv8 model on the synthetic dataset.")
    parser.add_argument("--weights", type=Path, default=settings.model_path)
    parser.add_argument("--data", type=Path, default=settings.dataset_dir / "data.yaml")
    args = parser.parse_args()

    if not args.weights.exists():
        print(f"Weights not found: {args.weights}", file=sys.stderr)
        return 1

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ultralytics is not installed. Install requirements.txt first.", file=sys.stderr)
        return 1

    model = YOLO(str(args.weights))
    metrics = model.val(data=str(args.data), imgsz=640, batch=16, plots=True)
    summary = {
        "box_precision": float(metrics.box.mp),
        "box_recall": float(metrics.box.mr),
        "map50": float(metrics.box.map50),
        "map50_95": float(metrics.box.map),
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
