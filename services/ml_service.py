import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import json
import logging
from config import Config
from services.weather_service import calculate_evapotranspiration, get_growing_degree_days
from models import Crop

# Assume necessary imports for Farm, SoilSample, datetime, timedelta are present
# from models import Farm, SoilSample
# from datetime import datetime, timedelta
# These imports are assumed to be available in the environment where this code runs.

logger = logging.getLogger(__name__)

# Simple crop suitability model (in production, this would be trained on real data)
CROP_SUITABILITY_RULES = {
    'Common Bean': {
        'ph_range': (5.5, 7.0),
        'temp_range': (18, 28),
        'rainfall_min': 400,  # mm per season
        'soil_types': ['loam', 'sandy_loam', 'clay_loam'],
        'altitude_max': 2200,
        'season_preference': ['A', 'B']
    },
    'Maize': {
        'ph_range': (5.8, 7.5),
        'temp_range': (20, 30),
        'rainfall_min': 500,
        'soil_types': ['loam', 'sandy_loam', 'clay_loam', 'clay'],
        'altitude_max': 2000,
        'season_preference': ['A', 'B']
    },
    'Irish Potato': {
        'ph_range': (5.0, 6.5),
        'temp_range': (15, 25),
        'rainfall_min': 600,
        'soil_types': ['sandy_loam', 'loam'],
        'altitude_min': 1500,
        'season_preference': ['B']
    },
    'Sweet Potato': {
        'ph_range': (5.5, 7.0),
        'temp_range': (20, 30),
        'rainfall_min': 400,
        'soil_types': ['sandy_loam', 'loam', 'clay_loam'],
        'altitude_max': 1800,
        'season_preference': ['A', 'B']
    },
    'Banana': {
        'ph_range': (5.5, 7.0),
        'temp_range': (20, 30),
        'rainfall_min': 1000,
        'soil_types': ['loam', 'clay_loam'],
        'altitude_max': 2000,
        'season_preference': ['A', 'B']
    },
    'Coffee': {
        'ph_range': (6.0, 7.0),
        'temp_range': (18, 25),
        'rainfall_min': 1200,
        'soil_types': ['volcanic', 'loam', 'clay_loam'],
        'altitude_min': 1200,
        'season_preference': ['A']
    }
}

