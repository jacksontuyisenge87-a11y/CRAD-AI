from datetime import datetime, timedelta
import json
import re
from config import Config
import logging

logger = logging.getLogger(__name__)

def validate_coordinates(lat, lon):
    """
    Validate latitude and longitude coordinates
    """
    try:
        lat = float(lat)
        lon = float(lon)
        
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return True, lat, lon
        else:
            return False, None, None
    except (ValueError, TypeError):
        return False, None, None

def parse_geojson(geojson_string):
    """
    Parse and validate GeoJSON string
    """
    try:
        if not geojson_string:
            return None
        
        geojson = json.loads(geojson_string)
        
        # Basic validation for Point geometry
        if geojson.get('type') == 'Point' and 'coordinates' in geojson:
            coordinates = geojson['coordinates']
            if len(coordinates) == 2:
                lon, lat = coordinates
                is_valid, _, _ = validate_coordinates(lat, lon)
                if is_valid:
                    return geojson
        
        return None
        
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        logger.error(f"GeoJSON parsing error: {str(e)}")
        return None

def get_current_season(date=None):
    """
    Determine current growing season based on date
    """
    if date is None:
        date = datetime.now()
    
    month = date.month
    
    # Season A: September (9) to January (1)
    # Season B: February (2) to July (7)
    if month in [9, 10, 11, 12, 1]:
        return 'A'
    elif month in [2, 3, 4, 5, 6, 7]:
        return 'B'
    else:
        return 'A'  # Default to Season A for August

def format_date_for_display(date):
    """
    Format date for user display
    """
    if isinstance(date, str):
        try:
            date = datetime.fromisoformat(date.replace('Z', '+00:00'))
        except ValueError:
            return date
    
    if isinstance(date, datetime):
        return date.strftime("%B %d, %Y")
    
    return str(date)

def sanitize_input(input_string, max_length=1000):
    """
    Sanitize user input to prevent XSS and injection attacks
    """
    if not input_string:
        return ""
    
    # Remove HTML tags
    clean_text = re.sub(r'<[^>]*>', '', str(input_string))
    
    # Remove potentially dangerous characters
    clean_text = re.sub(r'[<>&"\']', '', clean_text)
    
    # Limit length
    clean_text = clean_text[:max_length]
    
    return clean_text.strip()

def validate_soil_data(soil_data):
    """
    Validate soil sample data
    """
    errors = []
    
    # pH validation
    if 'ph' in soil_data and soil_data['ph'] is not None:
        try:
            ph = float(soil_data['ph'])
            if not (0 <= ph <= 14):
                errors.append("pH must be between 0 and 14")
        except (ValueError, TypeError):
            errors.append("pH must be a number")
    
    # Nutrient validations (ppm)
    nutrients = ['n_ppm', 'p_ppm', 'k_ppm']
    for nutrient in nutrients:
        if nutrient in soil_data and soil_data[nutrient] is not None:
            try:
                value = float(soil_data[nutrient])
                if value < 0 or value > 10000:  # Reasonable upper limit
                    errors.append(f"{nutrient} must be between 0 and 10000 ppm")
            except (ValueError, TypeError):
                errors.append(f"{nutrient} must be a number")
    
    # Percentage validations
    percentages = ['om_pct', 'moisture_pct']
    for pct in percentages:
        if pct in soil_data and soil_data[pct] is not None:
            try:
                value = float(soil_data[pct])
                if not (0 <= value <= 100):
                    errors.append(f"{pct} must be between 0 and 100%")
            except (ValueError, TypeError):
                errors.append(f"{pct} must be a percentage (0-100)")
    
    return errors

def check_policy_compliance(recommendations, region="RW"):
    """
    Check if recommendations comply with regional policies
    """
    warnings = []
    
    # Check fertilizer limits
    if 'total_nutrients_kg_ha' in recommendations:
        nutrients = recommendations['total_nutrients_kg_ha']
        
        if nutrients.get('N', 0) > Config.MAX_FERTILIZER_NPK_KG_HA['N']:
            warnings.append(f"Nitrogen rate {nutrients['N']} kg/ha exceeds policy limit of {Config.MAX_FERTILIZER_NPK_KG_HA['N']} kg/ha")
        
        if nutrients.get('P', 0) > Config.MAX_FERTILIZER_NPK_KG_HA['P']:
            warnings.append(f"Phosphorus rate {nutrients['P']} kg/ha exceeds policy limit of {Config.MAX_FERTILIZER_NPK_KG_HA['P']} kg/ha")
        
        if nutrients.get('K', 0) > Config.MAX_FERTILIZER_NPK_KG_HA['K']:
            warnings.append(f"Potassium rate {nutrients['K']} kg/ha exceeds policy limit of {Config.MAX_FERTILIZER_NPK_KG_HA['K']} kg/ha")
    
    # Check for banned substances
    if 'pesticides' in recommendations:
        for pesticide in recommendations['pesticides']:
            pesticide_name = pesticide.get('name', '').upper()
            if any(banned.upper() in pesticide_name for banned in Config.BANNED_PESTICIDES_RW):
                warnings.append(f"Pesticide {pesticide_name} is banned in {region}")
    
    return warnings

