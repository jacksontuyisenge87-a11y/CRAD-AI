import requests
import json
import os
from datetime import datetime, timedelta
from config import Config
import logging

logger = logging.getLogger(__name__)

def get_weather_data(location_geojson=None, days=7):
    """
    Get weather data from OpenWeather API
    """
    try:
        api_key = os.environ.get("WEATHER_API_KEY")
        if not api_key:
            logger.warning("No weather API key found, using default data")
            return get_default_weather_data()
        
        # Default to Kigali coordinates if no location provided
        lat, lon = -1.9441, 30.0619  # Kigali, Rwanda
        
        if location_geojson:
            try:
                location = json.loads(location_geojson)
                if location.get('type') == 'Point':
                    lon, lat = location['coordinates']
            except:
                logger.warning("Could not parse location, using Kigali coordinates")
        
        # Get current weather
        current_url = f"{Config.OPENWEATHER_BASE_URL}/weather"
        current_params = {
            'lat': lat,
            'lon': lon,
            'appid': api_key,
            'units': 'metric'
        }
        
        current_response = requests.get(current_url, params=current_params)
        current_data = current_response.json()
        
        # Get forecast
        forecast_url = f"{Config.OPENWEATHER_BASE_URL}/forecast"
        forecast_params = {
            'lat': lat,
            'lon': lon,
            'appid': api_key,
            'units': 'metric',
            'cnt': min(days * 8, 40)  # 3-hour intervals, max 40 (5 days)
        }
        
        forecast_response = requests.get(forecast_url, params=forecast_params)
        forecast_data = forecast_response.json()
        
        # Process weather data
        processed_data = {
            'current': {
                'temperature': current_data['main']['temp'],
                'humidity': current_data['main']['humidity'],
                'rainfall_mm': current_data.get('rain', {}).get('1h', 0),
                'wind_speed': current_data['wind']['speed'],
                'pressure': current_data['main']['pressure'],
                'description': current_data['weather'][0]['description']
            },
            'forecast': []
        }
        
        # Process forecast data
        daily_forecast = {}
        for item in forecast_data.get('list', []):
            date = datetime.fromtimestamp(item['dt']).date()
            if date not in daily_forecast:
                daily_forecast[date] = {
                    'date': date.isoformat(),
                    'temp_max': item['main']['temp_max'],
                    'temp_min': item['main']['temp_min'],
                    'humidity': item['main']['humidity'],
                    'rainfall_mm': item.get('rain', {}).get('3h', 0),
                    'wind_speed': item['wind']['speed'],
                    'description': item['weather'][0]['description']
                }
            else:
                # Update with max/min values
                daily_forecast[date]['temp_max'] = max(daily_forecast[date]['temp_max'], item['main']['temp_max'])
                daily_forecast[date]['temp_min'] = min(daily_forecast[date]['temp_min'], item['main']['temp_min'])
                daily_forecast[date]['rainfall_mm'] += item.get('rain', {}).get('3h', 0)
        
        processed_data['forecast'] = list(daily_forecast.values())
        
        return processed_data
        
    except Exception as e:
        logger.error(f"Weather API error: {str(e)}")
        return get_default_weather_data()

def get_default_weather_data():
    """
    Return typical Rwanda weather data when API is unavailable
    """
    return {
        'current': {
            'temperature': 22.0,
            'humidity': 75,
            'rainfall_mm': 0,
            'wind_speed': 3.5,
            'pressure': 1013,
            'description': 'partly cloudy'
        },
        'forecast': [
            {
                'date': (datetime.now() + timedelta(days=i)).date().isoformat(),
                'temp_max': 25 + (i % 3),
                'temp_min': 18 + (i % 2),
                'humidity': 70 + (i * 2),
                'rainfall_mm': 5 if i % 3 == 0 else 0,
                'wind_speed': 3.0 + (i * 0.5),
                'description': 'partly cloudy'
            } for i in range(7)
        ]
    }

def calculate_evapotranspiration(weather_data, crop_coefficient=1.0):
    """
    Calculate reference evapotranspiration (ET0) using simplified Penman equation
    """
    try:
        current = weather_data['current']
        temp = current['temperature']
        humidity = current['humidity']
        wind_speed = current['wind_speed']
        
        # Simplified ET0 calculation (mm/day)
        # This is a basic approximation - real calculations need more meteorological data
        delta = 4098 * (0.6108 * 2.7183 ** (17.27 * temp / (temp + 237.3))) / ((temp + 237.3) ** 2)
        gamma = 0.665  # Psychrometric constant (kPa/°C)
        
        et0 = (delta * (temp) + gamma * 2.5 * wind_speed * (0.01 * (100 - humidity))) / (delta + gamma)
        
        # Adjust by crop coefficient
        etc = et0 * crop_coefficient
        
        return max(0, etc)  # Ensure non-negative
        
    except Exception as e:
        logger.error(f"ET calculation error: {str(e)}")
        return 4.0  # Default 4mm/day for Rwanda

def get_growing_degree_days(weather_data, base_temp=10, max_temp=30):
    """
    Calculate Growing Degree Days from forecast data
    """
    try:
        gdd_total = 0
        for day in weather_data['forecast']:
            avg_temp = (day['temp_max'] + day['temp_min']) / 2
            daily_gdd = max(0, min(avg_temp - base_temp, max_temp - base_temp))
            gdd_total += daily_gdd
        
        return gdd_total
        
    except Exception as e:
        logger.error(f"GDD calculation error: {str(e)}")
        return 100  # Default value
