#type: ignore
from flask import Blueprint, request, session, jsonify, current_app
import traceback
from utils.validators import validate_user_data
from utils.helpers import generate_avatar_url
from datetime import datetime, timedelta
import secrets
import string

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        errors = validate_user_data(data)
        if errors:
            return jsonify({'success': False, 'errors': errors}), 400

        data_manager = current_app.data_manager
        email = data.get('email', '').strip().lower()

        if data_manager.get_user_by_email(email):
            return jsonify({'success': False, 'errors': {'email': 'This email is already registered.'}}), 409

        user_data = {
            'name': data.get('name', '').strip(),
            'email': email,
            'password': data.get('password', ''),
            'avatar': generate_avatar_url(data.get('name', '')),
            'status': 'online',
            'properties': {
                'plan': 'Basic',
                'company': data.get('company', '').strip(),
                'signup_date': datetime.utcnow().isoformat() + 'Z'
            },
            'tags': ['new_user'],
        }

        user = data_manager.add_user(user_data)
        
        # Clear any existing session and set new one
        session.clear()
        session['user'] = user
        session['user_type'] = 'user'
        session.permanent = True 
        
        print(f"[AUTH] User registered and logged in: {user['name']} ({user['email']})")
        
        return jsonify({'success': True, 'user': user, 'userType': 'user'}), 201

    except Exception as e:
        print(f"[AUTH] Registration error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'An internal error occurred.'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        user_type = data.get('user_type', 'user')

        print(f"[AUTH] Login attempt - Email: {email}, Type: {user_type}")

        if not email or not password:
            return jsonify({'success': False, 'error': 'Email and password are required'}), 400

        data_manager = current_app.data_manager

        if user_type == 'admin':
            admin = data_manager.get_admin_by_email(email)
            print(admin)
            print(f"[AUTH] Admin lookup result: {admin is not None}")
            print(f"[AUTH] Admin password: {password}")
            print(f"[AUTH] Admin password from config: {current_app.config.get('ADMIN_PASSWORD')}")
            
            if admin and current_app.config.get('ADMIN_PASSWORD') == password:
                # Clear any existing session and set new one
                session.clear()
                session['admin'] = admin
                session['user_type'] = 'admin'
                session.permanent = True  # Make session persistent
                
                print(f"[AUTH] Admin login successful: {admin['name']} ({admin['email']})")
                print(f"[AUTH] Session after admin login: {dict(session)}")
                
                return jsonify({'success': True, 'user': admin, 'userType': 'admin'})
            else:
                print(f"[AUTH] Admin login failed - Invalid credentials")
                return jsonify({'success': False, 'error': 'Invalid admin credentials'}), 401
        else:
            user = data_manager.get_user_by_email(email)
            print(f"[AUTH] User lookup result: {user is not None}")
            
            if user and (user.get('password') == password or 'password' not in user):
                # Clear any existing session and set new one
                session.clear()
                session['user'] = user
                session['user_type'] = 'user'
                session.permanent = True  # Make session persistent
                
                data_manager.update_user_status(user['id'], 'online')
                
                print(f"[AUTH] User login successful: {user['name']} ({user['email']})")
                print(f"[AUTH] Session after user login: {dict(session)}")
                
                return jsonify({'success': True, 'user': user, 'userType': 'user'})
            else:
                print(f"[AUTH] User login failed - Invalid credentials")
                return jsonify({'success': False, 'error': 'Invalid user credentials'}), 401

    except Exception as e:
        print(f"[AUTH] Login error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'An internal error occurred.'}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    try:
        user_id = session.get('user', {}).get('id')
        admin_id = session.get('admin', {}).get('id')
        
        print(f"[AUTH] Logout request - User: {user_id}, Admin: {admin_id}")
        
        if user_id:
            current_app.data_manager.update_user_status(user_id, 'offline')
            print(f"[AUTH] User {user_id} logged out")
            
            # ADDED: Mark any active conversations as resolved on logout
            if hasattr(current_app, 'chat_service'):
                try:
                    conversations = current_app.data_manager.get_user_conversations(user_id)
                    for conv in conversations:
                        if conv.get('status') in ['open', 'assigned']:
                            current_app.chat_service.mark_conversation_resolved_on_close(conv['id'])
                except Exception as e:
                    print(f"[AUTH] Error auto-resolving conversations on logout: {e}")
        
        session.clear()
        print(f"[AUTH] Session cleared")
        
        return jsonify({'success': True, 'message': 'Logged out successfully'})
    except Exception as e:
        print(f"[AUTH] Logout error: {e}")
        session.clear()  # Clear session anyway
        return jsonify({'success': True, 'message': 'Logged out successfully'})

@auth_bp.route('/health', methods=['GET'])
def health_check():
    """Simple health check endpoint"""
    try:
        return jsonify({'success': True, 'status': 'ok', 'message': 'Service is healthy'}), 200
    except Exception as e:
        print(f"[AUTH] Health check error: {e}")
        return jsonify({'success': False, 'status': 'error', 'message': 'Health check failed'}), 500
        
@auth_bp.route('/session', methods=['GET'])
def get_session():
    try:
        print(f"[AUTH] Session check - Keys: {list(session.keys())}")
        print(f"[AUTH] Full session: {dict(session)}")
        
        # Check admin session first
        if 'admin' in session and session.get('user_type') == 'admin':
            admin_data = session['admin']
            print(f"[AUTH] Valid admin session found: {admin_data.get('name')}")
            return jsonify({
                'success': True, 
                'user': admin_data, 
                'userType': 'admin'
            })
        
        # Check user session
        if 'user' in session and session.get('user_type') == 'user':
            user_data = session['user']
            print(f"[AUTH] Valid user session found: {user_data.get('name')}")
            return jsonify({
                'success': True, 
                'user': user_data, 
                'userType': 'user'
            })
        
        print(f"[AUTH] No valid session found")
        return jsonify({
            'success': False, 
            'user': None,
            'message': 'No active session'
        }), 200
        
    except Exception as e:
        print(f"[AUTH] Session check error: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False, 
            'user': None,
            'error': 'Session check failed'
        }), 200

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Handle forgot password requests"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        email = data.get('email', '').strip().lower()
        if not email:
            return jsonify({'success': False, 'error': 'Email is required'}), 400
        
        data_manager = current_app.data_manager
        user = data_manager.get_user_by_email(email)
        
        if user:
            # Generate reset token
            reset_token = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
            reset_expires = datetime.utcnow() + timedelta(hours=1)
            
            # Store reset token in user data
            user_updates = {
                'password_reset_token': reset_token,
                'password_reset_expires': reset_expires.isoformat() + 'Z',
                'password_reset_requested_at': datetime.utcnow().isoformat() + 'Z'
            }
            
            success = data_manager.update_user(user['id'], user_updates)
            if not success:
                print(f"[AUTH] Failed to update user with reset token")
                return jsonify({'success': False, 'error': 'Failed to process request'}), 500
            
            if hasattr(current_app, 'email_service') and current_app.email_service:
                try:
                    app_base_url = current_app.config.get('APP_BASE_URL')
                    reset_link = f"{app_base_url}/reset-password?token={reset_token}"
                    
                    email_body = f"""
Hello {user['name']},

You requested a password reset for your Interactly account.

Click the link below to reset your password:
{reset_link}

This link will expire in 1 hour.

If you didn't request this reset, please ignore this email.

Best regards,
Interactly Support Team
                    """
                    
                    current_app.email_service.send_email(
                        to_email=email,
                        subject="Password Reset - Interactly",
                        body=email_body
                    )
                    
                    print(f"[AUTH] Password reset email sent to {email}")
                    
                except Exception as email_error:
                    print(f"[AUTH] Failed to send reset email: {email_error}")
            
            print(f"[AUTH] Password reset requested for {email}")
        else:
            print(f"[AUTH] Password reset requested for non-existent email: {email}")
        
        # Always return success message
        return jsonify({
            'success': True, 
            'message': 'If an account with that email exists, we have sent a password reset link.'
        })
        
    except Exception as e:
        print(f"[AUTH] Forgot password error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'An error occurred. Please try again.'}), 500

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Handle password reset with token"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        token = data.get('token', '').strip()
        new_password = data.get('password', '').strip()
        
        if not token or not new_password:
            return jsonify({'success': False, 'error': 'Token and new password are required'}), 400
        
        if len(new_password) < 6:
            return jsonify({'success': False, 'error': 'Password must be at least 6 characters long'}), 400
        
        data_manager = current_app.data_manager
        
        # Find user with this reset token
        users = data_manager.get_users()
        user = None
        
        for u in users:
            if (u.get('password_reset_token') == token and 
                u.get('password_reset_expires')):
                
                # Check if token is still valid
                try:
                    expires_at = datetime.fromisoformat(u['password_reset_expires'].replace('Z', ''))
                    if expires_at > datetime.utcnow():
                        user = u
                        break
                except (ValueError, TypeError) as e:
                    print(f"[AUTH] Error parsing expiration date: {e}")
                    continue
        
        if not user:
            return jsonify({'success': False, 'error': 'Invalid or expired reset token'}), 400
        
        # Update password and clear reset token
        user_updates = {
            'password': new_password,
            'password_reset_token': None,
            'password_reset_expires': None,
            'password_reset_completed_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        success = data_manager.update_user(user['id'], user_updates)
        if not success:
            print(f"[AUTH] Failed to update user password")
            return jsonify({'success': False, 'error': 'Failed to reset password'}), 500
        
        print(f"[AUTH] Password reset completed for user {user['email']}")
        
        return jsonify({
            'success': True, 
            'message': 'Password has been reset successfully. You can now log in with your new password.'
        })
        
    except Exception as e:
        print(f"[AUTH] Reset password error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'An error occurred. Please try again.'}), 500

@auth_bp.route('/validate-reset-token', methods=['POST'])
def validate_reset_token():
    """FIXED: Validate reset token before showing reset form"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        token = data.get('token', '').strip()
        if not token:
            return jsonify({'success': False, 'error': 'Token is required'}), 400
        
        data_manager = current_app.data_manager
        users = data_manager.get_users()
        
        # Find user with this reset token
        for user in users:
            if (user.get('password_reset_token') == token and 
                user.get('password_reset_expires')):
                
                # Check if token is still valid
                try:
                    expires_at = datetime.fromisoformat(user['password_reset_expires'].replace('Z', ''))
                    if expires_at > datetime.utcnow():
                        return jsonify({
                            'success': True, 
                            'valid': True,
                            'email': user['email']
                        })
                except (ValueError, TypeError) as e:
                    print(f"[AUTH] Error parsing expiration date: {e}")
                    continue
        
        return jsonify({
            'success': True, 
            'valid': False,
            'message': 'Invalid or expired reset token'
        })
        
    except Exception as e:
        print(f"[AUTH] Validate reset token error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'An error occurred'}), 500

@auth_bp.route('/anonymous-session', methods=['POST'])
def create_anonymous_session():
    """Create anonymous session for chat"""
    try:
        data = request.get_json() or {}
        
        # Generate anonymous user data
        anonymous_id = f"anon_{secrets.token_hex(8)}"
        user_agent = request.headers.get('User-Agent', 'Unknown')
        ip_address = request.remote_addr
        
        anonymous_user = {
            'id': anonymous_id,
            'name': f'Guest-{anonymous_id[-4:]}',
            'email': f'{anonymous_id}@anonymous.local',
            'avatar': f'https://ui-avatars.com/api/?name=Guest&background=random',
            'status': 'online',
            'type': 'anonymous',
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'metadata': {
                'ip_address': ip_address,
                'user_agent': user_agent,
                'session_started': datetime.utcnow().isoformat() + 'Z'
            }
        }
        
        # Store in session
        session['anonymous_user'] = anonymous_user
        session['user_type'] = 'anonymous'
        session.permanent = True
        
        print(f"[AUTH] Anonymous session created: {anonymous_id}")
        
        return jsonify({
            'success': True,
            'user': anonymous_user,
            'userType': 'anonymous'
        })
        
    except Exception as e:
        print(f"[AUTH] Anonymous session error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': 'Failed to create anonymous session'}), 500

@auth_bp.route('/session/debug-info')
def debug_session_info():
    """Debug session endpoint"""
    return jsonify({
        'session_keys': list(session.keys()),
        'session_id': session.get('_id', 'No session ID'),
        'user': session.get('user'),
        'admin': session.get('admin'),
        'anonymous_user': session.get('anonymous_user'),
        'cookies': request.headers.get('Cookie', 'No cookies'),
        'origin': request.headers.get('Origin'),
        'flask_session': {
            'permanent': session.permanent,
            'modified': session.modified
        }
    })

@auth_bp.route('/session/force-admin', methods=['POST'])
def force_admin_session():
    """Force create admin session for testing"""
    try:
        # Create admin user data that matches your frontend expectations
        admin_data = {
            'id': 'admin_test',
            'name': 'Test Admin',
            'email': 'admin@test.com',
            'userType': 'admin',
            'avatar': None
        }
        
        # Set session
        session.permanent = True
        session['user'] = admin_data
        session.modified = True
        
        print(f"🔧 Force admin session created:")
        print(f"   Session keys: {list(session.keys())}")
        print(f"   User data: {session.get('user')}")
        
        return jsonify({
            'success': True,
            'message': 'Admin session created',
            'user': admin_data,
            'userType': 'admin',
            'session_debug': {
                'session_keys': list(session.keys()),
                'session_id': session.get('_id')
            }
        })
        
    except Exception as e:
        print(f"Error creating admin session: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@auth_bp.route('/session/verify')
def verify_session():
    """Check current session - matches your useAuth pattern"""
    try:
        user_data = session.get('user')
        admin_data = session.get('admin')
        anonymous_data = session.get('anonymous_user')
        
        print(f"Session check:")
        print(f"   Session keys: {list(session.keys())}")
        print(f"   User data: {user_data}")
        print(f"   Admin data: {admin_data}")
        print(f"   Anonymous data: {anonymous_data}")
        
        if user_data and user_data.get('id'):
            return jsonify({
                'success': True,
                'user': user_data,
                'userType': user_data.get('userType', 'user')
            })
        elif admin_data and admin_data.get('id'):
            return jsonify({
                'success': True,
                'user': admin_data,
                'userType': 'admin'
            })
        elif anonymous_data and anonymous_data.get('id'):
            return jsonify({
                'success': True,
                'user': anonymous_data,
                'userType': 'anonymous'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No active session'
            }), 401
            
    except Exception as e:
        print(f"Error checking session: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500