# -*- coding: utf-8 -*-
"""The frontend-plugin listing marks partial views while the background
plugin scan is still running (#9464)."""

import json
from types import SimpleNamespace

import pytest

from qwenpaw.app.routers.frontend_plugin import list_frontend_plugins


def _state(scan_done: bool | None):
    # No plugin_loader: the endpoint serves the disk view, which the test
    # patches, so the marker logic is exercised in isolation.
    state = SimpleNamespace()
    if scan_done is not None:
        state.plugin_scan_done = SimpleNamespace(is_set=lambda: scan_done)
    return state


def _request(state):
    return SimpleNamespace(app=SimpleNamespace(state=state))


@pytest.fixture
def patch_sync(monkeypatch):
    monkeypatch.setattr(
        "qwenpaw.app.routers.frontend_plugin._disk_frontends",
        lambda: [{"id": "disk-1"}],
    )


@pytest.mark.asyncio
async def test_scan_in_progress_marks_the_response(patch_sync):
    response = await list_frontend_plugins(_request(_state(False)), None)

    assert response.status_code == 200
    assert json.loads(response.body) == [{"id": "disk-1"}]
    assert response.headers["X-QwenPaw-Frontend-Scan-In-Progress"] == "1"


@pytest.mark.asyncio
async def test_completed_scan_returns_a_plain_list(patch_sync):
    response = await list_frontend_plugins(_request(_state(True)), None)

    # A plain list: FastAPI serializes it without the marker header, so
    # the completed scan is indistinguishable from the old contract.
    assert response == [{"id": "disk-1"}]


@pytest.mark.asyncio
async def test_scan_marker_absent_without_the_flag(patch_sync):
    """Hosts that never run the background scan keep the unheadered
    contract — a permanent in-progress mark would make clients poll
    forever."""
    response = await list_frontend_plugins(_request(_state(None)), None)

    assert response == [{"id": "disk-1"}]
