# AI for Construction Site Safety Monitoring

This repo is a lightweight, synthetic-data-first build of the construction safety monitoring project you described. It keeps the structure basic on purpose, but still covers the main phases: dataset generation, YOLOv8 training, violation logic, Flask APIs, and a simple dashboard.

## What Is Included

- Synthetic YOLO-format dataset generator for the 7 paper classes.
- 80/10/10 train, validation, and test split.
- Basic augmentation-friendly image generation with blur, occlusion, and varied backgrounds.
- Rule engine for helmet, vest, restricted zone, machinery proximity, and fall-risk alerts.
- Flask backend with incident, alert, and zone APIs.
- Demo live stream and a lightweight dashboard.
- YOLOv8 training and evaluation scripts.

## Tech Stack

- Python
- Flask
- Ultralytics YOLOv8
- OpenCV
- Pillow
- SQLite

## Folder Architecture

```text
src/construction_safety/
	app.py
	config.py
	backend/
		api.py
		storage.py
	data/
		synthetic_generator.py
		split_dataset.py
	detection/
		demo.py
		rules.py
	training/
		train_yolo.py
		evaluate_yolo.py
	web/
		templates/dashboard.html
		static/app.js
		static/styles.css
run.py
requirements.txt
```

## Development Roadmap

1. Generate the synthetic dataset and YOLO labels.
2. Train YOLOv8s on the dataset.
3. Evaluate on the validation and test splits.
4. Connect a real video source instead of the demo stream.
5. Replace the demo dashboard with live production integrations.

## Dataset Classes

0. Helmet
1. No_Helmet
2. Safety_Vest
3. No_Safety_Vest
4. Restricted_Zone
5. Machinery_Proximity
6. Fall_Risk

## Run It

Install dependencies first, then start the dashboard:

```bash
pip install -r requirements.txt
python run.py
```

Open `http://127.0.0.1:5000`.

## Generate Synthetic Data

```bash
python -m construction_safety.data.synthetic_generator
```

This creates `data/generated/dataset/` with `images/`, `labels/`, and `data.yaml`.

## Train YOLOv8

```bash
python -m construction_safety.training.train_yolo --generate-data --epochs 120 --imgsz 640 --batch 16
```

## Evaluate The Model

```bash
python -m construction_safety.training.evaluate_yolo
```

The synthetic dataset includes noise, blur, and occlusion so the model should not trivially reach 100% accuracy. Actual metrics will depend on the training run and hardware.

## Demo Smoke-Test Result

A short synthetic-data smoke test was run with `yolov8s.pt`, `epochs=1`, `imgsz=320`, and `batch=4`.

- Precision: 90.65%
- Recall: 90.11%
- mAP50: 95.99%
- mAP50-95: 87.11%

These values are from the demo run, not a production benchmark.
