from mcp.server.fastmcp import FastMCP
from app.tools.calculator import add, multiply
from app.tools.weather import weather

mcp = FastMCP("Production MCP Server")

# Register tools
mcp.tool()(add)
mcp.tool()(multiply)
mcp.tool()(weather)

# app = mcp
# app = mcp.sse_app()
app = mcp.streamable_http_app()
