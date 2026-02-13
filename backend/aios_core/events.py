from typing import Callable, Dict, List, Any, Awaitable
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger("aios.events")

@dataclass
class AIOSEvent:
    type: str
    payload: Dict[str, Any]
    project_id: int = 1
    timestamp: str = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
            
    def to_dict(self):
        return {
            "type": self.type,
            "payload": self.payload,
            "project_id": self.project_id,
            "timestamp": self.timestamp
        }

class AIOSEventBus:
    """
    Lightweight Event Bus for AIOS Internal Communication.
    M5 FIX: Errors in subscribers are now logged instead of silently discarded.
    """
    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[AIOSEvent], Awaitable[None]]]] = {}
        
    def subscribe(self, event_type: str, callback: Callable[[AIOSEvent], Awaitable[None]]):
        """Subscribe to an event type."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        print(f"📡 Subscribed to {event_type}")

    async def emit(self, event_type: str, payload: Dict[str, Any], project_id: int = 1):
        """Emit an event to all subscribers."""
        event = AIOSEvent(type=event_type, payload=payload, project_id=project_id)
        
        await self._dispatch(event_type, event)
        
        # Also emit wildcard for debugging
        if "*" in self._subscribers and event_type != "*":
            await self._dispatch("*", event)

    async def _dispatch(self, event_type: str, event: AIOSEvent):
        """Dispatch event to subscribers with error isolation."""
        if event_type not in self._subscribers:
            return
            
        tasks = [callback(event) for callback in self._subscribers[event_type]]
        if not tasks:
            return
            
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Log any errors from subscribers (M5 FIX)
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    f"EventBus subscriber error on '{event.type}': {result}",
                    exc_info=result
                )