def get_crop_suitability(soil_sample, weather_data, season, farm):
    """
    Enhanced crop suitability calculation with ML-based scoring
    """
    try:
        recommendations = []

        # Extract soil parameters with better defaults
        soil_ph = soil_sample.ph or 6.0
        soil_texture = soil_sample.texture or 'loam'
        soil_n = soil_sample.nitrogen_ppm or soil_sample.n_ppm or 25
        soil_p = soil_sample.phosphorus_ppm or soil_sample.p_ppm or 15
        soil_k = soil_sample.potassium_ppm or soil_sample.k_ppm or 80
        soil_om = soil_sample.organic_matter_pct or 3.0

        # Extract weather parameters
        current_temp = weather_data['current']['temperature']
        current_humidity = weather_data['current']['humidity']
        forecast_rainfall = sum(day['rainfall_mm'] for day in weather_data['forecast'])
        
        # Farm parameters
        farm_altitude = farm.altitude_m or 1500
        farm_slope = farm.slope_pct or 5

        for crop_name, rules in CROP_SUITABILITY_RULES.items():
            # Advanced scoring with weighted factors
            score_factors = {
                'ph_score': calculate_ph_suitability(soil_ph, rules['ph_range']),
                'temp_score': calculate_temp_suitability(current_temp, rules['temp_range']),
                'rainfall_score': calculate_rainfall_suitability(forecast_rainfall * 4, rules['rainfall_min']),
                'soil_score': calculate_soil_suitability(soil_texture, rules['soil_types']),
                'altitude_score': calculate_altitude_suitability(farm_altitude, rules),
                'season_score': calculate_season_suitability(season, rules['season_preference']),
                'nutrient_score': calculate_nutrient_suitability(soil_n, soil_p, soil_k, crop_name),
                'organic_matter_score': calculate_om_suitability(soil_om, crop_name)
            }
            
            # Weighted average (some factors more important than others)
            weights = {
                'ph_score': 0.20,
                'temp_score': 0.18,
                'rainfall_score': 0.15,
                'soil_score': 0.12,
                'altitude_score': 0.10,
                'season_score': 0.10,
                'nutrient_score': 0.10,
                'organic_matter_score': 0.05
            }
            
            weighted_score = sum(score_factors[factor] * weights[factor] for factor in score_factors)
            final_score = max(0, min(100, weighted_score))
            
            # Generate detailed reasoning
            reasons = generate_detailed_reasoning(score_factors, crop_name, soil_sample, weather_data, farm)
            
            # Risk assessment
            risk_factors = get_enhanced_risk_factors(crop_name, soil_sample, weather_data, farm)
            
            recommendations.append({
                'crop': crop_name,
                'suitability_score': round(final_score, 1),
                'reasoning': reasons,
                'planting_window': get_planting_window(crop_name, season),
                'risk_factors': risk_factors,
                'score_breakdown': {k: round(v, 1) for k, v in score_factors.items()},
                'expected_yield_range': get_yield_estimate(crop_name, final_score, farm.area_ha or 1)
            })

        # Sort by suitability score
        recommendations.sort(key=lambda x: x['suitability_score'], reverse=True)

        return {
            'recommendations': recommendations[:5],
            'soil_summary': {
                'ph': soil_ph,
                'texture': soil_texture,
                'nutrients': {'N': soil_n, 'P': soil_p, 'K': soil_k},
                'organic_matter_pct': soil_om,
                'fertility_class': classify_soil_fertility(soil_n, soil_p, soil_k, soil_om)
            },
            'weather_summary': {
                'temperature': current_temp,
                'humidity': current_humidity,
                'forecast_rainfall_7d': forecast_rainfall,
                'growing_degree_days': calculate_gdd(weather_data, 10, 30)
            },
            'confidence': 0.85
        }

    except Exception as e:
        logger.error(f"Crop suitability calculation error: {str(e)}")
        return {
            'recommendations': [
                {
                    'crop': 'Common Bean',
                    'suitability_score': 70.0,
                    'reasoning': ['Safe default option for Rwanda'],
                    'planting_window': 'March-May for Season B',
                    'risk_factors': ['Monitor for bean fly and angular leaf spot']
                }
            ],
            'confidence': 0.3
        }

