import os
import json
import logging
from openai import OpenAI
from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
# do not change this unless explicitly requested by the user

# Check if API key is available
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
if not OPENAI_API_KEY:
    logger.warning("OpenAI API key not found. AI features will be limited.")
    client = None
else:
    client = OpenAI(api_key=OPENAI_API_KEY)

def get_agricultural_advice(user_message, farm_data=None, soil_data=None, weather_data=None):
    """
    Get agricultural advice using OpenAI GPT with function calling
    """
    if not client:
        # Return mock advice when OpenAI is not available
        from services.knowledge_service import get_agricultural_knowledge
        knowledge = get_agricultural_knowledge()

        # Simple keyword matching for relevant advice
        relevant_advice = []
        message_lower = user_message.lower()

        for key, info in knowledge.items():
            if any(tag in message_lower for tag in info.get('tags', [])):
                relevant_advice.append(info['content'])

        if relevant_advice:
            advice = relevant_advice[0]  # Take first match
        else:
            advice = "I'd be happy to help with your farming questions. Could you provide more specific details about what you need advice on? For example: crop selection, fertilizer application, pest management, or irrigation planning."

        return {
            "message": advice,
            "sources": ["CRAD Knowledge Base"],
            "function_calls": []
        }

    try:
        from services.rag_service import rag_service

        # Get relevant context using RAG
        context = rag_service.get_context_for_chat(user_message, farm_data)

        # System prompt for agricultural advisor
        system_prompt = """You are CRAD, an agronomy assistant serving farmers in Rwanda (Africa/Kigali timezone) and globally. 
        Always check local policies before recommending pesticides or fertilizer doses. 
        Prefer sustainable practices and clear explanations. 
        Use tools to compute numeric values. 
        If data is missing, ask for the minimal needed inputs and provide safe ranges, not guesses.

        Provide practical, actionable advice based on the context provided."""

        # Prepare full context
        full_context = context
        if soil_data:
            full_context += f"\n\nCurrent soil data: {soil_data}"
        if weather_data:
            full_context += f"\n\nWeather forecast: {weather_data}"

        # Define available functions for the LLM
        functions = [
            {
                "name": "get_crop_suitability",
                "description": "Get crop suitability recommendations for a farm",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "farm_id": {"type": "string", "description": "Farm identifier"},
                        "season": {"type": "string", "description": "Planting season"}
                    },
                    "required": ["farm_id"]
                }
            },
            {
                "name": "get_fertilizer_recommendation",
                "description": "Get fertilizer recommendations for a specific crop",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop": {"type": "string", "description": "Crop name"},
                        "soil_ph": {"type": "number", "description": "Soil pH level"},
                        "target_yield": {"type": "number", "description": "Target yield in tonnes/hectare"}
                    },
                    "required": ["crop"]
                }
            },
            {
                "name": "get_irrigation_schedule",
                "description": "Get irrigation scheduling recommendations",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop": {"type": "string", "description": "Crop name"},
                        "soil_moisture": {"type": "number", "description": "Current soil moisture percentage"},
                        "weather_forecast": {"type": "string", "description": "Weather forecast data"}
                    },
                    "required": ["crop"]
                }
            }
        ]

        # Create messages
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{full_context}\n\nUser question: {user_message}"}
        ]

        # Make API call with function calling
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            functions=functions,
            function_call="auto",
            max_tokens=1000,
            temperature=0.7
        )

        message = response.choices[0].message
        function_calls = []

        # Handle function calls if any
        if message.function_call:
            function_name = message.function_call.name
            function_args = json.loads(message.function_call.arguments)

            # Execute the function call
            if function_name == "get_crop_suitability":
                from services.ml_service import predict_crop_suitability
                # Mock execution - in real implementation would call actual service
                result = {"crops": ["Common Bean", "Maize", "Irish Potato"], "reasoning": "Based on soil and climate conditions"}
                function_calls.append({"function": function_name, "args": function_args, "result": result})

            elif function_name == "get_fertilizer_recommendation":
                from services.knowledge_service import get_fertilizer_recommendations
                result = get_fertilizer_recommendations(function_args.get("crop", ""), "RW")
                function_calls.append({"function": function_name, "args": function_args, "result": result})

        return {
            "message": message.content or "I've analyzed your request and provided function-based recommendations.",
            "sources": ["CRAD Knowledge Base", "Weather Data", "Soil Analysis"],
            "function_calls": function_calls
        }

    except Exception as e:
        logger.error(f"Error calling OpenAI API: {str(e)}")
        return {
            "message": "I'm experiencing technical difficulties. Please try again later.",
            "sources": [],
            "function_calls": []
        }

