"""Unit tests for the deterministic synthetic music catalog generator."""

import random
from collections import Counter, defaultdict

import numpy as np
import pytest

from adaptive_music.catalog import CLUSTER_ARCHETYPES, generate_synthetic_catalog
from adaptive_music.domain.models import Track


def test_default_catalog_size_clusters_and_artists() -> None:
    """Default generation produces 200 balanced tracks across 8 clusters and 32 artists."""
    tracks = generate_synthetic_catalog()

    assert len(tracks) == 200
    assert all(isinstance(track, Track) for track in tracks)

    genre_counts = Counter(track.genre for track in tracks)
    mood_counts = Counter(track.mood for track in tracks)
    artists = {track.artist for track in tracks}

    assert len(genre_counts) == len(CLUSTER_ARCHETYPES) == 8
    assert len(mood_counts) == 8
    assert all(count == 25 for count in genre_counts.values())
    assert all(count == 25 for count in mood_counts.values())
    assert len(artists) == 32


def test_catalog_generation_is_deterministic_and_isolated_from_global_rng() -> None:
    """Same seed yields identical tracks without reading or mutating global RNG state."""
    random.seed(12345)
    state_before = random.getstate()
    first = generate_synthetic_catalog(count=200, seed=42)
    assert random.getstate() == state_before

    random.seed(9999)
    _ = [random.random() for _ in range(50)]
    second = generate_synthetic_catalog(count=200, seed=42)

    assert first == second


def test_different_seeds_produce_distinct_catalog_features() -> None:
    """Changing the seed produces distinct sampled track features and orderings."""
    catalog_a = generate_synthetic_catalog(count=40, seed=42)
    catalog_b = generate_synthetic_catalog(count=40, seed=101)

    assert [t.track_id for t in catalog_a] == [t.track_id for t in catalog_b]
    assert catalog_a != catalog_b


def test_track_ids_and_titles_are_unique() -> None:
    """Generated track IDs and titles should have zero duplicates."""
    tracks = generate_synthetic_catalog(count=200, seed=42)

    track_ids = [track.track_id for track in tracks]
    titles = [track.title for track in tracks]

    assert len(set(track_ids)) == 200
    assert track_ids[0] == "trk-001"
    assert track_ids[-1] == "trk-200"
    assert len(set(titles)) == 200


def test_custom_catalog_counts_and_invalid_count() -> None:
    """Custom counts work cleanly (including title cycling) and count < 1 fails."""
    single = generate_synthetic_catalog(count=1, seed=42)
    assert len(single) == 1

    large = generate_synthetic_catalog(count=400, seed=42)
    assert len(large) == 400
    assert len({track.track_id for track in large}) == 400
    assert len({track.title for track in large}) == 400

    with pytest.raises(ValueError, match="at least 1"):
        generate_synthetic_catalog(count=0)


def test_cluster_distributions_and_audio_correlations() -> None:
    """Verify realistic inter-cluster differences and measured feature correlations."""
    tracks = generate_synthetic_catalog(count=200, seed=42)

    by_genre: dict[str, list[Track]] = defaultdict(list)
    for track in tracks:
        by_genre[track.genre].append(track)

    def mean_attr(genre: str, attr: str) -> float:
        return float(np.mean([getattr(t.audio_features, attr) for t in by_genre[genre]]))

    assert mean_attr("electronic", "energy") > mean_attr("ambient", "energy")
    assert mean_attr("electronic", "tempo") > mean_attr("ambient", "tempo")
    assert mean_attr("ambient", "instrumentalness") > mean_attr("indie_folk", "instrumentalness")
    assert mean_attr("indie_folk", "acousticness") > mean_attr("electronic", "acousticness")
    assert mean_attr("hip_hop", "danceability") > mean_attr("ambient", "danceability")

    tempos = np.array([t.audio_features.tempo for t in tracks])
    energies = np.array([t.audio_features.energy for t in tracks])
    acousticnesses = np.array([t.audio_features.acousticness for t in tracks])

    tempo_energy_corr = float(np.corrcoef(tempos, energies)[0, 1])
    energy_acoustic_corr = float(np.corrcoef(energies, acousticnesses)[0, 1])

    assert tempo_energy_corr > 0.5
    assert energy_acoustic_corr < -0.5
