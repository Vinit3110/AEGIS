"""
AICS Backend — FastAPI Application Entry Point.

Starts all ingestors, the cluster loop, and the queue consumer as
background tasks on application startup.
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.database import init_db
from pipeline.orchestrator import cluster_loop, pipeline_graph
from pipeline.ingestion_pipeline import run_pipeline
from api.routes import signals, events, brief, simulate, health, sessions, analyze, heatmap
from core.session import cleanup_loop
from pipeline.refinement import refinement_loop
from services.llm_service import llm


async def pipeline_loop():
    """Infinitely loops the batched linear pipeline. Feeds buffers."""
    while True:
        try:
            analyzed_signals = await run_pipeline()
            from agents import correlator
            from pipeline.orchestrator import push_to_analyst_buffer
            
            for sig in analyzed_signals:
                await correlator.add(sig)
                await push_to_analyst_buffer(sig)
                
        except Exception as e:
            print(f"[PipelineLoop] Critical Error: {e}")
        
        # Sleep for a strict polling window
        await asyncio.sleep(120)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — start background tasks on startup."""
    print("[AICS] Initializing database...")
    await init_db()
    
    print("[AICS] Initializing LLM Cache...")
    await llm._init_db_cache()

    print("[AICS] Starting background tasks...")
    # Start all background tasks
    tasks = [
        asyncio.create_task(cluster_loop()),
        asyncio.create_task(pipeline_loop()),
        asyncio.create_task(cleanup_loop()),
        asyncio.create_task(refinement_loop()),
    ]

    print("[AICS] System online — linear pipeline active")
    yield

    # Cancel background tasks on shutdown
    for task in tasks:
        task.cancel()
        
    from core.database import close_db
    await close_db()


# --- FastAPI App ---
app = FastAPI(
    title="AICS — Autonomous Intelligence & Conflict Prediction System",
    description="Multi-agent conflict intelligence pipeline with real-time SSE streaming",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=False,
)

# CORS — allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Mount all routers
app.include_router(signals.router)
app.include_router(events.router)
app.include_router(brief.router)
app.include_router(simulate.router)
app.include_router(health.router)
app.include_router(sessions.router)
app.include_router(analyze.router)
app.include_router(heatmap.router)


@app.get("/")
async def root():
    """Root endpoint — system info."""
    return {
        "system": "AICS — Autonomous Intelligence & Conflict Prediction System",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "signals": "/signals",
            "signals_stream": "/signals/stream",
            "events": "/events",
            "brief": "/brief",
            "brief_trigger": "/brief/trigger",
            "simulate": "/simulate",
            "sessions": "/sessions",
        },
    }
