"""Unit tests for AudioFeatures and Track domain models."""

import math

import pytest
from pydantic import ValidationError

from adaptive_music.domain import AudioFeatures, Track


def _valid_audio_features() -> dict[str, float]:
    return {
        "tempo": 118.0,
        "energy": 0.72,
        "valence": 0.64,
        "danceability": 0.78,
        "acousticness": 0.12,
        "instrumentalness": 0.05,
    }


def _valid_track_payload() -> dict[str, object]:
    return {
        "track_id": "trk-001",
        "title": "Midnight Pulse",
        "artist": "Neon Drift",
        "genre": "electronic",
        "mood": "energetic",
        "duration_seconds": 214.5,
        "audio_features": _valid_audio_features(),
    }


def test_audio_features_accepts_valid_boundary_values() -> None:
    """Exact boundary values for tempo and [0.0, 1.0] attributes should pass."""
    low = AudioFeatures(
        tempo=40.0,
        energy=0.0,
        valence=0.0,
        danceability=0.0,
        acousticness=0.0,
        instrumentalness=0.0,
    )
    high = AudioFeatures(
        tempo=220.0,
        energy=1.0,
        valence=1.0,
        danceability=1.0,
        acousticness=1.0,
        instrumentalness=1.0,
    )

    assert low.tempo == 40.0
    assert high.tempo == 220.0
    assert high.energy == 1.0


def test_track_constructs_and_strips_metadata_whitespace() -> None:
    """Valid Track payload should construct cleanly and normalize whitespace."""
    payload = _valid_track_payload()
    payload["title"] = "  Midnight Pulse  "
    payload["artist"] = "  Neon Drift  "

    track = Track.model_validate(payload)

    assert track.track_id == "trk-001"
    assert track.title == "Midnight Pulse"
    assert track.artist == "Neon Drift"
    assert track.duration_seconds == pytest.approx(214.5)
    assert track.audio_features.tempo == pytest.approx(118.0)


def test_domain_models_are_immutable() -> None:
    """Tracks and AudioFeatures should be frozen to prevent accidental mutation."""
    track = Track.model_validate(_valid_track_payload())

    with pytest.raises(ValidationError):
        track.title = "Mutated Title"  # type: ignore[misc]

    with pytest.raises(ValidationError):
        track.audio_features.energy = 0.1  # type: ignore[misc]


@pytest.mark.parametrize(
    ("field_name", "bad_value"),
    [
        ("tempo", 39.9),
        ("tempo", 220.1),
        ("tempo", 0.0),
        ("tempo", -120.0),
        ("tempo", math.nan),
        ("tempo", math.inf),
        ("energy", -0.01),
        ("energy", 1.01),
        ("energy", math.nan),
        ("valence", -0.5),
        ("valence", 1.2),
        ("danceability", -0.1),
        ("danceability", 1.5),
        ("acousticness", -0.001),
        ("acousticness", 2.0),
        ("instrumentalness", -1.0),
        ("instrumentalness", 1.0001),
        ("instrumentalness", math.inf),
    ],
)
def test_audio_features_rejects_out_of_range_or_non_finite_values(
    field_name: str, bad_value: float
) -> None:
    """Out-of-bounds or non-finite audio attributes must raise ValidationError."""
    payload = _valid_audio_features()
    payload[field_name] = bad_value

    with pytest.raises(ValidationError):
        AudioFeatures.model_validate(payload)


@pytest.mark.parametrize("bad_duration", [0.0, -1.0, -180.5, math.nan, math.inf])
def test_track_rejects_non_positive_or_non_finite_duration(bad_duration: float) -> None:
    """duration_seconds must be strictly greater than zero and finite."""
    payload = _valid_track_payload()
    payload["duration_seconds"] = bad_duration

    with pytest.raises(ValidationError):
        Track.model_validate(payload)


@pytest.mark.parametrize("field_name", ["track_id", "title", "artist", "genre", "mood"])
@pytest.mark.parametrize("bad_text", ["", "   "])
def test_track_rejects_empty_or_whitespace_metadata(field_name: str, bad_text: str) -> None:
    """Required string fields must not be empty or whitespace-only."""
    payload = _valid_track_payload()
    payload[field_name] = bad_text

    with pytest.raises(ValidationError):
        Track.model_validate(payload)


@pytest.mark.parametrize(
    "missing_field",
    [
        "track_id",
        "title",
        "artist",
        "genre",
        "mood",
        "duration_seconds",
        "audio_features",
    ],
)
def test_track_rejects_missing_required_fields(missing_field: str) -> None:
    """Missing any required Track field should raise ValidationError."""
    payload = _valid_track_payload()
    del payload[missing_field]

    with pytest.raises(ValidationError):
        Track.model_validate(payload)
