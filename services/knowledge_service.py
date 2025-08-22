import json
import numpy as np
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# Simulated vector database with agricultural knowledge
# In production, this would be replaced with a real vector database like Pinecone or Weaviate
AGRICULTURAL_KNOWLEDGE_BASE = {
    "crop_rotation": {
        "content": "Crop rotation involves growing different types of crops in the same area across seasons. In Rwanda, common rotations include legumes (beans, peas) followed by cereals (maize, sorghum) to naturally fix nitrogen and improve soil fertility. A typical 3-season rotation might be: Season A - Beans, Season B - Maize, Season A - Irish Potato.",
        "tags": ["rotation", "soil_health", "nitrogen", "beans", "maize", "potato"],
        "region": "RW",
        "confidence": 0.9
    },
    "soil_ph_management": {
        "content": "Soil pH in Rwanda typically ranges from 4.5 to 6.8 due to volcanic soils. Most crops prefer pH 6.0-7.0. To raise pH: add lime (2-4 tons/ha) or wood ash (1-2 tons/ha). To lower pH (rare): add organic matter or sulfur. Test pH every 2-3 years. Lime should be applied 2-3 months before planting.",
        "tags": ["pH", "lime", "soil_amendment", "volcanic_soil"],
        "region": "RW",
        "confidence": 0.95
    },
    "fertilizer_npk_rwanda": {
        "content": "Rwanda's volcanic soils are often deficient in phosphorus and may have variable nitrogen and potassium levels. Common fertilizer recommendations: Maize 120-60-60 NPK kg/ha, Beans 40-40-30 NPK kg/ha, Irish Potato 100-80-120 NPK kg/ha. Apply NPK compound at planting, top-dress with Urea 4-6 weeks after planting. Maximum allowable rates: N 200kg/ha, P 100kg/ha, K 150kg/ha.",
        "tags": ["NPK", "fertilizer", "volcanic_soil", "maize", "beans", "potato"],
        "region": "RW",
        "confidence": 0.9
    },
    "irrigation_methods": {
        "content": "Rwanda has two rainy seasons but dry periods require irrigation. Methods include: 1) Drip irrigation - efficient for vegetables and small plots, 2) Sprinkler - good for field crops, 3) Furrow irrigation - suitable for sloped terraces. Water requirement: vegetables 4-6mm/day, cereals 3-5mm/day. Irrigate early morning (6-8 AM) or evening (5-7 PM) to reduce evaporation.",
        "tags": ["irrigation", "water_management", "drip", "sprinkler", "furrow"],
        "region": "RW",
        "confidence": 0.85
    },
    "coffee_production": {
        "content": "Rwanda produces high-quality Arabica coffee at 1200-2000m altitude. Planting season: March-May. Spacing: 2m x 2m (2,500 plants/ha). Fertilizer: 150-60-120 NPK kg/ha split 3 applications. Pruning: Remove suckers, maintain 2 main stems. Harvest: March-July when cherries are deep red. Wet processing preferred for quality.",
        "tags": ["coffee", "arabica", "altitude", "spacing", "fertilizer", "pruning", "harvest"],
        "region": "RW",
        "confidence": 0.95
    },
    "bean_diseases": {
        "content": "Common bean diseases in Rwanda include: 1) Angular leaf spot - causes brown spots, favored by wet weather, 2) Bean rust - orange pustules on leaves, 3) Root rot - caused by waterlogged soils. Prevention: Use resistant varieties, crop rotation, avoid overhead irrigation, fungicide sprays if severe (e.g., Mancozeb 2g/L).",
        "tags": ["beans", "diseases", "angular_leaf_spot", "rust", "root_rot", "fungicide"],
        "region": "RW",
        "confidence": 0.9
    },
    "maize_pests": {
        "content": "Major maize pests in Rwanda: 1) Fall armyworm - attacks leaves and cobs, use Bt varieties or Emamectin benzoate, 2) Stalk borer - larvae bore into stems, early planting helps, 3) Maize weevil - storage pest, use hermetic storage bags. Monitor weekly in first 6 weeks after planting.",
        "tags": ["maize", "pests", "fall_armyworm", "stalk_borer", "weevil", "bt"],
        "region": "RW",
        "confidence": 0.9
    },
    "organic_farming": {
        "content": "Organic farming practices for Rwanda: 1) Compost making - mix crop residues, animal manure, and kitchen waste, 2) Green manure - grow legumes and incorporate before flowering, 3) Bio-pesticides - neem oil for aphids, tobacco extract for caterpillars, 4) Companion planting - beans with maize, marigolds with vegetables.",
        "tags": ["organic", "compost", "green_manure", "bio_pesticides", "neem", "companion_planting"],
        "region": "RW",
        "confidence": 0.8
    },
    "terracing_slopes": {
        "content": "Rwanda's hilly terrain requires proper terracing. Bench terraces for slopes >15%, contour ridges for 5-15% slopes. Terrace spacing: 10-30m depending on slope. Plant grass strips (Vetiver, Napier) on terrace edges. Benefits: reduces erosion, increases water infiltration, creates flat planting areas. Maintain annually before rainy season.",
        "tags": ["terracing", "slopes", "erosion", "vetiver", "napier", "water_conservation"],
        "region": "RW",
        "confidence": 0.95
    },
    "post_harvest": {
        "content": "Post-harvest handling in Rwanda: 1) Drying - reduce moisture to safe levels (14% for cereals), use solar dryers, 2) Storage - use improved storage bags, silos, or warehouses, 3) Processing - hulling for rice, milling for maize, 4) Marketing - join cooperatives for better prices, use warehouse receipts system.",
        "tags": ["post_harvest", "drying", "storage", "processing", "marketing", "cooperatives"],
        "region": "RW",
        "confidence": 0.85
    }
}

