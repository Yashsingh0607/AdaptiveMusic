"""Typed configuration for AdaptiveMusic.

Settings are grouped by responsibility so each part of the recommendation
pipeline (feedback weighting, short-term taste updates, scoring, and queue rules)
can be tuned and tested independently.
"""

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FeedbackWeightsConfig(BaseModel):
    """Configurable weights for listener feedback events.

    Positive values pull the short-term session taste vector toward a track's
    features; negative values push it away. Completion thresholds are included
    so future milestones can scale update strength by listening duration and
    completion percentage without changing the configuration contract.
    """

    like: float = Field(default=1.0, ge=0.0, le=2.0)
    complete: float = Field(default=0.6, ge=0.0, le=2.0)
    neutral_skip: float = Field(default=-0.15, ge=-2.0, le=0.0)
    early_skip: float = Field(default=-0.65, ge=-2.0, le=0.0)
    dislike: float = Field(default=-1.0, ge=-2.0, le=0.0)

    early_skip_completion_threshold: float = Field(default=0.30, gt=0.0, lt=1.0)
    complete_completion_threshold: float = Field(default=0.85, gt=0.0, le=1.0)


class ScoringWeightsConfig(BaseModel):
    """Weights for the three separately measurable ranking components.

    Keeping similarity, exploration, and diversity separate allows the engine
    to explain each track's final rank as:
        final_score = (similarity_weight * similarity)
                    + (exploration_weight * exploration)
                    - (diversity_penalty_weight * diversity_penalty)
    """

    similarity_weight: float = Field(default=1.0, ge=0.0)
    exploration_weight: float = Field(default=0.15, ge=0.0)
    diversity_penalty_weight: float = Field(default=0.35, ge=0.0)


class ShortTermSessionConfig(BaseModel):
    """Controls how rapidly short-term session preferences adapt.

    Milestone 1 tracks only short-term session state. Long-term user taste
    profiles will be introduced separately in a later milestone and blended
    explicitly rather than mixed into session updates.
    """

    learning_rate: float = Field(default=0.35, gt=0.0, le=1.0)
    history_decay: float = Field(default=0.90, gt=0.0, le=1.0)
    seed_anchor_weight: float = Field(default=0.15, ge=0.0, le=1.0)


class AdaptiveMusicSettings(BaseSettings):
    """Top-level application settings loaded from defaults or environment vars."""

    model_config = SettingsConfigDict(
        env_prefix="ADAPTIVE_MUSIC_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app_name: str = "AdaptiveMusic"
    catalog_size: int = Field(default=200, ge=100, le=300)
    catalog_seed: int = Field(default=42, ge=0)
    default_queue_size: int = Field(default=10, ge=1, le=50)
    artist_cooldown_tracks: int = Field(default=3, ge=0, le=20)

    feedback_weights: FeedbackWeightsConfig = Field(default_factory=FeedbackWeightsConfig)
    scoring_weights: ScoringWeightsConfig = Field(default_factory=ScoringWeightsConfig)
    short_term_session: ShortTermSessionConfig = Field(default_factory=ShortTermSessionConfig)


def get_settings() -> AdaptiveMusicSettings:
    """Create a fresh settings instance from defaults and environment variables."""
    return AdaptiveMusicSettings()
