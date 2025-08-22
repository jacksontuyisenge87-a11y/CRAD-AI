
import logging
from typing import Dict, List, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolicyService:
    """
    Policy service for enforcing agricultural safety rules and regulations
    """
    
    def __init__(self):
        self.banned_pesticides = {
            "RW": ["DDT", "Endrin", "Dieldrin", "Aldrin", "Chlordane", "Heptachlor"],
            "GLOBAL": ["DDT", "Endrin", "Dieldrin", "Aldrin"]
        }
        
        self.fertilizer_limits = {
            "nitrogen_max_kg_ha": 200,
            "phosphorus_max_kg_ha": 100,
            "potassium_max_kg_ha": 150
        }
        
        self.pesticide_phi_days = {  # Pre-harvest intervals
            "lambda_cyhalothrin": 7,
            "cypermethrin": 14,
            "imidacloprid": 21,
            "glyphosate": 7
        }
    
    def check_pesticide_safety(self, pesticide_name: str, region: str = "RW") -> Dict[str, Any]:
        """
        Check if pesticide is allowed and safe to use
        """
        pesticide_lower = pesticide_name.lower()
        
        # Check banned list
        banned_regional = [p.lower() for p in self.banned_pesticides.get(region, [])]
        banned_global = [p.lower() for p in self.banned_pesticides.get("GLOBAL", [])]
        
        is_banned = pesticide_lower in banned_regional or pesticide_lower in banned_global
        
        # Get PHI if available
        phi_days = self.pesticide_phi_days.get(pesticide_lower, 14)  # Default 14 days
        
        return {
            "is_allowed": not is_banned,
            "pre_harvest_interval_days": phi_days,
            "warnings": [f"Pesticide '{pesticide_name}' is banned in {region}"] if is_banned else [],
            "safety_notes": [
                "Follow label instructions exactly",
                "Use appropriate protective equipment",
                f"Respect pre-harvest interval of {phi_days} days",
                "Do not spray during windy conditions"
            ]
        }
    
    def check_fertilizer_limits(self, npk_rates: Dict[str, float]) -> Dict[str, Any]:
        """
        Check fertilizer application rates against maximum limits
        """
        warnings = []
        violations = []
        
        n_rate = npk_rates.get('nitrogen', 0)
        p_rate = npk_rates.get('phosphorus', 0)
        k_rate = npk_rates.get('potassium', 0)
        
        if n_rate > self.fertilizer_limits['nitrogen_max_kg_ha']:
            violations.append(f"Nitrogen rate {n_rate} kg/ha exceeds maximum of {self.fertilizer_limits['nitrogen_max_kg_ha']} kg/ha")
        elif n_rate > self.fertilizer_limits['nitrogen_max_kg_ha'] * 0.8:
            warnings.append(f"Nitrogen rate {n_rate} kg/ha is approaching maximum limit")
        
        if p_rate > self.fertilizer_limits['phosphorus_max_kg_ha']:
            violations.append(f"Phosphorus rate {p_rate} kg/ha exceeds maximum of {self.fertilizer_limits['phosphorus_max_kg_ha']} kg/ha")
        
        if k_rate > self.fertilizer_limits['potassium_max_kg_ha']:
            violations.append(f"Potassium rate {k_rate} kg/ha exceeds maximum of {self.fertilizer_limits['potassium_max_kg_ha']} kg/ha")
        
        return {
            "is_compliant": len(violations) == 0,
            "warnings": warnings,
            "violations": violations,
            "recommendations": [
                "Split applications to reduce nutrient loss",
                "Apply fertilizer based on soil test results",
                "Consider organic alternatives for sustainability"
            ]
        }
    
    def get_rwanda_specific_policies(self) -> Dict[str, Any]:
        """
        Return Rwanda-specific agricultural policies and regulations
        """
        return {
            "fertilizer_subsidy_crops": ["Maize", "Rice", "Wheat", "Common Bean"],
            "mandatory_terracing_slope": 15,  # Slopes > 15% require terracing
            "organic_certification_available": True,
            "export_quality_standards": {
                "coffee": "Must be fully washed Arabica",
                "tea": "CTC and orthodox processing approved",
                "horticulture": "GlobalGAP certification preferred"
            },
            "water_usage_limits": {
                "irrigation_license_required_above_ha": 5,
                "water_conservation_mandatory": True
            }
        }

# Global instance
policy_service = PolicyService()
