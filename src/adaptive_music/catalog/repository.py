"""In-memory repository for validated music tracks.

Day 4 introduces ``TrackCatalog``, a lightweight read-only repository backed
by an insertion-ordered dictionary keyed on ``track_id``. Returning tuples of
frozen ``Track`` models ensures callers cannot mutate repository state.
"""

from collections.abc import Iterable

from adaptive_music.domain.models import Track


class TrackCatalog:
    """Immutable-view in-memory repository of ``Track`` objects."""

    def __init__(self, tracks: Iterable[Track] = ()) -> None:
        """Initialize the catalog from any iterable of tracks.

        Raises:
            ValueError: If two tracks share the same ``track_id``.
        """
        self._tracks: dict[str, Track] = {}
        for track in tracks:
            if track.track_id in self._tracks:
                raise ValueError(f"Duplicate track_id in catalog: '{track.track_id}'")
            self._tracks[track.track_id] = track

    def get(self, track_id: str) -> Track | None:
        """Return the track with ``track_id``, or ``None`` if not found."""
        return self._tracks.get(track_id)

    def get_all(self) -> tuple[Track, ...]:
        """Return all tracks as a tuple preserving insertion order."""
        return tuple(self._tracks.values())

    def get_by_genre(self, genre: str) -> tuple[Track, ...]:
        """Return tracks matching ``genre`` (case- and whitespace-insensitive)."""
        target = genre.strip().casefold()
        if not target:
            return ()
        return tuple(track for track in self._tracks.values() if track.genre.casefold() == target)

    def get_by_mood(self, mood: str) -> tuple[Track, ...]:
        """Return tracks matching ``mood`` (case- and whitespace-insensitive)."""
        target = mood.strip().casefold()
        if not target:
            return ()
        return tuple(track for track in self._tracks.values() if track.mood.casefold() == target)

    def __len__(self) -> int:
        """Return the total number of tracks stored in the catalog."""
        return len(self._tracks)
