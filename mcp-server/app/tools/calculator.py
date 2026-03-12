from mcp.server.fastmcp import FastMCP

mcp = FastMCP("calculator-tools")


@mcp.tool()
def add(a: int, b: int) -> int:
    """
    Add two numbers
    """
    return a + b


@mcp.tool()
def multiply(a: int, b: int) -> int:
    """
    Multiply numbers
    """
    return a * b