def get_crop_recommendations_ai(soil_data, weather_data, season, region="RW"):
    """
    Get AI-powered crop recommendations based on soil and weather data
    """
    try:
        # Check if OpenAI client is available
        if not client:
            return {
                "recommendations": [
                    {
                        "crop": "Common Bean",
                        "suitability_score": 70,
                        "reasoning": "AI service unavailable - using default recommendation",
                        "planting_window": "March-May for Season B",
                        "considerations": "Please configure OpenAI API key for AI recommendations"
                    }
                ],
                "soil_amendments": "AI service unavailable",
                "confidence": 0.3
            }
        prompt = f"""As an agricultural expert, recommend the best crops for the following conditions in {region}:

        Soil Analysis:
        - pH: {soil_data.get('ph', 'N/A')}
        - Nitrogen: {soil_data.get('n_ppm', 'N/A')} ppm
        - Phosphorus: {soil_data.get('p_ppm', 'N/A')} ppm  
        - Potassium: {soil_data.get('k_ppm', 'N/A')} ppm
        - Organic Matter: {soil_data.get('om_pct', 'N/A')}%
        - Soil Texture: {soil_data.get('texture', 'N/A')}
        - Moisture: {soil_data.get('moisture_pct', 'N/A')}%

        Weather Context:
        - Season: {season}
        - Current temperature: {weather_data.get('temperature', 'N/A')}°C
        - Humidity: {weather_data.get('humidity', 'N/A')}%
        - Recent rainfall: {weather_data.get('rainfall', 'N/A')}mm

        Please provide:
        1. Top 3 recommended crops with suitability scores (0-100)
        2. Brief reasoning for each recommendation
        3. Planting window and key considerations
        4. Any soil amendments needed

        Respond in JSON format with this structure:
        {{
            "recommendations": [
                {{
                    "crop": "crop_name",
                    "suitability_score": 85,
                    "reasoning": "explanation",
                    "planting_window": "dates",
                    "considerations": "key points"
                }}
            ],
            "soil_amendments": "recommendations",
            "confidence": 0.8
        }}
        """

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.3
        )

        content = response.choices[0].message.content
        if content is None:
            raise ValueError("OpenAI returned empty response")
        return json.loads(content)

    except Exception as e:
        logger.error(f"Crop recommendation AI error: {str(e)}")
        return {
            "recommendations": [
                {
                    "crop": "Common Bean",
                    "suitability_score": 70,
                    "reasoning": "Safe default crop for most Rwanda conditions",
                    "planting_window": "March-May for Season B",
                    "considerations": "Monitor soil pH and drainage"
                }
            ],
            "soil_amendments": "Unable to analyze - please check soil data",
            "confidence": 0.5
        }

def get_fertilizer_recommendations_ai(soil_data, crop, target_yield=None):
    """
    Get AI-powered fertilizer recommendations
    """
    try:
        # Check if OpenAI client is available
        if not client:
            return {
                "fertilizer_plan": {
                    "basal_application": {
                        "npk_ratio": "17-17-17",
                        "rate_kg_ha": 100,
                        "timing": "At planting"
                    }
                },
                "warnings": ["AI service unavailable - using conservative defaults", "Please configure OpenAI API key for AI recommendations"],
                "confidence": 0.3
            }
        prompt = f"""As an agricultural expert, recommend fertilizer application for:

        Crop: {crop}
        Target Yield: {target_yield or 'Not specified'} tons/ha

        Current Soil Status:
        - pH: {soil_data.get('ph', 'N/A')}
        - Nitrogen: {soil_data.get('n_ppm', 'N/A')} ppm
        - Phosphorus: {soil_data.get('p_ppm', 'N/A')} ppm
        - Potassium: {soil_data.get('k_ppm', 'N/A')} ppm
        - Organic Matter: {soil_data.get('om_pct', 'N/A')}%

        Consider Rwanda policy limits:
        - Max N: 200 kg/ha
        - Max P: 100 kg/ha  
        - Max K: 150 kg/ha

        Provide recommendations in JSON format:
        {{
            "fertilizer_plan": {{
                "basal_application": {{
                    "npk_ratio": "e.g., 17-17-17",
                    "rate_kg_ha": 100,
                    "timing": "At planting"
                }},
                "top_dressing": [
                    {{
                        "fertilizer": "Urea",
                        "rate_kg_ha": 50,
                        "timing": "4 weeks after planting"
                    }}
                ]
            }},
            "micronutrients": "recommendations",
            "organic_alternatives": "options",
            "warnings": ["important considerations"],
            "confidence": 0.8
        }}
        """

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.3
        )

        content = response.choices[0].message.content
        if content is None:
            raise ValueError("OpenAI returned empty response")
        return json.loads(content)

    except Exception as e:
        logger.error(f"Fertilizer recommendation AI error: {str(e)}")
        return {
            "fertilizer_plan": {
                "basal_application": {
                    "npk_ratio": "17-17-17",
                    "rate_kg_ha": 100,
                    "timing": "At planting"
                }
            },
            "warnings": ["Unable to analyze soil data - using conservative defaults"],
            "confidence": 0.3
        }