def calculate_farm_area_ha(geojson):
    """
    Calculate approximate farm area from GeoJSON (simplified calculation)
    """
    try:
        if not geojson:
            return None
        
        geometry = json.loads(geojson) if isinstance(geojson, str) else geojson
        
        if geometry.get('type') == 'Polygon':
            coordinates = geometry.get('coordinates', [])[0]  # Outer ring
            if len(coordinates) >= 4:
                # Simple polygon area calculation (very approximate for lat/lon)
                # In production, use proper geospatial libraries like Shapely
                area_deg_sq = 0
                n = len(coordinates)
                
                for i in range(n):
                    j = (i + 1) % n
                    area_deg_sq += coordinates[i][0] * coordinates[j][1]
                    area_deg_sq -= coordinates[j][0] * coordinates[i][1]
                
                area_deg_sq = abs(area_deg_sq) / 2.0
                
                # Convert to hectares (very rough approximation)
                # 1 degree ≈ 111 km at equator, so 1 deg² ≈ 12,321 km² ≈ 1,232,100 ha
                area_ha = area_deg_sq * 1232100
                
                return round(area_ha, 2)
        
        return None
        
    except Exception as e:
        logger.error(f"Area calculation error: {str(e)}")
        return None

def format_recommendation_summary(recommendation):
    """
    Format recommendation data for display
    """
    try:
        if isinstance(recommendation.response_json, str):
            response = json.loads(recommendation.response_json)
        else:
            response = recommendation.response_json or {}
        
        summary = {
            'id': recommendation.id,
            'type': recommendation.recommendation_type,
            'date': format_date_for_display(recommendation.created_at),
            'confidence': recommendation.confidence_score or 0.8,
            'summary_text': ""
        }
        
        # Generate summary text based on type
        if recommendation.recommendation_type == 'crop':
            crops = response.get('recommendations', [])
            if crops:
                top_crop = crops[0]
                summary['summary_text'] = f"Recommended: {top_crop.get('crop', 'Unknown')} (Score: {top_crop.get('suitability_score', 0)})"
        
        elif recommendation.recommendation_type == 'fertilizer':
            nutrients = response.get('total_nutrients_kg_ha', {})
            npk_text = f"N:{nutrients.get('N', 0)} P:{nutrients.get('P', 0)} K:{nutrients.get('K', 0)} kg/ha"
            summary['summary_text'] = f"Fertilizer: {npk_text}"
        
        elif recommendation.recommendation_type == 'irrigation':
            irrigation_summary = response.get('summary', {})
            total_irrigation = irrigation_summary.get('total_irrigation_mm', 0)
            frequency = irrigation_summary.get('frequency', 0)
            summary['summary_text'] = f"Irrigation: {total_irrigation}mm in {frequency} applications"
        
        return summary
        
    except Exception as e:
        logger.error(f"Recommendation formatting error: {str(e)}")
        return {
            'id': recommendation.id,
            'type': recommendation.recommendation_type,
            'date': format_date_for_display(recommendation.created_at),
            'summary_text': "Error formatting recommendation",
            'confidence': 0.3
        }

def get_rwandan_location_suggestions():
    """
    Get common Rwandan locations for form suggestions
    """
    return [
        {"name": "Kigali", "coordinates": [30.0619, -1.9441]},
        {"name": "Musanze", "coordinates": [29.6348, -1.4996]},
        {"name": "Huye", "coordinates": [29.7395, -2.5951]},
        {"name": "Rubavu", "coordinates": [29.3267, -1.6792]},
        {"name": "Rusizi", "coordinates": [28.9097, -2.4840]},
        {"name": "Muhanga", "coordinates": [29.7564, -2.0853]},
        {"name": "Kayonza", "coordinates": [30.6235, -1.8834]},
        {"name": "Nyagatare", "coordinates": [30.3311, -1.2954]},
        {"name": "Rwamagana", "coordinates": [30.4346, -1.9485]},
        {"name": "Bugesera", "coordinates": [30.2041, -2.2017]}
    ]
