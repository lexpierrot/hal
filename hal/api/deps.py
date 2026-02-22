"""FastAPI dependency injection helpers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import Request

if TYPE_CHECKING:
    from hal.automation.engine import AutomationEngine
    from hal.core.context import AppContext
    from hal.core.registry import DeviceRegistry
    from hal.memory.store import MemoryStore


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx


def get_registry(request: Request) -> DeviceRegistry:
    ctx: AppContext = request.app.state.ctx
    assert ctx.device_registry is not None
    return ctx.device_registry


def get_automation_engine(request: Request) -> AutomationEngine:
    ctx: AppContext = request.app.state.ctx
    engine = ctx.get("automation_engine")
    assert engine is not None
    return engine


def get_memory_store(request: Request) -> MemoryStore:
    ctx: AppContext = request.app.state.ctx
    store = ctx.get("memory_store")
    assert store is not None
    return store
