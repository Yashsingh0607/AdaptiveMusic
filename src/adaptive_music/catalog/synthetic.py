"""Deterministic synthetic music catalog generator.

Day 3 creates a reproducible 200-track catalog spanning eight genre/mood
archetypes so later stages (catalog lookup, feature vectorization, queue
ranking, and unbiased simulation) operate on realistic, inspectable data
without requiring external downloads.
"""

import random
from dataclasses import dataclass

from adaptive_music.domain.models import AudioFeatures, Track


@dataclass(frozen=True)
class ClusterArchetype:
    """Blueprint defining musical tendencies for one genre/mood cluster."""

    genre: str
    mood: str
    artists: tuple[str, ...]
    title_prefixes: tuple[str, ...]
    title_nouns: tuple[str, ...]
    tempo_mean: float
    tempo_std: float
    energy_mean: float
    energy_std: float
    valence_mean: float
    valence_std: float
    danceability_mean: float
    danceability_std: float
    acousticness_mean: float
    acousticness_std: float
    instrumentalness_mean: float
    instrumentalness_std: float
    duration_min: float
    duration_max: float


CLUSTER_ARCHETYPES: tuple[ClusterArchetype, ...] = (
    ClusterArchetype(
        genre="electronic",
        mood="energetic",
        artists=("Neon Drift", "Pulse Vector", "Kinetix", "Circuit Bloom"),
        title_prefixes=("Midnight", "Electric", "Hyper", "Solar", "Velocity", "Prism"),
        title_nouns=("Pulse", "Horizon", "Current", "Surge", "Overdrive", "Signal"),
        tempo_mean=128.0,
        tempo_std=6.0,
        energy_mean=0.84,
        energy_std=0.07,
        valence_mean=0.68,
        valence_std=0.10,
        danceability_mean=0.81,
        danceability_std=0.07,
        acousticness_mean=0.08,
        acousticness_std=0.05,
        instrumentalness_mean=0.38,
        instrumentalness_std=0.18,
        duration_min=185.0,
        duration_max=275.0,
    ),
    ClusterArchetype(
        genre="ambient",
        mood="calm",
        artists=("Stillwater", "Pale Horizon", "Aether Loom", "North Glass"),
        title_prefixes=("Silent", "Floating", "Distant", "Glass", "Velvet", "Quiet"),
        title_nouns=("Tide", "Mist", "Canopy", "Drift", "Skyline", "Echo"),
        tempo_mean=70.0,
        tempo_std=7.0,
        energy_mean=0.19,
        energy_std=0.07,
        valence_mean=0.38,
        valence_std=0.11,
        danceability_mean=0.22,
        danceability_std=0.08,
        acousticness_mean=0.66,
        acousticness_std=0.12,
        instrumentalness_mean=0.89,
        instrumentalness_std=0.07,
        duration_min=220.0,
        duration_max=360.0,
    ),
    ClusterArchetype(
        genre="lofi",
        mood="chill",
        artists=("Tape Dust", "Rainy Porch", "Paper Lantern", "Warm Vinyl"),
        title_prefixes=("Coffee", "Rainy", "Dusty", "Late", "Amber", "Window"),
        title_nouns=("Beats", "Notes", "Sidewalk", "Loops", "Hours", "Sketch"),
        tempo_mean=83.0,
        tempo_std=6.0,
        energy_mean=0.38,
        energy_std=0.08,
        valence_mean=0.52,
        valence_std=0.10,
        danceability_mean=0.58,
        danceability_std=0.08,
        acousticness_mean=0.56,
        acousticness_std=0.11,
        instrumentalness_mean=0.79,
        instrumentalness_std=0.10,
        duration_min=130.0,
        duration_max=205.0,
    ),
    ClusterArchetype(
        genre="indie_folk",
        mood="melancholic",
        artists=("Cedar & Pine", "Maren Cole", "Hollow Creek", "Rowan Vale"),
        title_prefixes=("Autumn", "Faded", "Wooden", "Cold", "Silver", "Broken"),
        title_nouns=("Letters", "Porch", "Harbor", "Trail", "Lantern", "River"),
        tempo_mean=96.0,
        tempo_std=9.0,
        energy_mean=0.41,
        energy_std=0.09,
        valence_mean=0.33,
        valence_std=0.10,
        danceability_mean=0.45,
        danceability_std=0.08,
        acousticness_mean=0.83,
        acousticness_std=0.08,
        instrumentalness_mean=0.12,
        instrumentalness_std=0.08,
        duration_min=175.0,
        duration_max=265.0,
    ),
    ClusterArchetype(
        genre="synthwave",
        mood="nostalgic",
        artists=("Chrome Sunset", "VHS Dreams", "Arcade Night", "Laser Coast"),
        title_prefixes=("Retro", "Neon", "Sunset", "Analog", "Starlight", "Outrun"),
        title_nouns=("Highway", "Mirage", "Cassette", "Sky", "Memory", "Drive"),
        tempo_mean=112.0,
        tempo_std=7.0,
        energy_mean=0.71,
        energy_std=0.08,
        valence_mean=0.56,
        valence_std=0.10,
        danceability_mean=0.70,
        danceability_std=0.07,
        acousticness_mean=0.11,
        acousticness_std=0.05,
        instrumentalness_mean=0.54,
        instrumentalness_std=0.16,
        duration_min=190.0,
        duration_max=270.0,
    ),
    ClusterArchetype(
        genre="jazz",
        mood="warm",
        artists=("Blue Note Trio", "Satin Brass", "Velvet Quartet", "Miles Avenue"),
        title_prefixes=("Smoky", "Golden", "Evening", "Blue", "Smooth", "Soft"),
        title_nouns=("Quarter", "Waltz", "Lounge", "Breeze", "Prelude", "Session"),
        tempo_mean=100.0,
        tempo_std=12.0,
        energy_mean=0.46,
        energy_std=0.09,
        valence_mean=0.63,
        valence_std=0.10,
        danceability_mean=0.56,
        danceability_std=0.09,
        acousticness_mean=0.76,
        acousticness_std=0.09,
        instrumentalness_mean=0.67,
        instrumentalness_std=0.15,
        duration_min=200.0,
        duration_max=320.0,
    ),
    ClusterArchetype(
        genre="alt_rock",
        mood="intense",
        artists=("Static Quarry", "Glass Riot", "Redline Harbor", "Iron Signal"),
        title_prefixes=("Crashing", "Restless", "Burning", "Wire", "Wild", "Shattered"),
        title_nouns=("Anthem", "Static", "Bridge", "Spark", "Gravity", "Noise"),
        tempo_mean=132.0,
        tempo_std=10.0,
        energy_mean=0.85,
        energy_std=0.07,
        valence_mean=0.43,
        valence_std=0.11,
        danceability_mean=0.52,
        danceability_std=0.08,
        acousticness_mean=0.15,
        acousticness_std=0.07,
        instrumentalness_mean=0.14,
        instrumentalness_std=0.10,
        duration_min=175.0,
        duration_max=255.0,
    ),
    ClusterArchetype(
        genre="hip_hop",
        mood="confident",
        artists=("Crown Alley", "Metro Poet", "Gold Standard", "Bassline Crew"),
        title_prefixes=("City", "Crown", "Night", "Bold", "Street", "Heavy"),
        title_nouns=("Flow", "Cadence", "Spotlight", "Motion", "Steps", "Echoes"),
        tempo_mean=96.0,
        tempo_std=6.0,
        energy_mean=0.69,
        energy_std=0.08,
        valence_mean=0.58,
        valence_std=0.10,
        danceability_mean=0.84,
        danceability_std=0.06,
        acousticness_mean=0.18,
        acousticness_std=0.08,
        instrumentalness_mean=0.08,
        instrumentalness_std=0.06,
        duration_min=160.0,
        duration_max=235.0,
    ),
)


