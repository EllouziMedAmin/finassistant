"""
FastAPI Backend — Serves the multi-agent finance assistant API and dashboard.
"""

import os
import json
import asyncio
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("finassistant")

app = FastAPI(title="AI Finance Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
CHARTS_DIR = os.path.join(STATIC_DIR, "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# In-memory watchlist
watchlist = []

# Connected WebSocket clients
ws_clients: list[WebSocket] = []

# Store latest analysis per ticker for chat agent
_analysis_cache: dict[str, dict] = {}

# Chat agent singleton
from agents.chat_agent import ReportChatAgent
_chat_agent = ReportChatAgent()


async def broadcast_progress(progress: dict):
    """Broadcast progress updates to all connected WebSocket clients."""
    message = json.dumps({"type": "progress", "data": progress})
    disconnected = []
    for ws in ws_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        ws_clients.remove(ws)


async def broadcast_agent_report(agent_name: str, report_data: dict):
    """Broadcast an individual agent's completed report over WebSocket."""
    try:
        cleaned = _clean_for_json(report_data)
        payload = json.dumps(cleaned, allow_nan=False, default=str)
    except Exception:
        cleaned = _deep_sanitize(report_data)
        payload = json.dumps(cleaned, allow_nan=False, default=str)
    message = json.dumps({"type": "agent_report", "agent": agent_name, "data": json.loads(payload)})
    disconnected = []
    for ws in ws_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        ws_clients.remove(ws)


@app.get("/")
async def root():
    """Serve the dashboard."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.websocket("/ws/progress")
async def websocket_progress(websocket: WebSocket):
    """WebSocket endpoint for real-time progress updates."""
    await websocket.accept()
    ws_clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in ws_clients:
            ws_clients.remove(websocket)


@app.get("/api/analyze/{ticker}")
async def analyze_stock(ticker: str):
    """Run full multi-agent analysis pipeline."""
    from agents.orchestrator import AgentOrchestrator

    orchestrator = AgentOrchestrator()

    try:
        result = await orchestrator.run_full_analysis(
            ticker.upper(),
            progress_callback=broadcast_progress,
            report_callback=broadcast_agent_report
        )

        # --- DEBUG: Log raw data before cleaning ---
        for agent_name in ["Technical Chartist", "Quant Analyst", "Risk Sentinel", "Fundamental Analyst"]:
            agent_data = result.get("agent_reports", {}).get(agent_name, {})
            if isinstance(agent_data, dict):
                keys = list(agent_data.keys())
                logger.info(f"[DEBUG] {agent_name} raw keys: {keys}")
                if "error" in agent_data:
                    logger.error(f"[DEBUG] {agent_name} ERROR: {agent_data['error']}")
                if "indicators" in agent_data:
                    ind = agent_data["indicators"]
                    logger.info(f"[DEBUG] {agent_name} indicators keys: {list(ind.keys()) if isinstance(ind, dict) else type(ind)}")
                if "statistics" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} statistics sample: {list(agent_data['statistics'].keys()) if isinstance(agent_data['statistics'], dict) else agent_data['statistics']}")
                if "current_price" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} current_price: {agent_data['current_price']} type={type(agent_data['current_price'])}")
                if "risk_score" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} risk_score: {agent_data['risk_score']}")
                if "indicators" in agent_data:
                    ind = agent_data["indicators"]
                    logger.info(f"[DEBUG] {agent_name} indicators keys: {list(ind.keys()) if isinstance(ind, dict) else type(ind)}")
                    if isinstance(ind, dict) and "rsi" in ind:
                        logger.info(f"[DEBUG] {agent_name} RSI raw: {ind['rsi']}")
                    if isinstance(ind, dict) and "ema" in ind:
                        logger.info(f"[DEBUG] {agent_name} EMA raw: {ind['ema']}")
                if "statistics" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} statistics: {agent_data['statistics']}")
                if "current_price" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} current_price raw: {agent_data['current_price']} type={type(agent_data['current_price'])}")
                if "risk_score" in agent_data:
                    logger.info(f"[DEBUG] {agent_name} risk_score: {agent_data['risk_score']}")

        logger.info(f"[DEBUG] Top-level current_price: {result.get('current_price')} type={type(result.get('current_price'))}")

        # Clean up non-serializable data
        result = _clean_for_json(result)

        # --- DEBUG: Log data AFTER cleaning ---
        for agent_name in ["Technical Chartist", "Quant Analyst"]:
            agent_data = result.get("agent_reports", {}).get(agent_name, {})
            if isinstance(agent_data, dict):
                if "indicators" in agent_data:
                    ind = agent_data["indicators"]
                    if isinstance(ind, dict) and "rsi" in ind:
                        logger.info(f"[DEBUG POST-CLEAN] {agent_name} RSI: {ind['rsi']}")
                    if isinstance(ind, dict) and "ema" in ind:
                        logger.info(f"[DEBUG POST-CLEAN] {agent_name} EMA: {ind['ema']}")
                if "statistics" in agent_data:
                    logger.info(f"[DEBUG POST-CLEAN] {agent_name} statistics: {agent_data['statistics']}")

        # Validate JSON is actually serializable
        try:
            json_str = json.dumps(result, allow_nan=False)
            logger.info(f"[DEBUG] JSON serialization succeeded, length={len(json_str)}")
        except (ValueError, TypeError) as json_err:
            logger.error(f"JSON serialization failed: {json_err}")
            # Second pass: force-clean any remaining issues
            result = _deep_sanitize(result)
            json_str = json.dumps(result, allow_nan=False, default=str)
            logger.info(f"[DEBUG] Deep sanitize fallback used, length={len(json_str)}")

        # Store cleaned result for chat agent
        cleaned_data = json.loads(json_str)
        _analysis_cache[ticker.upper()] = cleaned_data

        return JSONResponse(content=cleaned_data)

    except Exception as e:
        logger.error(f"Analysis failed for {ticker}: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "ticker": ticker}
        )


@app.post("/api/chat")
async def chat_with_report(request: Request):
    """Stream AI responses about the analysis report via SSE."""
    body = await request.json()
    ticker = body.get("ticker", "").upper()
    question = body.get("question", "")
    section = body.get("section")  # optional: "technical", "macro", etc.

    if not ticker or not question:
        return JSONResponse(status_code=400, content={"error": "ticker and question are required"})

    report_data = _analysis_cache.get(ticker)
    if not report_data:
        return JSONResponse(status_code=404, content={"error": f"No analysis found for {ticker}. Run an analysis first."})

    async def stream_tokens():
        try:
            async for chunk in _chat_agent.ask_streaming(ticker, question, report_data, section):
                # SSE format: data: <text>\n\n
                yield f"data: {json.dumps({'text': chunk})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            logger.error(f"[Chat] Streaming error: {e}")
            yield f"data: {json.dumps({'text': f'Error: {str(e)[:100]}'})}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(stream_tokens(), media_type="text/event-stream")


@app.get("/api/market-data/{ticker}")
async def get_market_data(ticker: str):
    """Get raw market data and indicators."""
    from agents.technical_chartist import TechnicalChartistAgent

    agent = TechnicalChartistAgent()
    try:
        result = await agent.analyze(ticker.upper())
        result = _clean_for_json(result)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/api/news/{ticker}")
async def get_news(ticker: str):
    """Get news analysis."""
    from agents.macro_strategist import MacroStrategistAgent

    agent = MacroStrategistAgent()
    try:
        result = await agent.analyze(ticker.upper())
        result = _clean_for_json(result)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/api/charts/{filename}")
async def get_chart(filename: str):
    """Serve generated chart images."""
    fpath = os.path.join(CHARTS_DIR, filename)
    if os.path.exists(fpath):
        return FileResponse(fpath, media_type="image/png")
    return JSONResponse(status_code=404, content={"error": "Chart not found"})


@app.get("/api/watchlist")
async def get_watchlist():
    """Get current watchlist."""
    return JSONResponse(content={"watchlist": watchlist})


@app.post("/api/watchlist/{ticker}")
async def add_to_watchlist(ticker: str):
    """Add a ticker to watchlist."""
    t = ticker.upper()
    if t not in watchlist:
        watchlist.append(t)
    return JSONResponse(content={"watchlist": watchlist})


@app.delete("/api/watchlist/{ticker}")
async def remove_from_watchlist(ticker: str):
    """Remove a ticker from watchlist."""
    t = ticker.upper()
    if t in watchlist:
        watchlist.remove(t)
    return JSONResponse(content={"watchlist": watchlist})


def _clean_for_json(obj):
    """Recursively clean an object for JSON serialization."""
    import math
    import numpy as np
    import pandas as pd

    if isinstance(obj, dict):
        return {str(k): _clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_clean_for_json(item) for item in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist() if obj.size < 100 else None
    elif isinstance(obj, pd.Timestamp):
        return str(obj)
    elif isinstance(obj, pd.Series):
        return None
    elif isinstance(obj, pd.DataFrame):
        return None
    elif isinstance(obj, (int, str, bool, type(None))):
        return obj
    elif isinstance(obj, bytes):
        return None
    else:
        return str(obj)


def _deep_sanitize(obj):
    """Second-pass sanitizer for any remaining non-serializable values."""
    import math

    if isinstance(obj, dict):
        return {str(k): _deep_sanitize(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_deep_sanitize(item) for item in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, (int, str, bool, type(None))):
        return obj
    else:
        return str(obj)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

