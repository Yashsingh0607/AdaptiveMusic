"""Unit tests for ScoreBreakdown, QueueItem, and short-term SessionState schemas."""

import math
from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from adaptive_music.domain import (
    FeedbackEvent,
    FeedbackType,
    QueueItem,
    ScoreBreakdown,
    SessionState,
)


def _make_queue_item(track_id: str, position: int, final_score: float = 0.8) -> QueueItem:
    return QueueItem(
        track_id=track_id,
        position=position,
        score_breakdown=ScoreBreakdown(
            similarity=0.8,
            exploration=0.1,
            diversity_penalty=0.05,
            final_score=final_score,
        ),
    )


def test_score_breakdown_defaults_boundaries_and_formula_independence() -> None:
    """ScoreBreakdown accepts boundaries and does not enforce a fixed score formula."""
    minimal = ScoreBreakdown(similarity=-1.0, final_score=42.5)
    assert minimal.similarity == -1.0
    assert minimal.exploration == 0.0
    assert minimal.diversity_penalty == 0.0
    assert minimal.final_score == 42.5

    upper = ScoreBreakdown(
        similarity=1.0,
        exploration=0.5,
        diversity_penalty=0.25,
        final_score=-3.0,
    )
    assert upper.similarity == 1.0

    with pytest.raises(ValidationError):
        minimal.final_score = 0.0  # type: ignore[misc]


@pytest.mark.parametrize(
    "bad_kwargs",
    [
        {"similarity": -1.01, "final_score": 0.0},
        {"similarity": 1.01, "final_score": 0.0},
        {"similarity": math.nan, "final_score": 0.0},
        {"similarity": math.inf, "final_score": 0.0},
        {"similarity": 0.5, "exploration": -0.01, "final_score": 0.5},
        {"similarity": 0.5, "exploration": math.nan, "final_score": 0.5},
        {"similarity": 0.5, "diversity_penalty": -0.1, "final_score": 0.5},
        {"similarity": 0.5, "diversity_penalty": math.inf, "final_score": 0.5},
        {"similarity": 0.5, "final_score": math.nan},
        {"similarity": 0.5, "final_score": math.inf},
    ],
)
def test_score_breakdown_rejects_invalid_or_non_finite_values(
    bad_kwargs: dict[str, float],
) -> None:
    """Out-of-range or non-finite values in ScoreBreakdown must fail validation."""
    with pytest.raises(ValidationError):
        ScoreBreakdown(**bad_kwargs)


def test_queue_item_construction_immutability_and_validation() -> None:
    """QueueItem strips whitespace, stays immutable, and rejects invalid inputs."""
    item = _make_queue_item("  trk-001  ", position=1)
    assert item.track_id == "trk-001"
    assert item.position == 1

    with pytest.raises(ValidationError):
        item.position = 2  # type: ignore[misc]

    with pytest.raises(ValidationError):
        _make_queue_item("", position=1)

    with pytest.raises(ValidationError):
        _make_queue_item("   ", position=1)

    with pytest.raises(ValidationError):
        _make_queue_item("trk-001", position=0)


def test_session_state_minimal_defaults_and_immutability() -> None:
    """Minimal SessionState uses UTC defaults, empty tuples, and stays immutable."""
    session = SessionState(session_id="  sess-001  ")

    assert session.session_id == "sess-001"
    assert session.created_at.tzinfo is UTC
    assert session.updated_at.tzinfo is UTC
    assert session.updated_at == session.created_at
    assert session.seed_genres == ()
    assert session.seed_moods == ()
    assert session.seed_track_ids == ()
    assert session.taste_vector is None
    assert session.played_track_ids == ()
    assert session.skipped_track_ids == ()
    assert session.feedback_history == ()
    assert session.upcoming_queue == ()

    with pytest.raises(ValidationError):
        session.session_id = "sess-other"  # type: ignore[misc]


