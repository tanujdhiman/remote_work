#type: ignore
from flask import Blueprint, request, session, jsonify, current_app
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

def require_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin' not in session:
            return jsonify({'success': False, 'error': 'Admin access required'}), 401
        return f(*args, **kwargs)
    return decorated_function

# Dashboard and Analytics
@admin_bp.route('/dashboard-data')
@require_admin
def get_dashboard_data():
    """Provides the necessary data for the admin dashboard."""
    analytics_service = current_app.analytics_service
    data_manager = current_app.data_manager
    
    stats = analytics_service.get_dashboard_stats()
    
    # Add ticket metrics if available
    if hasattr(current_app, 'ticket_service') and current_app.ticket_service:
        ticket_metrics = current_app.ticket_service.get_ticket_metrics()
        stats['tickets'] = ticket_metrics
    
    # Add AI performance metrics
    if hasattr(current_app, 'chat_service') and current_app.chat_service:
        ai_metrics = current_app.chat_service.get_ai_metrics()
        stats['ai_performance'] = ai_metrics
    
    # Get recent conversations for the dashboard view
    conversations = data_manager.get_conversations()
    conversations.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
    recent_conversations = conversations[:5]

    # Enhance with user data and ticket info
    for conv in recent_conversations:
        conv['user'] = data_manager.get_user_by_id(conv['user_id'])
        if conv.get('ticket_id'):
            ticket = data_manager.get_ticket_by_id(conv['ticket_id'])
            conv['ticket'] = ticket

    return jsonify({
        'success': True,
        'stats': stats,
        'recent_conversations': recent_conversations
    })

@admin_bp.route('/analytics')
@require_admin
def get_analytics():
    """Get comprehensive analytics data including tickets."""
    analytics_service = current_app.analytics_service
    
    # Get different time periods
    days = int(request.args.get('days', 30))
    
    conversation_analytics = analytics_service.get_conversation_analytics(days)
    ticket_analytics = analytics_service.get_ticket_analytics(days)
    user_analytics = analytics_service.get_user_analytics(days)
    agent_performance = analytics_service.get_agent_performance(days)
    
    return jsonify({
        'success': True,
        'conversation_analytics': conversation_analytics,
        'ticket_analytics': ticket_analytics,
        'user_analytics': user_analytics,
        'agent_performance': agent_performance
    })

@admin_bp.route('/analytics/export')
@require_admin
def export_analytics():
    """Export analytics data."""
    analytics_service = current_app.analytics_service
    format_type = request.args.get('format', 'json')
    days = int(request.args.get('days', 30))
    
    data = {
        'conversation_analytics': analytics_service.get_conversation_analytics(days),
        'ticket_analytics': analytics_service.get_ticket_analytics(days),
        'user_analytics': analytics_service.get_user_analytics(days),
        'agent_performance': analytics_service.get_agent_performance(days),
        'exported_at': datetime.utcnow().isoformat() + 'Z'
    }
    
    if format_type == 'csv':
        return jsonify({'success': False, 'error': 'CSV export not implemented yet'}), 501
    
    return jsonify({'success': True, 'data': data})

# Conversation Management
@admin_bp.route('/conversations')
@require_admin
def get_all_conversations():
    """List all conversations for the admin panel."""
    data_manager = current_app.data_manager
    
    # Get query parameters
    status = request.args.get('status', 'all')
    priority = request.args.get('priority', 'all')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    conversations = data_manager.get_conversations()
    admins = data_manager.get_admins()
    
    # Filter conversations
    if status != 'all':
        conversations = [c for c in conversations if c.get('status') == status]
    
    if priority != 'all':
        conversations = [c for c in conversations if c.get('priority') == priority]
    
    # Enhance with user and admin data
    enhanced_conversations = []
    for conv in conversations:
        user = data_manager.get_user_by_id(conv['user_id'])
        admin = next((a for a in admins if a['id'] == conv.get('admin_id')), None)
        
        # Get last message
        messages = data_manager.get_conversation_messages(conv['id'])
        last_message = max(messages, key=lambda x: x['created_at']) if messages else None
        
        enhanced_conv = {
            **conv, 
            'user': user, 
            'admin': admin,
            'last_message': last_message,
            'message_count': len(messages)
        }
        enhanced_conversations.append(enhanced_conv)
    
    # Sort and paginate
    enhanced_conversations.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
    
    total = len(enhanced_conversations)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_conversations = enhanced_conversations[start:end]
    
    return jsonify({
        'success': True,
        'conversations': paginated_conversations,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })

