#type: ignore
from flask import Blueprint, request, jsonify, current_app, session
from utils.validators import validate_message

chat_bp = Blueprint('chat', __name__)

def require_auth(f):
    """Decorator that requires either user or admin authentication"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session and 'admin' not in session and 'anonymous_user' not in session: # Added anonymous_user
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def require_user(f):
    """Decorator that requires user authentication only"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session and 'anonymous_user' not in session: # Added anonymous_user
            return jsonify({'success': False, 'error': 'User authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Get current user or admin from session"""
    if 'user' in session:
        return session['user'], 'user'
    elif 'admin' in session:
        return session['admin'], 'admin'
    elif 'anonymous_user' in session:
        return session['anonymous_user'], 'anonymous'
    return None, None

@chat_bp.route('/initial-data')
@require_auth
def get_initial_data():
    """Get all necessary data to initialize the chat interface - FIXED: Preserve conversation statuses"""
    current_user, user_type = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    chat_service = current_app.chat_service
    data_manager = current_app.data_manager
    
    conversations = []
    if user_type == 'admin':
        conversations = data_manager.get_conversations()
        for conv in conversations:
            conv['user'] = data_manager.get_user_by_id(conv['user_id'])
            if conv.get('ticket_id'):
                conv['ticket'] = data_manager.get_ticket_by_id(conv['ticket_id'])
            print(f"[ROUTES] Admin loading conversation {conv['id']} with status: {conv.get('status', 'NONE')}")
        conversations.sort(key=lambda x: x.get('updated_at', x.get('created_at', '')), reverse=True)
    elif user_type == 'user' or user_type == 'anonymous':
        conversations = chat_service.get_user_conversations(current_user['id'])
        for conv in conversations:
            print(f"[ROUTES] User loading conversation {conv['id']} with status: {conv.get('status', 'NONE')}")
    
    active_conversation_id = request.args.get('conversation_id')
    active_conversation = None
    messages = []
    
    if active_conversation_id:
        active_conversation = data_manager.get_conversation_by_id(active_conversation_id)
        if active_conversation:
            if (user_type == 'user' or user_type == 'anonymous') and active_conversation['user_id'] != current_user['id']:
                active_conversation = None
                active_conversation_id = None
            else:
                messages = chat_service.get_conversation_history(active_conversation_id)
                print(f"[ROUTES] Loading active conversation {active_conversation_id} with status: {active_conversation.get('status', 'NONE')}")
        else: 
            active_conversation_id = None
    
    predefined_questions = []
    if user_type == 'user':
        user_language = active_conversation.get('language', 'english') if active_conversation else 'english'
        predefined_questions = chat_service.get_predefined_questions(user_language)
    
    return jsonify({
        'success': True,
        'user': current_user,
        'userType': user_type,
        'conversations': conversations,
        'activeConversationId': active_conversation_id,
        'activeConversation': active_conversation,
        'messages': messages,
        'predefinedQuestions': predefined_questions
    })

@chat_bp.route('/start', methods=['POST'])
@require_auth
def start_chat():
    """Start a new chat session for users or admins."""
    current_user, user_type = get_current_user()
    data = request.get_json()
    
    initial_message = data.get('initial_message', '').strip()
    subject = data.get('subject', '').strip()
    language = data.get('language', 'english').strip()
    attachments = data.get('attachments', [])

    if not initial_message or not subject:
        return jsonify({'success': False, 'error': 'Subject and message are required.'}), 400
    if not validate_message(initial_message):
        return jsonify({'success': False, 'error': 'Invalid message content.'}), 400

    chat_service = current_app.chat_service
    
    recipient_user_id = None
    admin_initiating_id = None

    if user_type == 'admin':
        recipient_user_id = data.get('user_id') 
        admin_initiating_id = current_user['id']

        if not recipient_user_id:
            recipient_user_id = current_user['id']
            admin_initiating_id = None
            print(f"[CHAT] Admin {current_user['id']} starting a self-service chat via FloatingChat/Admin Chat Page without specific user selection. User ID set to admin's ID: {recipient_user_id}")
            
    elif user_type == 'user' or user_type == 'anonymous':
        recipient_user_id = current_user['id']
        admin_initiating_id = None
    
    if not recipient_user_id:
        return jsonify({'success': False, 'error': 'Conversation recipient user ID is missing.'}), 400

    conversation = chat_service.start_chat_session(
        user_id=recipient_user_id,
        initial_message=initial_message,
        subject=subject,
        language=language,
        admin_id=admin_initiating_id 
    )

    if not conversation or not conversation.get('success', True):
        error_message = conversation.get('error', 'Failed to create conversation.') if isinstance(conversation, dict) else 'Failed to create conversation.'
        return jsonify({'success': False, 'error': error_message}), 500
    
    if attachments:
        try:
            current_app.data_manager.update_message_with_attachments(
                conversation['last_message']['id'], attachments
            )
        except Exception as e:
            print(f"[CHAT] Error adding attachments to initial message: {e}")
    
    if not conversation.get('status'):
        conversation['status'] = 'open'
        
    return jsonify({'success': True, 'conversation': conversation})

@chat_bp.route('/<string:conversation_id>/messages', methods=['POST'])
@require_auth
def send_message(conversation_id):
    """Send a message in a conversation - FIXED: Proper escalation blocking"""
    current_user, user_type = get_current_user()
    data = request.get_json()
    content = data.get('content', '').strip()
    attachments = data.get('attachments', [])

    if not content and not attachments:
        return jsonify({'success': False, 'error': 'Message content or attachments required.'}), 400
    
    if content and not validate_message(content):
        return jsonify({'success': False, 'error': 'Invalid message content.'}), 400

    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found.'}), 404
    
    if (user_type == 'user' or user_type == 'anonymous') and conversation.get('user_id') != current_user['id']:
        return jsonify({'success': False, 'error': 'Access denied.'}), 403

    if (user_type == 'user' or user_type == 'anonymous'):
        conversation_status = conversation.get('status', 'open')
        print(f"[ROUTES] User {current_user['id']} trying to send message to conversation {conversation_id} with status: {conversation_status}")
        
        if conversation_status == 'escalated':
            print(f"[ROUTES] BLOCKING message - Conversation {conversation_id} is escalated")
            return jsonify({
                'success': False, 
                'error': 'This conversation has been escalated to a human agent. Please wait for their response.',
                'status': conversation_status
            }), 403
        elif conversation_status == 'resolved':
            print(f"[ROUTES] BLOCKING message - Conversation {conversation_id} is resolved")
            return jsonify({
                'success': False, 
                'error': 'This conversation has been resolved. Start a new conversation if you need more help.',
                'status': conversation_status
            }), 403
        elif conversation_status not in ['open', 'assigned']:
            print(f"[ROUTES] BLOCKING message - Conversation {conversation_id} has invalid status for user messages: {conversation_status}")
            return jsonify({
                'success': False, 
                'error': f'Cannot send messages. Conversation is {conversation_status}.',
                'status': conversation_status
            }), 403

    chat_service = current_app.chat_service
    sender_type = 'user' if (user_type == 'user' or user_type == 'anonymous') else 'admin'
    message_content = content if content else "📎 File attachment"
    
    message = chat_service.send_message(
        sender_id=current_user['id'], 
        sender_type=sender_type,
        conversation_id=conversation_id, 
        content=message_content
    )

    if not message:
        return jsonify({'success': False, 'error': 'Failed to send message.'}), 500

    if attachments:
        try:
            current_app.data_manager.update_message_with_attachments(
                message['id'], attachments
            )
            message['attachments'] = attachments
        except Exception as e:
            print(f"[CHAT] Error adding attachments to message: {e}")

    return jsonify({'success': True, 'message': message})

@chat_bp.route('/<string:conversation_id>/messages', methods=['GET'])
@require_auth
def get_messages(conversation_id):
    """Get messages for a conversation"""
    current_user, user_type = get_current_user()
    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found.'}), 404
    
    if (user_type == 'user' or user_type == 'anonymous') and conversation.get('user_id') != current_user['id']:
        return jsonify({'success': False, 'error': 'Access denied.'}), 403

    messages = current_app.chat_service.get_conversation_history(conversation_id)
    
    return jsonify({
        'success': True, 
        'messages': messages,
        'conversation_status': conversation.get('status', 'open')
    })

@chat_bp.route('/dashboard-data')
@require_auth
def get_dashboard_data():
    """Provides the necessary data for the dashboard - FIXED: Preserve conversation statuses"""
    current_user, user_type = get_current_user()
    data_manager = current_app.data_manager
    chat_service = current_app.chat_service
    
    if user_type == 'admin':
        analytics_service = current_app.analytics_service
        stats = analytics_service.get_dashboard_stats()
        stats['tickets'] = current_app.ticket_service.get_ticket_metrics()
        stats['ai_performance'] = chat_service.get_ai_metrics()
        
        conversations = data_manager.get_conversations()
        conversations.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        recent_conversations = conversations[:5]

        for conv in recent_conversations:
            conv['user'] = data_manager.get_user_by_id(conv['user_id'])
            if conv.get('ticket_id'):
                conv['ticket'] = data_manager.get_ticket_by_id(conv['ticket_id'])
            print(f"[ROUTES] Dashboard loading conversation {conv['id']} with status: {conv.get('status', 'NONE')}")

        return jsonify({
            'success': True,
            'stats': stats,
            'recent_conversations': recent_conversations,
            'userType': 'admin'
        })
    else:
        conversations = chat_service.get_user_conversations(current_user['id'])
        for conv in conversations:
            print(f"[ROUTES] Dashboard loading user conversation {conv['id']} with status: {conv.get('status', 'NONE')}")
        
        open_conversations = [c for c in conversations if c.get('status') == 'open']
        resolved_conversations = [c for c in conversations if c.get('status') == 'resolved']
        escalated_conversations = [c for c in conversations if c.get('status') == 'escalated']
        ticket_conversations = [c for c in conversations if c.get('ticket_id')]

        return jsonify({
            'success': True,
            'stats': {
                'total_conversations': len(conversations),
                'open_conversations': len(open_conversations),
                'resolved_conversations': len(resolved_conversations),
                'escalated_conversations': len(escalated_conversations),
                'ticket_conversations': len(ticket_conversations),
            },
            'recent_conversations': conversations[:5],
            'userType': user_type
        })

@chat_bp.route('/<string:conversation_id>/assign', methods=['POST'])
@require_auth
def assign_conversation(conversation_id):
    """Assign a conversation to an admin (admin only)"""
    current_user, user_type = get_current_user()
    if user_type != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    data = request.get_json()
    admin_id = data.get('admin_id')
    
    if not admin_id:
        return jsonify({'success': False, 'error': 'Admin ID is required'}), 400
    
    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    success = current_app.chat_service.assign_conversation_to_admin(conversation_id, admin_id)
    
    if success:
        updated_conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
        return jsonify({'success': True, 'conversation': updated_conversation})
    else:
        return jsonify({'success': False, 'error': 'Failed to assign conversation'}), 500

@chat_bp.route('/<string:conversation_id>/status', methods=['PUT'])
@require_auth
def update_conversation_status(conversation_id):
    """Update conversation status (admin only)"""
    current_user, user_type = get_current_user()
    if user_type != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    data = request.get_json()
    status = data.get('status')
    
    if not status or status not in ['open', 'resolved', 'pending', 'assigned', 'escalated']:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400
    
    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    print(f"[ROUTES] Admin {current_user['id']} updating conversation {conversation_id} status from {conversation.get('status')} to {status}")
    success = current_app.chat_service.update_conversation_status(conversation_id, status)
    
    if success:
        updated_conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
        print(f"[ROUTES] Conversation {conversation_id} status updated to: {updated_conversation.get('status')}")
        return jsonify({'success': True, 'conversation': updated_conversation})
    else:
        return jsonify({'success': False, 'error': 'Failed to update conversation status'}), 500

@chat_bp.route('/<string:conversation_id>/create-ticket', methods=['POST'])
@require_auth
def create_ticket_from_conversation(conversation_id):
    """Create a ticket from conversation (admin only)"""
    current_user, user_type = get_current_user()
    if user_type != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    data = request.get_json()
    reason = data.get('reason', 'manual_admin_escalation')
    
    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    if conversation.get('ticket_id'):
        return jsonify({'success': False, 'error': 'Ticket already exists for this conversation'}), 400
    
    result = current_app.ticket_service.create_ticket_from_conversation(conversation_id, reason)
    
    if result['success']:
        current_app.data_manager.update_conversation(conversation_id, {'status': 'escalated'})
        return jsonify({
            'success': True,
            'ticket': result['ticket'],
            'message': f'Ticket #{result["ticket"]["id"]} created successfully'
        })
    else:
        return jsonify({'success': False, 'error': result['error']}), 500

@chat_bp.route('/<string:conversation_id>/ticket', methods=['GET'])
@require_auth
def get_conversation_ticket(conversation_id):
    """Get ticket associated with conversation"""
    try:
        current_user, user_type = get_current_user()
        conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
        if not conversation:
            return jsonify({'success': False, 'error': 'Conversation not found'}), 404
        
        if (user_type == 'user' or user_type == 'anonymous') and conversation.get('user_id') != current_user['id']:
            return jsonify({'success': False, 'error': 'Access denied'}), 403
        
        if not conversation.get('ticket_id'):
            return jsonify({'success': True, 'ticket': None}), 200
        
        ticket = current_app.data_manager.get_ticket_by_id(conversation['ticket_id'])
        if not ticket:
            return jsonify({'success': True, 'ticket': None}), 200
        
        if user_type == 'admin':
            ticket['user'] = current_app.data_manager.get_user_by_id(ticket['user_id'])
            if ticket.get('assigned_agent'):
                ticket['assigned_agent_info'] = current_app.data_manager.get_admin_by_id(ticket['assigned_agent'])
            if hasattr(current_app, 'ticket_service'):
                ticket['sla_status'] = current_app.ticket_service._calculate_sla_status(ticket)
        
        return jsonify({'success': True, 'ticket': ticket}), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@chat_bp.route('/ai-metrics', methods=['GET'])
@require_auth
def get_ai_metrics():
    """Get AI performance metrics (admin only)"""
    current_user, user_type = get_current_user()
    if user_type != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    try:
        metrics = current_app.chat_service.get_ai_metrics()
        return jsonify({'success': True, 'metrics': metrics})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@chat_bp.route('/predefined-questions', methods=['GET'])
@require_auth
def get_predefined_questions():
    """Get predefined questions for quick access"""
    try:
        language = request.args.get('language', 'english')
        questions = current_app.chat_service.get_predefined_questions(language)
        return jsonify({'success': True, 'questions': questions, 'language': language})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@chat_bp.route('/stats', methods=['GET'])
@require_auth
def get_chat_stats():
    """Get chat statistics - FIXED: Preserve conversation statuses"""
    current_user, user_type = get_current_user()
    try:
        if user_type == 'admin':
            conversation_stats = current_app.data_manager.get_conversation_stats()
            message_stats = current_app.data_manager.get_message_stats()
            ai_metrics = current_app.chat_service.get_ai_metrics()
            return jsonify({
                'success': True,
                'conversations': conversation_stats,
                'messages': message_stats,
                'ai_performance': ai_metrics
            })
        else:
            user_conversations = current_app.chat_service.get_user_conversations(current_user['id'])
            for conv in user_conversations:
                print(f"[ROUTES] Stats loading user conversation {conv['id']} with status: {conv.get('status', 'NONE')}")
            
            stats = {
                'total_conversations': len(user_conversations),
                'open_conversations': len([c for c in user_conversations if c.get('status') == 'open']),
                'resolved_conversations': len([c for c in user_conversations if c.get('status') == 'resolved']),
                'escalated_conversations': len([c for c in user_conversations if c.get('status') == 'escalated']),
                'ticket_conversations': len([c for c in user_conversations if c.get('ticket_id')])
            }
            return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@chat_bp.route('/satisfaction-response', methods=['POST'])
@require_user
def handle_satisfaction_response():
    """ENHANCED: Handle satisfaction response from user with auto-resolution"""
    user = session['user']
    data = request.get_json()
    
    conversation_id = data.get('conversation_id')
    response = data.get('response', '').lower().strip()
    
    if not conversation_id:
        return jsonify({'success': False, 'error': 'Conversation ID is required'}), 400
    
    conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    if conversation.get('user_id') != user['id']:
        return jsonify({'success': False, 'error': 'Access denied'}), 403
    
    try:
        success = current_app.chat_service.handle_satisfaction_response(
            conversation_id, response, user['id']
        )
        
        if success:
            updated_conversation = current_app.data_manager.get_conversation_by_id(conversation_id)
            action = 'resolved' if updated_conversation.get('status') == 'resolved' else 'escalated' if updated_conversation.get('status') == 'escalated' else 'recorded'
            print(f"[ROUTES] Satisfaction response processed for conversation {conversation_id}: status={updated_conversation.get('status')}, action={action}")
            
            return jsonify({
                'success': True,
                'conversation_status': updated_conversation.get('status'),
                'auto_resolved': updated_conversation.get('auto_resolved', False),
                'message': 'Response processed successfully',
                'action': action
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to process response'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500