def search_knowledge_base(query: str, region: str = "RW", top_k: int = 3) -> List[Dict[str, Any]]:
    """
    Search the agricultural knowledge base using simple keyword matching
    In production, this would use vector similarity search
    """
    try:
        query_words = set(query.lower().split())
        results = []
        
        for key, knowledge in AGRICULTURAL_KNOWLEDGE_BASE.items():
            # Check if knowledge is relevant to region
            if knowledge.get("region") != region and knowledge.get("region") != "GLOBAL":
                continue
            
            # Calculate relevance score based on keyword matches
            content_words = set(knowledge["content"].lower().split())
            tag_words = set(knowledge.get("tags", []))
            
            # Score based on matches in content and tags
            content_matches = len(query_words.intersection(content_words))
            tag_matches = len(query_words.intersection(tag_words)) * 2  # Tags weighted more
            
            total_score = content_matches + tag_matches
            
            if total_score > 0:
                results.append({
                    "id": key,
                    "content": knowledge["content"],
                    "tags": knowledge.get("tags", []),
                    "relevance_score": total_score,
                    "confidence": knowledge.get("confidence", 0.8),
                    "region": knowledge.get("region", "GLOBAL")
                })
        
        # Sort by relevance score and return top k
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        return results[:top_k]
        
    except Exception as e:
        logger.error(f"Knowledge base search error: {str(e)}")
        return []

def get_crop_specific_knowledge(crop_name: str, category: str | None = None) -> List[Dict[str, Any]]:
    """
    Get knowledge specific to a crop
    """
    try:
        crop_query = crop_name.lower()
        if category:
            crop_query += f" {category.lower()}"
        
        results = search_knowledge_base(crop_query)
        
        # Filter for crop-specific results
        crop_specific = []
        for result in results:
            if crop_name.lower() in result["content"].lower() or \
               any(crop_name.lower() in tag.lower() for tag in result["tags"]):
                crop_specific.append(result)
        
        return crop_specific
        
    except Exception as e:
        logger.error(f"Crop knowledge search error: {str(e)}")
        return []

