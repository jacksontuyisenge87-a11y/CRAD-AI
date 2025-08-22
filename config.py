import os
from datetime import timedelta

class Config:
    # API Keys
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY")
    
    # Regional settings
    REGION_DEFAULT = os.environ.get("REGION_DEFAULT", "RW")
    TZ_DEFAULT = os.environ.get("TZ_DEFAULT", "Africa/Kigali")
    
    # JWT settings
    JWT_SECRET = os.environ.get("JWT_SECRET", "change_me_in_production")
    JWT_EXPIRATION = timedelta(hours=24)
    
    # Weather API settings
    OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"
    
    # Policy limits (Rwanda-specific defaults)
    MAX_FERTILIZER_NPK_KG_HA = {
        "N": 200,
        "P": 100,
        "K": 150
    }
    
    BANNED_PESTICIDES_RW = [
        "DDT",
        "Endosulfan",
        "Paraquat",
        "2,4-D"
    ]
    
    # Crop growing seasons
    SEASONS = {
        "A": {"start": "09-01", "end": "01-31", "name": "Season A (Sept-Jan)"},
        "B": {"start": "02-01", "end": "07-31", "name": "Season B (Feb-Jul)"}
    }
