from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Farm, SoilSample, Recommendation, Crop
from services.openai_service import get_agricultural_advice
from services.ml_service import get_crop_suitability, predict_irrigation_needs, calculate_fertilizer_recommendation
from services.weather_service import get_weather_data
from services.knowledge_service import get_pest_disease_info
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# API versioning info
@api_bp.route('/', methods=['GET'])
def api_info():
    return jsonify({
        "name": "CRAD AI Agricultural Advisory API",
        "version": "1.0",
        "description": "AI-powered agricultural recommendations for Rwanda and beyond",
        "endpoints": {
            "chat": "POST /chat - Get agricultural advice via AI chat",
            "soil_ingest": "POST /ingest/soil - Store soil sample data",
            "crop_recommendations": "GET /recommend/crops - Get crop suitability recommendations",
            "fertilizer_recommendations": "POST /recommend/fertilizer - Get fertilizer recommendations",
            "irrigation_recommendations": "POST /recommend/irrigation - Get irrigation recommendations",
            "weather": "GET /weather - Get weather data for location",
            "test": "GET /test - API health check"
        },
        "timestamp": datetime.now().isoformat()
    })

@api_bp.route('/test', methods=['GET'])
def test_api():
    return jsonify({
        "message": "CRAD AI API is working",
        "version": "1.0",
        "timestamp": datetime.now().isoformat()
    })

