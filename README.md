# AdaptiveMusic

AdaptiveMusic is an AI-powered music recommendation engine that dynamically adapts its upcoming playback queue in response to live listener feedback, changing moods, genres, artists, and audio characteristics.

## Milestone 1 Scope

Milestone 1 builds a clean, testable content-based baseline as a modular monolith under `src/adaptive_music/`:

- **Deterministic Synthetic Catalog:** 200 reproducible tracks with correlated audio features, genres, moods, and artists.
- **Short-Term Session Adaptation:** In-memory session state tracking live taste shifts separately from any future long-term user profile.
- **Configurable Feedback Model:** Weighted feedback signals (`like`, `complete`, `neutral_skip`, `early_skip`, `dislike`) designed so listening duration and completion ratio can modulate updates in future milestones.
- **Explainable Queue Ranking:** Separately measurable `similarity`, `exploration`, and `diversity_penalty` contributions, plus artist cooldown spacing.
- **Honest Offline Evaluation:** Simulation comparing the adaptive engine against a non-adaptive baseline on mid-session mood shifts without artificially rewarding the target mood.
- **FastAPI Interface:** Lightweight REST endpoints for session creation, queue inspection, and feedback ingestion.

## Architecture Layout

```text
src/adaptive_music/
├── config.py          # Typed configuration (scoring, feedback weights, cooldowns, seeds)
├── domain/            # Core schemas and contracts
├── catalog/           # Synthetic catalog generation and lookup repository
├── modeling/          # Feature vectorization, cosine similarity, and online preference updates
├── state/             # In-memory short-term session state store
├── recommender/       # Candidate filtering, diversity re-ranking, cooldowns, queue generation
├── evaluation/        # Adaptive vs. non-adaptive offline simulation
└── api/               # FastAPI schemas and routes
```

## Setup & Verification (Windows PowerShell)

```powershell
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install package and dev tools in editable mode
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check src tests
```