@admin_bp.route('/conversations/<string:conversation_id>/assign', methods=['POST'])
@require_admin
def assign_conversation(conversation_id):
    """Assign a conversation to an admin."""
    data = request.get_json()
    admin_id = data.get('admin_id')
    
    if not admin_id:
        return jsonify({'success': False, 'error': 'Admin ID is required'}), 400
    
    data_manager = current_app.data_manager
    conversation = data_manager.get_conversation_by_id(conversation_id)
    
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    # Update conversation with admin assignment
    updated_conversation = data_manager.update_conversation(
        conversation_id, 
        {'admin_id': admin_id, 'status': 'assigned', 'updated_at': datetime.utcnow().isoformat() + 'Z'}
    )
    
    # Send notification
    notification_service = current_app.notification_service
    admin = data_manager.get_admin_by_id(admin_id)
    user = data_manager.get_user_by_id(conversation['user_id'])
    
    if admin and user:
        notification_service.send_assignment_notification(conversation, admin, user)
    
    if updated_conversation:
        return jsonify({'success': True, 'conversation': updated_conversation})
    else:
        return jsonify({'success': False, 'error': 'Failed to assign conversation'}), 500

@admin_bp.route('/conversations/<string:conversation_id>/status', methods=['PUT'])
@require_admin
def update_conversation_status(conversation_id):
    """Update conversation status."""
    data = request.get_json()
    status = data.get('status')
    
    if not status or status not in ['open', 'resolved', 'pending', 'assigned']:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400
    
    data_manager = current_app.data_manager
    conversation = data_manager.get_conversation_by_id(conversation_id)
    
    if not conversation:
        return jsonify({'success': False, 'error': 'Conversation not found'}), 404
    
    # Update conversation status
    updated_conversation = data_manager.update_conversation(
        conversation_id, 
        {'status': status, 'updated_at': datetime.utcnow().isoformat() + 'Z'}
    )
    
    # Send notification if resolved
    if status == 'resolved':
        notification_service = current_app.notification_service
        user = data_manager.get_user_by_id(conversation['user_id'])
        admin = session.get('admin')
        
        if user and admin:
            notification_service.send_resolution_notification(conversation, user, admin)
    
    if updated_conversation:
        return jsonify({'success': True, 'conversation': updated_conversation})
    else:
        return jsonify({'success': False, 'error': 'Failed to update conversation status'}), 500

# User Management
@admin_bp.route('/users')
@require_admin
def get_all_users():
    """List all users."""
    data_manager = current_app.data_manager
    
    # Get query parameters
    status = request.args.get('status', 'all')
    search = request.args.get('search', '').strip()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    users = data_manager.get_users()
    
    # Filter users
    if status != 'all':
        users = [u for u in users if u.get('status') == status]
    
    if search:
        users = [u for u in users if 
                search.lower() in u.get('name', '').lower() or 
                search.lower() in u.get('email', '').lower()]
    
    # Enhance with conversation counts
    enhanced_users = []
    for user in users:
        conversations = data_manager.get_user_conversations(user['id'])
        enhanced_user = {
            **user,
            'conversation_count': len(conversations),
            'open_conversations': len([c for c in conversations if c.get('status') == 'open']),
            'resolved_conversations': len([c for c in conversations if c.get('status') == 'resolved'])
        }
        enhanced_users.append(enhanced_user)
    
    # Sort and paginate
    enhanced_users.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    total = len(enhanced_users)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_users = enhanced_users[start:end]
    
    return jsonify({
        'success': True,
        'users': paginated_users,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })

@admin_bp.route('/users/<string:user_id>')
@require_admin
def get_user_detail(user_id):
    """Get detailed user information."""
    data_manager = current_app.data_manager
    user = data_manager.get_user_by_id(user_id)
    
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404
    
    # Get user's conversations
    conversations = data_manager.get_user_conversations(user_id)
    
    # Get user's notifications
    notification_service = current_app.notification_service
    notifications = notification_service.get_notifications(user_id, 'user')
    
    user_detail = {
        **user,
        'conversations': conversations,
        'notifications': notifications[:5],  # Last 5 notifications
        'stats': {
            'total_conversations': len(conversations),
            'open_conversations': len([c for c in conversations if c.get('status') == 'open']),
            'resolved_conversations': len([c for c in conversations if c.get('status') == 'resolved']),
            'unread_notifications': notification_service.get_unread_count(user_id, 'user')
        }
    }
    
    return jsonify({'success': True, 'user': user_detail})

