from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter

from construction_safety.config import settings


CLASS_NAMES = [
    "Helmet",
    "No_Helmet",
    "Safety_Vest",
    "No_Safety_Vest",
    "Restricted_Zone",
    "Machinery_Proximity",
    "Fall_Risk",
]

CLASS_TO_ID = {name: index for index, name in enumerate(CLASS_NAMES)}


@dataclass(frozen=True)
class BoundingBox:
    class_name: str
    left: int
    top: int
    right: int
    bottom: int

    def to_yolo(self, width: int, height: int) -> str:
        center_x = ((self.left + self.right) / 2) / width
        center_y = ((self.top + self.bottom) / 2) / height
        box_width = (self.right - self.left) / width
        box_height = (self.bottom - self.top) / height
        return f"{CLASS_TO_ID[self.class_name]} {center_x:.6f} {center_y:.6f} {box_width:.6f} {box_height:.6f}"


def _sample_background(width: int, height: int, rng: random.Random) -> Image.Image:
    canvas = Image.new("RGB", (width, height), (236, 238, 241))
    draw = ImageDraw.Draw(canvas)
    for y in range(0, height, 32):
        shade = 220 + rng.randint(-10, 10)
        draw.rectangle([0, y, width, y + 16], fill=(shade, shade, shade + 2))
    for _ in range(18):
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)
        draw.ellipse([x, y, x + rng.randint(4, 14), y + rng.randint(4, 14)], fill=(200, 200, 200))
    return canvas


