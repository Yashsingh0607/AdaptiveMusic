"""In-memory repository for short-term listening session snapshots.

Day 7 introduces ``SessionStore``, mirroring ``TrackCatalog``'s encapsulation
pattern: snapshots are stored privately by ``session_id`` and revalidated on
both creation and replacement so ``model_copy(update=...)`` bypasses cannot
introduce corrupted state.
"""

from adaptive_music.domain.models import SessionState


class SessionStore:
    """In-memory store managing validated short-term ``SessionState`` snapshots."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionState] = {}

    def create(self, session: SessionState) -> None:
        """Store a new validated session snapshot.

        Raises:
            ValidationError: If the snapshot fails ``SessionState`` validation.
            ValueError: If a session with the same ``session_id`` already exists.
        """
        validated_session = SessionState.model_validate(session.model_dump())
        if validated_session.session_id in self._sessions:
            raise ValueError(f"Duplicate session_id in store: '{validated_session.session_id}'")
        self._sessions[validated_session.session_id] = validated_session

    def get(self, session_id: str) -> SessionState | None:
        """Return the stored snapshot for exact ``session_id``, or ``None``."""
        return self._sessions.get(session_id)

    def update(self, session: SessionState) -> None:
        """Replace an existing session with a new validated snapshot.

        Raises:
            ValidationError: If the snapshot fails ``SessionState`` validation.
            KeyError: If ``session.session_id`` does not exist in the store.
            ValueError: If ``created_at`` changed or ``updated_at`` moved backwards.
        """
        validated_session = SessionState.model_validate(session.model_dump())
        existing = self._sessions.get(validated_session.session_id)
        if existing is None:
            raise KeyError(f"Unknown session_id: '{validated_session.session_id}'")
        if validated_session.created_at != existing.created_at:
            raise ValueError("created_at cannot be modified when updating an existing session.")
        if validated_session.updated_at < existing.updated_at:
            raise ValueError("updated_at cannot move backwards when updating an existing session.")
        self._sessions[validated_session.session_id] = validated_session

    def delete(self, session_id: str) -> bool:
        """Delete the session for exact ``session_id`` and return whether it existed."""
        if session_id not in self._sessions:
            return False
        del self._sessions[session_id]
        return True

    def __len__(self) -> int:
        """Return the number of active sessions currently stored."""
        return len(self._sessions)