def _clamp(value: float, low: float, high: float) -> float:
    """Restrict a sampled numeric value to inclusive bounds."""
    return max(low, min(high, value))


def _sample_audio_features(rng: random.Random, archetype: ClusterArchetype) -> AudioFeatures:
    """Sample correlated audio features around a cluster archetype.

    A shared latent intensity factor couples energy, tempo, and (inversely)
    acousticness, while a shared groove factor gently couples danceability
    and valence inside each cluster.
    """
    latent_intensity = rng.gauss(0.0, 1.0)
    latent_groove = rng.gauss(0.0, 1.0)

    tempo = _clamp(
        archetype.tempo_mean + rng.gauss(0.0, archetype.tempo_std) + 4.0 * latent_intensity,
        40.0,
        220.0,
    )
    energy = _clamp(
        archetype.energy_mean + rng.gauss(0.0, archetype.energy_std) + 0.04 * latent_intensity,
        0.0,
        1.0,
    )
    valence = _clamp(
        archetype.valence_mean + rng.gauss(0.0, archetype.valence_std) + 0.03 * latent_groove,
        0.0,
        1.0,
    )
    danceability = _clamp(
        archetype.danceability_mean
        + rng.gauss(0.0, archetype.danceability_std)
        + 0.04 * latent_groove,
        0.0,
        1.0,
    )
    acousticness = _clamp(
        archetype.acousticness_mean
        + rng.gauss(0.0, archetype.acousticness_std)
        - 0.04 * latent_intensity,
        0.0,
        1.0,
    )
    instrumentalness = _clamp(
        archetype.instrumentalness_mean + rng.gauss(0.0, archetype.instrumentalness_std),
        0.0,
        1.0,
    )

    return AudioFeatures(
        tempo=round(tempo, 2),
        energy=round(energy, 4),
        valence=round(valence, 4),
        danceability=round(danceability, 4),
        acousticness=round(acousticness, 4),
        instrumentalness=round(instrumentalness, 4),
    )


