
import asyncio
import hashlib
import json
from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    WebSocket,
    WebSocketDisconnect,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware

from config import POLL_INTERVAL_SECONDS
from pipeline.runner import run_pipeline_cycle
from schemas import ConcallSummary
from storage.database import (
    init_db,
    save_summary,
    get_all_summaries
)


# --------------------------------------------------
# 1. Generate a unique ID for every summary
# --------------------------------------------------

def create_summary_id(summary: dict) -> str:

    unique_value = (
        f"{summary.get('nse_symbol', '')}_"
        f"{summary.get('call_date', '')}_"
        f"{summary.get('source_url', '')}"
    )

    return hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()[:16]


# --------------------------------------------------
# 2. WebSocket Connection Manager
# --------------------------------------------------

class ConnectionManager:

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):

        dead_connections = []

        for connection in self.active_connections:
            try:
                await connection.send_json(message)

            except Exception:
                dead_connections.append(connection)

        for connection in dead_connections:
            self.disconnect(connection)


manager = ConnectionManager()


# --------------------------------------------------
# 3. Background Watcher
# --------------------------------------------------

async def background_watcher_loop():

    while True:

        try:
            print(
                "[Watcher] Scanning NSE & BSE "
                "for new concall transcripts..."
            )

            count = await run_pipeline_cycle(
                broadcast_fn=manager.broadcast,
                days_back=90
            )

            print(
                f"[Watcher] Cycle finished. "
                f"Newly processed: {count}"
            )

        except Exception as exc:
            print(f"[Watcher Error] {exc}")

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


# --------------------------------------------------
# 4. FastAPI Lifespan
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("[Backend] Initializing database...")

    init_db()

    print("[Backend] Database initialized.")

    task = asyncio.create_task(
        background_watcher_loop()
    )

    print("[Backend] Background watcher started.")

    try:
        yield

    finally:

        task.cancel()

        try:
            await task

        except asyncio.CancelledError:
            print("[Backend] Background watcher stopped.")


# --------------------------------------------------
# 5. Create FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title="Concall Pipeline API",
    description="Real-time NSE/BSE Concall Intelligence",
    lifespan=lifespan
)


# --------------------------------------------------
# 6. CORS Configuration
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# 7. Health Check API
# --------------------------------------------------

@app.get("/api/health")
def health_check():

    return {
        "status": "ok",
        "connected_ws_clients": len(
            manager.active_connections
        )
    }


# --------------------------------------------------
# 8. Get All Summaries
# --------------------------------------------------

@app.get("/api/summaries")
def list_summaries():

    summaries = get_all_summaries()

    result = []

    for summary in summaries:

        item = dict(summary)

        item["id"] = create_summary_id(item)

        result.append(item)

    return {
        "summaries": result
    }


# --------------------------------------------------
# 9. Get Summary By ID
# --------------------------------------------------

@app.get("/api/summaries/{summary_id}")
def get_summary_by_id(summary_id: str):

    summaries = get_all_summaries()

    for summary in summaries:

        current_id = create_summary_id(summary)

        if current_id == summary_id:

            item = dict(summary)

            item["id"] = current_id

            return {
                "summary": item
            }

    raise HTTPException(
        status_code=404,
        detail="Summary not found"
    )


# --------------------------------------------------
# 10. Test Broadcast API
# --------------------------------------------------

@app.post("/api/test-broadcast")
async def test_broadcast(summary: ConcallSummary):

    data = summary.model_dump()

    dedup_key = (
        f"{data['nse_symbol']}_"
        f"{data['call_date']}_"
        f"{data['source_url']}"
    )

    save_summary(dedup_key, data)

    data["id"] = create_summary_id(data)

    await manager.broadcast({
        "event": "new_summary",
        "data": data
    })

    return {
        "status": "broadcasted",
        "clients": len(manager.active_connections)
    }


# --------------------------------------------------
# 11. WebSocket Endpoint
# --------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    await manager.connect(websocket)

    print("[WebSocket] Client connected.")

    try:

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:

        manager.disconnect(websocket)

        print("[WebSocket] Client disconnected.")
