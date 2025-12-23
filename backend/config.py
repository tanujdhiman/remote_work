#type: ignore
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the application with PostgreSQL support"""
    
    # Basic Flask configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
    APP_BASE_URL = os.environ.get('APP_BASE_URL') or 'http://localhost:5173'
    DATA_DIR = os.environ.get('DATA_DIR') or 'data'
    DATABASE_TYPE = os.environ.get('DATABASE_TYPE', 'postgresql').lower()
    
    database_url = os.environ.get('DATABASE_URL', '')
    if database_url:
        if database_url.startswith(('postgresql://', 'postgres://')):
            DATABASE_TYPE = 'postgresql'
        elif database_url.startswith('mysql+'):
            DATABASE_TYPE = 'mysql'
    
    if DATABASE_TYPE == 'postgresql':
        POSTGRES_HOST = os.environ.get('POSTGRES_HOST', 'localhost')
        POSTGRES_PORT = os.environ.get('POSTGRES_PORT', '5432')
        POSTGRES_USER = os.environ.get('POSTGRES_USER', 'postgres')
        POSTGRES_PASS = os.environ.get('POSTGRES_PASS', 'password')
        POSTGRES_DB = os.environ.get('DB', 'interactly_support_tool')
        
        if database_url:
            DATABASE_URL = database_url
            if DATABASE_URL.startswith('postgres://'):
                DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
        else:
            DATABASE_URL = f'postgresql://{POSTGRES_USER}:{POSTGRES_PASS}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}'
    
    elif DATABASE_TYPE == 'mysql':
        MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
        MYSQL_USER = os.environ.get('MYSQL_USER', 'root') 
        MYSQL_PASS = os.environ.get('MYSQL_PASS', 'password')
        MYSQL_DB = os.environ.get('DB', 'interactly_support_tool')
        
        if database_url:
            DATABASE_URL = database_url
        else:
            DATABASE_URL = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASS}@{MYSQL_HOST}/{MYSQL_DB}'
    
    else:
        DATABASE_TYPE = 'postgresql'
        DATABASE_URL = 'postgresql://postgres:password@localhost:5432/interactly_support_tool'
        print(f"⚠️ Unknown database type, defaulting to PostgreSQL")
    
    # AI Configuration
    GEMINI_ENABLED = os.environ.get('GEMINI_ENABLED', 'True').lower() == 'true'
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    AI_MODEL = os.environ.get('AI_MODEL')
    
    # Email Configuration
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # WhatsApp Configuration
    WHATSAPP_ENABLED = os.environ.get('WHATSAPP_ENABLED', 'False').lower() == 'true'
    WHATSAPP_API_URL = os.environ.get('WHATSAPP_API_URL') or 'https://graph.facebook.com/v18.0'
    WHATSAPP_ACCESS_TOKEN = os.environ.get('WHATSAPP_ACCESS_TOKEN')
    WHATSAPP_PHONE_NUMBER_ID = os.environ.get('WHATSAPP_PHONE_NUMBER_ID')
    WHATSAPP_BUSINESS_ACCOUNT_ID = os.environ.get('WHATSAPP_BUSINESS_ACCOUNT_ID')
    WHATSAPP_VERIFY_TOKEN = os.environ.get('WHATSAPP_VERIFY_TOKEN')
    
    # Twilio Configuration
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID') or 'your_actual_account_sid'
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN') or 'your_actual_auth_token'
    TWILIO_PHONE_NUMBER = os.environ.get('TWILIO_PHONE_NUMBER') or '+14155238886'
    TWILIO_WHATSAPP_NUMBER = os.environ.get('TWILIO_WHATSAPP_NUMBER') or 'whatsapp:+14155238886'

    # Campaign Configuration
    CAMPAIGN_ENABLED = os.environ.get('CAMPAIGN_ENABLED', 'True').lower() == 'true'
    CAMPAIGN_MAX_RECIPIENTS = int(os.environ.get('CAMPAIGN_MAX_RECIPIENTS', '1000'))
    CAMPAIGN_RATE_LIMIT = int(os.environ.get('CAMPAIGN_RATE_LIMIT', '100'))  # per hour
    
    # Analytics Configuration
    ANALYTICS_ENABLED = os.environ.get('ANALYTICS_ENABLED', 'True').lower() == 'true'
    
    # Ticket System Configuration
    TICKET_SYSTEM_ENABLED = os.environ.get('TICKET_SYSTEM_ENABLED', 'True').lower() == 'true'
    TICKET_AUTO_ASSIGN = os.environ.get('TICKET_AUTO_ASSIGN', 'True').lower() == 'true'
    TICKET_SLA_HOURS = int(os.environ.get('TICKET_SLA_HOURS', '24'))
    
    # Notification Configuration
    NOTIFICATION_ENABLED = os.environ.get('NOTIFICATION_ENABLED', 'True').lower() == 'true'
    
    # Security Configuration
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # CORS Configuration
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:5173').split(',')
    
    # File Upload Configuration
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', '16777216'))  # 16MB
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'uploads'
    
    # Rate Limiting Configuration
    RATE_LIMIT_ENABLED = os.environ.get('RATE_LIMIT_ENABLED', 'True').lower() == 'true'
    RATE_LIMIT_DEFAULT = os.environ.get('RATE_LIMIT_DEFAULT', '100 per hour')
    
    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE') or 'app.log'
    
    # Redis Configuration (for future use)
    REDIS_URL = os.environ.get('REDIS_URL')
    
    # Webhook Configuration
    WEBHOOK_SECRET = os.environ.get('WEBHOOK_SECRET')

    # Admin Configuration
    ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL') or 'admin@interactly.com'
    ADMIN_NAME = os.environ.get('ADMIN_NAME') or 'Admin User'
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD') or 'admin123'
    
    @classmethod
    def get_whatsapp_config(cls):
        """Get WhatsApp configuration"""
        return {
            'WHATSAPP_ENABLED': cls.WHATSAPP_ENABLED,
            'WHATSAPP_API_URL': cls.WHATSAPP_API_URL,
            'WHATSAPP_ACCESS_TOKEN': cls.WHATSAPP_ACCESS_TOKEN,
            'WHATSAPP_PHONE_NUMBER_ID': cls.WHATSAPP_PHONE_NUMBER_ID,
            'WHATSAPP_BUSINESS_ACCOUNT_ID': cls.WHATSAPP_BUSINESS_ACCOUNT_ID,
            'WHATSAPP_VERIFY_TOKEN': cls.WHATSAPP_VERIFY_TOKEN,
        }
    
    @classmethod
    def get_email_config(cls):
        """Get email configuration"""
        return {
            'MAIL_SERVER': cls.MAIL_SERVER,
            'MAIL_PORT': cls.MAIL_PORT,
            'MAIL_USE_TLS': cls.MAIL_USE_TLS,
            'MAIL_USERNAME': cls.MAIL_USERNAME,
            'MAIL_PASSWORD': cls.MAIL_PASSWORD,
        }
    
    @classmethod
    def get_campaign_config(cls):
        """Get campaign configuration"""
        return {
            'CAMPAIGN_ENABLED': cls.CAMPAIGN_ENABLED,
            'CAMPAIGN_MAX_RECIPIENTS': cls.CAMPAIGN_MAX_RECIPIENTS,
            'CAMPAIGN_RATE_LIMIT': cls.CAMPAIGN_RATE_LIMIT,
        }
    
    @classmethod
    def is_production(cls):
        """Check if running in production"""
        return not cls.DEBUG
    
    @classmethod  
    def get_database_info(cls):
        """Get database configuration info"""
        return {
            'type': cls.DATABASE_TYPE,
            'url_preview': cls.DATABASE_URL[:50] + '...' if len(cls.DATABASE_URL) > 50 else cls.DATABASE_URL,
            'host': getattr(cls, f'{cls.DATABASE_TYPE.upper()}_HOST', 'unknown'),
            'database': getattr(cls, f'{cls.DATABASE_TYPE.upper()}_DB', 'unknown')
        }
    
    @classmethod
    def validate_config(cls):
        """Validate configuration"""
        errors = []
        
        # Check required configurations
        if not cls.SECRET_KEY or cls.SECRET_KEY == 'your-secret-key-here-change-in-production':
            errors.append("SECRET_KEY not set or using default value")
        
        if cls.GEMINI_ENABLED and not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY not set but Gemini is enabled")
        
        if cls.WHATSAPP_ENABLED:
            required_whatsapp = [
                'WHATSAPP_ACCESS_TOKEN',
                'WHATSAPP_PHONE_NUMBER_ID',
                'WHATSAPP_BUSINESS_ACCOUNT_ID'
            ]
            for field in required_whatsapp:
                if not getattr(cls, field):
                    errors.append(f"{field} not set but WhatsApp is enabled")
        
        if cls.MAIL_USERNAME and not cls.MAIL_PASSWORD:
            errors.append("MAIL_PASSWORD not set but MAIL_USERNAME is provided")
        
        # Database validation
        if not cls.DATABASE_URL:
            errors.append("DATABASE_URL not configured")
        elif cls.DATABASE_TYPE == 'postgresql':
            if 'postgresql://' not in cls.DATABASE_URL and 'postgres://' not in cls.DATABASE_URL:
                errors.append("DATABASE_URL does not appear to be a valid PostgreSQL URL")
        elif cls.DATABASE_TYPE == 'mysql':
            if 'mysql+pymysql://' not in cls.DATABASE_URL:
                errors.append("DATABASE_URL does not appear to be a valid MySQL URL")
        
        return errors
    
    @classmethod
    def print_config_summary(cls):
        """Print configuration summary"""
        db_info = cls.get_database_info()
        print(f"\n=== APPLICATION CONFIGURATION ===")
        print(f"Database Type: {db_info['type'].upper()}")
        print(f"Database URL: {db_info['url_preview']}")
        print(f"Debug Mode: {cls.DEBUG}")
        print(f"Gemini AI: {'Enabled' if cls.GEMINI_ENABLED else 'Disabled'}")
        print(f"WhatsApp: {'Enabled' if cls.WHATSAPP_ENABLED else 'Disabled'}")
        print(f"Campaigns: {'Enabled' if cls.CAMPAIGN_ENABLED else 'Disabled'}")
        print(f"Tickets: {'Enabled' if cls.TICKET_SYSTEM_ENABLED else 'Disabled'}")
        
        validation_errors = cls.validate_config()
        if validation_errors:
            print(f"\nConfiguration Warnings:")
            for error in validation_errors:
                print(f"  - {error}")
        print("=" * 35)