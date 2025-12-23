#type: ignore
import os
from datetime import datetime

from flask import Flask, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO

from config import Config
from services.chat_service import ChatService
from services.gemini_service import GeminiService
from services.ticket_service import TicketService
from services.analytics_service import AnalyticsService
from services.email_service import EmailService
from services.notification_service import NotificationService
from services.file_processing_service import FileProcessingService
from services.campaign_service import CampaignService
from services.whatsapp_service import WhatsAppService

from routes.auth import auth_bp
from routes.chat import chat_bp
from routes.admin import admin_bp
from routes.knowledge_base import kb_bp
from routes.campaigns import campaigns_bp
from routes.upload import upload_bp
from routes.tickets import tickets_bp

from utils.helpers import create_initial_admin, register_socket_events
from utils import DataManager

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# CORS configuration
CORS(app, supports_credentials=True)

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Create uploads directory
upload_dir = os.path.join(app.root_path, 'uploads')
os.makedirs(upload_dir, exist_ok=True)

# Initialize services
data_manager = DataManager(app.config['DATABASE_URL'])
create_initial_admin(data_manager, app)

# Initialize Socket.IO events
register_socket_events(socketio, data_manager)

# Initialize other services
gemini_service = GeminiService(app.config.get('GEMINI_API_KEY'), app.config.get('AI_MODEL')) if app.config.get('GEMINI_API_KEY') and app.config.get('AI_MODEL') else None
ticket_service = TicketService(data_manager, gemini_service)
analytics_service = AnalyticsService(data_manager)
email_service = EmailService(app.config)
notification_service = NotificationService()
whatsapp_service = WhatsAppService(app.config) if app.config.get('WHATSAPP_ENABLED') else None
campaign_service = CampaignService(data_manager, email_service, whatsapp_service, notification_service)
file_processing_service = FileProcessingService(upload_dir)
chat_service = ChatService(data_manager, gemini_service, ticket_service, app)

# Make services available to app
app.data_manager = data_manager
app.chat_service = chat_service
app.gemini_service = gemini_service
app.ticket_service = ticket_service
app.analytics_service = analytics_service
app.email_service = email_service
app.notification_service = notification_service
app.whatsapp_service = whatsapp_service
app.campaign_service = campaign_service
app.file_processing_service = file_processing_service

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(chat_bp, url_prefix='/api/chat')
app.register_blueprint(admin_bp, url_prefix='/api/admin')
app.register_blueprint(tickets_bp, url_prefix='/api/tickets')
app.register_blueprint(kb_bp, url_prefix='/api/kb')
app.register_blueprint(campaigns_bp, url_prefix='/api/campaigns')
app.register_blueprint(upload_bp, url_prefix='/api')

#Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        stats = data_manager.get_system_health()
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)