def _draw_helmet(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.ellipse([box.left, box.top, box.right, box.bottom], fill=(255, 206, 0), outline=(120, 90, 0), width=3)


def _draw_no_helmet(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.ellipse([box.left, box.top, box.right, box.bottom], fill=(210, 72, 72), outline=(120, 20, 20), width=3)
    draw.line([box.left + 4, box.top + 4, box.right - 4, box.bottom - 4], fill=(255, 255, 255), width=3)


def _draw_vest(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.rounded_rectangle([box.left, box.top, box.right, box.bottom], radius=8, fill=(245, 128, 37), outline=(120, 70, 20), width=3)
    draw.line([box.left + 6, box.top + 12, box.right - 6, box.bottom - 12], fill=(255, 255, 255), width=3)


def _draw_no_vest(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.rounded_rectangle([box.left, box.top, box.right, box.bottom], radius=8, fill=(92, 129, 196), outline=(38, 59, 100), width=3)


def _draw_zone(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.rectangle([box.left, box.top, box.right, box.bottom], fill=(228, 88, 88, 80), outline=(176, 0, 0), width=4)
    draw.text((box.left + 8, box.top + 8), "ZONE", fill=(176, 0, 0))


def _draw_machine(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.rectangle([box.left, box.top + 10, box.right, box.bottom - 8], fill=(246, 183, 47), outline=(90, 60, 0), width=3)
    draw.rectangle([box.left + 6, box.top, box.left + 20, box.top + 26], fill=(246, 183, 47), outline=(90, 60, 0), width=3)
    draw.ellipse([box.left + 4, box.bottom - 14, box.left + 18, box.bottom], fill=(40, 40, 40))
    draw.ellipse([box.right - 18, box.bottom - 14, box.right - 4, box.bottom], fill=(40, 40, 40))


def _draw_fall_risk(draw: ImageDraw.ImageDraw, box: BoundingBox) -> None:
    draw.polygon(
        [
            (box.left, box.bottom),
            (box.left + 12, box.top),
            (box.left + 26, box.top + 4),
            (box.left + 14, box.bottom),
        ],
        fill=(128, 86, 255),
        outline=(58, 20, 140),
    )
    draw.line([box.left + 7, box.top + 8, box.right - 4, box.bottom - 6], fill=(255, 255, 255), width=3)


DRAWERS = {
    "Helmet": _draw_helmet,
    "No_Helmet": _draw_no_helmet,
    "Safety_Vest": _draw_vest,
    "No_Safety_Vest": _draw_no_vest,
    "Restricted_Zone": _draw_zone,
    "Machinery_Proximity": _draw_machine,
    "Fall_Risk": _draw_fall_risk,
}


def _make_box(rng: random.Random, width: int, height: int, class_name: str) -> BoundingBox:
    if class_name == "Restricted_Zone":
        box_width = rng.randint(width // 3, width // 2)
        box_height = rng.randint(height // 5, height // 3)
    elif class_name == "Machinery_Proximity":
        box_width = rng.randint(90, 150)
        box_height = rng.randint(70, 120)
    elif class_name == "Fall_Risk":
        box_width = rng.randint(70, 130)
        box_height = rng.randint(60, 110)
    else:
        box_width = rng.randint(36, 90)
        box_height = rng.randint(36, 90)

    left = rng.randint(10, max(12, width - box_width - 10))
    top = rng.randint(10, max(12, height - box_height - 10))
    return BoundingBox(
        class_name=class_name,
        left=left,
        top=top,
        right=left + box_width,
        bottom=top + box_height,
    )


def _draw_scene(image: Image.Image, boxes: Iterable[BoundingBox]) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    for box in boxes:
        DRAWERS[box.class_name](draw, box)


def _write_labels(label_path: Path, boxes: Iterable[BoundingBox], width: int, height: int) -> None:
    label_path.write_text("\n".join(box.to_yolo(width, height) for box in boxes) + ("\n" if boxes else ""), encoding="utf-8")


def generate_synthetic_dataset(total_images: int = 300, seed: int = 42) -> dict:
    rng = random.Random(seed)
    settings.generated_dir.mkdir(parents=True, exist_ok=True)
    dataset_dir = settings.dataset_dir
    image_size = (640, 640)
    split_sizes = {
        "train": int(total_images * 0.8),
        "val": int(total_images * 0.1),
    }
    split_sizes["test"] = total_images - split_sizes["train"] - split_sizes["val"]

    manifest = {"classes": CLASS_NAMES, "splits": {}}

    for split_name, split_count in split_sizes.items():
        image_dir = dataset_dir / "images" / split_name
        label_dir = dataset_dir / "labels" / split_name
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)
        split_entries = []

        for index in range(split_count):
            image = _sample_background(*image_size, rng)
            num_objects = rng.randint(2, 5)
            classes = rng.sample(CLASS_NAMES, k=num_objects)
            boxes = [_make_box(rng, *image_size, class_name) for class_name in classes]

            if rng.random() < 0.35:
                image = image.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.5, 1.5)))

            _draw_scene(image, boxes)

            if rng.random() < 0.3:
                occlusion = Image.new("RGBA", image_size, (0, 0, 0, 0))
                overlay = ImageDraw.Draw(occlusion, "RGBA")
                x1 = rng.randint(0, 420)
                y1 = rng.randint(0, 420)
                overlay.rectangle([x1, y1, x1 + rng.randint(80, 180), y1 + rng.randint(20, 60)], fill=(80, 80, 80, 70))
                image = Image.alpha_composite(image.convert("RGBA"), occlusion).convert("RGB")

            image_name = f"{split_name}_{index:04d}.jpg"
            label_name = f"{split_name}_{index:04d}.txt"
            image.save(image_dir / image_name, quality=92)
            _write_labels(label_dir / label_name, boxes, *image_size)

            split_entries.append(
                {
                    "image": str(image_dir / image_name),
                    "label": str(label_dir / label_name),
                    "objects": [box.class_name for box in boxes],
                }
            )

        manifest["splits"][split_name] = split_entries

    data_yaml = dataset_dir / "data.yaml"
    data_yaml.write_text(
        "\n".join(
            [
                f"path: {dataset_dir.as_posix()}",
                "train: images/train",
                "val: images/val",
                "test: images/test",
                f"nc: {len(CLASS_NAMES)}",
                "names:",
                *[f"  {index}: {name}" for index, name in enumerate(CLASS_NAMES)],
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    manifest_path = dataset_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"dataset_dir": str(dataset_dir), "data_yaml": str(data_yaml), "manifest": str(manifest_path)}


if __name__ == "__main__":
    result = generate_synthetic_dataset()
    print(json.dumps(result, indent=2))
