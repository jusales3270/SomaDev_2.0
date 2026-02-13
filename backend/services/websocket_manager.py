import socketio
import os

class WebSocketManager:
    def __init__(self):
        # M7 FIX: Use restricted CORS origins instead of '*'
        allowed = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
        self.sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins=allowed)
        self.app = socketio.ASGIApp(self.sio)
        self._setup_handlers()

    def _setup_handlers(self):
        @self.sio.event
        async def connect(sid, environ):
            query = environ.get('QUERY_STRING', '')
            tenant_id = "default-tenant"
            
            if 'tenant_id=' in query:
                try:
                    parts = query.split('&')
                    for p in parts:
                        if p.startswith('tenant_id='):
                            tenant_id = p.split('=')[1]
                except Exception:
                    pass
            
            print(f"🔌 WS Connect: {sid} (Tenant: {tenant_id})")
            await self.sio.enter_room(sid, tenant_id)
            await self.sio.emit('connection_ack', {'status': 'connected', 'tenant': tenant_id}, to=sid)

        @self.sio.event
        async def disconnect(sid):
            print(f"🔌 WS Disconnect: {sid}")

        @self.sio.event
        async def join_preview(sid, data):
            project_id = data.get('project_id')
            if project_id:
                room = f"preview_{project_id}"
                await self.sio.enter_room(sid, room)
                print(f"🔌 {sid} joined preview room: {room}")

        @self.sio.event
        async def leave_preview(sid, data):
            project_id = data.get('project_id')
            if project_id:
                room = f"preview_{project_id}"
                await self.sio.leave_room(sid, room)
                print(f"🔌 {sid} left preview room: {room}")

    def subscribe_to_kernel(self, kernel):
        """
        H2 FIX: Subscribe to AIOS Kernel events and forward them via WebSocket.
        This bridges the internal EventBus to the frontend.
        """
        async def on_any_event(event):
            """Forward all kernel events to connected clients."""
            await self.sio.emit('aios_event', event.to_dict())

        async def on_queue_update(event):
            """Forward queue updates with stats."""
            await self.sio.emit('QUEUE_UPDATE', event.payload)

        # Subscribe to all relevant events
        kernel.events.subscribe("TASK_QUEUED", on_any_event)
        kernel.events.subscribe("TASK_STARTED", on_any_event)
        kernel.events.subscribe("TASK_COMPLETED", on_any_event)
        kernel.events.subscribe("TOKEN_THROTTLE", on_any_event)
        kernel.events.subscribe("CONTEXT_INJECTED", on_any_event)
        
        print("📡 WebSocketManager subscribed to AIOS Kernel events.")

    async def broadcast(self, event: str, data: dict, tenant_id: str = None):
        """
        Broadcast event. If tenant_id provided, only to that room.
        """
        if tenant_id:
            await self.sio.emit(event, data, room=tenant_id)
        else:
            await self.sio.emit(event, data)
            
    async def emit_queue_update(self, stats: dict, tenant_id: str = "default-tenant"):
        await self.broadcast("QUEUE_UPDATE", stats, tenant_id=tenant_id)


# =====================================
# Singleton Factory (H3 FIX)
# =====================================
_ws_manager: WebSocketManager = None

def init_ws_manager(app=None) -> WebSocketManager:
    """Initialize the global WebSocketManager and mount it on the FastAPI app."""
    global _ws_manager
    if _ws_manager is None:
        _ws_manager = WebSocketManager()
        if app:
            app.mount("/ws", _ws_manager.app)
            print("✅ WebSocket Manager mounted at /ws")
    return _ws_manager

def get_ws_manager() -> WebSocketManager:
    """Get the global WebSocketManager instance."""
    return _ws_manager
