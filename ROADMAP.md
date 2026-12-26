# AdaptiveMusic — 30-Calendar-Day Development Roadmap

Branch: `feat/milestone-1-core`  
Schedule: **30 calendar days · 7 days per week · ~60 minutes per day**  
Remote: `origin` (`https://github.com/Yashsingh0607/AdaptiveMusic.git`)

## Daily Engineering & Git Rules
- Work **one day at a time** (~60-minute scope) and wait for approval before starting the next day.
- Update `ROADMAP.md` and `DEVELOPMENT_LOG.md` with each completed day.
- Run `pytest`, `ruff check src tests`, and `ruff format --check src tests`, then inspect `git diff` before committing.
- Create one meaningful conventional commit per completed day and push to GitHub.
- Never create empty commits, rewrite history, or commit `.venv/`, secrets, or credentials.

## Core Architecture & Evaluation Rules
- Keep **short-term session preferences** strictly isolated from any future long-term user taste profile (short-term only in Milestone 1).
- Keep **feedback weights configurable** and compatible with listening duration / completion-ratio scaling.
- Keep `similarity`, `exploration`, and `diversity_penalty` **separately measurable** in recommendation score explanations.
- Retain sufficient **recent event history** to support recency-based preference recalculation during preference drift.
- Keep evaluation **unbiased**: compare against a non-adaptive baseline, never artificially tune the simulator to guarantee adaptive wins, and report actual results (including negative results).

---

## Week 1 (Days 1–7): Foundation, Track Models, Synthetic Catalog, Sessions & Feedback

- [x] **Day 1 — Project Foundation, Config, Roadmap & Development Log** *(Commit: `6964ec9`)*
  - Deliverables: `pyproject.toml`, `.gitignore`, `README.md`, `src/adaptive_music/config.py`, package `__init__.py` markers, `ROADMAP.md`, `DEVELOPMENT_LOG.md`, `tests/unit/test_config.py`.
  - Acceptance & Tests: Config defaults, nested env overrides, and bounds validation pass in `pytest`; `ruff check` and `ruff format --check` pass.
  - Commit: `chore: establish project foundation, roadmap, and configuration`

- [x] **Day 2 — Core Audio Features & Track Domain Models** *(Commit: `618b03c`)*
  - Deliverables: `AudioFeatures` and `Track` in `src/adaptive_music/domain/models.py`; `tests/unit/test_domain_models.py`.
  - Acceptance & Tests: Musical bounds enforced (`tempo`, `0.0–1.0` audio attributes, `duration_seconds > 0`); invalid payloads rejected.
  - Commit: `feat(domain): add AudioFeatures and Track models with validation`

- [x] **Day 3 — Deterministic 200-Track Synthetic Catalog Generator** *(Commit: `1bdb629`)*
  - Deliverables: `src/adaptive_music/catalog/synthetic.py` (8 genre/mood clusters, correlated audio features, multiple artists, deterministic seed); `tests/unit/test_synthetic_catalog.py`.
  - Acceptance & Tests: Reproducible across runs, `200` unique tracks, realistic cluster distributions.
  - Commit: `feat(catalog): implement deterministic 200-track synthetic catalog`

- [x] **Day 4 — In-Memory Track Catalog Repository** *(Commit: `e3232d5`)*
  - Deliverables: `TrackCatalog` in `src/adaptive_music/catalog/repository.py`; `tests/unit/test_catalog_repository.py`.
  - Acceptance & Tests: Lookup by ID, filtering by genre/mood, insertion order, duplicate rejection, immutable returned views.
  - Commit: `feat(catalog): add in-memory track repository`

- [x] **Day 5 — Feedback Event Schema & Configurable Weight Resolution** *(Commit: `5bd64a5`)*
  - Deliverables: `FeedbackType` (`like`, `skip`, `replay`, `completion`) and `FeedbackEvent` in `src/adaptive_music/domain/models.py`; `resolve_feedback_weight` in `src/adaptive_music/domain/feedback.py`; centralized `FeedbackWeightsConfig` in `src/adaptive_music/config.py`; `tests/unit/test_feedback_models.py`.
  - Acceptance & Tests: Validated event schema, centralized positive/negative weight resolution, rejection of unsupported types.
  - Commit: `feat(domain): add feedback events and configurable weights`

