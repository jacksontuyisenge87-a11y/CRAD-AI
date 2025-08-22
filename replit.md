# CRAD AI Agricultural Advisory System

## Overview

CRAD AI is a comprehensive agricultural advisory system designed to help farmers in Rwanda and beyond make data-driven decisions about crop selection, fertilizer optimization, irrigation planning, and pest management. The system combines machine learning, AI-powered recommendations, and agricultural expertise to provide personalized farming guidance based on soil conditions, weather data, and local agricultural policies.

The platform serves as an intelligent assistant that ingests soil sample data, weather information, and farm characteristics to generate actionable recommendations through both a web interface and REST API endpoints.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: HTML templates with Bootstrap 5 dark theme for responsive design
- **JavaScript**: Vanilla JavaScript with Bootstrap components for interactive features
- **UI Components**: Feather icons for consistent iconography, custom CSS for agricultural-themed styling
- **Navigation**: Role-based navigation (farmer, agronomist, admin) with different access levels
- **Real-time Features**: Chat interface for AI assistant interactions

### Backend Architecture
- **Framework**: Flask with Blueprint-based modular structure
- **Authentication**: Flask-Login with session management and role-based access control (RBAC)
- **Database ORM**: SQLAlchemy with declarative base models
- **API Design**: RESTful endpoints under `/api/v1` prefix for external integrations
- **Service Layer**: Modular services for OpenAI, weather data, machine learning, and knowledge retrieval
- **Configuration**: Environment-based configuration with regional defaults for Rwanda

### Data Storage Architecture
- **Primary Database**: PostgreSQL configured for agricultural data with optimized connection pooling
- **Data Models**: Comprehensive schema covering users, farms, soil samples, crops, recommendations, and crop rotations
- **Soil Data**: Detailed soil characteristics including pH, NPK levels, organic matter, texture, moisture, salinity, and microbial data
- **Geospatial Data**: GeoJSON storage for farm locations and boundaries
- **Vector Knowledge Base**: Simulated vector database for agricultural knowledge retrieval (designed for future Pinecone/Weaviate integration)

### AI and Machine Learning Components
- **Large Language Model**: OpenAI GPT-4o integration for agricultural advice and recommendations
- **ML Services**: Random Forest models for crop suitability analysis, fertilizer recommendations, and irrigation predictions
- **Knowledge Retrieval**: Agricultural knowledge base with Rwanda-specific farming practices, crop rotation guidelines, and regional soil management
- **Weather Integration**: OpenWeatherMap API for current conditions and forecasts affecting agricultural decisions

### Recommendation Engine
- **Crop Suitability**: Multi-factor analysis considering soil pH, temperature, rainfall, altitude, and seasonal preferences
- **Fertilizer Optimization**: NPK and micronutrient recommendations based on soil deficiencies and crop requirements
- **Irrigation Planning**: ET-based calculations with soil moisture and weather forecast integration
- **Pest Management**: Risk prediction models considering crop type, weather conditions, and historical patterns

## External Dependencies

### Third-Party APIs
- **OpenAI API**: GPT-4o model for intelligent agricultural advisory and natural language processing
- **OpenWeatherMap API**: Real-time weather data and forecasts for agricultural planning
- **Weather Service Integration**: Custom service layer wrapping OpenWeatherMap with agricultural-specific data processing

### Development and Deployment
- **Runtime Environment**: Flask development server with production-ready WSGI configuration
- **Database**: PostgreSQL with connection pooling and automatic reconnection handling
- **Containerization**: Docker-ready architecture with ProxyFix middleware for deployment
- **Cloud Platforms**: Configured for deployment on Replit, Railway, Fly.io, Render, or major cloud providers

### Frontend Libraries
- **Bootstrap 5**: UI framework with Replit dark theme integration
- **Feather Icons**: Lightweight icon library for consistent visual elements
- **JavaScript Libraries**: Bootstrap JavaScript components for interactive features

### Regional Compliance
- **Rwanda Agricultural Policies**: Built-in compliance checking for fertilizer limits and banned pesticides
- **Seasonal Adaptation**: Rwanda-specific growing seasons (Season A: Sept-Jan, Season B: Feb-Jul)
- **Local Crop Database**: Pre-configured with common Rwandan crops including coffee, beans, maize, irish potato, and banana
- **Timezone Support**: Africa/Kigali timezone with proper date/time handling

### Security and Authentication
- **Session Management**: Flask-Login with secure session handling
- **Password Security**: Werkzeug password hashing with salt
- **Environment Variables**: Secure API key management through environment configuration
- **Access Control**: Role-based permissions for farmers, agronomists, and administrators