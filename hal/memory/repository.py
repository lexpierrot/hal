"""SQLite data access layer."""

from __future__ import annotations

import json
from datetime import datetime

import aiosqlite
import structlog

from hal.models.memory import ConversationMessage, Memory, MemoryType

log = structlog.stdlib.get_logger()


class Repository:
    """Async SQLite data access for conversations, memories, and events."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path

    async def _connect(self) -> aiosqlite.Connection:
        return await aiosqlite.connect(self._db_path)

    # --- Conversations ---

    async def save_message(self, session_id: str, message: ConversationMessage) -> None:
        async with await self._connect() as db:
            await db.execute(
                "INSERT INTO conversations (session_id, role, content, timestamp, metadata) VALUES (?, ?, ?, ?, ?)",
                (
                    session_id,
                    message.role,
                    message.content,
                    message.timestamp.isoformat(),
                    json.dumps(message.metadata),
                ),
            )
            await db.commit()

    async def get_conversation(self, session_id: str, limit: int = 50) -> list[ConversationMessage]:
        async with await self._connect() as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT role, content, timestamp, metadata FROM conversations WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
                (session_id, limit),
            )
            rows = await cursor.fetchall()
            return [
                ConversationMessage(
                    role=row["role"],
                    content=row["content"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    metadata=json.loads(row["metadata"]),
                )
                for row in reversed(rows)
            ]

    # --- Memories ---

    async def save_memory(self, memory: Memory) -> None:
        async with await self._connect() as db:
            await db.execute(
                """INSERT OR REPLACE INTO memories
                   (memory_id, type, content, context, importance, created_at, last_accessed, access_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    memory.memory_id,
                    memory.type.value,
                    memory.content,
                    memory.context,
                    memory.importance,
                    memory.created_at.isoformat(),
                    memory.last_accessed.isoformat(),
                    memory.access_count,
                ),
            )
            await db.commit()

    async def get_memories(
        self, memory_type: MemoryType | None = None, limit: int = 20
    ) -> list[Memory]:
        async with await self._connect() as db:
            db.row_factory = aiosqlite.Row
            if memory_type:
                cursor = await db.execute(
                    "SELECT * FROM memories WHERE type = ? ORDER BY importance DESC, last_accessed DESC LIMIT ?",
                    (memory_type.value, limit),
                )
            else:
                cursor = await db.execute(
                    "SELECT * FROM memories ORDER BY importance DESC, last_accessed DESC LIMIT ?",
                    (limit,),
                )
            rows = await cursor.fetchall()
            return [
                Memory(
                    memory_id=row["memory_id"],
                    type=MemoryType(row["type"]),
                    content=row["content"],
                    context=row["context"],
                    importance=row["importance"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    last_accessed=datetime.fromisoformat(row["last_accessed"]),
                    access_count=row["access_count"],
                )
                for row in rows
            ]

    async def search_memories(self, query: str, limit: int = 10) -> list[Memory]:
        """Simple text search across memory content."""
        async with await self._connect() as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM memories WHERE content LIKE ? ORDER BY importance DESC LIMIT ?",
                (f"%{query}%", limit),
            )
            rows = await cursor.fetchall()
            return [
                Memory(
                    memory_id=row["memory_id"],
                    type=MemoryType(row["type"]),
                    content=row["content"],
                    context=row["context"],
                    importance=row["importance"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    last_accessed=datetime.fromisoformat(row["last_accessed"]),
                    access_count=row["access_count"],
                )
                for row in rows
            ]

    async def delete_memory(self, memory_id: str) -> None:
        async with await self._connect() as db:
            await db.execute("DELETE FROM memories WHERE memory_id = ?", (memory_id,))
            await db.commit()

    # --- Device Events ---

    async def log_device_event(
        self, device_id: str, event_type: str, data: dict
    ) -> None:
        async with await self._connect() as db:
            await db.execute(
                "INSERT INTO device_events (device_id, event_type, data) VALUES (?, ?, ?)",
                (device_id, event_type, json.dumps(data)),
            )
            await db.commit()
