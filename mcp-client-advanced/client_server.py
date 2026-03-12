import base64
import httpx
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager
import json
import re

MCP_URL = "http://localhost:8000/mcp"

# ── MCP session (one shared session for all requests) ──────────────────────
mcp_session_id: str | None = None
http_client: httpx.AsyncClient | None = None


async def mcp_request(payload: dict) -> dict:
    """Send a JSON-RPC request to the MCP server."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if mcp_session_id:
        headers["mcp-session-id"] = mcp_session_id

    response = await http_client.post(MCP_URL, json=payload, headers=headers, timeout=120)
    response.raise_for_status()

    # Streamable HTTP may return SSE or plain JSON
    content_type = response.headers.get("content-type", "")
    if "text/event-stream" in content_type:
        return parse_sse(response.text)
    return response.json()


def parse_sse(raw: str) -> dict:
    """Extract JSON from SSE event stream response."""
    for line in raw.splitlines():
        if line.startswith("data:"):
            data = line[5:].strip()
            if data and data != "[DONE]":
                try:
                    return json.loads(data)
                except json.JSONDecodeError:
                    continue
    return {}


async def init_mcp_session():
    global mcp_session_id
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "web-client", "version": "1.0"},
        },
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    response = await http_client.post(MCP_URL, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    mcp_session_id = response.headers.get("mcp-session-id")
    print(f"✅ MCP session initialized: {mcp_session_id}")


# ── App lifespan ────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    global http_client
    http_client = httpx.AsyncClient()
    await init_mcp_session()
    yield
    await http_client.aclose()


app = FastAPI(lifespan=lifespan)


# ── API routes ──────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str
    doc_id: str


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()
    pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
    doc_id = file.filename.replace(".pdf", "").replace(" ", "_").lower()

    result = await mcp_request({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "ingest_pdf",
            "arguments": {"pdf_base64": pdf_base64, "doc_id": doc_id},
        },
    })

    # Extract structured content from MCP response
    try:
        content = result["result"]["content"][0]["text"]
        data = json.loads(content)
    except (KeyError, json.JSONDecodeError):
        data = {"success": False, "error": "Unexpected MCP response format"}

    if not data.get("success"):
        raise HTTPException(status_code=500, detail=data.get("error", "Ingestion failed"))

    return {"doc_id": doc_id, "chunks_stored": data.get("chunks_stored"), "message": data.get("message")}


@app.post("/query")
async def query_pdf(req: QueryRequest):
    result = await mcp_request({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "query_pdf",
            "arguments": {
                "question": req.question,
                "doc_id": req.doc_id,
                "top_k": 5,
            },
        },
    })

    try:
        content = result["result"]["content"][0]["text"]
        data = json.loads(content)
    except (KeyError, json.JSONDecodeError):
        data = {"success": False, "error": "Unexpected MCP response format"}

    if not data.get("success"):
        raise HTTPException(status_code=500, detail=data.get("error", "Query failed"))

    return {"answer": data.get("answer"), "chunks_used": data.get("chunks_used"), "relevance": data.get("top_chunk_relevance")}


# ── Serve frontend ──────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    with open("static/index.html") as f:
        return f.read()


app.mount("/static", StaticFiles(directory="static"), name="static")
