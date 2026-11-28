"""Unit tests for AdaptiveMusic typed configuration."""

import pytest
from pydantic import ValidationError

from adaptive_music.config import AdaptiveMusicSettings, get_settings


def test_default_settings_load_cleanly() -> None:
    """Default settings should load with valid Milestone 1 baseline values."""
    settings = get_settings()

    assert settings.app_name == "AdaptiveMusic"
    assert settings.catalog_size == 200
    assert settings.catalog_seed == 42
    assert settings.default_queue_size == 10
    assert settings.artist_cooldown_tracks == 3

    assert settings.feedback_weights.like > 0
    assert settings.feedback_weights.complete > 0
    assert settings.feedback_weights.early_skip < 0
    assert settings.feedback_weights.dislike < 0

    assert settings.scoring_weights.similarity_weight > 0
    assert settings.scoring_weights.exploration_weight >= 0
    assert settings.scoring_weights.diversity_penalty_weight >= 0

    assert 0.0 < settings.short_term_session.learning_rate <= 1.0


def test_environment_variable_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    """Top-level and nested settings should be overridable via env vars."""
    monkeypatch.setenv("ADAPTIVE_MUSIC_CATALOG_SIZE", "150")
    monkeypatch.setenv("ADAPTIVE_MUSIC_FEEDBACK_WEIGHTS__LIKE", "1.5")
    monkeypatch.setenv("ADAPTIVE_MUSIC_SCORING_WEIGHTS__EXPLORATION_WEIGHT", "0.25")
    monkeypatch.setenv("ADAPTIVE_MUSIC_SHORT_TERM_SESSION__LEARNING_RATE", "0.5")

    settings = get_settings()

    assert settings.catalog_size == 150
    assert settings.feedback_weights.like == pytest.approx(1.5)
    assert settings.scoring_weights.exploration_weight == pytest.approx(0.25)
    assert settings.short_term_session.learning_rate == pytest.approx(0.5)


def test_invalid_settings_raise_validation_error() -> None:
    """Out-of-bounds values should fail fast during configuration validation."""
    with pytest.raises(ValidationError):
        AdaptiveMusicSettings(catalog_size=50)

    with pytest.raises(ValidationError):
        AdaptiveMusicSettings(scoring_weights={"similarity_weight": -0.1})

    with pytest.raises(ValidationError):
        AdaptiveMusicSettings(feedback_weights={"early_skip": 0.5})

    with pytest.raises(ValidationError):
        AdaptiveMusicSettings(short_term_session={"learning_rate": 0.0})
