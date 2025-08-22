
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta
import math

logger = logging.getLogger(__name__)

class IrrigationService:
    """
    Irrigation scheduling service using FAO-56 ETc calculations
    """
    
    # Crop coefficients (Kc) for different growth stages
    CROP_COEFFICIENTS = {
        "maize": {
            "initial": 0.3,
            "development": 0.7,
            "mid_season": 1.2,
            "late_season": 0.6
        },
        "common_bean": {
            "initial": 0.4,
            "development": 0.7,
            "mid_season": 1.15,
            "late_season": 0.8
        },
        "irish_potato": {
            "initial": 0.5,
            "development": 0.75,
            "mid_season": 1.15,
            "late_season": 0.85
        },
        "rice": {
            "initial": 1.05,
            "development": 1.1,
            "mid_season": 1.2,
            "late_season": 0.9
        }
    }
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def calculate_etc(self, crop: str, growth_stage: str, et0: float) -> float:
        """
        Calculate crop evapotranspiration (ETc) using FAO-56 method
        ETc = Kc × ET0
        """
        try:
            crop_lower = crop.lower().replace(" ", "_")
            if crop_lower not in self.CROP_COEFFICIENTS:
                # Default coefficient for unknown crops
                kc = 0.8
            else:
                kc = self.CROP_COEFFICIENTS[crop_lower].get(growth_stage.lower(), 0.8)
            
            etc = kc * et0
            return round(etc, 2)
            
        except Exception as e:
            self.logger.error(f"ETc calculation error: {str(e)}")
            return 0.8 * et0  # Fallback calculation
    
    def calculate_et0_penman_monteith(self, weather_data: Dict[str, Any]) -> float:
        """
        Simplified ET0 calculation using temperature-based method
        (For full Penman-Monteith, would need wind speed, humidity, radiation)
        """
        try:
            temp_max = weather_data.get('temp_max', 25)
            temp_min = weather_data.get('temp_min', 15)
            temp_mean = (temp_max + temp_min) / 2
            
            # Simplified Hargreaves equation as approximation
            # ET0 = 0.0023 × (Tmean + 17.8) × sqrt(Tmax - Tmin) × Ra
            # Using simplified version for demonstration
            et0 = 0.0135 * (temp_mean + 17.8) * math.sqrt(abs(temp_max - temp_min))
            
            return round(max(et0, 0.5), 2)  # Minimum 0.5mm/day
            
        except Exception as e:
            self.logger.error(f"ET0 calculation error: {str(e)}")
            return 3.0  # Default ET0 for Rwanda conditions
    
    def get_irrigation_schedule(self, crop: str, soil_data: Dict[str, Any], 
                              weather_forecast: List[Dict[str, Any]], 
                              growth_stage: str = "mid_season") -> Dict[str, Any]:
        """
        Generate irrigation schedule recommendations
        """
        try:
            # Calculate current soil water deficit
            field_capacity = soil_data.get('field_capacity_pct', 25)
            current_moisture = soil_data.get('moisture_pct', 15)
            soil_depth_cm = soil_data.get('rooting_depth_cm', 30)
            
            # Water deficit calculation
            water_deficit_mm = (field_capacity - current_moisture) * soil_depth_cm / 10
            
            # Calculate daily water requirements for next 7 days
            daily_requirements = []
            cumulative_deficit = max(water_deficit_mm, 0)
            
            for i, day_weather in enumerate(weather_forecast[:7]):
                # Calculate ET0 for the day
                et0 = self.calculate_et0_penman_monteith(day_weather)
                
                # Calculate crop ETc
                etc = self.calculate_etc(crop, growth_stage, et0)
                
                # Account for rainfall
                rainfall = day_weather.get('rainfall_mm', 0)
                effective_rainfall = min(rainfall * 0.8, etc)  # 80% efficiency
                
                # Net irrigation need
                net_irrigation = max(etc - effective_rainfall, 0)
                cumulative_deficit += net_irrigation
                
                # Determine if irrigation is needed
                irrigation_needed = cumulative_deficit > 15  # Threshold: 15mm deficit
                irrigation_amount = min(cumulative_deficit, 25) if irrigation_needed else 0
                
                if irrigation_needed:
                    cumulative_deficit -= irrigation_amount
                
                daily_requirements.append({
                    "date": (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d"),
                    "et0_mm": et0,
                    "etc_mm": etc,
                    "rainfall_mm": rainfall,
                    "net_irrigation_mm": net_irrigation,
                    "cumulative_deficit_mm": round(cumulative_deficit, 1),
                    "irrigation_needed": irrigation_needed,
                    "irrigation_amount_mm": round(irrigation_amount, 1)
                })
            
            # Generate recommendations
            next_irrigation = next((day for day in daily_requirements if day["irrigation_needed"]), None)
            
            recommendations = {
                "crop": crop,
                "growth_stage": growth_stage,
                "current_soil_moisture_pct": current_moisture,
                "field_capacity_pct": field_capacity,
                "current_deficit_mm": round(water_deficit_mm, 1),
                "next_irrigation": next_irrigation,
                "weekly_schedule": daily_requirements,
                "irrigation_method_recommendations": self._get_method_recommendations(soil_data),
                "water_conservation_tips": self._get_conservation_tips(),
                "generated_at": datetime.now().isoformat()
            }
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Irrigation scheduling error: {str(e)}")
            return {
                "error": "Unable to generate irrigation schedule",
                "message": str(e),
                "fallback_recommendation": "Water when top 5cm of soil feels dry"
            }
    
    def _get_method_recommendations(self, soil_data: Dict[str, Any]) -> List[str]:
        """Get irrigation method recommendations based on soil"""
        recommendations = []
        
        texture = soil_data.get('texture', '').lower()
        slope = soil_data.get('slope_pct', 0)
        
        if 'clay' in texture:
            recommendations.append("Use slow application rates to prevent runoff")
            recommendations.append("Consider basin irrigation for better water retention")
        elif 'sand' in texture:
            recommendations.append("Use frequent, light applications")
            recommendations.append("Drip irrigation recommended for water efficiency")
        
        if slope > 5:
            recommendations.append("Use terracing or contour irrigation to prevent erosion")
        
        recommendations.append("Apply irrigation early morning or evening to reduce evaporation")
        
        return recommendations
    
    def _get_conservation_tips(self) -> List[str]:
        """Get water conservation tips"""
        return [
            "Use mulch to reduce soil evaporation",
            "Check soil moisture before irrigating",
            "Maintain proper soil organic matter for water retention",
            "Consider rainwater harvesting during wet season",
            "Use efficient irrigation methods like drip or micro-sprinklers"
        ]

# Global instance
irrigation_service = IrrigationService()