- [x] **Day 6 — Short-Term Session State & Queue Item Schemas** *(Commit: `2d86fb4`)*
  - Deliverables: `ScoreBreakdown`, `QueueItem`, `SessionState` in `src/adaptive_music/domain/models.py`; `tests/unit/test_session_models.py`.
  - Acceptance & Tests: Separate score terms (`similarity`, `exploration`, `diversity_penalty`, `final_score`); short-term history isolated from any long-term user profile; validated UTC timestamps, `taste_vector`, and contiguous 1-based `upcoming_queue`.
  - Commit: `feat(domain): add session state and queue schemas`

- [x] **Day 7 — In-Memory Short-Term Session Store** *(Pending review & commit)*
  - Deliverables: `SessionStore` in `src/adaptive_music/state/session_store.py`; `tests/unit/test_session_store.py`.
  - Acceptance & Tests: Snapshot CRUD (`create`, `get`, `update`, `delete`, `__len__`), snapshot revalidation, `created_at` immutability and monotonic `updated_at`, exact-key lookups, session isolation.
  - Commit: `feat(state): implement in-memory short-term session store`

---

## Week 2 (Days 8–14): Feature Vectors, Similarity, Content-Based Recommendations, Adaptive Preferences & Queue Ranking

- [ ] **Day 8 — Continuous Audio Feature Normalization** *(Next)*
  - Deliverables: Continuous audio scaler in `src/adaptive_music/modeling/vectorizer.py`; `tests/unit/test_audio_scaling.py`.
  - Acceptance & Tests: Deterministic `[0, 1]` scaling for tempo and musical attributes with no NaN/overflow issues.
  - Commit: `feat(modeling): implement continuous audio feature normalization`

- [ ] **Day 9 — Genre/Mood Encoding & Unit-Norm `TrackVectorizer`**
  - Deliverables: `TrackVectorizer` in `src/adaptive_music/modeling/vectorizer.py`; `tests/unit/test_vectorizer.py`.
  - Acceptance & Tests: Fixed-length L2 unit-norm vectors (`||v|| == 1.0`); intra-cluster tracks closer than distant clusters.
  - Commit: `feat(modeling): complete TrackVectorizer with genre and mood encoding`

- [ ] **Day 10 — Cosine Similarity & Seed Preference Vector Initialization**
  - Deliverables: `cosine_similarity` and `build_initial_taste_vector` in `src/adaptive_music/modeling/preference.py`; `tests/unit/test_similarity_and_seed.py`.
  - Acceptance & Tests: Exact unit-vector cosine similarity, seed genre/mood/track vector construction, safe empty-seed fallback.
  - Commit: `feat(modeling): add cosine similarity and seed taste vector builder`

- [ ] **Day 11 — Baseline Content-Based Queue Ranker**
  - Deliverables: Initial `RecommenderEngine` in `src/adaptive_music/recommender/engine.py`; `tests/unit/test_baseline_recommender.py`.
  - Acceptance & Tests: Excludes already-consumed tracks, ranks by cosine similarity, populates `ScoreBreakdown`.
  - Commit: `feat(recommender): add baseline content-based candidate ranker`

- [ ] **Day 12 — Feedback-Driven Online Short-Term Preference Updates**
  - Deliverables: `update_taste_vector` in `src/adaptive_music/modeling/preference.py`; `tests/unit/test_preference_updates.py`.
  - Acceptance & Tests: Positive events pull toward track features; negative events push away; vector stays normalized and finite.
  - Commit: `feat(modeling): implement feedback-driven online taste vector updates`

- [ ] **Day 13 — Completion-Ratio Modulation for Feedback Strength**
  - Deliverables: `effective_feedback_weight` in `src/adaptive_music/modeling/preference.py`; `tests/unit/test_completion_weighting.py`.
  - Acceptance & Tests: Scales feedback strength smoothly when `completion_ratio` / duration is supplied; discrete fallback when omitted.
  - Commit: `feat(modeling): modulate feedback weights using listening completion ratio`

