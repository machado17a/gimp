import uuid
from typing import Optional

import numpy as np

from core.history import HistoryManager


class SessionState:
    def __init__(self, session_id: str, image: np.ndarray, filename: str):
        self.session_id = session_id
        self.original_image = image.copy()
        self.current_image = image.copy()
        self.history = HistoryManager()
        self.annotations: list[dict] = []
        self.metadata: dict = {
            'filename': filename,
            'case_number': '',
            'analyst_name': '',
            'institution': '',
            'notes': '',
        }
        self.history.push('upload', {'filename': filename}, image)


class SessionManager:
    def __init__(self):
        self._sessions: dict[str, SessionState] = {}

    def create_session(self, image: np.ndarray, filename: str) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = SessionState(session_id, image, filename)
        return session_id

    def get_session(self, session_id: str) -> Optional[SessionState]:
        return self._sessions.get(session_id)

    def delete_session(self, session_id: str):
        self._sessions.pop(session_id, None)