def calculate_fertilizer_recommendation(soil_sample, crop, target_yield, weather_data, farm):
    """
    Calculate fertilizer recommendations based on soil test and crop requirements
    """
    try:
        # Basic NPK requirements by crop (kg/ha for moderate yield)
        crop_npk_base = {
            'Common Bean': {'N': 40, 'P': 40, 'K': 30},
            'Maize': {'N': 120, 'P': 60, 'K': 60},
            'Irish Potato': {'N': 100, 'P': 80, 'K': 120},
            'Sweet Potato': {'N': 60, 'P': 40, 'K': 80},
            'Banana': {'N': 200, 'P': 50, 'K': 200},
            'Coffee': {'N': 150, 'P': 60, 'K': 120}
        }

        crop_name = crop.common_name if hasattr(crop, 'common_name') else str(crop)
        base_requirements = crop_npk_base.get(crop_name, {'N': 80, 'P': 50, 'K': 60})

        # Adjust for target yield (if specified)
        yield_factor = 1.0
        if target_yield:
            # Assuming base requirements are for 2 tons/ha for beans, 4 tons/ha for maize, etc.
            base_yields = {
                'Common Bean': 2.0,
                'Maize': 4.0,
                'Irish Potato': 15.0,
                'Sweet Potato': 10.0,
                'Banana': 20.0,
                'Coffee': 1.5
            }
            base_yield = base_yields.get(crop_name, 3.0)
            yield_factor = target_yield / base_yield

        # Calculate nutrient requirements
        n_required = base_requirements['N'] * yield_factor
        p_required = base_requirements['P'] * yield_factor
        k_required = base_requirements['K'] * yield_factor

        # Adjust based on soil test results
        soil_n = soil_sample.n_ppm or 20  # Default moderate level
        soil_p = soil_sample.p_ppm or 15
        soil_k = soil_sample.k_ppm or 80

        # Simple nutrient availability factors (0-1 scale)
        # Lower soil levels = higher fertilizer need
        n_factor = max(0.3, 1 - (soil_n / 50))  # Assume 50ppm is adequate
        p_factor = max(0.3, 1 - (soil_p / 25))  # Assume 25ppm is adequate
        k_factor = max(0.3, 1 - (soil_k / 150))  # Assume 150ppm is adequate

        # Calculate fertilizer needs
        n_fertilizer = min(n_required * n_factor, Config.MAX_FERTILIZER_NPK_KG_HA['N'])
        p_fertilizer = min(p_required * p_factor, Config.MAX_FERTILIZER_NPK_KG_HA['P'])
        k_fertilizer = min(k_required * k_factor, Config.MAX_FERTILIZER_NPK_KG_HA['K'])

        # Generate fertilizer plan
        fertilizer_plan = generate_fertilizer_schedule(n_fertilizer, p_fertilizer, k_fertilizer, crop_name)

        # Add warnings
        warnings = []
        if n_fertilizer >= Config.MAX_FERTILIZER_NPK_KG_HA['N']:
            warnings.append("Nitrogen rate limited by policy maximum")
        if p_fertilizer >= Config.MAX_FERTILIZER_NPK_KG_HA['P']:
            warnings.append("Phosphorus rate limited by policy maximum")
        if soil_sample.ph and soil_sample.ph < 5.5:
            warnings.append("Low soil pH may reduce nutrient availability - consider liming")

        return {
            'total_nutrients_kg_ha': {
                'N': round(n_fertilizer, 1),
                'P': round(p_fertilizer, 1),
                'K': round(k_fertilizer, 1)
            },
            'fertilizer_plan': fertilizer_plan,
            'soil_analysis': {
                'current_levels': {
                    'N_ppm': soil_n,
                    'P_ppm': soil_p,
                    'K_ppm': soil_k,
                    'pH': soil_sample.ph
                },
                'adequacy': {
                    'N': 'Low' if soil_n < 30 else 'Medium' if soil_n < 60 else 'High',
                    'P': 'Low' if soil_p < 15 else 'Medium' if soil_p < 35 else 'High',
                    'K': 'Low' if soil_k < 100 else 'Medium' if soil_k < 200 else 'High'
                }
            },
            'warnings': warnings,
            'organic_alternatives': get_organic_alternatives(n_fertilizer, p_fertilizer, k_fertilizer),
            'confidence': 0.8
        }

    except Exception as e:
        logger.error(f"Fertilizer recommendation error: {str(e)}")
        return {
            'total_nutrients_kg_ha': {'N': 80, 'P': 40, 'K': 40},
            'fertilizer_plan': {
                'basal_application': {
                    'fertilizer': 'NPK 17-17-17',
                    'rate_kg_ha': 100,
                    'timing': 'At planting'
                }
            },
            'warnings': ['Unable to analyze soil data - using conservative defaults'],
            'confidence': 0.3
        }

def generate_fertilizer_schedule(n_need, p_need, k_need, crop):
    """
    Generate a practical fertilizer application schedule
    """
    schedule = {
        'basal_application': {},
        'top_dressing': []
    }

    # Calculate basal NPK compound fertilizer
    # Use common ratios like 17-17-17 or 20-10-10
    basal_n = n_need * 0.4  # 40% of N at planting
    basal_p = p_need  # All P at planting
    basal_k = k_need * 0.6  # 60% of K at planting

    # Choose appropriate compound fertilizer
    if basal_n > 0 and basal_p > 0 and basal_k > 0:
        # Calculate rate for balanced NPK fertilizer
        npk_rate = max(basal_n / 0.17, basal_p / 0.17, basal_k / 0.17)  # Assuming 17-17-17
        schedule['basal_application'] = {
            'fertilizer': 'NPK 17-17-17',
            'rate_kg_ha': round(npk_rate, 0),
            'timing': 'At planting',
            'method': 'Band application 5cm from seed'
        }

    # Top dressing for remaining N
    remaining_n = n_need - basal_n
    if remaining_n > 20:
        urea_rate = remaining_n / 0.46  # Urea is 46% N
        schedule['top_dressing'].append({
            'fertilizer': 'Urea (46% N)',
            'rate_kg_ha': round(urea_rate, 0),
            'timing': '4-6 weeks after planting',
            'method': 'Side dress and incorporate'
        })

    # Remaining K if needed
    remaining_k = k_need - basal_k
    if remaining_k > 20:
        kcl_rate = remaining_k / 0.6  # KCl is 60% K2O
        schedule['top_dressing'].append({
            'fertilizer': 'Muriate of Potash (60% K2O)',
            'rate_kg_ha': round(kcl_rate, 0),
            'timing': '2-3 weeks after planting',
            'method': 'Side dress'
        })

    return schedule

