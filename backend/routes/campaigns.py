#type: ignore
from flask import Blueprint, jsonify, current_app, session, request
from functools import wraps
import logging

campaigns_bp = Blueprint('campaigns', __name__)

def require_admin(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Debug session information
        print(f"Session check for {request.endpoint}:")
        print(f"   Session keys: {list(session.keys())}")
        print(f"   Session ID: {session.get('_id', 'No session ID')}")
        print(f"   Cookie header: {request.headers.get('Cookie', 'No cookies')}")
        print(f"   Origin: {request.headers.get('Origin', 'No origin')}")
        
        # Check for admin session based on your existing auth pattern
        user_data = session.get('user')
        admin_data = session.get('admin')
        
        print(f"   User data: {user_data}")
        print(f"   Admin data: {admin_data}")
        
        # Allow if admin session exists
        if admin_data and admin_data.get('id'):
            print(f"   Admin session found - ID: {admin_data.get('id')}")
            return f(*args, **kwargs)
        
        # Allow if user session exists with admin userType (based on your useAuth pattern)
        if user_data and user_data.get('userType') == 'admin':
            print(f"   User with admin privileges - ID: {user_data.get('id')}")
            return f(*args, **kwargs)
        
        print(f"   Access denied - no valid admin session")
        
        # Return detailed error for debugging
        return jsonify({
            'success': False, 
            'error': 'Admin access required',
            'debug': {
                'session_keys': list(session.keys()),
                'has_cookies': 'Cookie' in request.headers,
                'origin': request.headers.get('Origin'),
                'user_type': user_data.get('userType') if user_data else None,
                'message': 'Please ensure you are logged in as admin'
            }
        }), 401
    return decorated_function

def get_logger():
    return logging.getLogger(__name__)

@campaigns_bp.route('/debug')
def debug_campaigns():
    """Debug endpoint to check session and permissions"""
    session_data = {
        'session_keys': list(session.keys()),
        'session_id': session.get('_id', 'No session ID'),
        'has_admin': 'admin' in session,
        'has_user': 'user' in session,
        'admin_data': session.get('admin', {}),
        'user_data': session.get('user', {}),
        'user_type': session.get('user', {}).get('userType'),
        'user_role': session.get('user', {}).get('role'),
        'request_info': {
            'headers': dict(request.headers),
            'origin': request.headers.get('origin'),
            'method': request.method,
            'cookies': request.headers.get('Cookie', 'No cookies'),
            'user_agent': request.headers.get('User-Agent', 'No user agent')
        },
        'flask_session_info': {
            'session_permanent': session.permanent,
            'session_new': session.new if hasattr(session, 'new') else 'unknown'
        }
    }
    
    print("Campaign Debug Info:")
    for key, value in session_data.items():
        print(f"   {key}: {value}")
    
    return jsonify(session_data)

@campaigns_bp.route('/test-no-auth')
def test_campaigns_no_auth():
    """Test endpoint without authentication to verify the route works"""
    try:
        data_manager = current_app.data_manager
        campaigns = data_manager.get_campaigns()
        return jsonify({
            'success': True,
            'message': 'Route works without auth',
            'campaign_count': len(campaigns),
            'sample_campaign': campaigns[0] if campaigns else None,
            'session_debug': {
                'session_keys': list(session.keys()),
                'cookies_present': 'Cookie' in request.headers
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@campaigns_bp.route('/force-login', methods=['POST'])
def force_admin_login():
    """Temporary endpoint to force admin login for testing"""
    try:
        admin_data = {
            'id': 'admin_debug',
            'name': 'Debug Admin',
            'email': 'admin@debug.com',
            'userType': 'admin'
        }
        
        session.permanent = True
        session['user'] = admin_data 
        
        print(f"🔧 Debug: Force admin login - Session keys: {list(session.keys())}")
        
        return jsonify({
            'success': True,
            'message': 'Debug admin session created',
            'admin': admin_data,
            'session_keys': list(session.keys())
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@campaigns_bp.route('/')
@require_admin
def get_campaigns():
    """Get all campaigns with enhanced filtering"""
    try:
        print(f"📧 Fetching campaigns...")
        
        data_manager = current_app.data_manager
        campaigns = data_manager.get_campaigns()
        
        # Apply filters
        status_filter = request.args.get('status')
        type_filter = request.args.get('type')
        
        if status_filter:
            campaigns = [c for c in campaigns if c.get('status') == status_filter]
        
        if type_filter:
            campaigns = [c for c in campaigns if c.get('type') == type_filter]
        
        # Sort by updated_at descending
        campaigns.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        
        print(f"Returning {len(campaigns)} campaigns")
        return jsonify({
            'success': True,
            'campaigns': campaigns,
            'total': len(campaigns)
        })
        
    except Exception as e:
        get_logger().error(f"Error fetching campaigns: {str(e)}")
        print(f"Error fetching campaigns: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to fetch campaigns'}), 500

@campaigns_bp.route('/<campaign_id>')
@require_admin
def get_campaign_detail(campaign_id):
    """Get a single campaign's details"""
    try:
        data_manager = current_app.data_manager
        campaign = data_manager.get_campaign_by_id(campaign_id)
        
        if not campaign:
            return jsonify({'success': False, 'error': 'Campaign not found'}), 404
        
        return jsonify({'success': True, 'campaign': campaign})
        
    except Exception as e:
        get_logger().error(f"Error fetching campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to fetch campaign'}), 500

@campaigns_bp.route('/', methods=['POST'])
@require_admin
def create_campaign():
    """Create a new campaign"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'type', 'subject', 'content']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
        
        # Validate campaign type (now includes SMS)
        valid_types = ['email', 'whatsapp', 'sms', 'in_app', 'push']
        if data['type'] not in valid_types:
            return jsonify({'success': False, 'error': f'Invalid campaign type. Must be one of: {", ".join(valid_types)}'}), 400
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            campaign = current_app.campaign_service.create_campaign(data)
        else:
            # Fallback to data manager
            campaign = current_app.data_manager.create_campaign(data)
        
        return jsonify({'success': True, 'campaign': campaign}), 201
        
    except ValueError as e:
        get_logger().error(f"Validation error creating campaign: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error creating campaign: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to create campaign'}), 500

@campaigns_bp.route('/<campaign_id>', methods=['PUT'])
@require_admin
def update_campaign(campaign_id):
    """Update a campaign"""
    try:
        data = request.get_json()
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            campaign = current_app.campaign_service.update_campaign(campaign_id, data)
        else:
            # Fallback to data manager
            campaign = current_app.data_manager.update_campaign(campaign_id, data)
        
        if not campaign:
            return jsonify({'success': False, 'error': 'Campaign not found'}), 404
        
        return jsonify({'success': True, 'campaign': campaign})
        
    except ValueError as e:
        get_logger().error(f"Validation error updating campaign: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error updating campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to update campaign'}), 500

@campaigns_bp.route('/<campaign_id>', methods=['DELETE'])
@require_admin
def delete_campaign(campaign_id):
    """Delete a campaign"""
    try:
        data_manager = current_app.data_manager
        success = data_manager.delete_campaign(campaign_id)
        
        if not success:
            return jsonify({'success': False, 'error': 'Campaign not found'}), 404
        
        return jsonify({'success': True, 'message': 'Campaign deleted successfully'})
        
    except Exception as e:
        get_logger().error(f"Error deleting campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to delete campaign'}), 500

@campaigns_bp.route('/<campaign_id>/send', methods=['POST'])
@require_admin
def send_campaign(campaign_id):
    """Send a campaign to target users"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            results = current_app.campaign_service.send_campaign(campaign_id)
        else:
            return jsonify({'success': False, 'error': 'Campaign service not available'}), 503
        
        return jsonify({
            'success': True,
            'message': f'Campaign sent to {results["sent_count"]} users',
            'results': results
        })
        
    except ValueError as e:
        get_logger().error(f"Validation error sending campaign: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error sending campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to send campaign'}), 500

@campaigns_bp.route('/<campaign_id>/test', methods=['POST'])
@require_admin
def test_campaign(campaign_id):
    """Send test campaign to specified recipients"""
    try:
        data = request.get_json()
        test_recipients = data.get('recipients', [])
        
        if not test_recipients:
            return jsonify({'success': False, 'error': 'No test recipients provided'}), 400
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            results = current_app.campaign_service.test_campaign_delivery(campaign_id, test_recipients)
        else:
            return jsonify({'success': False, 'error': 'Campaign service not available'}), 503
        
        return jsonify({
            'success': True,
            'message': f'Test campaign sent to {results["sent_count"]} recipients',
            'results': results
        })
        
    except ValueError as e:
        get_logger().error(f"Validation error testing campaign: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error testing campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to test campaign'}), 500

@campaigns_bp.route('/<campaign_id>/schedule', methods=['POST'])
@require_admin
def schedule_campaign(campaign_id):
    """Schedule a campaign for future delivery"""
    try:
        data = request.get_json()
        schedule_datetime = data.get('schedule_datetime')
        
        if not schedule_datetime:
            return jsonify({'success': False, 'error': 'Schedule datetime is required'}), 400
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            result = current_app.campaign_service.schedule_campaign(campaign_id, schedule_datetime)
        else:
            return jsonify({'success': False, 'error': 'Campaign service not available'}), 503
        
        return jsonify({
            'success': True,
            'message': result['message'],
            'result': result
        })
        
    except ValueError as e:
        get_logger().error(f"Validation error scheduling campaign: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error scheduling campaign {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to schedule campaign'}), 500

@campaigns_bp.route('/scheduled/process', methods=['POST'])
@require_admin
def process_scheduled_campaigns():
    """Process all scheduled campaigns that are ready to send"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            results = current_app.campaign_service.process_scheduled_campaigns()
        else:
            return jsonify({'success': False, 'error': 'Campaign service not available'}), 503
        
        return jsonify({
            'success': True,
            'message': f'Processed {results["processed"]} scheduled campaigns',
            'results': results
        })
        
    except Exception as e:
        get_logger().error(f"Error processing scheduled campaigns: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to process scheduled campaigns'}), 500

@campaigns_bp.route('/<campaign_id>/analytics')
@require_admin
def get_campaign_analytics(campaign_id):
    """Get campaign analytics"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            analytics = current_app.campaign_service.get_campaign_analytics(campaign_id)
        else:
            # Fallback to basic analytics
            campaign = current_app.data_manager.get_campaign_by_id(campaign_id)
            if not campaign:
                return jsonify({'success': False, 'error': 'Campaign not found'}), 404
            
            analytics = {
                'campaign_id': campaign_id,
                'campaign_name': campaign['name'],
                'sent_count': campaign.get('sent_count', 0),
                'opened_count': campaign.get('opened_count', 0),
                'clicked_count': campaign.get('clicked_count', 0),
            }
        
        return jsonify({'success': True, 'analytics': analytics})
        
    except Exception as e:
        get_logger().error(f"Error getting campaign analytics {campaign_id}: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get campaign analytics'}), 500

@campaigns_bp.route('/users/selection-criteria')
@require_admin
def get_user_selection_criteria():
    """Get available user selection criteria"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            criteria = current_app.campaign_service.get_user_selection_criteria()
        else:
            # Fallback to basic criteria
            users = current_app.data_manager.get_users()
            criteria = {
                'total_users': len(users),
                'available_tags': [],
                'available_properties': [],
                'available_statuses': ['online', 'offline', 'away'],
                'audience_types': [
                    {'value': 'all_users', 'label': 'All Users'},
                    {'value': 'selected_users', 'label': 'Selected Users'},
                    {'value': 'new_users', 'label': 'New Users'},
                    {'value': 'active_users', 'label': 'Active Users'},
                ],
                'campaign_types': [
                    {'value': 'email', 'label': 'Email', 'requires': 'email'},
                    {'value': 'whatsapp', 'label': 'WhatsApp', 'requires': 'phone'},
                    {'value': 'sms', 'label': 'SMS', 'requires': 'phone'},
                    {'value': 'in_app', 'label': 'In-App Notification', 'requires': 'none'}
                ]
            }
        
        return jsonify({'success': True, 'criteria': criteria})
        
    except Exception as e:
        get_logger().error(f"Error getting user selection criteria: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get user selection criteria'}), 500

@campaigns_bp.route('/users')
@require_admin
def get_users_for_campaign():
    """Get users for campaign targeting"""
    try:
        data_manager = current_app.data_manager
        users = data_manager.get_users()
        
        # Apply filters
        status_filter = request.args.get('status')
        tag_filter = request.args.get('tag')
        search_query = request.args.get('search', '').lower()
        
        if status_filter:
            users = [u for u in users if u.get('status') == status_filter]
        
        if tag_filter:
            users = [u for u in users if tag_filter in u.get('tags', [])]
        
        if search_query:
            users = [u for u in users if 
                    search_query in u.get('name', '').lower() or 
                    search_query in u.get('email', '').lower()]
        
        # Format users for campaign selection
        formatted_users = []
        for user in users:
            formatted_users.append({
                'id': user['id'],
                'name': user.get('name', 'Unknown'),
                'email': user.get('email', ''),
                'phone': user.get('phone', user.get('properties', {}).get('phone', '')),
                'status': user.get('status', 'offline'),
                'tags': user.get('tags', []),
                'created_at': user.get('created_at', ''),
                'last_seen': user.get('last_seen', ''),
                'avatar': user.get('avatar', ''),
                'properties': user.get('properties', {})
            })
        
        return jsonify({
            'success': True,
            'users': formatted_users,
            'total': len(formatted_users)
        })
        
    except Exception as e:
        get_logger().error(f"Error getting users for campaign: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get users'}), 500

@campaigns_bp.route('/audience/preview', methods=['POST'])
@require_admin
def preview_campaign_audience():
    """Preview campaign audience based on targeting criteria"""
    try:
        data = request.get_json()
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            preview = current_app.campaign_service.preview_campaign_audience(data)
        else:
            # Fallback to basic preview
            users = current_app.data_manager.get_users()
            preview = {
                'total_users': len(users),
                'eligible_users': len(users),
                'users_preview': users[:10],
                'has_more': len(users) > 10,
                'breakdown': {
                    'with_email': len([u for u in users if u.get('email')]),
                    'with_phone': len([u for u in users if u.get('phone') or u.get('properties', {}).get('phone')]),
                    'active': len([u for u in users if u.get('status') == 'online']),
                    'new': 0,
                    'eligible_for_campaign': len(users)
                },
                'estimated_reach': len(users)
            }
        
        return jsonify({'success': True, 'preview': preview})
        
    except Exception as e:
        get_logger().error(f"Error previewing campaign audience: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to preview audience'}), 500

@campaigns_bp.route('/stats')
@require_admin
def get_campaign_stats():
    """Get overall campaign statistics"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            stats = current_app.campaign_service.get_campaign_stats()
        else:
            # Fallback to basic stats
            campaigns = current_app.data_manager.get_campaigns()
            stats = {
                'total_campaigns': len(campaigns),
                'active_campaigns': len([c for c in campaigns if c.get('status') == 'active']),
                'draft_campaigns': len([c for c in campaigns if c.get('status') == 'draft']),
                'sent_campaigns': len([c for c in campaigns if c.get('status') == 'sent']),
                'total_sent': sum(c.get('sent_count', 0) for c in campaigns),
                'total_opened': sum(c.get('opened_count', 0) for c in campaigns),
                'total_clicked': sum(c.get('clicked_count', 0) for c in campaigns),
                'by_type': {},
                'recent_campaigns': campaigns[-5:] if campaigns else []
            }
        
        return jsonify({'success': True, 'stats': stats})
        
    except Exception as e:
        get_logger().error(f"Error getting campaign stats: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get campaign stats'}), 500

@campaigns_bp.route('/templates')
@require_admin
def get_campaign_templates():
    """Get campaign templates"""
    try:
        data_manager = current_app.data_manager
        templates = data_manager.get_campaign_templates()
        
        return jsonify({'success': True, 'templates': templates})
        
    except Exception as e:
        get_logger().error(f"Error getting campaign templates: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get templates'}), 500

@campaigns_bp.route('/capabilities')
@require_admin
def get_service_capabilities():
    """Get capabilities of available messaging services"""
    try:
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            capabilities = current_app.campaign_service.get_service_capabilities()
        else:
            # Fallback to basic capabilities
            capabilities = {
                'email': {
                    'available': hasattr(current_app, 'email_service') and current_app.email_service is not None,
                    'supports': ['html', 'attachments'],
                    'requirements': ['email_address']
                },
                'whatsapp': {
                    'available': hasattr(current_app, 'whatsapp_service') and current_app.whatsapp_service is not None,
                    'supports': ['text', 'media'],
                    'requirements': ['phone_number']
                },
                'sms': {
                    'available': False,
                    'supports': ['text_only'],
                    'requirements': ['phone_number']
                },
                'in_app': {
                    'available': hasattr(current_app, 'notification_service') and current_app.notification_service is not None,
                    'supports': ['rich_notifications'],
                    'requirements': ['user_session']
                }
            }
        
        return jsonify({'success': True, 'capabilities': capabilities})
        
    except Exception as e:
        get_logger().error(f"Error getting service capabilities: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get service capabilities'}), 500

@campaigns_bp.route('/whatsapp/status')
@require_admin
def get_whatsapp_status():
    """Get WhatsApp and SMS service status"""
    try:
        if hasattr(current_app, 'whatsapp_service') and current_app.whatsapp_service:
            status = current_app.whatsapp_service.get_service_status()
        else:
            status = {
                'configured': False,
                'services': {
                    'facebook': {
                        'configured': False,
                        'connection_test': False
                    },
                    'twilio': {
                        'configured': False,
                        'connection_test': False,
                        'has_sms': False,
                        'has_whatsapp': False
                    }
                },
                'message': 'WhatsApp/SMS service not initialized'
            }
        
        return jsonify({'success': True, 'status': status})
        
    except Exception as e:
        get_logger().error(f"Error getting WhatsApp/SMS status: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get service status'}), 500

@campaigns_bp.route('/sms/status')
@require_admin
def get_sms_status():
    """Get SMS service status (Twilio)"""
    try:
        if hasattr(current_app, 'whatsapp_service') and current_app.whatsapp_service:
            service_status = current_app.whatsapp_service.get_service_status()
            twilio_status = service_status.get('services', {}).get('twilio', {})
            
            status = {
                'configured': twilio_status.get('configured', False),
                'connection_test': twilio_status.get('connection_test', False),
                'has_sms_capability': twilio_status.get('has_sms', False),
                'account_info': twilio_status.get('account_info', {}),
                'phone_info': twilio_status.get('phone_info', {}),
                'message': 'Twilio SMS service status'
            }
        else:
            status = {
                'configured': False,
                'connection_test': False,
                'has_sms_capability': False,
                'message': 'SMS service not initialized'
            }
        
        return jsonify({'success': True, 'status': status})
        
    except Exception as e:
        get_logger().error(f"Error getting SMS status: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to get SMS status'}), 500

@campaigns_bp.route('/bulk/send', methods=['POST'])
@require_admin
def send_bulk_messages():
    """Send bulk messages to multiple recipients"""
    try:
        data = request.get_json()
        
        campaign_id = data.get('campaign_id')
        recipients = data.get('recipients', [])
        message_type = data.get('message_type', 'whatsapp')  # whatsapp, sms
        
        if not campaign_id:
            return jsonify({'success': False, 'error': 'Campaign ID is required'}), 400
        
        if not recipients:
            return jsonify({'success': False, 'error': 'Recipients list is required'}), 400
        
        # Validate message type
        valid_types = ['whatsapp', 'sms']
        if message_type not in valid_types:
            return jsonify({'success': False, 'error': f'Invalid message type. Must be one of: {", ".join(valid_types)}'}), 400
        
        # Use campaign service if available
        if hasattr(current_app, 'campaign_service') and current_app.campaign_service:
            results = current_app.campaign_service.send_bulk_messages(campaign_id, recipients, message_type)
        else:
            return jsonify({'success': False, 'error': 'Campaign service not available'}), 503
        
        return jsonify({
            'success': True,
            'message': f'Bulk {message_type} messages sent to {results["sent"]} recipients',
            'results': results
        })
        
    except ValueError as e:
        get_logger().error(f"Validation error sending bulk messages: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        get_logger().error(f"Error sending bulk messages: {str(e)}")
        return jsonify({'success': False, 'error': 'Failed to send bulk messages'}), 500

@campaigns_bp.route('/webhook/whatsapp', methods=['GET', 'POST'])
def whatsapp_webhook():
    """Handle WhatsApp webhooks"""
    try:
        if request.method == 'GET':
            # Webhook verification
            hub_mode = request.args.get('hub.mode')
            hub_verify_token = request.args.get('hub.verify_token')
            hub_challenge = request.args.get('hub.challenge')
            
            if hasattr(current_app, 'whatsapp_service') and current_app.whatsapp_service:
                challenge = current_app.whatsapp_service.verify_webhook(hub_mode, hub_verify_token, hub_challenge)
                if challenge:
                    return challenge
            
            return jsonify({'error': 'Webhook verification failed'}), 403
            
        elif request.method == 'POST':
            # Handle webhook data
            webhook_data = request.get_json()
            
            if hasattr(current_app, 'whatsapp_service') and current_app.whatsapp_service:
                result = current_app.whatsapp_service.handle_webhook(webhook_data)
                return jsonify(result)
            else:
                return jsonify({'status': 'error', 'message': 'WhatsApp service not available'}), 503
                
    except Exception as e:
        get_logger().error(f"Error handling WhatsApp webhook: {str(e)}")
        return jsonify({'status': 'error', 'error': str(e)}), 500