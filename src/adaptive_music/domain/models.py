"""Core domain models for AdaptiveMusic.

Day 2 implements the foundational immutable track contracts: ``AudioFeatures``
and ``Track``. Additional domain models (feedback events, session state, and
queue entries) will be added on their scheduled roadmap days.
"""

from pydantic import BaseModel, ConfigDict, Field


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
