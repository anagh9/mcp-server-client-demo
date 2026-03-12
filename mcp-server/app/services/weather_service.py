def get_weather(city: str):
    # mock service
    data = {
        "delhi": "35°C Sunny",
        "mumbai": "30°C Humid",
        "bangalore": "25°C Cloudy"
    }

    return data.get(city.lower(), "Weather data not available")
