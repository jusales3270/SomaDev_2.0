import asyncio
import socketio
import requests
import time
import os
import sys

# Force SQLite
os.environ["DATABASE_URL"] = "sqlite:///./test_realtime.db"

# We will start the Main Server in background (if not running) OR just assume it's running?
# Ideally we should run this against the running server.
# But for now, let's assume we can run a minimal server instance here OR connect to existing one.
# Since we can't easily start the whole fastapi app in this script without blocking, 
# we will rely on the user having the server running OR we simulate the component integration.

# ACTUALLY: The best way to verify this without a running server is to 
# instantiate the app and ws_manager and kernel, and manually wire them up, 
# then mock a client connection.

from fastapi import FastAPI
from fastapi.testclient import TestClient
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from services.websocket_manager import init_ws_manager
from aios_core.kernel import AIOSKernel

async def test_realtime_integration():
    print("🧪 Testing Real-Time Integration...")
    
    # 1. Setup minimal app & kernel
    app = FastAPI()
    ws_manager = init_ws_manager(app)
    kernel = AIOSKernel()
    ws_manager.subscribe_to_kernel(kernel)
    
    # 2. Mock broadcast (since we can't easily spin up a full socket.io server and client in one process without complexity)
    # We will 'spy' on broadcast_to_room
    
    broadcasts = []
    
    original_broadcast = ws_manager.broadcast_to_room
    
    async def mock_broadcast(room, event, data):
        print(f"📡 Broadcast captured: [{room}] {event} -> {data}")
        broadcasts.append({"room": room, "event": event, "data": data})
        # await original_broadcast(room, event, data) # Skip underlying SIO call as we don't have clients
        
    ws_manager.broadcast_to_room = mock_broadcast
    
    # 3. Trigger Kernel Events
    print("\n🚀 Triggering Kernel Events...")
    
    # Task Queue Event
    task_id = await kernel.scheduler.submit_task({"task": "test"}, priority=1, agent_id="TestBot")
    
    # Allow async loop to process events
    await asyncio.sleep(0.1)
    
    # Verify TASK_QUEUED
    queued_event = next((e for e in broadcasts if e['data']['type'] == 'TASK_QUEUED'), None)
    if queued_event:
        print("✅ Captured TASK_QUEUED event")
    else:
        print("❌ FAILED to capture TASK_QUEUED event")
        
    # Trigger Throttle
    # Force limit check failure? Hard to mock internal method without patching.
    # But we can emit event manually to test wiring
    await kernel.events.emit("TOKEN_THROTTLE", {"wait": 1})
    await asyncio.sleep(0.1)
    
    throttle_event = next((e for e in broadcasts if e['data']['type'] == 'TOKEN_THROTTLE'), None)
    if throttle_event:
        print("✅ Captured TOKEN_THROTTLE event")
    else:
        print("❌ FAILED to capture TOKEN_THROTTLE event")

    print(f"\n📊 Total Broadcasts: {len(broadcasts)}")
    
    if len(broadcasts) >= 2:
        print("✅ Real-Time Integration Verified!")
    else:
        print("❌ Integration Verification Failed")

if __name__ == "__main__":
    asyncio.run(test_realtime_integration())