def _build_title_pool(rng: random.Random, archetype: ClusterArchetype) -> list[str]:
    """Build and deterministically shuffle unique candidate titles for a cluster."""
    titles = [
        f"{prefix} {noun}" for prefix in archetype.title_prefixes for noun in archetype.title_nouns
    ]
    rng.shuffle(titles)
    return titles


def generate_synthetic_catalog(count: int = 200, seed: int = 42) -> list[Track]:
    """Generate a deterministic list of synthetic tracks across 8 genre/mood clusters.

    Uses an isolated ``random.Random(seed)`` instance so catalog generation
    never depends on or mutates Python's global PRNG state.
    """
    if count < 1:
        raise ValueError("Catalog count must be at least 1.")

    rng = random.Random(seed)
    num_clusters = len(CLUSTER_ARCHETYPES)
    title_pools = [_build_title_pool(rng, archetype) for archetype in CLUSTER_ARCHETYPES]
    width = max(3, len(str(count)))

    tracks: list[Track] = []
    for index in range(count):
        cluster_idx = index % num_clusters
        cluster_slot = index // num_clusters
        archetype = CLUSTER_ARCHETYPES[cluster_idx]

        pool = title_pools[cluster_idx]
        base_title = pool[cluster_slot % len(pool)]
        cycle = cluster_slot // len(pool)
        title = base_title if cycle == 0 else f"{base_title} Vol. {cycle + 1}"

        # Rotate across cluster artists with deterministic per-slot jitter.
        artist_offset = (cluster_slot + rng.randrange(len(archetype.artists))) % len(
            archetype.artists
        )
        artist = archetype.artists[artist_offset]
        duration = round(rng.uniform(archetype.duration_min, archetype.duration_max), 1)
        features = _sample_audio_features(rng, archetype)

        tracks.append(
            Track(
                track_id=f"trk-{index + 1:0{width}d}",
                title=title,
                artist=artist,
                genre=archetype.genre,
                mood=archetype.mood,
                duration_seconds=duration,
                audio_features=features,
            )
        )

    return tracks