- [ ] **Day 14 — Live Feedback Wiring & Dynamic Queue Re-Ranking**
  - Deliverables: Session feedback -> preference update -> dynamic queue re-ranking orchestration; `tests/unit/test_dynamic_reranking.py`.
  - Acceptance & Tests: Likes shift upcoming queue toward liked cluster; early skips shift upcoming queue away.
  - Commit: `feat(recommender): wire live feedback updates to dynamic queue re-ranking`

---

## Week 3 (Days 15–21): Queue Optimization, Diversity, Exploration, Explanations & Preference Drift

- [ ] **Day 15 — Artist Cooldown Enforcement**
  - Deliverables: Artist cooldown window across recent history and upcoming queue in `src/adaptive_music/recommender/engine.py`; `tests/unit/test_artist_cooldown.py`.
  - Acceptance & Tests: Enforces `artist_cooldown_tracks` spacing with graceful fallback if eligible pool narrows.
  - Commit: `feat(recommender): enforce artist cooldown across history and queue`

- [ ] **Day 16 — Intra-List Diversity Re-Ranking (MMR Penalty)**
  - Deliverables: Sequential diversity penalty in `src/adaptive_music/recommender/engine.py`; `tests/unit/test_diversity_reranking.py`.
  - Acceptance & Tests: Separately measures `diversity_penalty`; higher `diversity_penalty_weight` increases queue spread.
  - Commit: `feat(recommender): add intra-list diversity re-ranking penalty`

- [ ] **Day 17 — Controlled Exploration Bonus**
  - Deliverables: Deterministic session exploration scoring in `src/adaptive_music/recommender/engine.py`; `tests/unit/test_exploration.py`.
  - Acceptance & Tests: Separately measures `exploration`; rewards under-represented genres/moods in session history.
  - Commit: `feat(recommender): add deterministic session exploration bonus`

- [ ] **Day 18 — Human-Readable Score Explanations & Reason Tags**
  - Deliverables: Score breakdown arithmetic verification & reason tags on `QueueItem`; `tests/unit/test_score_explanations.py`.
  - Acceptance & Tests: `final_score == similarity_w*sim + exploration_w*exp - diversity_w*div` holds exactly; accurate reason tags.
  - Commit: `feat(recommender): add inspectable score breakdown arithmetic and reason tags`

- [ ] **Day 19 — Preference Drift & Recency-Based Recalculation**
  - Deliverables: Retained recent event history window + recency-weighted preference recalculation (`history_decay`, bounded `seed_anchor_weight`) in `src/adaptive_music/modeling/preference.py`; `tests/unit/test_preference_drift.py`.
  - Acceptance & Tests: Retains sufficient recent events to recompute recency-decayed taste cleanly during mid-session mood drift.
  - Commit: `feat(modeling): add recency-based preference recalculation for drift`

- [ ] **Day 20 — Consecutive-Skip Pivot Guard**
  - Deliverables: Consecutive-skip streak tracking and bounded responsiveness boost; `tests/unit/test_skip_streak_adaptation.py`.
  - Acceptance & Tests: Repeated consecutive skips pivot faster than isolated skips without collapsing taste stability.
  - Commit: `feat(modeling): accelerate adaptation on consecutive skip streaks`

- [ ] **Day 21 — Queue Lock Window & Transition Smoothness Diagnostics**
  - Deliverables: Optional top-*N* queue lock + tempo/energy transition smoothness metric in `src/adaptive_music/recommender/engine.py`; `tests/unit/test_queue_stability.py`.
  - Acceptance & Tests: Locked items stay fixed at queue front; smoothness metric is deterministic.
  - Commit: `feat(recommender): support queue lock window and transition smoothness metrics`

---

## Week 4 (Days 22–28): FastAPI Endpoints, Listener Simulation & Evaluation Metrics

