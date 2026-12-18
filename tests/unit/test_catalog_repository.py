"""Unit tests for the in-memory TrackCatalog repository."""

import pytest
from pydantic import ValidationError

from adaptive_music.catalog import TrackCatalog, generate_synthetic_catalog
from adaptive_music.domain.models import AudioFeatures, Track


def _make_track(
    track_id: str,
    *,
    genre: str = "electronic",
    mood: str = "energetic",
    title: str = "Sample Track",
    artist: str = "Sample Artist",
) -> Track:
    return Track(
        track_id=track_id,
        title=title,
        artist=artist,
        genre=genre,
        mood=mood,
        duration_seconds=180.0,
        audio_features=AudioFeatures(
            tempo=120.0,
            energy=0.7,
            valence=0.6,
            danceability=0.75,
            acousticness=0.15,
            instrumentalness=0.2,
        ),
    )


def test_empty_catalog_behavior() -> None:
    """Empty catalog has length 0 and returns None or empty tuples on queries."""
    catalog = TrackCatalog()

    assert len(catalog) == 0
    assert catalog.get("trk-001") is None
    assert catalog.get_all() == ()
    assert catalog.get_by_genre("electronic") == ()
    assert catalog.get_by_mood("energetic") == ()


def test_initialization_lookup_and_length_with_multiple_tracks() -> None:
    """Catalog stores multiple tracks, supports ID lookup, and reports length."""
    t1 = _make_track("trk-001", genre="electronic", mood="energetic")
    t2 = _make_track("trk-002", genre="ambient", mood="calm")
    t3 = _make_track("trk-003", genre="lofi", mood="chill")

    catalog = TrackCatalog([t1, t2, t3])

    assert len(catalog) == 3
    assert catalog.get("trk-001") == t1
    assert catalog.get("trk-002") == t2
    assert catalog.get("trk-003") == t3
    assert catalog.get("trk-missing") is None


def test_insertion_order_is_preserved() -> None:
    """get_all returns a tuple preserving the exact insertion order."""
    tracks = [
        _make_track("trk-010"),
        _make_track("trk-002"),
        _make_track("trk-099"),
        _make_track("trk-001"),
    ]
    catalog = TrackCatalog(tracks)

    all_tracks = catalog.get_all()
    assert isinstance(all_tracks, tuple)
    assert [t.track_id for t in all_tracks] == ["trk-010", "trk-002", "trk-099", "trk-001"]


def test_genre_and_mood_filtering() -> None:
    """Filtering by genre and mood returns matching tuples in insertion order."""
    tracks = generate_synthetic_catalog(count=24, seed=42)
    catalog = TrackCatalog(tracks)

    electronic_tracks = catalog.get_by_genre("electronic")
    calm_tracks = catalog.get_by_mood("calm")

    assert isinstance(electronic_tracks, tuple)
    assert isinstance(calm_tracks, tuple)
    assert len(electronic_tracks) == 3
    assert len(calm_tracks) == 3
    assert all(t.genre == "electronic" for t in electronic_tracks)
    assert all(t.mood == "calm" for t in calm_tracks)

    # Case- and whitespace-insensitive matching, plus empty/missing inputs.
    assert catalog.get_by_genre("  Electronic  ") == electronic_tracks
    assert catalog.get_by_mood("  CALM ") == calm_tracks
    assert catalog.get_by_genre("nonexistent") == ()
    assert catalog.get_by_mood("") == ()


def test_duplicate_track_id_raises_value_error() -> None:
    """Initializing with duplicate track IDs must fail with a clear ValueError."""
    t1 = _make_track("trk-dup", title="First")
    t2 = _make_track("trk-dup", title="Second")

    with pytest.raises(ValueError, match="trk-dup"):
        TrackCatalog([t1, t2])


def test_generator_input_is_supported() -> None:
    """Catalog accepts one-shot generators and exhausts them cleanly."""
    generator = (track for track in generate_synthetic_catalog(count=16, seed=42))
    catalog = TrackCatalog(generator)

    assert len(catalog) == 16
    assert len(catalog.get_all()) == 16
    assert catalog.get("trk-001") is not None


def test_returned_collections_cannot_mutate_repository_state() -> None:
    """Callers cannot alter repository state via returned tuples, tracks, or input lists."""
    source_list = [_make_track("trk-001"), _make_track("trk-002")]
    catalog = TrackCatalog(source_list)

    # Mutating the caller's original list does not affect the repository.
    source_list.append(_make_track("trk-003"))
    assert len(catalog) == 2

    all_tracks = catalog.get_all()
    by_genre = catalog.get_by_genre("electronic")
    by_mood = catalog.get_by_mood("energetic")

    assert isinstance(all_tracks, tuple)
    assert isinstance(by_genre, tuple)
    assert isinstance(by_mood, tuple)

    with pytest.raises(TypeError):
        all_tracks[0] = _make_track("trk-999")  # type: ignore[index]

    with pytest.raises(ValidationError):
        all_tracks[0].title = "Hacked"  # type: ignore[misc]