def test_session_state_allows_played_and_skipped_overlap_and_valid_queue() -> None:
    """Tracks that entered playback and were then skipped may overlap across fields."""
    event = FeedbackEvent(
        track_id="trk-002",
        event_type=FeedbackType.SKIP,
        session_id="sess-001",
    )
    queue = (
        _make_queue_item("trk-003", position=1, final_score=0.9),
        _make_queue_item("trk-004", position=2, final_score=0.7),
    )

    session = SessionState(
        session_id="sess-001",
        seed_genres=("electronic",),
        seed_moods=("energetic",),
        seed_track_ids=("trk-001",),
        taste_vector=(0.6, 0.8),
        played_track_ids=("trk-001", "trk-002"),
        skipped_track_ids=("trk-002",),
        feedback_history=(event,),
        upcoming_queue=queue,
    )

    assert "trk-002" in session.played_track_ids
    assert "trk-002" in session.skipped_track_ids
    assert session.taste_vector == (0.6, 0.8)
    assert len(session.upcoming_queue) == 2


def test_session_state_utc_timestamp_validation_and_ordering() -> None:
    """Timestamps must be timezone-aware, normalized to UTC, and satisfy updated >= created."""
    ist = timezone(timedelta(hours=5, minutes=30))
    created_ist = datetime(2026, 12, 27, 8, 0, 0, tzinfo=ist)
    updated_ist = datetime(2026, 12, 27, 8, 15, 0, tzinfo=ist)

    session = SessionState(
        session_id="sess-utc",
        created_at=created_ist,
        updated_at=updated_ist,
    )
    assert session.created_at == datetime(2026, 12, 27, 2, 30, 0, tzinfo=UTC)
    assert session.updated_at == datetime(2026, 12, 27, 2, 45, 0, tzinfo=UTC)

    # Omitting updated_at when passing a future created_at aligns updated_at safely.
    future = datetime(2030, 1, 1, 0, 0, 0, tzinfo=UTC)
    future_session = SessionState(session_id="sess-future", created_at=future)
    assert future_session.updated_at == future

    # Naive timestamps must be rejected.
    naive = datetime(2026, 12, 27, 2, 30, 0)
    with pytest.raises(ValidationError, match="timezone-aware"):
        SessionState(session_id="sess-naive-c", created_at=naive)

    with pytest.raises(ValidationError, match="timezone-aware"):
        SessionState(session_id="sess-naive-u", created_at=created_ist, updated_at=naive)

    # updated_at < created_at must be rejected.
    with pytest.raises(ValidationError, match="updated_at"):
        SessionState(session_id="sess-order", created_at=updated_ist, updated_at=created_ist)


@pytest.mark.parametrize(
    "bad_vector",
    [
        (),
        (0.5, math.nan),
        (math.inf, 0.0),
        (-math.inf,),
    ],
)
def test_session_state_rejects_empty_or_non_finite_taste_vector(
    bad_vector: tuple[float, ...],
) -> None:
    """taste_vector must be None or a non-empty tuple of finite floats."""
    with pytest.raises(ValidationError):
        SessionState(session_id="sess-vec", taste_vector=bad_vector)


@pytest.mark.parametrize(
    "bad_queue",
    [
        # Duplicate track_id
        (_make_queue_item("trk-001", position=1), _make_queue_item("trk-001", position=2)),
        # Duplicate position
        (_make_queue_item("trk-001", position=1), _make_queue_item("trk-002", position=1)),
        # Non-contiguous gap (1, 3)
        (_make_queue_item("trk-001", position=1), _make_queue_item("trk-002", position=3)),
        # Does not start at 1
        (_make_queue_item("trk-001", position=2),),
        # Out-of-order positions (2, 1)
        (_make_queue_item("trk-001", position=2), _make_queue_item("trk-002", position=1)),
    ],
)
def test_session_state_rejects_invalid_upcoming_queue(bad_queue: tuple[QueueItem, ...]) -> None:
    """upcoming_queue must have unique track IDs and contiguous 1-based positions."""
    with pytest.raises(ValidationError):
        SessionState(session_id="sess-q", upcoming_queue=bad_queue)


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"session_id": ""},
        {"session_id": "   "},
        {"session_id": "sess-1", "seed_genres": ("",)},
        {"session_id": "sess-1", "seed_moods": ("   ",)},
        {"session_id": "sess-1", "seed_track_ids": ("",)},
        {"session_id": "sess-1", "played_track_ids": ("   ",)},
        {"session_id": "sess-1", "skipped_track_ids": ("",)},
    ],
)
def test_session_state_rejects_blank_identifiers_or_tags(
    bad_payload: dict[str, object],
) -> None:
    """Session IDs, seeds, and track ID tuples must reject blank/whitespace strings."""
    with pytest.raises(ValidationError):
        SessionState.model_validate(bad_payload)
