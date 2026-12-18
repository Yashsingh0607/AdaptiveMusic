"""Unit tests for FeedbackEvent schema and configurable weight resolution."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from adaptive_music.config import FeedbackWeightsConfig
from adaptive_music.domain import (
    FeedbackEvent,
    FeedbackType,
    resolve_feedback_weight,
)


@pytest.mark.parametrize(
    "raw_type",
    ["like", "skip", "replay", "completion"],
)
def test_feedback_event_accepts_every_supported_type(raw_type: str) -> None:
    """Every supported FeedbackType string should validate cleanly."""
    event = FeedbackEvent(track_id="  trk-001  ", event_type=raw_type)  # type: ignore[arg-type]

    assert event.track_id == "trk-001"
    assert event.event_type == FeedbackType(raw_type)
    assert event.timestamp.tzinfo is UTC
    assert event.session_id is None


def test_feedback_event_accepts_explicit_timestamp_and_session_id() -> None:
    """Explicit timestamp and session_id should be preserved and stripped."""
    ts = datetime(2026, 12, 19, 1, 30, 0, tzinfo=UTC)
    event = FeedbackEvent(
        track_id="trk-042",
        event_type=FeedbackType.REPLAY,
        timestamp=ts,
        session_id="  sess-123  ",
    )

    assert event.track_id == "trk-042"
    assert event.event_type is FeedbackType.REPLAY
    assert event.timestamp == ts
    assert event.session_id == "sess-123"


def test_feedback_event_defaults_to_utc_timestamp() -> None:
    """Omitting timestamp should populate a timezone-aware UTC datetime."""
    before = datetime.now(UTC)
    event = FeedbackEvent(track_id="trk-001", event_type=FeedbackType.LIKE)
    after = datetime.now(UTC)

    assert event.timestamp.tzinfo is UTC
    assert event.timestamp.utcoffset() == timedelta(0)
    assert before <= event.timestamp <= after


def test_feedback_event_rejects_naive_timestamp() -> None:
    """Naive datetimes without timezone info must fail validation."""
    naive_ts = datetime(2026, 12, 19, 1, 30, 0)

    with pytest.raises(ValidationError, match="timezone-aware"):
        FeedbackEvent(track_id="trk-001", event_type=FeedbackType.LIKE, timestamp=naive_ts)


def test_feedback_event_converts_non_utc_aware_timestamp_to_utc() -> None:
    """Non-UTC timezone-aware datetimes should be normalized to UTC."""
    ist = timezone(timedelta(hours=5, minutes=30))
    aware_ts = datetime(2026, 12, 19, 7, 0, 0, tzinfo=ist)

    event = FeedbackEvent(
        track_id="trk-001", event_type=FeedbackType.COMPLETION, timestamp=aware_ts
    )

    assert event.timestamp.tzinfo is UTC
    assert event.timestamp == datetime(2026, 12, 19, 1, 30, 0, tzinfo=UTC)


def test_feedback_event_is_immutable() -> None:
    """FeedbackEvent instances should be frozen."""
    event = FeedbackEvent(track_id="trk-001", event_type=FeedbackType.LIKE)

    with pytest.raises(ValidationError):
        event.event_type = FeedbackType.SKIP  # type: ignore[misc]


@pytest.mark.parametrize("missing_field", ["track_id", "event_type"])
def test_feedback_event_rejects_missing_required_fields(missing_field: str) -> None:
    """Missing track_id or event_type must fail validation."""
    payload = {"track_id": "trk-001", "event_type": "like"}
    del payload[missing_field]

    with pytest.raises(ValidationError):
        FeedbackEvent.model_validate(payload)


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"track_id": "", "event_type": "like"},
        {"track_id": "   ", "event_type": "like"},
        {"track_id": "trk-001", "event_type": "thumbs_down"},
        {"track_id": "trk-001", "event_type": ""},
        {"track_id": "trk-001", "event_type": "like", "session_id": ""},
        {"track_id": "trk-001", "event_type": "like", "session_id": "   "},
        {"track_id": "trk-001", "event_type": "like", "timestamp": "not-a-timestamp"},
    ],
)
def test_feedback_event_rejects_invalid_values(bad_payload: dict[str, object]) -> None:
    """Blank IDs, unsupported event types, and bad timestamps must raise ValidationError."""
    with pytest.raises(ValidationError):
        FeedbackEvent.model_validate(bad_payload)


def test_default_weight_resolution_signs_and_ordering() -> None:
    """Default weights should make positive signals > 0 and skip < 0."""
    like_w = resolve_feedback_weight(FeedbackEvent(track_id="t1", event_type=FeedbackType.LIKE))
    replay_w = resolve_feedback_weight(FeedbackEvent(track_id="t1", event_type=FeedbackType.REPLAY))
    completion_w = resolve_feedback_weight(
        FeedbackEvent(track_id="t1", event_type=FeedbackType.COMPLETION)
    )
    skip_w = resolve_feedback_weight(FeedbackEvent(track_id="t1", event_type=FeedbackType.SKIP))

    assert like_w == pytest.approx(1.0)
    assert replay_w == pytest.approx(0.8)
    assert completion_w == pytest.approx(0.6)
    assert skip_w == pytest.approx(-0.5)
    assert like_w > replay_w > completion_w > 0.0 > skip_w


def test_weight_resolution_accepts_enum_and_custom_config() -> None:
    """Resolver uses injected FeedbackWeightsConfig instead of hardcoded constants."""
    custom = FeedbackWeightsConfig(like=1.8, replay=1.2, completion=0.4, skip=-0.9)

    assert resolve_feedback_weight(FeedbackType.LIKE, weights=custom) == pytest.approx(1.8)
    assert resolve_feedback_weight(FeedbackType.REPLAY, weights=custom) == pytest.approx(1.2)
    assert resolve_feedback_weight(FeedbackType.COMPLETION, weights=custom) == pytest.approx(0.4)
    assert resolve_feedback_weight(FeedbackType.SKIP, weights=custom) == pytest.approx(-0.9)


def test_weight_resolution_uses_central_env_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Default resolver should honor centralized ADAPTIVE_MUSIC_FEEDBACK_WEIGHTS__ overrides."""
    monkeypatch.setenv("ADAPTIVE_MUSIC_FEEDBACK_WEIGHTS__LIKE", "1.4")
    monkeypatch.setenv("ADAPTIVE_MUSIC_FEEDBACK_WEIGHTS__SKIP", "-0.75")

    assert resolve_feedback_weight(FeedbackType.LIKE) == pytest.approx(1.4)
    assert resolve_feedback_weight(FeedbackType.SKIP) == pytest.approx(-0.75)


@pytest.mark.parametrize("unsupported", ["like", "unknown", None, 123])
def test_weight_resolution_rejects_unsupported_event_types(unsupported: object) -> None:
    """Unsupported or raw unvalidated event types must raise ValueError."""
    with pytest.raises(ValueError, match="Unsupported feedback event type"):
        resolve_feedback_weight(unsupported)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "bad_weights",
    [
        {"like": 0.0},
        {"like": -0.2},
        {"like": 2.1},
        {"replay": 0.0},
        {"completion": 0.0},
        {"skip": 0.0},
        {"skip": 0.3},
        {"skip": -2.1},
    ],
)
def test_feedback_weights_config_enforces_sign_and_range_bounds(
    bad_weights: dict[str, float],
) -> None:
    """Positive event weights must stay > 0 and skip weight must stay < 0 within bounds."""
    with pytest.raises(ValidationError):
        FeedbackWeightsConfig(**bad_weights)
