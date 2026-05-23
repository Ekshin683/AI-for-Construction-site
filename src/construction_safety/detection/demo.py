from __future__ import annotations

import random
import time
from io import BytesIO

from PIL import Image, ImageDraw

from construction_safety.data.synthetic_generator import BoundingBox
from construction_safety.detection.rules import Detection, detect_violations


CAMERA_PROFILES = [
    {"camera_id": 1, "name": "Gate Entrance", "available": True, "risk": "Medium", "seed": 11},
    {"camera_id": 2, "name": "Scaffold Zone", "available": True, "risk": "High", "seed": 22},
    {"camera_id": 3, "name": "Loading Bay", "available": True, "risk": "Low", "seed": 33},
    {"camera_id": 4, "name": "Far Corner", "available": False, "risk": "No Signal", "seed": 44},
]


def get_camera_profiles() -> list[dict]:
    return [dict(profile) for profile in CAMERA_PROFILES]


def _camera_detections(camera_id: int) -> list[BoundingBox]:
    if camera_id == 1:
        return [
            BoundingBox("Helmet", 124, 150, 186, 214),
            BoundingBox("No_Safety_Vest", 298, 214, 384, 324),
            BoundingBox("Restricted_Zone", 540, 92, 860, 286),
            BoundingBox("Machinery_Proximity", 664, 152, 820, 292),
            BoundingBox("Fall_Risk", 182, 252, 326, 334),
        ]
    if camera_id == 2:
        return [
            BoundingBox("Helmet", 120, 160, 182, 222),
            BoundingBox("No_Safety_Vest", 270, 220, 350, 320),
            BoundingBox("Restricted_Zone", 560, 110, 860, 292),
            BoundingBox("Fall_Risk", 190, 248, 312, 330),
        ]
    return [
        BoundingBox("Helmet", 140, 166, 204, 230),
        BoundingBox("Safety_Vest", 310, 208, 394, 316),
        BoundingBox("Restricted_Zone", 570, 118, 842, 286),
    ]


def _build_construction_scene(seed: int | None = None, camera_id: int = 1) -> tuple[Image.Image, list[Detection], list[dict]]:
    rng = random.Random(seed)
    image = Image.new("RGB", (960, 540), (24, 34, 51))
    draw = ImageDraw.Draw(image)

    draw.rectangle([0, 300, 960, 540], fill=(54, 59, 66))
    draw.polygon([(0, 540), (90, 330), (170, 540)], fill=(70, 76, 84))
    draw.polygon([(880, 540), (780, 320), (960, 320), (960, 540)], fill=(60, 66, 74))

    for x in range(0, 960, 72):
        draw.line([x, 300, x + 28, 540], fill=(97, 104, 116), width=2)

    # crane mast
    draw.rectangle([760, 110, 792, 430], fill=(243, 176, 43), outline=(130, 92, 20), width=2)
    for y in range(118, 430, 28):
        draw.line([760, y, 792, y + 20], fill=(120, 86, 18), width=3)
    arm_offset = 35 + int(10 * rng.random())
    draw.line([776, 120, 920, 88], fill=(243, 176, 43), width=12)
    draw.line([776, 120, 920, 88], fill=(130, 92, 20), width=2)
    draw.line([900, 92, 900, 165 + arm_offset], fill=(35, 40, 47), width=4)
    draw.rectangle([885, 165 + arm_offset, 915, 193 + arm_offset], fill=(34, 42, 52), outline=(15, 15, 18))

    # building shell and scaffold
    draw.rectangle([160, 160, 430, 320], fill=(178, 188, 198), outline=(118, 130, 144), width=3)
    for x in range(175, 415, 48):
        draw.rectangle([x, 185, x + 28, 245], fill=(82, 99, 120))
        draw.rectangle([x, 257, x + 28, 307], fill=(82, 99, 120))
    for x in [470, 510, 550]:
        draw.line([x, 170, x, 415], fill=(227, 137, 39), width=4)
    for y in [170, 220, 270, 320, 370, 415]:
        draw.line([470, y, 550, y], fill=(227, 137, 39), width=4)

    # material stack and cones
    draw.rectangle([650, 392, 748, 452], fill=(130, 97, 62), outline=(78, 54, 32), width=3)
    draw.rectangle([675, 360, 728, 392], fill=(198, 205, 212), outline=(86, 90, 96), width=2)
    for x in [260, 312, 364]:
        draw.polygon([(x, 476), (x + 20, 434), (x + 40, 476)], fill=(231, 113, 35), outline=(255, 240, 220))
        draw.line([x + 20, 434, x + 20, 476], fill=(255, 255, 255), width=3)

    draw.text((34, 28), "ACTIVE CONSTRUCTION ZONE", fill=(229, 241, 255))
    draw.text((34, 54), "PPE + zone + machinery demo feed", fill=(145, 193, 255))

    demo_boxes = _camera_detections(camera_id)

    detections: list[Detection] = []
    for box in demo_boxes:
        color = {
            "Helmet": (255, 206, 0),
            "No_Safety_Vest": (92, 129, 196),
            "Safety_Vest": (245, 128, 37),
            "Restricted_Zone": (228, 88, 88),
            "Machinery_Proximity": (246, 183, 47),
            "Fall_Risk": (128, 86, 255),
        }[box.class_name]
        draw.rectangle([box.left, box.top, box.right, box.bottom], outline=color, width=4)
        draw.text((box.left + 5, box.top + 5), box.class_name, fill=color)
        detections.append(
            Detection(
                class_name=box.class_name,
                confidence=round(rng.uniform(0.72, 0.94), 2),
                left=box.left,
                top=box.top,
                right=box.right,
                bottom=box.bottom,
            )
        )

    alerts = detect_violations(detections)
    y = 20
    for alert in alerts[:4]:
        draw.rounded_rectangle([20, y, 470, y + 36], radius=8, fill=(15, 18, 22), outline=(255, 255, 255, 40), width=1)
        draw.text((34, y + 8), alert["message"], fill=(255, 255, 255))
        y += 44

    draw.text((20, 500), "Synthetic live feed for demo and API smoke-testing", fill=(215, 231, 255))
    return image, detections, alerts


