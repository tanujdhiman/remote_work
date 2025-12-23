#type: ignore
from datetime import datetime, timezone
import hashlib
import secrets
import string
import re
import urllib.parse
from flask import request, session
from flask_socketio import join_room

def generate_avatar_url(name: str, size: int = 80) -> str:
    """Generate avatar URL using UI Avatars service"""
    if not name:
        name = "User"
    encoded_name = urllib.parse.quote(name)
    name_hash = hashlib.md5(name.encode()).hexdigest()
    bg_colors = ['0D8ABC', 'FF6B6B', '4ECDC4', '845EC2', 'F7931E', '22c55e', 'f59e0b']
    bg_color = bg_colors[int(name_hash[0], 16) % len(bg_colors)]
    
    return f"https://ui-avatars.com/api/?name={encoded_name}&size={size}&background={bg_color}&color=fff"

def format_timestamp(timestamp: str) -> str:
    """Format ISO timestamp to human-readable relative time"""
    try:
        if not timestamp:
            return "Unknown"
        if timestamp.endswith('Z'):
            timestamp = timestamp[:-1] + '+00:00'
        dt = datetime.fromisoformat(timestamp)
        now = datetime.now(dt.tzinfo or timezone.utc)
        diff = now - dt

        if diff.days > 7:
            return dt.strftime("%b %d, %Y")
        elif diff.days > 0:
            return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        else:
            return "Just now"
    except Exception as e:
        print(f"Error formatting timestamp {timestamp}: {e}")
        return "Unknown"

def generate_secure_token(length: int = 32) -> str:
    """Generate secure random token"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return hash_password(password) == hashed

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def get_client_ip() -> str:
    """Get client IP address from request"""
    forwarded_for = request.headers.get('X-Forwarded-For')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    
    real_ip = request.headers.get('X-Real-IP')
    if real_ip:
        return real_ip
    
    return request.remote_addr or 'unknown'

def get_request_data():
    """Safely get request data from either JSON or form data"""
    data = {}
    try:
        if request.is_json and request.get_data():
            data = request.get_json() or {}
        elif request.form:
            data = request.form.to_dict()
        elif request.args:
            data = request.args.to_dict()
    except Exception as e:
        print(f"Error parsing request data: {e}")
        data = {}
    
    return data

def generate_id(prefix: str = "", length: int = 8) -> str:
    """Generate a unique ID"""
    token = secrets.token_hex(length // 2)
    return f"{prefix}_{token}" if prefix else token

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage"""
    filename = re.sub(r'[^\w\s.-]', '', filename)
    filename = re.sub(r'[-\s]+', '-', filename)
    return filename.strip('-')

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.1f} {size_names[i]}"

def create_initial_admin(data_manager, app):
    """Create initial admin user if it doesn't exist"""
    try:
        admin_email = app.config.get('ADMIN_EMAIL', 'admin@clasing.com')
        existing_admin = data_manager.get_admin_by_email(admin_email)
        
        if not existing_admin:
            admin_data = {
                'name': app.config.get('ADMIN_NAME', 'Admin User'),
                'email': admin_email,
                'avatar': generate_avatar_url('Admin'),
                'role': 'admin',
                'permissions': ['manage_users', 'manage_campaigns', 'delete', 'manage_tickets']
            }
            data_manager.add_admin(admin_data)
            print(f"Created initial admin: {admin_email}")
    except Exception as e:
        print(f"Error creating admin: {e}")

# --- Socket.IO event handlers ---
def register_socket_events(socketio, data_manager):
    
    @socketio.on('connect')
    def on_connect(auth=None):
        print(f"Client connected: {request.sid}")
        try:
            user_id = session.get('user', {}).get('id')
            admin_id = session.get('admin', {}).get('id')
            
            if user_id:
                data_manager.update_user_status(user_id, 'online')
                socketio.emit('status_update', {'user_id': user_id, 'status': 'online'})
            elif admin_id:
                join_room("admins")
                socketio.emit('admin_status_update', {'admin_id': admin_id, 'status': 'online'}, room="admins")
        except Exception as e:
            print(f"Error in connect handler: {e}")

    @socketio.on('disconnect')
    def on_disconnect():
        print(f"Client disconnected: {request.sid}")
        try:
            user_id = session.get('user', {}).get('id')
            admin_id = session.get('admin', {}).get('id')
            
            if user_id:
                data_manager.update_user_status(user_id, 'offline')
                socketio.emit('status_update', {'user_id': user_id, 'status': 'offline'})
            elif admin_id:
                socketio.emit('admin_status_update', {'admin_id': admin_id, 'status': 'offline'}, room="admins")
        except Exception as e:
            print(f"Error in disconnect handler: {e}")

    @socketio.on('join_conversation')
    def handle_join_conversation(data):
        try:
            user_id = session.get('user', {}).get('id')
            admin_id = session.get('admin', {}).get('id')
            conversation_id = data.get('conversation_id')
            
            if conversation_id and (user_id or admin_id):
                join_room(f"conversation_{conversation_id}")
                socketio.emit('joined_conversation', {'conversation_id': conversation_id}, room=request.sid)
        except Exception as e:
            print(f"Error in join_conversation handler: {e}")
