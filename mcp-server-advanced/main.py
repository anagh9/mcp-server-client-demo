from mcp.server.fastmcp import FastMCP
from app.tools.pdf_ingest import ingest_pdf
from app.tools.pdf_query import query_pdf

mcp = FastMCP("PDF RAG MCP Server")

# Register tools
mcp.tool()(ingest_pdf)
mcp.tool()(query_pdf)

# Streamable HTTP transport (MCP 1.x standard)
app = mcp.streamable_http_app()

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