def _build_no_signal_frame(camera_name: str) -> Image.Image:
    image = Image.new("RGB", (960, 540), (9, 16, 30))
    draw = ImageDraw.Draw(image)
    draw.rectangle([18, 18, 942, 522], outline=(78, 146, 255), width=3)
    draw.rounded_rectangle([70, 120, 890, 420], radius=28, fill=(16, 28, 48), outline=(74, 138, 230), width=2)
    draw.text((108, 168), "NO SIGNAL", fill=(200, 224, 255))
    draw.text((108, 238), camera_name, fill=(94, 180, 255))
    draw.text((108, 292), "Getting signal from CCTV camera...", fill=(155, 180, 212))
    draw.line([108, 356, 852, 356], fill=(42, 81, 135), width=3)
    for index, offset in enumerate(range(108, 852, 84)):
        height = 18 + (index % 3) * 16
        draw.rectangle([offset, 372 - height, offset + 44, 372], fill=(42, 128, 255))
    return image


def get_camera_state(camera_id: int) -> dict:
    profile = next((item for item in CAMERA_PROFILES if item["camera_id"] == camera_id), None)
    if profile is None:
        profile = {"camera_id": camera_id, "name": f"Camera {camera_id}", "available": False, "risk": "No Signal", "seed": camera_id}

    if not profile["available"]:
        return {
            "camera_id": profile["camera_id"],
            "name": profile["name"],
            "available": False,
            "risk": profile["risk"],
            "stream_url": None,
            "placeholder_url": f"/api/cameras/{camera_id}/placeholder",
            "alerts": [],
        }

    image, detections, alerts = _build_construction_scene(profile["seed"], camera_id)
    risk = "Low"
    if any(alert["severity"] == "critical" for alert in alerts):
        risk = "High"
    elif alerts:
        risk = "Medium"

    if camera_id == 2 and risk == "High":
        risk = "Medium"
    if camera_id == 3:
        risk = "Low"

    return {
        "camera_id": profile["camera_id"],
        "name": profile["name"],
        "available": True,
        "risk": risk,
        "stream_url": f"/video_feed/{camera_id}",
        "placeholder_url": f"/api/cameras/{camera_id}/placeholder",
        "alerts": alerts,
        "detections": [d.__dict__ for d in detections],
    }


def get_placeholder_frame(camera_id: int) -> Image.Image:
    profile = next((item for item in CAMERA_PROFILES if item["camera_id"] == camera_id), None)
    camera_name = profile["name"] if profile else f"Camera {camera_id}"
    return _build_no_signal_frame(camera_name)


def iter_demo_frames(camera_id: int):
    profile = next((item for item in CAMERA_PROFILES if item["camera_id"] == camera_id), None)
    if profile is not None and not profile["available"]:
        frame = get_placeholder_frame(camera_id)
        buffer = BytesIO()
        frame.save(buffer, format="JPEG", quality=88)
        blob = buffer.getvalue()
        while True:
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + blob + b"\r\n"
            time.sleep(0.6)
    
    frame_index = 0
    while True:
        seed = frame_index if profile is None else profile["seed"] + frame_index
        image, _, _ = _build_construction_scene(seed, camera_id)
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=88)
        frame = buffer.getvalue()
        yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        frame_index += 1
        time.sleep(0.12)


def get_demo_snapshot(camera_id: int = 1) -> dict:
    state = get_camera_state(camera_id)
    return {
        "camera_id": state["camera_id"],
        "name": state["name"],
        "available": state["available"],
        "risk": state["risk"],
        "alerts": state.get("alerts", []),
        "detections": state.get("detections", []),
    }
