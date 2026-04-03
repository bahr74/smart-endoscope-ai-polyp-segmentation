# Smart Endoscope Simulation and AI Polyp Segmentation

Production-minded portfolio project that combines a real-time monitoring dashboard, a Flask backend, and an AI-assisted polyp segmentation workflow.

This repository is prepared for public review and collaboration with a clear code structure, documented training-to-inference path, and deployment-ready defaults.

## Problem and Purpose

Endoscopy systems need reliable monitoring and rapid decision support. This project simulates a smart endoscope environment where sensor telemetry, operating modes, alarm logic, and image-based AI analysis are integrated into one cohesive application.

The goal is to demonstrate full-stack engineering capability across:

- frontend system design and real-time UX
- backend API design and stateful simulation logic
- model training and export workflow
- repository architecture and maintainability for public sharing

## Main Features

- Real-time sensor simulation for temperature, pressure, flow, light, and IMU
- Three operating modes: diagnostic, therapeutic, emergency
- Rule-based alarm engine with critical-condition handling
- AI trend and predictive analysis over time-series telemetry
- AI image segmentation endpoint for polyp detection
- Segmentation response includes confidence, mask, overlay, and bounding box
- Frontend dashboard with live charts, status panels, and alert visualization
- Training notebook retained as a first-class technical artifact

## Tech Stack

- Frontend: HTML, CSS, Vanilla JavaScript, Chart.js
- Backend: Python, Flask, Flask-CORS
- AI/ML: TensorFlow, segmentation-models, OpenCV, NumPy
- Deployment: Gunicorn, Render (Procfile and render.yaml)

## Architecture Overview

1. Frontend requests live telemetry and control endpoints from the Flask backend.
2. Backend runs a background sensor simulation loop and exposes REST endpoints.
3. AI inference endpoint uses backend model-loading utilities for segmentation.
4. Training notebook documents model development and artifact export process.
5. Exported model/config artifacts are consumed by backend inference code.

## How Frontend, Backend, Notebook, and Model Fit Together

- Frontend UI: endoscope/frontend/index.html
- Backend app and routes: endoscope/backend/app.py
- Model inference module: endoscope/backend/flask_inference.py
- Model training notebook: notebooks/smart-endoscope-polyp-segmentation-training.ipynb

Workflow:

1. Train and evaluate model in the notebook.
2. Export model artifacts (model file and config).
3. Place artifacts in endoscope/backend.
4. Run backend; frontend consumes /ai/predict and telemetry endpoints.

## Repository Structure

```text
.
├─ endoscope/
│  ├─ backend/
│  │  ├─ app.py
│  │  ├─ flask_inference.py
│  │  ├─ config.json
│  │  ├─ requirements.txt
│  │  └─ start.bat
│  └─ frontend/
│     └─ index.html
├─ notebooks/
│  ├─ smart-endoscope-polyp-segmentation-training.ipynb
│  └─ README.md
├─ docs/
│  └─ screenshots/
├─ .env.example
├─ .gitignore
├─ CHANGELOG.md
├─ CONTRIBUTING.md
├─ LICENSE
├─ Procfile
├─ README.md
├─ render.yaml
├─ requirements.txt
└─ runtime.txt
```

## Setup and Local Run

### Prerequisites

- Python 3.12 recommended
- pip

### Environment Setup

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Start Application

```bash
python endoscope/backend/app.py
```

Open:

```text
http://localhost:5000
```

## Build and Production Run

There is no separate frontend build step in this version. Frontend assets are served by Flask.

Production-style run:

```bash
gunicorn app:app --chdir endoscope/backend
```

## Deployment Notes

### Render

This repository includes:

- render.yaml
- Procfile
- runtime.txt

Default start command:

```text
gunicorn app:app --chdir endoscope/backend
```

### Other Platforms

Set environment variables as needed:

- HOST (default: 0.0.0.0)
- PORT (default: 5000)

## Notebook Integration Notes

The notebook is intentionally part of the repository for technical transparency.

- Path: notebooks/smart-endoscope-polyp-segmentation-training.ipynb
- Purpose: shows dataset handling, preprocessing, training, evaluation, threshold tuning, and export logic
- Relation to backend: exported artifacts are consumed by endoscope/backend/flask_inference.py and served by endoscope/backend/app.py

This creates a complete trace from model development to production inference API.

## Model Artifact Handling (Large Files)

The trained model file endoscope/backend/polyp_model.keras is excluded from Git because it is large.

Recommended public GitHub pattern:

1. Keep source code and config in repository.
2. Store large model artifact in one of:
   - GitHub Release asset
   - object storage bucket
   - Git LFS (if required by your workflow)
3. Document where to place the file locally:

```text
endoscope/backend/polyp_model.keras
```

Behavior when model is missing:

- backend starts normally
- /ai/predict returns a controlled service-unavailable style response

## Editable Content Map

Customize these files before publication:

- UI text and branding: endoscope/frontend/index.html
- simulation thresholds and mode behavior: endoscope/backend/app.py
- inference preprocessing and model loading: endoscope/backend/flask_inference.py
- inference config defaults: endoscope/backend/config.json
- training and export workflow: notebooks/smart-endoscope-polyp-segmentation-training.ipynb

## Screenshots

Place screenshots in docs/screenshots and reference them here.

Suggested assets:

- docs/screenshots/dashboard-overview.png
- docs/screenshots/alarm-system.png
- docs/screenshots/ai-polyp-segmentation.png
- docs/screenshots/training-notebook.png

## Future Improvements

- Add automated tests for API and inference contract
- Add Docker support for reproducible local and cloud deployment
- Add CI workflow for lint and startup health checks
- Add model artifact downloader script and checksum validation
- Split frontend into modular components for maintainability

## Author and Contact

Update before publishing:

- Name: Your Name
- Email: your.email@example.com
- LinkedIn: https://www.linkedin.com/in/your-profile
- Portfolio: https://your-portfolio-url

## License

MIT License. See LICENSE.
