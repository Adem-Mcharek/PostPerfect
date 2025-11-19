"""
Main Flask application for LinkedIn Post Generator
Provides web interface for file uploads, post generation, and content management
"""

# Import telemetry suppression FIRST
import suppress_telemetry

import os
import warnings
import logging
from datetime import datetime, timedelta
import secrets

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from services.content_manager import ContentManager
from services.post_generator import PostGenerator
from services.scheduler_manager import scheduler_manager
from services.health_service import health_service
from services.monitoring_service import performance_monitor, azure_api_monitor
from utils.error_handler import ErrorHandler
from utils.logging_config import setup_logging
from config import get_config
from api_routes import api

def create_app(config=None):
    """Create and configure Flask application"""
    app = Flask(__name__)
    
    # Load configuration
    if config:
        app.config.from_object(config)
        Config = config
    else:
        Config = get_config()
        app.config.from_object(Config)
    
    # Set up logging
    setup_logging()
    
    # Register blueprints
    app.register_blueprint(api)
    
    # Add custom Jinja2 filters
    @app.template_filter('format_datetime')
    def format_datetime_filter(date_string, format='%Y-%m-%d %H:%M'):
        """Format datetime string for display"""
        if not date_string:
            return 'Unknown'
        try:
            # If it's already a datetime object, format it
            if isinstance(date_string, datetime):
                return date_string.strftime(format)
            # If it's a string, parse it first
            if isinstance(date_string, str):
                # Try parsing ISO format
                dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
                return dt.strftime(format)
            return str(date_string)
        except (ValueError, AttributeError):
            return str(date_string)
    
    # Initialize background scheduling if enabled
    if getattr(Config, 'ENABLE_SCHEDULED_SCRAPING', True):
        scraping_interval = getattr(Config, 'SCRAPING_INTERVAL_HOURS', 24)
        scheduler_manager.start_scheduled_scraping(scraping_interval)
    
    return app

# Initialize Flask app
app = create_app()
logger = logging.getLogger(__name__)

# Initialize services
content_manager = ContentManager()
post_generator = PostGenerator()
error_handler = ErrorHandler()

# Session configuration
app.permanent_session_lifetime = timedelta(hours=2)

@app.before_request
def before_request():
    """Handle session management and security checks"""
    session.permanent = True
    
    # Initialize session if not exists
    if 'session_id' not in session:
        session['session_id'] = secrets.token_hex(16)
        session['created_at'] = datetime.now().isoformat()
    
    # Check session timeout
    if 'created_at' in session:
        created_at = datetime.fromisoformat(session['created_at'])
        if datetime.now() - created_at > app.permanent_session_lifetime:
            session.clear()
            flash('Session expired. Please refresh the page.', 'warning')

@app.route('/')
def index():
    """Main dashboard interface"""
    try:
        return render_template('index_minimal.html')
    except Exception as e:
        logger.error(f"Error loading dashboard: {str(e)}")
        error_response = error_handler.handle_general_error(e)
        flash(error_response['message'], 'error')
        return render_template('index_minimal.html')

@app.route('/upload')
def upload_page():
    """File upload interface"""
    return render_template('upload_minimal.html')

@app.route('/generate')
def generate_page():
    """Post generation interface"""
    return render_template('generate_minimal.html')

@app.route('/history')
def history_page():
    """Generated posts history interface"""
    try:
        return render_template('history_minimal.html')
    except Exception as e:
        logger.error(f"Error loading history: {str(e)}")
        error_response = error_handler.handle_general_error(e)
        flash(error_response['message'], 'error')
        return render_template('history_minimal.html')

# Removed documents and scraped-posts pages for minimalistic design

@app.route('/favicon.ico')
def favicon():
    """Serve favicon to prevent 404 errors"""
    return '', 204

@app.route('/about')
def presentation():
    """Show PostPerfect presentation/about page"""
    try:
        return render_template('presentation.html')
    except Exception as e:
        logger.error(f"Error loading presentation: {str(e)}")
        return render_template('error.html', error_code=500, error_message="Could not load presentation page"), 500

# Health check endpoints
@app.route('/health')
def health_check():
    """Basic health check endpoint"""
    try:
        health_status = health_service.check_overall_health()
        status_code = 200 if health_status['status'] == 'healthy' else 503
        return jsonify(health_status), status_code
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'message': f'Health check failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 503

@app.route('/health/<component>')
def component_health_check(component):
    """Health check for specific component"""
    try:
        health_status = health_service.check_component_health(component)
        if 'error' in health_status:
            return jsonify(health_status), 400
        
        status_code = 200 if health_status['status'] == 'healthy' else 503
        return jsonify(health_status), status_code
    except Exception as e:
        logger.error(f"Component health check failed for {component}: {str(e)}")
        return jsonify({
            'component': component,
            'status': 'unhealthy',
            'message': f'Health check failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 503

@app.route('/metrics')
def metrics():
    """Performance metrics endpoint"""
    try:
        performance_summary = performance_monitor.get_performance_summary()
        azure_stats = azure_api_monitor.get_api_stats()
        
        return jsonify({
            'performance': performance_summary,
            'azure_api': azure_stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Metrics endpoint failed: {str(e)}")
        return jsonify({
            'error': f'Metrics collection failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/metrics/<operation>')
def operation_metrics(operation):
    """Metrics for specific operation"""
    try:
        operation_stats = performance_monitor.get_operation_stats(operation)
        recent_metrics = performance_monitor.get_recent_metrics(operation, hours=1)
        
        return jsonify({
            'operation': operation,
            'stats': operation_stats,
            'recent_metrics': [
                {
                    'duration': m.duration,
                    'success': m.success,
                    'timestamp': m.timestamp.isoformat(),
                    'error_message': m.error_message
                } for m in recent_metrics
            ],
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Operation metrics failed for {operation}: {str(e)}")
        return jsonify({
            'operation': operation,
            'error': f'Metrics collection failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', 
                         error_code=404, 
                         error_message="Page not found"), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return render_template('error.html', 
                         error_code=500, 
                         error_message="Internal server error"), 500

@app.errorhandler(413)
def file_too_large(error):
    return render_template('error.html', 
                         error_code=413, 
                         error_message="File too large"), 413

if __name__ == '__main__':
    Config = get_config()
    app.run(debug=getattr(Config, 'DEBUG', True), host='0.0.0.0', port=5000)