- [ ] **Day 22 — FastAPI App Scaffold, Health Check & Catalog Listing**
  - Deliverables: `src/adaptive_music/api/schemas.py`, `src/adaptive_music/api/app.py` (`GET /health`, `GET /tracks`); `tests/integration/test_api_catalog.py`.
  - Acceptance & Tests: `200 OK` health check; catalog listing and genre/mood query filtering via `TestClient`.
  - Commit: `feat(api): add FastAPI app factory, health check, and catalog endpoints`

- [ ] **Day 23 — Session Creation & Adaptive Queue Endpoints**
  - Deliverables: `POST /sessions`, `GET /sessions/{session_id}`, `GET /sessions/{session_id}/queue`; `tests/integration/test_api_sessions.py`.
  - Acceptance & Tests: `201 Created` on session start, clean `404`/`422` handling.
  - Commit: `feat(api): add session creation and adaptive queue retrieval endpoints`

- [ ] **Day 24 — Live Feedback Ingestion Endpoint**
  - Deliverables: `POST /sessions/{session_id}/events` returning updated queue + score breakdowns; `tests/integration/test_api_feedback.py`.
  - Acceptance & Tests: Feedback updates state and re-ranks queue live; invalid IDs/payloads handled cleanly.
  - Commit: `feat(api): add playback feedback ingestion and live queue re-ranking`

- [ ] **Day 25 — Non-Adaptive Baseline Recommender for Fair Comparison**
  - Deliverables: `StaticSeedBaselineRecommender` in `src/adaptive_music/evaluation/baseline.py`; `tests/unit/test_baseline_evaluator.py`.
  - Acceptance & Tests: Uses identical catalog, exclusion, and artist-cooldown constraints while keeping seed taste static.
  - Commit: `feat(evaluation): add non-adaptive baseline recommender for comparison`

- [ ] **Day 26 — Unbiased Synthetic Listener Persona**
  - Deliverables: `SimulatedListener` and `MoodPhase` in `src/adaptive_music/evaluation/simulator.py`; `tests/evaluation/test_listener_persona.py`.
  - Acceptance & Tests: Deterministic listener reactions driven strictly by latent audio+genre alignment with zero artificial tuning or target-mood reward hacks.
  - Commit: `feat(evaluation): implement unbiased deterministic synthetic listener`

- [ ] **Day 27 — Mid-Session Mood-Shift Benchmark & Quantitative Metrics**
  - Deliverables: `run_comparison_simulation` and `EvaluationMetrics` (pre/post skip rate, recovery latency, artist uniqueness, genre diversity) in `src/adaptive_music/evaluation/simulator.py`; `tests/evaluation/test_simulation.py`.
  - Acceptance & Tests: Compares adaptive vs. non-adaptive honestly across scenarios and reports actual outcomes (including any negative/mixed cases).
  - Commit: `feat(evaluation): add mood-shift benchmark comparing adaptive vs baseline`

- [ ] **Day 28 — Reproducible CLI Evaluation Report Runner**
  - Deliverables: `src/adaptive_music/evaluation/__main__.py`; `tests/evaluation/test_eval_cli.py`.
  - Acceptance & Tests: Prints side-by-side Adaptive vs. Non-Adaptive benchmark results cleanly with exit code `0`.
  - Commit: `feat(evaluation): add CLI runner for adaptive vs baseline benchmark report`

---

## Days 29–30: Integration Testing, Documentation & Review

- [ ] **Day 29 — Comprehensive End-to-End Integration Test Suite**
  - Deliverables: `tests/integration/test_api_e2e.py`.
  - Acceptance & Tests: Multi-step HTTP session journey with preference shift, cooldown verification, edge cases, and error paths.
  - Commit: `test(integration): add end-to-end multi-step API session tests`

- [ ] **Day 30 — Documentation, Walkthrough, Log Sync & Final Review**
  - Deliverables: Polished `README.md` (API walkthrough & math notes), final `ROADMAP.md` & `DEVELOPMENT_LOG.md` sync.
  - Acceptance & Tests: Full `pytest`, `ruff check`, and `ruff format --check` pass with zero errors.
  - Commit: `docs: finalize Milestone 1 documentation, walkthrough, and review`