# System Management
@admin_bp.route('/system/status')
@require_admin
def get_system_status():
    """Get system status information."""
    data_manager = current_app.data_manager
    
    # Get email service status safely
    email_status = 'not_configured'
    try:
        email_service = current_app.email_service
        if email_service.is_configured():
            email_status = email_service.get_status()
        else:
            email_status = 'not_configured'
    except Exception as e:
        print(f"Error checking email status: {e}")
        email_status = 'error'
    
    # Get system stats
    stats = {
        'database': 'connected',
        'ai_service': 'online' if current_app.gemini_service else 'offline',
        'ticket_service': 'online' if current_app.ticket_service else 'offline',
        'email_service': email_status,
        'uptime': '24h 35m', 
        'memory_usage': '245MB', 
        'active_users': len([u for u in data_manager.get_users() if u.get('status') == 'online']),
        'active_conversations': len([c for c in data_manager.get_conversations() if c.get('status') == 'open'])
    }
    
    return jsonify({'success': True, 'status': stats})

# Knowledge Base Management
@admin_bp.route('/knowledge-base/articles')
@require_admin
def get_kb_articles():
    """Get all knowledge base articles."""
    data_manager = current_app.data_manager
    articles = data_manager.get_articles()
    categories = data_manager.get_article_categories()
    
    # Enhance articles with category info
    enhanced_articles = []
    for article in articles:
        category = next((c for c in categories if c['name'] == article['category']), None)
        enhanced_article = {
            **article,
            'category_info': category
        }
        enhanced_articles.append(enhanced_article)
    
    enhanced_articles.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
    
    return jsonify({
        'success': True,
        'articles': enhanced_articles,
        'categories': categories
    })

@admin_bp.route('/knowledge-base/articles/<string:article_id>')
@require_admin
def get_kb_article_detail(article_id):
    """Get detailed article information."""
    data_manager = current_app.data_manager
    article = data_manager.get_article_by_id(article_id)
    
    if not article:
        return jsonify({'success': False, 'error': 'Article not found'}), 404
    
    return jsonify({'success': True, 'article': article})

@admin_bp.route('/knowledge-base/articles', methods=['POST'])
@require_admin
def create_kb_article():
    """Create a new knowledge base article."""
    data = request.get_json()
    admin = session.get('admin')
    
    required_fields = ['title', 'content', 'category']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'error': f'{field.title()} is required'}), 400
    
    article_data = {
        'title': data['title'],
        'content': data['content'],
        'category': data['category'],
        'author': admin['id'],
        'published': data.get('published', False),
        'featured': data.get('featured', False),
        'tags': data.get('tags', [])
    }
    
    data_manager = current_app.data_manager
    article = data_manager.create_article(article_data)
    
    if article:
        return jsonify({'success': True, 'article': article}), 201
    else:
        return jsonify({'success': False, 'error': 'Failed to create article'}), 500

@admin_bp.route('/knowledge-base/articles/<string:article_id>', methods=['PUT'])
@require_admin
def update_kb_article(article_id):
    """Update a knowledge base article."""
    data = request.get_json()
    data_manager = current_app.data_manager
    
    article = data_manager.get_article_by_id(article_id)
    if not article:
        return jsonify({'success': False, 'error': 'Article not found'}), 404
    
    # Update article
    update_data = {
        'updated_at': datetime.utcnow().isoformat() + 'Z'
    }
    
    allowed_fields = ['title', 'content', 'category', 'published', 'featured', 'tags']
    for field in allowed_fields:
        if field in data:
            update_data[field] = data[field]
    
    updated_article = data_manager.update_article(article_id, update_data)
    
    if updated_article:
        return jsonify({'success': True, 'article': updated_article})
    else:
        return jsonify({'success': False, 'error': 'Failed to update article'}), 500

@admin_bp.route('/knowledge-base/articles/<string:article_id>', methods=['DELETE'])
@require_admin
def delete_kb_article(article_id):
    """Delete a knowledge base article."""
    data_manager = current_app.data_manager
    
    if data_manager.delete_article(article_id):
        return jsonify({'success': True, 'message': 'Article deleted successfully'})
    else:
        return jsonify({'success': False, 'error': 'Failed to delete article'}), 500

@admin_bp.route('/knowledge-base/categories')
@require_admin
def get_kb_categories():
    """Get all knowledge base categories."""
    data_manager = current_app.data_manager
    categories = data_manager.get_article_categories()
    
    return jsonify({
        'success': True,
        'categories': categories
    })
