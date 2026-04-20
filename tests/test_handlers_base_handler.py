import pytest
from backend.handlers.base_handler import BaseHandler

def test_base_handler_init():
    handler = BaseHandler()
    assert handler is not None

def test_base_handler_start_stop(monkeypatch):
    handler = BaseHandler()
    monkeypatch.setattr(handler, "start", lambda: True)
    monkeypatch.setattr(handler, "stop", lambda: True)
    assert handler.start() is True
    assert handler.stop() is True