@api_bp.route('/chat', methods=['POST'])
@login_required
def chat():
    """
    Chat endpoint for agricultural advice
    """
    try:
        data = request.get_json()
        message = data.get('message', '')
        farm_id = data.get('farm_id')

        if not message:
            return jsonify({'error': 'Message is required'}), 400

        # Get farm context if farm_id provided
        farm_data = None
        soil_data = None
        if farm_id:
            farm = Farm.query.filter_by(id=farm_id, owner_id=current_user.id).first()
            if farm:
                farm_data = {
                    'name': farm.name,
                    'location': farm.location,
                    'area_ha': farm.area_ha,
                    'altitude_m': farm.altitude_m,
                    'slope_pct': farm.slope_pct
                }

                # Get latest soil sample
                latest_soil = SoilSample.query.filter_by(farm_id=farm_id).order_by(SoilSample.date.desc()).first()
                if latest_soil:
                    soil_data = {
                        'ph': latest_soil.ph,
                        'nitrogen_ppm': latest_soil.nitrogen_ppm,
                        'phosphorus_ppm': latest_soil.phosphorus_ppm,
                        'potassium_ppm': latest_soil.potassium_ppm,
                        'organic_matter_pct': latest_soil.organic_matter_pct,
                        'moisture_pct': latest_soil.moisture_pct,
                        'texture': latest_soil.texture
                    }

        # Get weather data
        weather_data = get_weather_data()

        # Get AI advice
        advice = get_agricultural_advice(message, farm_data, soil_data, weather_data)

        # Save recommendation
        recommendation = Recommendation(
            farm_id=farm_id,
            request_data=json.dumps({
                'message': message,
                'farm_data': farm_data,
                'soil_data': soil_data
            }),
            response_data=json.dumps(advice),
            created_at=datetime.utcnow()
        )
        db.session.add(recommendation)
        db.session.commit()

        return jsonify({
            'success': True,
            'response': advice['message'],
            'sources': advice.get('sources', []),
            'function_calls': advice.get('function_calls', [])
        })

    except Exception as e:
        logger.error(f"Chat endpoint error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/ingest/soil', methods=['POST'])
@login_required
def ingest_soil():
    """
    Store soil sample data
    """
    try:
        data = request.get_json()
        farm_id = data.get('farm_id')

        if not farm_id:
            return jsonify({'error': 'farm_id is required'}), 400

        # Verify farm ownership
        farm = Farm.query.filter_by(id=farm_id, owner_id=current_user.id).first()
        if not farm:
            return jsonify({'error': 'Farm not found or access denied'}), 404

        # Create soil sample
        soil_sample = SoilSample(
            farm_id=farm_id,
            ph=data.get('ph'),
            nitrogen_ppm=data.get('nitrogen_ppm'),
            phosphorus_ppm=data.get('phosphorus_ppm'),
            potassium_ppm=data.get('potassium_ppm'),
            organic_matter_pct=data.get('organic_matter_pct'),
            texture=data.get('texture'),
            moisture_pct=data.get('moisture_pct'),
            salinity_ds_m=data.get('salinity_ds_m'),
            depth_cm=data.get('depth_cm'),
            compaction_kpa=data.get('compaction_kpa'),
            microbes_data=json.dumps(data.get('microbes_data', {})),
            date=datetime.utcnow()
        )

        db.session.add(soil_sample)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Soil sample data stored successfully',
            'soil_sample_id': soil_sample.id
        })

    except Exception as e:
        logger.error(f"Ingest soil endpoint error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/recommend/crops', methods=['GET'])
@login_required
def recommend_crops():
    """
    Get crop recommendations for a farm based on soil and weather data.
    """
    try:
        farm_id = request.args.get('farm_id')
        season = request.args.get('season', 'A') # Default to season A

        if not farm_id:
            return jsonify({'error': 'farm_id is required'}), 400

        # Verify farm ownership
        farm = Farm.query.filter_by(id=farm_id, owner_id=current_user.id).first()
        if not farm:
            return jsonify({'error': 'Farm not found or access denied'}), 404

        # Get latest soil sample
        latest_soil = SoilSample.query.filter_by(farm_id=farm_id).order_by(SoilSample.date.desc()).first()
        if not latest_soil:
            return jsonify({'error': 'No soil data available for this farm'}), 404

        # Get weather data
        weather_data = get_weather_data(farm.location) # Assuming farm.location can be passed to get_weather_data

        # Get crop suitability recommendations using ML service
        recommendations = get_crop_suitability(latest_soil, weather_data, season, farm)

        # Save recommendation
        recommendation = Recommendation(
            farm_id=farm_id,
            request_data=json.dumps({'farm_id': farm_id, 'season': season}),
            response_data=json.dumps(recommendations),
            created_at=datetime.utcnow()
        )
        db.session.add(recommendation)
        db.session.commit()

        return jsonify({
            'success': True,
            'recommendations': recommendations
        })

    except Exception as e:
        logger.error(f"Recommend crops endpoint error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/recommend/fertilizer', methods=['POST'])
@login_required
def recommend_fertilizer():
    """
    Get fertilizer recommendations for a specific crop on a farm.
    """
    try:
        data = request.get_json()
        farm_id = data.get('farm_id')
        crop_id = data.get('crop_id')
        soil_sample_id = data.get('soil_sample_id') # Optional: specify a soil sample

        if not farm_id or not crop_id:
            return jsonify({'error': 'farm_id and crop_id are required'}), 400

        # Verify farm ownership
        farm = Farm.query.filter_by(id=farm_id, owner_id=current_user.id).first()
        if not farm:
            return jsonify({'error': 'Farm not found or access denied'}), 404

        # Get crop
        crop = Crop.query.get(crop_id)
        if not crop:
            return jsonify({'error': 'Crop not found'}), 404

        # Get soil sample
        soil_sample = None
        if soil_sample_id:
            soil_sample = SoilSample.query.get(soil_sample_id)
            if not soil_sample or soil_sample.farm_id != farm_id:
                 return jsonify({'error': 'Specified soil sample not found for this farm'}), 404
        else:
            # Get latest soil sample if not specified
            soil_sample = SoilSample.query.filter_by(farm_id=farm_id).order_by(SoilSample.date.desc()).first()

        if not soil_sample:
            return jsonify({'error': 'No soil data available for this farm'}), 404

        # Get weather data for a specified forecast window
        forecast_days = data.get('forecast_window_days', 30)
        weather_data = get_weather_data(farm.location, days=forecast_days)

        # Get fertilizer recommendations using ML service
        recommendations = calculate_fertilizer_recommendation(soil_sample, crop, data.get('target_yield'), weather_data, farm)

        # Save recommendation
        recommendation = Recommendation(
            farm_id=farm_id,
            request_data=json.dumps({
                'farm_id': farm_id,
                'crop_id': crop_id,
                'soil_sample_id': soil_sample_id,
                'target_yield': data.get('target_yield'),
                'forecast_window_days': forecast_days
            }),
            response_data=json.dumps(recommendations),
            created_at=datetime.utcnow()
        )
        db.session.add(recommendation)
        db.session.commit()

        return jsonify({
            'success': True,
            'recommendations': recommendations
        })

    except Exception as e:
        logger.error(f"Recommend fertilizer endpoint error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/recommend/irrigation', methods=['POST'])
@login_required
def recommend_irrigation():
    """
    Get irrigation recommendations for a specific crop on a farm.
    """
    try:
        data = request.get_json()
        farm_id = data.get('farm_id')
        crop_id = data.get('crop_id')
        soil_sample_id = data.get('soil_sample_id') # Optional: specify a soil sample

        if not farm_id or not crop_id:
            return jsonify({'error': 'farm_id and crop_id are required'}), 400

        # Verify farm ownership
        farm = Farm.query.filter_by(id=farm_id, owner_id=current_user.id).first()
        if not farm:
            return jsonify({'error': 'Farm not found or access denied'}), 404

        # Get crop
        crop = Crop.query.get(crop_id)
        if not crop:
            return jsonify({'error': 'Crop not found'}), 404

        # Get soil sample
        soil_sample = None
        if soil_sample_id:
            soil_sample = SoilSample.query.get(soil_sample_id)
            if not soil_sample or soil_sample.farm_id != farm_id:
                 return jsonify({'error': 'Specified soil sample not found for this farm'}), 404
        else:
            # Get latest soil sample if not specified
            soil_sample = SoilSample.query.filter_by(farm_id=farm_id).order_by(SoilSample.date.desc()).first()

        if not soil_sample:
            return jsonify({'error': 'No soil data available for this farm'}), 404

        # Get weather data for a specified forecast window
        forecast_days = data.get('forecast_window_days', 14)
        weather_data = get_weather_data(farm.location, days=forecast_days)

        # Get irrigation recommendations using ML service
        recommendations = predict_irrigation_needs(soil_sample, crop, weather_data, farm)

        # Save recommendation
        recommendation = Recommendation(
            farm_id=farm_id,
            request_data=json.dumps({
                'farm_id': farm_id,
                'crop_id': crop_id,
                'soil_sample_id': soil_sample_id,
                'forecast_window_days': forecast_days
            }),
            response_data=json.dumps(recommendations),
            created_at=datetime.utcnow()
        )
        db.session.add(recommendation)
        db.session.commit()

        return jsonify({
            'success': True,
            'recommendations': recommendations
        })

    except Exception as e:
        logger.error(f"Recommend irrigation endpoint error: {str(e)}")
        return jsonify({'error': str(e)}), 500