def get_policy_information(region: str, policy_type: str | None = None) -> List[Dict[str, Any]]:
    """
    Get policy and regulatory information for a region
    """
    try:
        # Rwanda-specific policies
        policies = {
            "fertilizer_limits": {
                "content": "Rwanda fertilizer application limits: Maximum nitrogen 200 kg/ha, phosphorus 100 kg/ha, potassium 150 kg/ha per season. Subsidized fertilizers available through cooperatives. Import permits required for unlisted fertilizers.",
                "type": "fertilizer_regulation",
                "region": "RW",
                "effective_date": "2024-01-01"
            },
            "pesticide_regulations": {
                "content": "Banned pesticides in Rwanda: DDT, Endosulfan, Paraquat, 2,4-D. Approved pesticides require registration with Rwanda Agriculture and Animal Resources Development Board (RAB). PHI (Pre-harvest interval) and REI (Re-entry interval) must be observed.",
                "type": "pesticide_regulation", 
                "region": "RW",
                "effective_date": "2023-07-01"
            },
            "organic_certification": {
                "content": "Rwanda organic certification through RAB. Requirements: 3-year transition period, no synthetic pesticides/fertilizers, record keeping, annual inspection. Certified organic products can access premium markets and export opportunities.",
                "type": "organic_standards",
                "region": "RW", 
                "effective_date": "2024-01-01"
            }
        }
        
        results = []
        for key, policy in policies.items():
            if policy["region"] == region:
                if policy_type is None or policy["type"] == policy_type:
                    results.append({
                        "id": key,
                        "content": policy["content"],
                        "type": policy["type"],
                        "region": policy["region"],
                        "effective_date": policy["effective_date"]
                    })
        
        return results
        
    except Exception as e:
        logger.error(f"Policy information error: {str(e)}")
        return []

def get_seasonal_advice(season: str, region: str = "RW") -> Dict[str, Any]:
    """
    Get seasonal agricultural advice
    """
    try:
        seasonal_advice = {
            "A": {  # September - January (main rainy season)
                "planting_priorities": [
                    "Plant maize and beans early September",
                    "Prepare Irish potato fields for October planting",
                    "Coffee harvest and post-harvest processing"
                ],
                "field_activities": [
                    "Land preparation and terracing maintenance",
                    "Apply basal fertilizers at planting",
                    "Pest monitoring - fall armyworm peak season"
                ],
                "weather_considerations": [
                    "Heavy rains possible - ensure good drainage",
                    "Fungal disease risk increases with humidity",
                    "Plan irrigation for dry spells in December"
                ]
            },
            "B": {  # February - July
                "planting_priorities": [
                    "Irish potato planting February-March",
                    "Second season beans in February",
                    "Vegetable production with irrigation"
                ],
                "field_activities": [
                    "Top-dress nitrogen fertilizer in growing crops",
                    "Harvest Season A crops",
                    "Prepare for dry season irrigation needs"
                ],
                "weather_considerations": [
                    "Dry season starts June - plan water sources",
                    "Lower disease pressure due to dry conditions",
                    "Monitor soil moisture levels closely"
                ]
            }
        }
        
        advice = seasonal_advice.get(season, {})
        result: Dict[str, Any] = dict(advice)
        result["season"] = season
        result["region"] = region
        result["confidence"] = 0.9
        
        return result
        
    except Exception as e:
        logger.error(f"Seasonal advice error: {str(e)}")
        return {"season": season, "error": "Unable to retrieve seasonal advice"}

