from mcp.server.fastmcp import FastMCP
from app.services.weather_service import get_weather

mcp = FastMCP("weather-tools")


@mcp.tool()
def weather(city: str) -> str:
    """
    Get weather of a city
    """
    return get_weather(city)
