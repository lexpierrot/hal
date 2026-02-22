"""Tests for the API endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from hal.app import create_app
from hal.automation.engine import AutomationEngine
from hal.config import HalConfig
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry
from hal.plugins_builtin.simulated.devices import SimulatedLight


@pytest.fixture
def app() -> TestClient:
    """Create a test client with pre-configured context (no lifespan)."""
    from fastapi import FastAPI
    from hal.api.router import api_router

    app = FastAPI()
    app.include_router(api_router, prefix="/api")

    # Set up context manually
    event_bus = EventBus()
    registry = DeviceRegistry(event_bus)
    config = HalConfig()
    ctx = AppContext(config=config, event_bus=event_bus, device_registry=registry)
    ctx.set("automation_engine", AutomationEngine(ctx))

    # Add simulated devices
    registry.register(SimulatedLight("light1", "Kitchen Light", "Kitchen"))
    registry.register(SimulatedLight("light2", "Bedroom Light", "Bedroom"))

    app.state.ctx = ctx
    return TestClient(app)


class TestStatusEndpoint:
    def test_get_status(self, app: TestClient) -> None:
        resp = app.get("/api/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "HAL"
        assert data["device_count"] == 2


class TestDeviceEndpoints:
    def test_list_devices(self, app: TestClient) -> None:
        resp = app.get("/api/devices")
        assert resp.status_code == 200
        devices = resp.json()["devices"]
        assert len(devices) == 2

    def test_list_states(self, app: TestClient) -> None:
        resp = app.get("/api/devices/states")
        assert resp.status_code == 200
        states = resp.json()["states"]
        assert len(states) == 2

    def test_get_device(self, app: TestClient) -> None:
        resp = app.get("/api/devices/light1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["info"]["name"] == "Kitchen Light"

    def test_get_device_not_found(self, app: TestClient) -> None:
        resp = app.get("/api/devices/nonexistent")
        assert resp.status_code == 404

    def test_send_command(self, app: TestClient) -> None:
        resp = app.post(
            "/api/devices/command",
            json={"device_id": "light1", "action": "turn_on", "params": {}},
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    def test_send_command_unknown_device(self, app: TestClient) -> None:
        resp = app.post(
            "/api/devices/command",
            json={"device_id": "fake", "action": "turn_on", "params": {}},
        )
        assert resp.status_code == 404


class TestAutomationEndpoints:
    def test_list_automations_empty(self, app: TestClient) -> None:
        resp = app.get("/api/automations")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_create_automation(self, app: TestClient) -> None:
        resp = app.post(
            "/api/automations",
            json={
                "name": "Test Rule",
                "triggers": [{"type": "state", "config": {"device_id": "light1", "attribute": "is_on", "to": True}}],
                "actions": [{"type": "device_command", "config": {"device_id": "light1", "action": "set_brightness", "params": {"brightness": 50}}}],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Test Rule"
        assert "rule_id" in data

    def test_delete_automation(self, app: TestClient) -> None:
        # Create first
        resp = app.post(
            "/api/automations",
            json={
                "name": "To Delete",
                "triggers": [{"type": "event", "config": {"event_type": "test"}}],
                "actions": [{"type": "notify", "config": {"message": "hi"}}],
            },
        )
        rule_id = resp.json()["rule_id"]

        # Delete
        resp = app.delete(f"/api/automations/{rule_id}")
        assert resp.status_code == 200