def get_market_insights(crop: str, region: str = "RW") -> Dict[str, Any]:
    """
    Provide market insights and price trends (simulated data)
    """
    try:
        # Simulated market data for Rwanda
        market_data = {
            "Common Bean": {
                "current_price_rwf_kg": 800,
                "trend": "stable",
                "demand": "high",
                "export_potential": "moderate",
                "best_varieties": ["Red haricot", "Climbing beans"],
                "market_advice": "Good demand in local and regional markets. Quality and proper storage key for premium prices."
            },
            "Maize": {
                "current_price_rwf_kg": 400,
                "trend": "increasing", 
                "demand": "high",
                "export_potential": "low",
                "best_varieties": ["SC627", "PAN67"],
                "market_advice": "Strong local demand for animal feed and human consumption. Focus on post-harvest handling to reduce losses."
            },
            "Irish Potato": {
                "current_price_rwf_kg": 300,
                "trend": "seasonal",
                "demand": "very_high",
                "export_potential": "high",
                "best_varieties": ["Victoria", "Kinigi", "Mabondo"],
                "market_advice": "High value crop with export potential. Proper storage and grading essential for premium markets."
            },
            "Coffee": {
                "current_price_rwf_kg": 2000,
                "trend": "stable",
                "demand": "premium",
                "export_potential": "very_high", 
                "best_varieties": ["Bourbon", "Red Bourbon", "Catuai"],
                "market_advice": "Rwanda specialty coffee commands premium prices. Focus on quality processing and certification."
            }
        }
        
        crop_data = market_data.get(crop, {
            "current_price_rwf_kg": 500,
            "trend": "unknown",
            "demand": "moderate",
            "market_advice": "Market data not available for this crop"
        })
        
        crop_data.update({
            "crop": crop,
            "region": region,
            "currency": "RWF",
            "last_updated": "2024-01-01",
            "confidence": 0.7
        })
        
        return crop_data
        
    except Exception as e:
        logger.error(f"Market insights error: {str(e)}")
        return {"crop": crop, "error": "Unable to retrieve market data"}

def get_pest_disease_info(crop_name: str, region: str = "RW") -> Dict[str, Any]:
    """
    Get pest and disease information for a specific crop
    """
    try:
        # Search for pest and disease knowledge for the crop
        query = f"{crop_name} pest disease"
        relevant_info = search_knowledge_base(query, region, top_k=5)
        
        # Filter for pest/disease specific content
        pest_disease_info = []
        for info in relevant_info:
            content_lower = info["content"].lower()
            tags_lower = [tag.lower() for tag in info["tags"]]
            
            # Check if content relates to pests or diseases
            if any(keyword in content_lower for keyword in ["pest", "disease", "fungus", "insect", "virus", "bacteria"]) or \
               any(keyword in tags_lower for keyword in ["pest", "disease", "fungicide", "insecticide"]):
                pest_disease_info.append(info)
        
        return {
            "crop": crop_name,
            "region": region,
            "pest_disease_info": pest_disease_info,
            "total_found": len(pest_disease_info)
        }
        
    except Exception as e:
        logger.error(f"Pest disease info error: {str(e)}")
        return {
            "crop": crop_name,
            "region": region,
            "pest_disease_info": [],
            "error": "Unable to retrieve pest and disease information"
        }

def enhance_response_with_context(response: str, query: str, region: str = "RW") -> Dict[str, Any]:
    """
    Enhance AI response with relevant knowledge base context
    """
    try:
        # Search for relevant knowledge
        relevant_knowledge = search_knowledge_base(query, region, top_k=2)
        
        # Get policy information if query relates to chemicals/regulations
        policy_keywords = ["pesticide", "fertilizer", "chemical", "regulation", "policy", "ban", "limit"]
        if any(keyword in query.lower() for keyword in policy_keywords):
            policy_info = get_policy_information(region)
            relevant_knowledge.extend(policy_info)
        
        enhanced_response = {
            "ai_response": response,
            "supporting_knowledge": relevant_knowledge,
            "query": query,
            "region": region,
            "sources_cited": len(relevant_knowledge)
        }
        
        return enhanced_response
        
    except Exception as e:
        logger.error(f"Response enhancement error: {str(e)}")
        return {
            "ai_response": response,
            "supporting_knowledge": [],
            "error": "Could not enhance response with additional context"
        }
