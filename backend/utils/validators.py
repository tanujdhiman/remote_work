#type: ignore
import re
from typing import Dict

def validate_email(email: str) -> bool:
    """Validate email format"""
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_message(content: str) -> bool:
    """Validate message content"""
    if not content or not content.strip():
        return False
    
    if len(content.strip()) > 5000:
        return False
    
    malicious_patterns = [r'<script', r'javascript:', r'on\w+\s*=']
    content_lower = content.lower()
    for pattern in malicious_patterns:
        if re.search(pattern, content_lower):
            return False
    
    return True

def validate_user_data(data: Dict) -> Dict:
    """Validate user registration data"""
    errors = {}
    
    name = data.get('name', '').strip()
    if not name:
        errors['name'] = 'Name is required'
    elif len(name) < 2:
        errors['name'] = 'Name must be at least 2 characters'
    elif len(name) > 100:
        errors['name'] = 'Name must be less than 100 characters'
    
    email = data.get('email', '').strip().lower()
    if not email:
        errors['email'] = 'Email is required'
    elif not validate_email(email):
        errors['email'] = 'Invalid email format'
    
    return errors

def validate_password(password: str) -> Dict:
    """Validate password strength"""
    errors = []
    
    if not password:
        errors.append("Password is required")
        return {"valid": False, "errors": errors}
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    
    if len(password) > 128:
        errors.append("Password must be less than 128 characters")
    
    if not re.search(r'[A-Z]', password):
        errors.append("Password must contain at least one uppercase letter")
    
    if not re.search(r'[a-z]', password):
        errors.append("Password must contain at least one lowercase letter")
    
    if not re.search(r'\d', password):
        errors.append("Password must contain at least one number")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }

def sanitize_input(text: str) -> str:
    """Sanitize user input"""
    if not text:
        return ""
    text = re.sub(r'<[^>]*>', '', text)
    text = re.sub(r'\s+', ' ', text.strip())
    return text