# Notebooks

This folder contains reproducible research and model-development artifacts.

## Training Notebook

- `smart-endoscope-polyp-segmentation-training.ipynb`

This notebook documents the full segmentation model lifecycle:

1. Environment setup and dataset download (Kvasir-SEG)
2. Data validation, preprocessing, and augmentation
3. U-Net training with encoder backbone and medical segmentation metrics
4. Evaluation, failure-case analysis, and threshold tuning
5. Export of backend-ready artifacts (`polyp_model.keras`, `config.json`, `flask_inference.py`)

## Relationship to Application Code

- Training workflow lives in this notebook.
- Inference serving lives in `endoscope/backend/flask_inference.py`.
- Production API integration lives in `endoscope/backend/app.py` (`/ai/predict`).

The notebook is intentionally retained in-source as a portfolio and reproducibility artifact.
