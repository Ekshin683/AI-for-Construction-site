from __future__ import annotations

import argparse
import sys
from pathlib import Path

from construction_safety.config import settings
from construction_safety.data.synthetic_generator import generate_synthetic_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description="Train a YOLOv8 model on the synthetic construction dataset.")
    parser.add_argument("--data", type=Path, default=None, help="Path to data.yaml")
    parser.add_argument("--model", type=str, default="yolov8s.pt", help="Base YOLOv8 checkpoint")
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--generate-data", action="store_true", help="Generate the synthetic dataset before training")
    args = parser.parse_args()

    data_yaml = args.data or (settings.dataset_dir / "data.yaml")
    if args.generate_data or not data_yaml.exists():
        result = generate_synthetic_dataset()
        data_yaml = Path(result["data_yaml"])

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ultralytics is not installed. Install requirements.txt first.", file=sys.stderr)
        return 1

    model = YOLO(args.model)
    results = model.train(data=str(data_yaml), epochs=args.epochs, imgsz=args.imgsz, batch=args.batch, project="runs", name="construction_safety")
    print(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
