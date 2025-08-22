from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Farm, SoilSample, Crop, Recommendation
from app import db
from services.openai_service import get_agricultural_advice
from services.weather_service import get_weather_data
from services.ml_service import get_crop_suitability, calculate_fertilizer_recommendation
import json
from datetime import datetime

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    farms = current_user.farms.all()
    recent_recommendations = Recommendation.query.filter_by(farm_id=[f.id for f in farms]).order_by(Recommendation.created_at.desc()).limit(5).all()
    return render_template('dashboard.html', farms=farms, recommendations=recent_recommendations)

@main_bp.route('/farms')
@login_required
def farms():
    farms = current_user.farms.all()
    return render_template('farms.html', farms=farms)

@main_bp.route('/farms/new', methods=['GET', 'POST'])
@login_required
def new_farm():
    if request.method == 'POST':
        farm = Farm(  # type: ignore
            owner_id=current_user.id,
            name=request.form['name'],
            area_ha=float(request.form['area_ha']) if request.form['area_ha'] else None,
            altitude_m=float(request.form['altitude_m']) if request.form['altitude_m'] else None,
            slope_pct=float(request.form['slope_pct']) if request.form['slope_pct'] else None
        )
        
        db.session.add(farm)
        db.session.commit()
        
        flash('Farm created successfully!', 'success')
        return redirect(url_for('main.farms'))
    
    return render_template('farm_form.html')

@main_bp.route('/farms/<int:farm_id>')
@login_required
def farm_detail(farm_id):
    farm = Farm.query.get_or_404(farm_id)
    
    # Check ownership
    if farm.owner_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('main.farms'))
    
    soil_samples = farm.soil_samples.order_by(SoilSample.date.desc()).all()
    recommendations = farm.recommendations.order_by(Recommendation.created_at.desc()).limit(10).all()
    
    return render_template('farm_detail.html', farm=farm, soil_samples=soil_samples, recommendations=recommendations)

@main_bp.route('/farms/<int:farm_id>/soil', methods=['POST'])
@login_required
def add_soil_sample(farm_id):
    farm = Farm.query.get_or_404(farm_id)
    
    if farm.owner_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('main.farms'))
    
    soil_sample = SoilSample(  # type: ignore
        farm_id=farm_id,
        ph=float(request.form['ph']) if request.form['ph'] else None,
        n_ppm=float(request.form['n_ppm']) if request.form['n_ppm'] else None,
        p_ppm=float(request.form['p_ppm']) if request.form['p_ppm'] else None,
        k_ppm=float(request.form['k_ppm']) if request.form['k_ppm'] else None,
        om_pct=float(request.form['om_pct']) if request.form['om_pct'] else None,
        texture=request.form['texture'],
        moisture_pct=float(request.form['moisture_pct']) if request.form['moisture_pct'] else None
    )
    
    db.session.add(soil_sample)
    db.session.commit()
    
    flash('Soil sample added successfully!', 'success')
    return redirect(url_for('main.farm_detail', farm_id=farm_id))

@main_bp.route('/recommendations')
@login_required
def recommendations():
    farm_ids = [f.id for f in current_user.farms.all()]
    recommendations = Recommendation.query.filter(Recommendation.farm_id.in_(farm_ids)).order_by(Recommendation.created_at.desc()).all()
    return render_template('recommendations.html', recommendations=recommendations)

@main_bp.route('/chat')
@login_required
def chat():
    return render_template('chat.html')

@main_bp.route('/chat/message', methods=['POST'])
@login_required
def chat_message():
    data = request.get_json()
    message = data.get('message', '')
    farm_id = data.get('farm_id')
    
    try:
        # Get farm context if provided
        farm_context = {}
        if farm_id:
            farm = Farm.query.get(farm_id)
            if farm and farm.owner_id == current_user.id:
                latest_soil = farm.soil_samples.order_by(SoilSample.date.desc()).first()
                farm_context = {
                    'farm_name': farm.name,
                    'area_ha': farm.area_ha,
                    'altitude_m': farm.altitude_m,
                    'latest_soil': {
                        'ph': latest_soil.ph if latest_soil else None,
                        'n_ppm': latest_soil.n_ppm if latest_soil else None,
                        'p_ppm': latest_soil.p_ppm if latest_soil else None,
                        'k_ppm': latest_soil.k_ppm if latest_soil else None,
                        'texture': latest_soil.texture if latest_soil else None
                    } if latest_soil else None
                }
        
        # Get AI response
        response = get_agricultural_advice(message, farm_context)
        
        return jsonify({
            'response': response,
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({
            'response': f'Sorry, I encountered an error: {str(e)}',
            'status': 'error'
        }), 500
