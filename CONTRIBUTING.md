# Contributing

Thanks for your interest in improving this project.

## Development Workflow

1. Create a feature branch from `main`.
2. Keep changes focused and small.
3. Test locally before opening a pull request.
4. Document behavior changes in `CHANGELOG.md`.

## Local Setup

1. Create a Python 3.12 virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the backend:

```bash
python endoscope/backend/app.py
```

4. Open:

```text
http://localhost:5000
```

## Pull Request Checklist

- [ ] Code runs locally without errors
- [ ] README updated for behavior or setup changes
- [ ] No large binaries or local artifacts committed
- [ ] No secrets or machine-specific paths committed

## Notebook Contributions

If you update the training workflow notebook:

- Keep it in `notebooks/smart-endoscope-polyp-segmentation-training.ipynb`
- Add a short note in `CHANGELOG.md` describing what changed
- Ensure exported artifact names remain compatible with backend inference expectations

## Model Artifacts

Do not commit large trained model files directly to git history.

Use one of the following instead:

- GitHub Release assets
- Git LFS
- external artifact storage
