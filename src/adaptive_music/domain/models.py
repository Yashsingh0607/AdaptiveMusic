"""Core domain models for AdaptiveMusic.

Day 2 implements the foundational immutable track contracts: ``AudioFeatures``
and ``Track``. Day 5 adds ``FeedbackType`` and ``FeedbackEvent``. Day 6 adds
``ScoreBreakdown``, ``QueueItem``, and short-term ``SessionState``.
"""

import math
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

NonEmptyId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
NonEmptyTag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


def _ensure_utc_timestamp(value: datetime) -> datetime:
    """Require timezone-aware timestamps and normalize them to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware.")
    return value.astimezone(UTC)


class AudioFeatures(BaseModel):
    """Musical and acoustic characteristics of a track.

    Continuous perceptual features are normalized to ``[0.0, 1.0]``, while
    ``tempo`` is stored in beats per minute (BPM) and scaled during feature
    vectorization.
    """

    model_config = ConfigDict(frozen=True)

    tempo: float = Field(
        ge=40.0,
        le=220.0,
        allow_inf_nan=False,
        description="Track tempo in beats per minute (BPM).",
    )
    energy: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Perceptual intensity and activity in [0.0, 1.0].",
    )
    valence: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Musical positiveness/cheerfulness in [0.0, 1.0].",
    )
    danceability: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Rhythmic suitability for dancing in [0.0, 1.0].",
    )
    acousticness: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Confidence that the track is acoustic in [0.0, 1.0].",
    )
    instrumentalness: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Likelihood the track contains no vocals in [0.0, 1.0].",
    )


class Track(BaseModel):
    """Immutable catalog track metadata paired with validated audio features."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    track_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field(min_length=1, max_length=120)
    genre: str = Field(min_length=1, max_length=60)
    mood: str = Field(min_length=1, max_length=60)
    duration_seconds: float = Field(
        gt=0.0,
        allow_inf_nan=False,
        description="Track playback duration in seconds (> 0).",
    )
    audio_features: AudioFeatures


class FeedbackType(StrEnum):
    """Supported listener feedback actions on a track."""

    LIKE = "like"
    SKIP = "skip"
    REPLAY = "replay"
    COMPLETION = "completion"


class FeedbackEvent(BaseModel):
    """Immutable record describing a listener's feedback action on a track."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    track_id: str = Field(min_length=1, max_length=64)
    event_type: FeedbackType
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp when the feedback event occurred.",
    )
    session_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Optional session identifier associated with the event.",
    )

    @field_validator("timestamp")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and normalize them to UTC."""
        return _ensure_utc_timestamp(value)


class ScoreBreakdown(BaseModel):
    """Separately measurable ranking contributions for a recommended track.

    Kept intentionally independent of ``ScoringWeightsConfig`` so domain score
    snapshots do not hardcode or enforce weighting formulas.
    """

    model_config = ConfigDict(frozen=True)

    similarity: float = Field(
        ge=-1.0,
        le=1.0,
        allow_inf_nan=False,
        description="Cosine similarity to the short-term session taste vector in [-1.0, 1.0].",
    )
    exploration: float = Field(
        default=0.0,
        ge=0.0,
        allow_inf_nan=False,
        description="Non-negative exploration bonus before config weighting.",
    )
    diversity_penalty: float = Field(
        default=0.0,
        ge=0.0,
        allow_inf_nan=False,
        description="Non-negative intra-list diversity penalty magnitude.",
    )
    final_score: float = Field(
        allow_inf_nan=False,
        description="Net ranking score used to order the upcoming queue.",
    )


class QueueItem(BaseModel):
    """Immutable entry representing one ranked track in an upcoming queue."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    track_id: NonEmptyId
    position: int = Field(ge=1, description="1-based slot index in the upcoming queue.")
    score_breakdown: ScoreBreakdown


class SessionState(BaseModel):
    """Immutable snapshot of a short-term listening session.

    Milestone 1 models only short-term session state, kept strictly separate
    from any future long-term user taste profile.

    Because this model is frozen, future ``SessionStore`` updates must construct
    validated new ``SessionState`` snapshots (e.g., via ``model_validate``)
    rather than calling ``model_copy(update=...)`` without validation.
    """

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    session_id: NonEmptyId
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp when the session was created.",
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp of the latest validated session update.",
    )
    seed_genres: tuple[NonEmptyTag, ...] = Field(default=())
    seed_moods: tuple[NonEmptyTag, ...] = Field(default=())
    seed_track_ids: tuple[NonEmptyId, ...] = Field(default=())
    taste_vector: tuple[float, ...] | None = Field(
        default=None,
        description="Current normalized short-term session preference vector, if initialized.",
    )
    played_track_ids: tuple[NonEmptyId, ...] = Field(
        default=(),
        description="Tracks that entered playback during this session (may overlap skips).",
    )
    skipped_track_ids: tuple[NonEmptyId, ...] = Field(
        default=(),
        description="Tracks explicitly skipped during this session (may overlap played tracks).",
    )
    feedback_history: tuple[FeedbackEvent, ...] = Field(default=())
    upcoming_queue: tuple[QueueItem, ...] = Field(default=())

    @model_validator(mode="before")
    @classmethod
    def _default_timestamps(cls, data: Any) -> Any:
        """Align omitted updated_at with created_at on fresh session construction."""
        if not isinstance(data, dict):
            return data
        copied = dict(data)
        if "created_at" not in copied and "updated_at" not in copied:
            now = datetime.now(UTC)
            copied["created_at"] = now
            copied["updated_at"] = now
        elif "created_at" in copied and "updated_at" not in copied:
            copied["updated_at"] = copied["created_at"]
        return copied

    @field_validator("created_at", "updated_at")
    @classmethod
    def _validate_session_timestamps(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and normalize them to UTC."""
        return _ensure_utc_timestamp(value)

    @field_validator("taste_vector")
    @classmethod
    def _validate_taste_vector(cls, value: tuple[float, ...] | None) -> tuple[float, ...] | None:
        """Ensure provided taste_vector is non-empty and contains only finite numbers."""
        if value is None:
            return None
        if len(value) == 0:
            raise ValueError("taste_vector must not be empty when provided.")
        if not all(math.isfinite(item) for item in value):
            raise ValueError("taste_vector must contain only finite numbers.")
        return value

    @field_validator("upcoming_queue")
    @classmethod
    def _validate_upcoming_queue(cls, value: tuple[QueueItem, ...]) -> tuple[QueueItem, ...]:
        """Enforce unique track IDs, unique positions, and contiguous 1-based positions."""
        track_ids = [item.track_id for item in value]
        if len(set(track_ids)) != len(track_ids):
            raise ValueError("upcoming_queue must not contain duplicate track_ids.")

        positions = [item.position for item in value]
        if len(set(positions)) != len(positions):
            raise ValueError("upcoming_queue must not contain duplicate positions.")

        if positions != list(range(1, len(value) + 1)):
            raise ValueError("upcoming_queue positions must be contiguous 1-based integers.")

        return value

    @model_validator(mode="after")
    def _validate_timestamp_order(self) -> "SessionState":
        """Ensure updated_at never precedes created_at."""
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must be greater than or equal to created_at.")
        return self
