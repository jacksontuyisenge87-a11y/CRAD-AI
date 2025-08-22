
import unittest
import json
from app import app, db
from models import User, Farm, SoilSample

class APITestCase(unittest.TestCase):
    
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        with app.app_context():
            db.create_all()
            
            # Create test user
            user = User(username='testuser', email='test@example.com', role='farmer')
            user.set_password('testpass')
            db.session.add(user)
            db.session.commit()
            
            # Create test farm
            farm = Farm(
                name='Test Farm',
                location='Kigali, Rwanda',
                area_ha=2.5,
                altitude_m=1500,
                slope_pct=10,
                owner_id=user.id
            )
            db.session.add(farm)
            db.session.commit()
            
            self.user_id = user.id
            self.farm_id = farm.id
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def login(self):
        """Helper method to log in"""
        return self.app.post('/auth/login', data={
            'username': 'testuser',
            'password': 'testpass'
        }, follow_redirects=True)
    
    def test_soil_ingest(self):
        """Test soil data ingestion"""
        self.login()
        
        soil_data = {
            'farm_id': self.farm_id,
            'ph': 6.5,
            'nitrogen_ppm': 150,
            'phosphorus_ppm': 45,
            'potassium_ppm': 200,
            'organic_matter_pct': 3.2,
            'texture': 'loam',
            'moisture_pct': 65
        }
        
        response = self.app.post('/api/v1/ingest/soil',
                               data=json.dumps(soil_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
    
    def test_crop_recommendations(self):
        """Test crop recommendation endpoint"""
        self.login()
        
        response = self.app.get(f'/api/v1/recommend/crops?farm_id={self.farm_id}')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('recommendations', data)

if __name__ == '__main__':
    unittest.main()