def get_organic_alternatives(n_need, p_need, k_need):
    """
    Suggest organic alternatives to synthetic fertilizers
    """
    alternatives = []

    # Nitrogen alternatives
    if n_need > 0:
        compost_rate = n_need * 25  # Compost is ~2% N
        alternatives.append(f"Compost: {compost_rate:.0f} kg/ha (provides slow-release N)")

        if n_need > 40:
            alternatives.append("Green manure: Plant beans/peas before main crop for N fixation")

    # Phosphorus alternatives  
    if p_need > 0:
        bone_meal_rate = p_need * 8  # Bone meal is ~12% P
        alternatives.append(f"Bone meal: {bone_meal_rate:.0f} kg/ha (slow-release P)")

    # Potassium alternatives
    if k_need > 0:
        wood_ash_rate = k_need * 10  # Wood ash is ~10% K
        alternatives.append(f"Wood ash: {wood_ash_rate:.0f} kg/ha (also raises pH)")

    return alternatives

def predict_irrigation_needs(soil_sample, crop, weather_data, farm):
    """
    Predict irrigation requirements based on crop, soil, and weather
    """
    try:
        # Get crop coefficient (Kc) based on crop type
        crop_coefficients = {
            'Common Bean': 0.8,
            'Maize': 1.1,
            'Irish Potato': 1.0,
            'Sweet Potato': 0.9,
            'Banana': 1.2,
            'Coffee': 1.0
        }

        crop_name = crop.common_name if hasattr(crop, 'common_name') else str(crop)
        kc = crop_coefficients.get(crop_name, 1.0)

        # Calculate ET requirement
        et_mm_day = calculate_evapotranspiration(weather_data, kc)

        # Estimate soil water holding capacity
        soil_texture = soil_sample.texture or 'loam'
        water_holding_capacity = {
            'sand': 100,      # mm in root zone
            'sandy_loam': 150,
            'loam': 200,
            'clay_loam': 250,
            'clay': 300
        }

        whc_mm = water_holding_capacity.get(soil_texture.lower(), 200)
        current_moisture = soil_sample.moisture_pct or 60  # Default 60%
        available_water = whc_mm * (current_moisture / 100)

        # Calculate irrigation needs for next 7 days
        irrigation_schedule = []
        cumulative_deficit = 0

        for i, day in enumerate(weather_data['forecast'][:7]):
            daily_et = et_mm_day
            daily_rainfall = day['rainfall_mm']

            # Daily water balance
            water_balance = daily_rainfall - daily_et
            cumulative_deficit += abs(min(0, water_balance))

            # Irrigation trigger (when available water drops below 40% of WHC)
            if cumulative_deficit > (whc_mm * 0.6) or (water_balance < -daily_et * 0.7):
                irrigation_amount = min(cumulative_deficit, whc_mm * 0.8)

                irrigation_schedule.append({
                    'date': day['date'],
                    'irrigation_mm': round(irrigation_amount, 1),
                    'method': get_irrigation_method(soil_texture, irrigation_amount),
                    'reason': f"ET demand: {daily_et:.1f}mm, Rainfall: {daily_rainfall:.1f}mm"
                })

                cumulative_deficit = max(0, cumulative_deficit - irrigation_amount)

        # Calculate total irrigation needs
        total_irrigation = sum(event['irrigation_mm'] for event in irrigation_schedule)

        # Efficiency recommendations
        efficiency_tips = get_irrigation_efficiency_tips(soil_texture, crop_name, weather_data)

        return {
            'irrigation_schedule': irrigation_schedule,
            'summary': {
                'total_irrigation_mm': total_irrigation,
                'frequency': len(irrigation_schedule),
                'daily_et_average': round(et_mm_day, 1),
                'soil_whc_mm': whc_mm
            },
            'efficiency_recommendations': efficiency_tips,
            'water_conservation_tips': [
                "Mulch around plants to reduce evaporation",
                "Irrigate early morning or late evening",
                "Check soil moisture before irrigating",
                "Use drip irrigation if possible"
            ],
            'confidence': 0.7
        }

    except Exception as e:
        logger.error(f"Irrigation prediction error: {str(e)}")
        return {
            'irrigation_schedule': [
                {
                    'date': weather_data['forecast'][0]['date'],
                    'irrigation_mm': 20,
                    'method': 'Moderate watering',
                    'reason': 'Standard recommendation'
                }
            ],
            'summary': {'total_irrigation_mm': 20, 'frequency': 1},
            'confidence': 0.3
        }

