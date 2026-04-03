# Smart Endoscope Simulation Platform

A full-stack interactive medical simulation dashboard that showcases real-time monitoring, alarm intelligence, and AI-assisted polyp segmentation in a single portfolio-ready project.

This repository is structured and documented for public review by recruiters, professors, and collaborators.

## Why This Project Exists

This project demonstrates the ability to design and ship a complete, production-minded software system:

- Real-time simulation pipeline (sensor generation, state management, history)
- Responsive frontend UI with live charts and alert handling
- REST API backend with multiple operational modes
- AI image inference endpoint with confidence, severity, and emergency logic
- Repository hygiene and deployment readiness for public publishing

## Core Features

- Multi-sensor simulation: temperature, pressure, flow, light, IMU
- Three clinical operation modes: diagnostic, therapeutic, emergency
- Closed-loop LED control behavior
- Live alarm evaluation (warning/danger/critical)
- AI trend/prediction analysis over rolling sensor history
- Polyp segmentation endpoint with:
  - Binary mask output
  - Overlay image output
  - Bounding box extraction
  - Severity classification and emergency flag
- Session statistics and CSV logging
- Single-page dashboard with camera/simulated stream and analytics views

## Tech Stack

- Backend: Python, Flask, Flask-CORS
- AI/ML: TensorFlow, segmentation-models, OpenCV, NumPy
- Frontend: HTML, CSS, vanilla JavaScript, Chart.js
- Deployment support: Gunicorn, Render (`render.yaml`, `Procfile`)

## Project Structure

```text
.
├─ endoscope/
│  ├─ backend/
│  │  ├─ app.py
│  │  ├─ flask_inference.py
│  │  ├─ config.json
│  │  ├─ requirements.txt
│  │  ├─ start.bat
│  │  └─ (local-only artifacts ignored in git)
│  └─ frontend/
│     └─ index.html
├─ docs/
│  └─ screenshots/
├─ README.md
├─ LICENSE
├─ .gitignore
├─ .env.example
├─ CONTRIBUTING.md
├─ CHANGELOG.md
├─ requirements.txt
├─ Procfile
├─ render.yaml
└─ runtime.txt
```

## Installation

### 1) Prerequisites

- Python 3.12.x recommended
- `pip` up to date

### 2) Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3) Install dependencies

```bash
pip install -r requirements.txt
```

## Run Locally

```bash
python endoscope/backend/app.py
```

Open in browser:

```text
http://localhost:5000
```

The Flask server serves the frontend from `endoscope/frontend/index.html`.

## Build

There is no separate frontend build pipeline in this version.

- Frontend is static and served directly by Flask.
- Backend runs as a standard Python web service.

For production-style serving, use Gunicorn:

```bash
gunicorn app:app --chdir endoscope/backend
```

## Deployment Notes

### Option A: Render (recommended)

This repo includes:

- `render.yaml`
- `Procfile`
- root `requirements.txt`

Render will install dependencies and run:

```text
gunicorn app:app --chdir endoscope/backend
```

### Option B: Any Python host

Set environment variables:

- `HOST` (default `0.0.0.0`)
- `PORT` (default `5000`)

Then run the same Gunicorn command or `python endoscope/backend/app.py`.

## AI Model Artifact Policy

The trained model file (`polyp_model.keras`) is intentionally excluded from version control because it is very large.

- Backend still runs without the model.
- AI endpoint `/ai/predict` returns a graceful error if model is missing.
- For full AI demo, place your model file at:

```text
endoscope/backend/polyp_model.keras
```

## Editable Content Map

Use this section to quickly customize portfolio-facing content before sharing.

- UI branding and titles:
  - `endoscope/frontend/index.html`
- API base behavior:
  - `endoscope/frontend/index.html` (`API` constant)
- Simulation thresholds and mode behavior:
  - `endoscope/backend/app.py` (`MODES` dictionary)
- AI model config values:
  - `endoscope/backend/config.json`
- Backend startup behavior:
  - `endoscope/backend/app.py` (`HOST`/`PORT` env)
  - `endoscope/backend/start.bat`

## Personal Data and Public Sharing Checklist

Before publishing publicly:

- Replace author/contact placeholders in this README.
- Keep virtual environments out of Git (already handled by `.gitignore`).
- Keep generated logs and local artifacts out of Git (already handled).
- Keep large model binaries out of Git unless using Git LFS.
- Review all text labels in frontend for final portfolio tone.

## Screenshots

Add screenshots to:

```text
docs/screenshots/
```

Suggested files:

- `dashboard-overview.png`
- `alerts-panel.png`
- `ai-polyp-segmentation.png`

Then embed them here for recruiter-friendly visual proof.

## Future Improvements

- Add automated tests for API endpoints and inference responses
- Add Dockerfile for one-command reproducible deployment
- Move frontend to modular component structure
- Add CI pipeline for linting and startup smoke tests
- Provide optional model download script and checksum verification

## Author and Contact

Update this section before publishing:

- Name: Your Name
- Email: your.email@example.com
- LinkedIn: https://www.linkedin.com/in/your-profile
- Portfolio: https://your-portfolio-url

## License

This project is licensed under the MIT License. See `LICENSE`.
