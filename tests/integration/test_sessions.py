"""Integration tests for Django sessions."""
import threading

import pytest
from django.contrib.sessions.backends.cache import SessionStore


@pytest.mark.django_db(transaction=True)
class TestSessionOperations:
    """Tests for session operations with cache backend."""

    def test_session_create(self):
        """Test session creation."""
        session = SessionStore()
        session["test_key"] = "test_value"
        session.create()

        assert session.session_key is not None

    def test_session_save_load(self):
        """Test session save and load."""
        session = SessionStore()
        session["test_key"] = "test_value"
        session.create()
        session_key = session.session_key

        loaded_session = SessionStore(session_key=session_key)
        assert loaded_session["test_key"] == "test_value"

    def test_session_delete(self):
        """Test session deletion."""
        session = SessionStore()
        session["test_key"] = "test_value"
        session.create()
        session_key = session.session_key

        session.delete()

        new_session = SessionStore(session_key=session_key)
        assert new_session.get("test_key") is None


@pytest.mark.django_db(transaction=True)
class TestConcurrentSessions:
    """Tests for concurrent session operations."""

    def test_concurrent_session_creation(self):
        """Test concurrent session creation."""
        sessions = []

        def create_session():
            session = SessionStore()
            session["data"] = "value"
            session.create()
            sessions.append(session.session_key)

        threads = [threading.Thread(target=create_session) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All sessions should have unique keys
        assert len(sessions) == len(set(sessions))

    def test_concurrent_session_access(self):
        """Test concurrent access to same session."""
        session = SessionStore()
        session["counter"] = 0
        session.create()
        session_key = session.session_key
        results = []

        def access_session():
            s = SessionStore(session_key=session_key)
            value = s.get("counter", 0)
            results.append(value)

        threads = [threading.Thread(target=access_session) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All reads should succeed
        assert len(results) == 20