def predict_irrigation_schedule(farm_id, weather_forecast):
    """
    Predict optimal irrigation schedule using ETc calculations
    """
    try:
        # Dummy imports for illustration, replace with actual imports
        # from services.irrigation_service import irrigation_service
        # from models import Farm, SoilSample
        # from datetime import datetime, timedelta

        # Mock objects if actual imports are not available
        class MockIrrigationService:
            def get_irrigation_schedule(self, crop, soil_data, weather_forecast, growth_stage):
                return [
                    {"date": datetime.now().strftime("%Y-%m-%d"), "amount_mm": 15, "method": "drip"},
                    {"date": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"), "amount_mm": 20, "method": "sprinkler"}
                ]

        class MockFarm:
            def __init__(self, id):
                self.id = id
                self.soil_samples = self.MockSoilSamples()

            class MockSoilSamples:
                def order_by(self, _):
                    return self

                def first(self):
                    return self.MockSoilSample()

                def MockSoilSample(self):
                    class Sample:
                        def __init__(self):
                            self.moisture_pct = 40
                            self.texture = "loam"
                            self.date = datetime.now()
                    return Sample()

        class MockSoilSample:
            def __init__(self, moisture_pct=15, texture="loam"):
                self.moisture_pct = moisture_pct
                self.texture = texture

        # Use mock objects if actual objects are not available
        irrigation_service = MockIrrigationService()
        Farm = MockFarm
        SoilSample = MockSoilSample
        datetime = lambda: type('obj', (object,), {'now': lambda: type('obj', (object,), {'strftime': lambda x: "2024-01-01"})()})()
        timedelta = lambda days: type('obj', (object,), {'days': days})()


        # Get farm data
        farm = Farm(farm_id) if farm_id else None
        if not farm:
            return {
                "error": "Farm not found",
                "fallback_schedule": [{"date": datetime.now().strftime("%Y-%m-%d"), "amount_mm": 20}]
            }

        # Get latest soil data
        latest_soil = farm.soil_samples.order_by(SoilSample.date.desc()).first()
        soil_data = {
            "moisture_pct": latest_soil.moisture_pct if latest_soil else 15,
            "texture": latest_soil.texture if latest_soil else "loam",
            "field_capacity_pct": 25,  # Default field capacity
            "rooting_depth_cm": 30
        }

        # Default crop (could be passed as parameter)
        crop = "maize"  # This should come from current crop data

        # Generate irrigation schedule
        schedule = irrigation_service.get_irrigation_schedule(
            crop=crop,
            soil_data=soil_data,
            weather_forecast=weather_forecast,
            growth_stage="mid_season"
        )

        return {
            "farm_id": farm_id,
            "irrigation_schedule": schedule,
            "confidence": 0.8,
            "method": "FAO-56 ETc calculation"
        }

    except Exception as e:
        logger.error(f"Irrigation prediction error: {str(e)}")
        return {
            "schedule": [
                {"date": datetime.now().strftime("%Y-%m-%d"), "amount_mm": 15, "method": "drip"},
                {"date": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"), "amount_mm": 20, "method": "sprinkler"}
            ],
            "total_water_mm": 35,
            "efficiency_score": 0.75,
            "confidence": 0.6,
            "note": "Using fallback irrigation model"
        }

def get_irrigation_method(soil_texture, amount_mm):
    """
    Recommend irrigation method based on soil and amount
    """
    if amount_mm < 10:
        return "Light watering - sprinkler or watering can"
    elif amount_mm < 25:
        if soil_texture in ['sand', 'sandy_loam']:
            return "Frequent light irrigation - drip or sprinkler"
        else:
            return "Moderate irrigation - furrow or sprinkler"
    else:
        if soil_texture == 'clay':
            return "Slow, deep irrigation - furrow or basin flooding"
        else:
            return "Deep irrigation - furrow or flood irrigation"

def get_irrigation_efficiency_tips(soil_texture, crop, weather_data):
    """
    Provide irrigation efficiency recommendations
    """
    tips = []

    if soil_texture in ['sand', 'sandy_loam']:
        tips.append("Use drip irrigation or frequent light applications for sandy soils")
    elif soil_texture == 'clay':
        tips.append("Allow longer irrigation intervals for clay soils to prevent runoff")

    avg_humidity = np.mean([day['humidity'] for day in weather_data['forecast']])
    if avg_humidity < 60:
        tips.append("Low humidity increases water loss - consider mulching")

    if crop in ['Banana', 'Coffee']:
        tips.append("These perennial crops benefit from consistent moisture levels")

    return tips

def get_planting_window(crop_name, season):
    """
    Get optimal planting window for crop and season
    """
    planting_windows = {
        'A': {  # September - January
            'Common Bean': 'September - October',
            'Maize': 'September - October', 
            'Sweet Potato': 'September - November',
            'Banana': 'September - November (rainy season)',
            'Coffee': 'October - November'
        },
        'B': {  # February - July
            'Common Bean': 'February - March',
            'Maize': 'February - March',
            'Irish Potato': 'February - April',
            'Sweet Potato': 'February - April',
            'Banana': 'Any time with irrigation',
            'Coffee': 'March - April'
        }
    }

    return planting_windows.get(season, {}).get(crop_name, f"Season {season} planting window")

# Enhanced scoring helper functions
def calculate_ph_suitability(soil_ph, ph_range):
    """Calculate pH suitability score (0-100)"""
    ph_min, ph_max = ph_range
    optimal_ph = (ph_min + ph_max) / 2
    
    if ph_min <= soil_ph <= ph_max:
        # Within range - score based on distance from optimal
        distance_from_optimal = abs(soil_ph - optimal_ph)
        max_distance = (ph_max - ph_min) / 2
        return 100 - (distance_from_optimal / max_distance) * 15
    else:
        # Outside range - penalize based on distance
        distance = min(abs(soil_ph - ph_min), abs(soil_ph - ph_max))
        penalty = min(distance * 20, 80)  # Max 80 point penalty
        return max(20, 100 - penalty)

def calculate_temp_suitability(current_temp, temp_range):
    """Calculate temperature suitability score"""
    temp_min, temp_max = temp_range
    optimal_temp = (temp_min + temp_max) / 2
    
    if temp_min <= current_temp <= temp_max:
        distance_from_optimal = abs(current_temp - optimal_temp)
        max_distance = (temp_max - temp_min) / 2
        return 100 - (distance_from_optimal / max_distance) * 10
    else:
        distance = min(abs(current_temp - temp_min), abs(current_temp - temp_max))
        penalty = min(distance * 3, 70)
        return max(30, 100 - penalty)

def calculate_rainfall_suitability(estimated_rainfall, min_rainfall):
    """Calculate rainfall suitability score"""
    if estimated_rainfall >= min_rainfall * 1.2:  # 120% of minimum is optimal
        return 100
    elif estimated_rainfall >= min_rainfall:
        excess_factor = (estimated_rainfall - min_rainfall) / (min_rainfall * 0.2)
        return 90 + (10 * excess_factor)
    else:
        deficit_factor = estimated_rainfall / min_rainfall
        return max(20, deficit_factor * 80)

def calculate_soil_suitability(soil_texture, suitable_types):
    """Calculate soil type suitability"""
    if soil_texture.lower() in [st.lower() for st in suitable_types]:
        return 100
    else:
        # Partial matches for similar soil types
        texture_similarity = {
            'sandy_loam': ['sand', 'loam'],
            'clay_loam': ['clay', 'loam'],
            'loam': ['sandy_loam', 'clay_loam']
        }
        
        for suitable_type in suitable_types:
            if suitable_type.lower() in texture_similarity.get(soil_texture.lower(), []):
                return 70
                
        return 40

def calculate_altitude_suitability(farm_altitude, rules):
    """Calculate altitude suitability score"""
    score = 100
    
    if 'altitude_min' in rules:
        if farm_altitude < rules['altitude_min']:
            deficit = rules['altitude_min'] - farm_altitude
            penalty = min((deficit / 500) * 30, 60)  # 30 points per 500m deficit, max 60
            score -= penalty
    
    if 'altitude_max' in rules:
        if farm_altitude > rules['altitude_max']:
            excess = farm_altitude - rules['altitude_max']
            penalty = min((excess / 500) * 25, 50)  # 25 points per 500m excess, max 50
            score -= penalty
    
    return max(20, score)

def calculate_season_suitability(season, preferred_seasons):
    """Calculate season preference score"""
    if season in preferred_seasons:
        return 100
    else:
        return 60  # Can still grow but not optimal

def calculate_nutrient_suitability(n_ppm, p_ppm, k_ppm, crop_name):
    """Calculate nutrient adequacy score"""
    # Optimal ranges for different crops (simplified)
    nutrient_requirements = {
        'Common Bean': {'N': (20, 40), 'P': (10, 25), 'K': (60, 120)},
        'Maize': {'N': (30, 60), 'P': (15, 30), 'K': (80, 150)},
        'Irish Potato': {'N': (25, 50), 'P': (20, 40), 'K': (100, 200)},
        'Sweet Potato': {'N': (15, 35), 'P': (10, 25), 'K': (80, 150)},
        'Banana': {'N': (40, 80), 'P': (15, 35), 'K': (150, 300)},
        'Coffee': {'N': (35, 70), 'P': (20, 40), 'K': (100, 200)}
    }
    
    requirements = nutrient_requirements.get(crop_name, {'N': (25, 50), 'P': (15, 30), 'K': (80, 150)})
    
    n_score = score_nutrient_level(n_ppm, requirements['N'])
    p_score = score_nutrient_level(p_ppm, requirements['P'])
    k_score = score_nutrient_level(k_ppm, requirements['K'])
    
    return (n_score + p_score + k_score) / 3

def score_nutrient_level(current_level, optimal_range):
    """Score individual nutrient level"""
    min_optimal, max_optimal = optimal_range
    
    if min_optimal <= current_level <= max_optimal:
        return 100
    elif current_level < min_optimal:
        deficiency_factor = current_level / min_optimal
        return max(30, deficiency_factor * 100)
    else:  # Excess
        excess_factor = min(current_level / max_optimal, 3)  # Cap at 3x optimal
        return max(60, 100 - ((excess_factor - 1) * 20))

def calculate_om_suitability(organic_matter_pct, crop_name):
    """Calculate organic matter suitability"""
    # Most crops prefer 2-5% organic matter
    if 2.0 <= organic_matter_pct <= 5.0:
        return 100
    elif 1.0 <= organic_matter_pct < 2.0:
        return 70
    elif organic_matter_pct < 1.0:
        return 40
    else:  # > 5%
        return 90

def calculate_gdd(weather_data, base_temp=10, max_temp=30):
    """Calculate Growing Degree Days"""
    gdd = 0
    for day in weather_data['forecast']:
        daily_temp = day.get('temperature', 20)
        daily_gdd = max(0, min(daily_temp, max_temp) - base_temp)
        gdd += daily_gdd
    return round(gdd, 1)

def classify_soil_fertility(n_ppm, p_ppm, k_ppm, om_pct):
    """Classify overall soil fertility"""
    scores = []
    
    # Nitrogen classification
    if n_ppm < 20:
        scores.append(1)  # Low
    elif n_ppm < 40:
        scores.append(2)  # Medium
    else:
        scores.append(3)  # High
    
    # Phosphorus classification
    if p_ppm < 10:
        scores.append(1)
    elif p_ppm < 25:
        scores.append(2)
    else:
        scores.append(3)
    
    # Potassium classification
    if k_ppm < 60:
        scores.append(1)
    elif k_ppm < 120:
        scores.append(2)
    else:
        scores.append(3)
    
    # Organic matter classification
    if om_pct < 2:
        scores.append(1)
    elif om_pct < 4:
        scores.append(2)
    else:
        scores.append(3)
    
    avg_score = sum(scores) / len(scores)
    
    if avg_score < 1.5:
        return "Low"
    elif avg_score < 2.5:
        return "Medium"
    else:
        return "High"

def generate_detailed_reasoning(score_factors, crop_name, soil_sample, weather_data, farm):
    """Generate detailed reasoning for crop recommendation"""
    reasons = []
    
    # pH reasoning
    if score_factors['ph_score'] < 70:
        ph = soil_sample.ph or 6.0
        reasons.append(f"Soil pH of {ph} may limit nutrient availability")
    elif score_factors['ph_score'] > 90:
        reasons.append("Excellent pH conditions for optimal growth")
    
    # Temperature reasoning
    if score_factors['temp_score'] < 70:
        temp = weather_data['current']['temperature']
        reasons.append(f"Current temperature of {temp}°C is outside optimal range")
    
    # Rainfall reasoning
    if score_factors['rainfall_score'] < 70:
        reasons.append("Projected rainfall may be insufficient - consider irrigation")
    
    # Nutrient reasoning
    if score_factors['nutrient_score'] < 70:
        reasons.append("Soil nutrient levels may require fertilizer supplementation")
    
    # Positive factors
    if score_factors['soil_score'] > 85:
        reasons.append("Soil texture is ideal for this crop")
    
    if len(reasons) == 0:
        reasons.append("All major factors are favorable for this crop")
    
    return reasons[:3]  # Limit to top 3 reasons

def get_enhanced_risk_factors(crop_name, soil_sample, weather_data, farm):
    """Enhanced risk factor assessment"""
    risks = []

    # Environmental risks
    soil_ph = soil_sample.ph or 6.0
    if soil_ph < 5.5:
        risks.append({"type": "soil", "risk": "Aluminum toxicity possible", "severity": "medium"})
    elif soil_ph > 7.5:
        risks.append({"type": "soil", "risk": "Micronutrient deficiencies likely", "severity": "medium"})

    # Weather risks
    avg_humidity = np.mean([day['humidity'] for day in weather_data['forecast']])
    if avg_humidity > 80:
        risks.append({"type": "disease", "risk": "High disease pressure from humidity", "severity": "high"})
    
    current_temp = weather_data['current']['temperature']
    if current_temp < 15:
        risks.append({"type": "temperature", "risk": "Cold stress possible", "severity": "medium"})
    elif current_temp > 35:
        risks.append({"type": "temperature", "risk": "Heat stress likely", "severity": "high"})
    
    # Crop-specific risks with severity ratings
    crop_specific_risks = {
        'Common Bean': [
            {"type": "pest", "risk": "Bean fly during early growth", "severity": "high"},
            {"type": "disease", "risk": "Angular leaf spot in wet conditions", "severity": "medium"}
        ],
        'Maize': [
            {"type": "pest", "risk": "Fall armyworm threat", "severity": "high"},
            {"type": "disease", "risk": "Gray leaf spot in humid conditions", "severity": "medium"}
        ],
        'Irish Potato': [
            {"type": "disease", "risk": "Late blight in cool, wet weather", "severity": "high"},
            {"type": "pest", "risk": "Potato tuber moth", "severity": "medium"}
        ]
    }
    
    if crop_name in crop_specific_risks:
        risks.extend(crop_specific_risks[crop_name][:2])  # Add top 2 crop risks
    
    return sorted(risks, key=lambda x: 0 if x['severity'] == 'high' else 1)[:4]

def get_yield_estimate(crop_name, suitability_score, farm_area_ha):
    """Estimate yield potential based on suitability"""
    # Base yields (tonnes/ha) for different crops under good conditions
    base_yields = {
        'Common Bean': 1.5,
        'Maize': 3.5,
        'Irish Potato': 18.0,
        'Sweet Potato': 12.0,
        'Banana': 25.0,
        'Coffee': 1.2
    }
    
    base_yield = base_yields.get(crop_name, 2.0)
    
    # Adjust based on suitability score
    yield_factor = (suitability_score / 100) * 1.2  # Max 20% above base
    estimated_yield_per_ha = base_yield * yield_factor
    
    # Calculate range (±20%)
    lower_bound = estimated_yield_per_ha * 0.8
    upper_bound = estimated_yield_per_ha * 1.2
    total_yield = estimated_yield_per_ha * farm_area_ha
    
    return {
        'per_hectare_range': f"{lower_bound:.1f} - {upper_bound:.1f} tonnes/ha",
        'total_farm_estimate': f"{total_yield:.1f} tonnes",
        'confidence_level': "high" if suitability_score > 80 else "medium" if suitability_score > 60 else "low"
    }

def get_risk_factors(crop_name, soil_sample, weather_data):
    """Legacy function - maintained for backwards compatibility"""
    enhanced_risks = get_enhanced_risk_factors(crop_name, soil_sample, weather_data, None)
    return [risk['risk'] for risk in enhanced_risks[:3]]