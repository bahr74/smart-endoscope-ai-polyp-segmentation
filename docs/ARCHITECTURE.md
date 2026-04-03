# Architecture Overview

## System Components

- Frontend dashboard: `endoscope/frontend/index.html`
- Backend API and simulation engine: `endoscope/backend/app.py`
- Segmentation inference service logic: `endoscope/backend/flask_inference.py`
- Model training and evaluation notebook: `notebooks/smart-endoscope-polyp-segmentation-training.ipynb`

## Data and Control Flow

1. Frontend polls backend telemetry endpoints (`/data`, `/history`, `/stats`) and renders charts and alarms.
2. Backend simulation loop continuously updates sensor state and logs data.
3. Frontend sends control actions (`/mode`, `/led`, `/blockage`) to modify simulation behavior.
4. Frontend can upload endoscopy image to `/ai/predict` for segmentation response.
5. Inference module loads model and config once, performs preprocessing, prediction, postprocessing, and returns encoded artifacts.

## Training to Inference Traceability

- Notebook contains dataset pipeline, augmentation strategy, model training, threshold analysis, and export logic.
- Exported artifacts map directly to backend inputs:
  - `polyp_model.keras` -> model weights and architecture
  - `config.json` -> preprocessing and threshold metadata
- Backend inference uses these artifacts to preserve parity between training and serving.

## Operational Notes

- Backend starts even when model file is missing.
- AI endpoint degrades gracefully when model is unavailable.
- Host and port are configurable using environment variables.
