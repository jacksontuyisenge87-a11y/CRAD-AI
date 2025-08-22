from app import db
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), default='farmer')  # farmer, agronomist, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    farms = db.relationship('Farm', backref='owner', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'

class Farm(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    location_geojson = db.Column(db.Text)  # GeoJSON string
    area_ha = db.Column(db.Float)
    altitude_m = db.Column(db.Float)
    slope_pct = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    soil_samples = db.relationship('SoilSample', backref='farm', lazy='dynamic')
    recommendations = db.relationship('Recommendation', backref='farm', lazy='dynamic')
    rotations = db.relationship('Rotation', backref='farm', lazy='dynamic')

    def __repr__(self):
        return f'<Farm {self.name}>'

class SoilSample(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farm_id = db.Column(db.Integer, db.ForeignKey('farm.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow)
    ph = db.Column(db.Float)
    n_ppm = db.Column(db.Float)  # Nitrogen
    p_ppm = db.Column(db.Float)  # Phosphorus
    k_ppm = db.Column(db.Float)  # Potassium
    om_pct = db.Column(db.Float)  # Organic matter percentage
    texture = db.Column(db.String(50))  # clay, loam, sand, etc.
    moisture_pct = db.Column(db.Float)
    salinity_ds_m = db.Column(db.Float)  # Electrical conductivity
    depth_cm = db.Column(db.Float)
    compaction_kpa = db.Column(db.Float)
    microbes_json = db.Column(db.Text)  # JSON string for microbial data
    
    def get_microbes(self):
        if self.microbes_json:
            return json.loads(self.microbes_json)
        return {}
    
    def set_microbes(self, microbes_dict):
        self.microbes_json = json.dumps(microbes_dict)

class Crop(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    common_name = db.Column(db.String(100), nullable=False)
    variety = db.Column(db.String(100))
    climate_zone = db.Column(db.String(50))
    temp_min_c = db.Column(db.Float)
    temp_max_c = db.Column(db.Float)
    ph_min = db.Column(db.Float)
    ph_max = db.Column(db.Float)
    water_need_mm = db.Column(db.Float)  # Total water requirement
    season_window = db.Column(db.String(10))  # A, B, or A,B
    notes = db.Column(db.Text)
    
    # Relationships
    rotations = db.relationship('Rotation', backref='crop', lazy='dynamic')

class Rotation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farm_id = db.Column(db.Integer, db.ForeignKey('farm.id'), nullable=False)
    season = db.Column(db.String(10), nullable=False)  # Season identifier
    crop_id = db.Column(db.Integer, db.ForeignKey('crop.id'), nullable=False)
    intercropping_json = db.Column(db.Text)  # JSON for intercropping details
    year = db.Column(db.Integer, default=datetime.now().year)
    
    def get_intercropping(self):
        if self.intercropping_json:
            return json.loads(self.intercropping_json)
        return {}

class Recommendation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farm_id = db.Column(db.Integer, db.ForeignKey('farm.id'), nullable=False)
    recommendation_type = db.Column(db.String(50), nullable=False)  # crop, fertilizer, irrigation, pest
    request_json = db.Column(db.Text)  # Original request parameters
    response_json = db.Column(db.Text)  # AI/ML response
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    confidence_score = db.Column(db.Float)
    
    def get_request(self):
        if self.request_json:
            return json.loads(self.request_json)
        return {}
    
    def get_response(self):
        if self.response_json:
            return json.loads(self.response_json)
        return {}

class MarketPrice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    region = db.Column(db.String(10), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey('crop.id'), nullable=False)
    price_per_kg = db.Column(db.Float)
    date = db.Column(db.Date, default=datetime.utcnow)
    source = db.Column(db.String(100))
    
    # Relationship
    crop = db.relationship('Crop', backref='market_prices')

class Policy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    region = db.Column(db.String(10), nullable=False)
    policy_type = db.Column(db.String(50), nullable=False)  # pesticide_ban, fertilizer_limit, etc.
    payload_json = db.Column(db.Text)
    effective_date = db.Column(db.Date, default=datetime.utcnow)
    
    def get_payload(self):
        if self.payload_json:
            return json.loads(self.payload_json)
        return {}
