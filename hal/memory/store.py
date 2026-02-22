"""Memory store — high-level interface for HAL's memory system."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

from hal.memory.repository import Repository
from hal.models.memory import Memory, MemoryType

log = structlog.stdlib.get_logger()


class MemoryStore:
    """High-level memory interface used by the brain layer."""

    def __init__(self, repository: Repository) -> None:
        self._repo = repository

    async def remember(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.FACT,
        context: str = "",
        importance: float = 0.5,
    ) -> Memory:
        """Store a new memory."""
        memory = Memory(
            memory_id=str(uuid.uuid4()),
            type=memory_type,
            content=content,
            context=context,
            importance=importance,
        )
        await self._repo.save_memory(memory)
        log.info("memory.stored", type=memory_type.value, content=content[:50])
        return memory

    async def recall(
        self,
        query: str | None = None,
        memory_type: MemoryType | None = None,
        limit: int = 10,
    ) -> list[Memory]:
        """Recall memories, optionally filtered by query or type."""
        if query:
            memories = await self._repo.search_memories(query, limit)
        else:
            memories = await self._repo.get_memories(memory_type, limit)

        # Update access timestamps
        for mem in memories:
            mem.last_accessed = datetime.now()
            mem.access_count += 1
            await self._repo.save_memory(mem)

        return memories

    async def forget(self, memory_id: str) -> None:
        """Remove a memory."""
        await self._repo.delete_memory(memory_id)
        log.info("memory.forgotten", memory_id=memory_id)

    async def get_preferences(self) -> list[Memory]:
        """Get all preference memories."""
        return await self._repo.get_memories(MemoryType.PREFERENCE, limit=50)

    async def get_context_for_prompt(self) -> str:
        """Build memory context string for LLM system prompt injection."""
        memories = await self._repo.get_memories(limit=15)
        if not memories:
            return ""

        lines = ["## Things I remember:"]
        for mem in memories:
            lines.append(f"- [{mem.type.value}] {mem.content}")
        return "\n".join(lines)
