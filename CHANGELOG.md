# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

### Added
- Repository standards for public GitHub publishing:
  - `README.md`
  - `.gitignore`
  - `LICENSE`
  - `.env.example`
  - `CONTRIBUTING.md`
  - `CHANGELOG.md`
  - `Procfile`, `render.yaml`, `runtime.txt`
- Root `requirements.txt` for platform-friendly dependency installation.
- `docs/screenshots/` placeholder folder.
- `notebooks/` folder with integrated training notebook and notebook-specific documentation.

### Changed
- Backend startup uses `HOST` and `PORT` environment variables.
- Frontend API base now defaults to same-origin for easier deployment.
- Windows launcher script is now path-agnostic and no longer hardcodes a local machine path.
- README upgraded with full architecture and notebook-to-inference workflow documentation.
- Contributing guide expanded with notebook and model artifact contribution rules.

### Security and Hygiene
- Added ignores for virtual environments, generated logs, cache files, and large local model artifacts.
- Extended ignore rules for notebook checkpoints and training export byproducts.
