#type: ignore
from flask import Blueprint, request, session, jsonify, current_app
from datetime import datetime

tickets_bp = Blueprint('tickets', __name__)

def require_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        print(f"[AUTH CHECK] Session keys: {list(session.keys())}")
        print(f"[AUTH CHECK] Has admin: {'admin' in session}")
        print(f"[AUTH CHECK] Admin data: {session.get('admin')}")
        
        if 'admin' not in session:
            print(f"[AUTH DENIED] No admin session found")
            return jsonify({'success': False, 'error': 'Admin access required'}), 401
        
        print(f"[AUTH SUCCESS] Admin {session['admin'].get('name')} accessing {request.endpoint}")
        return f(*args, **kwargs)
    return decorated_function

@tickets_bp.route('/', methods=['GET'])
@require_admin
def get_tickets():
    """Get all tickets with filtering and pagination"""
    try:
        print(f"[TICKETS] Getting tickets - Admin: {session['admin'].get('name')}")
        
        # Get query parameters
        status = request.args.get('status', 'all')
        priority = request.args.get('priority', 'all')
        assigned_to = request.args.get('assigned_to', 'all')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        print(f"[TICKETS] Filters - Status: {status}, Priority: {priority}, Page: {page}")
        
        tickets = current_app.data_manager.get_tickets()
        print(f"[TICKETS] Found {len(tickets)} total tickets")
        
        # Filter tickets
        if status != 'all':
            tickets = [t for t in tickets if t.get('status') == status]
        
        if priority != 'all':
            tickets = [t for t in tickets if t.get('priority') == priority]
        
        if assigned_to != 'all':
            if assigned_to == 'unassigned':
                tickets = [t for t in tickets if not t.get('assigned_agent')]
            else:
                tickets = [t for t in tickets if t.get('assigned_agent') == assigned_to]
        
        print(f"[TICKETS] After filtering: {len(tickets)} tickets")
        
        # Enhance tickets with additional info
        enhanced_tickets = []
        for ticket in tickets:
            # Get user info
            user = current_app.data_manager.get_user_by_id(ticket['user_id'])
            ticket['user'] = user
            
            # Get assigned agent info
            if ticket.get('assigned_agent'):
                agent = current_app.data_manager.get_admin_by_id(ticket['assigned_agent'])
                ticket['assigned_agent_info'] = agent
            
            # Get conversation info
            conversation = current_app.data_manager.get_conversation_by_id(ticket['conversation_id'])
            ticket['conversation'] = conversation
            
            # Calculate SLA status
            if hasattr(current_app, 'ticket_service') and current_app.ticket_service:
                ticket['sla_status'] = current_app.ticket_service._calculate_sla_status(ticket)
            
            enhanced_tickets.append(ticket)
        
        # Sort by priority and creation date
        priority_order = {'urgent': 4, 'high': 3, 'medium': 2, 'low': 1}
        enhanced_tickets.sort(key=lambda x: (
            priority_order.get(x.get('priority', 'low'), 1),
            x.get('created_at', '')
        ), reverse=True)
        
        # Paginate
        total = len(enhanced_tickets)
        start = (page - 1) * per_page
        end = start + per_page
        paginated_tickets = enhanced_tickets[start:end]
        
        print(f"[TICKETS] Returning {len(paginated_tickets)} tickets (page {page})")
        
        return jsonify({
            'success': True,
            'tickets': paginated_tickets,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        print(f"[TICKETS] Error getting tickets: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@tickets_bp.route('/<string:ticket_id>', methods=['GET'])
@require_admin
def get_ticket(ticket_id):
    """Get specific ticket with full details"""
    try:
        print(f"[TICKETS] Getting ticket {ticket_id}")
        
        ticket = current_app.data_manager.get_ticket_by_id(ticket_id)
        if not ticket:
            return jsonify({'success': False, 'error': 'Ticket not found'}), 404
        
        # Enhance ticket with full details
        user = current_app.data_manager.get_user_by_id(ticket['user_id'])
        ticket['user'] = user
        
        if ticket.get('assigned_agent'):
            agent = current_app.data_manager.get_admin_by_id(ticket['assigned_agent'])
            ticket['assigned_agent_info'] = agent
        
        conversation = current_app.data_manager.get_conversation_by_id(ticket['conversation_id'])
        ticket['conversation'] = conversation
        
        # Get conversation messages
        messages = current_app.data_manager.get_conversation_messages(ticket['conversation_id'])
        ticket['messages'] = messages
        
        # Calculate SLA status
        if hasattr(current_app, 'ticket_service') and current_app.ticket_service:
            ticket['sla_status'] = current_app.ticket_service._calculate_sla_status(ticket)
        
        return jsonify({
            'success': True,
            'ticket': ticket
        })
        
    except Exception as e:
        print(f"[TICKETS] Error getting ticket: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@tickets_bp.route('/stats', methods=['GET'])
@require_admin
def get_ticket_stats():
    """Get ticket statistics"""
    try:
        print(f"[TICKETS] Getting stats")
        
        tickets = current_app.data_manager.get_tickets()
        
        # Calculate basic stats
        stats = {
            'total_tickets': len(tickets),
            'open_tickets': len([t for t in tickets if t.get('status') in ['open', 'ai_handling']]),
            'resolved_tickets': len([t for t in tickets if t.get('status') == 'resolved']),
            'breached_sla': 0, 
            'avg_resolution_time': 0,
            'sla_compliance': 100
        }
        
        if hasattr(current_app, 'ticket_service') and current_app.ticket_service:
            enhanced_stats = current_app.ticket_service.get_ticket_metrics()
            stats.update(enhanced_stats)
        
        print(f"[TICKETS] Stats: {stats}")
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        print(f"[TICKETS] Error getting stats: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@tickets_bp.route('/<string:ticket_id>/assign', methods=['PUT'])
@require_admin
def assign_ticket(ticket_id):
    """Assign ticket to admin"""
    try:
        admin = session.get('admin')
        data = request.get_json()
        admin_id = data.get('admin_id')
        
        print(f"[TICKETS] Assigning ticket {ticket_id} to admin {admin_id}")
        
        if admin_id == 'current':
            admin_id = admin['id']
        
        ticket = current_app.data_manager.get_ticket_by_id(ticket_id)
        if not ticket:
            return jsonify({'success': False, 'error': 'Ticket not found'}), 404
        
        # Update ticket
        updates = {
            'assigned_agent': admin_id,
            'status': 'open',
            'updated_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        updated_ticket = current_app.data_manager.update_ticket(ticket_id, updates)
        
        # Update related conversation
        if ticket.get('conversation_id'):
            current_app.data_manager.update_conversation(ticket['conversation_id'], {
                'status': 'escalated',
                'assigned_admin': admin_id
            })
        
        print(f"[TICKETS] Successfully assigned ticket {ticket_id}")
        
        return jsonify({
            'success': True,
            'ticket': updated_ticket,
            'message': f'Ticket assigned to {admin["name"]}'
        })
        
    except Exception as e:
        print(f"[TICKETS] Error assigning ticket: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@tickets_bp.route('/<string:ticket_id>/status', methods=['PUT'])
@require_admin
def update_ticket_status(ticket_id):
    """Update ticket status"""
    try:
        data = request.get_json()
        status = data.get('status')
        
        print(f"[TICKETS] Updating ticket {ticket_id} status to {status}")
        
        if not status or status not in ['open', 'ai_handling', 'resolved', 'closed']:
            return jsonify({'success': False, 'error': 'Invalid status'}), 400
        
        ticket = current_app.data_manager.get_ticket_by_id(ticket_id)
        if not ticket:
            return jsonify({'success': False, 'error': 'Ticket not found'}), 404
        
        updates = {
            'status': status,
            'updated_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        if status == 'resolved':
            updates['resolved_at'] = datetime.utcnow().isoformat() + 'Z'
            updates['resolved_by'] = session.get('admin', {}).get('id')
        
        updated_ticket = current_app.data_manager.update_ticket(ticket_id, updates)
        
        # Update related conversation
        if ticket.get('conversation_id'):
            conv_status = 'resolved' if status == 'resolved' else 'escalated'
            current_app.data_manager.update_conversation(ticket['conversation_id'], {
                'status': conv_status
            })
        
        print(f"[TICKETS] Successfully updated ticket {ticket_id} status")
        
        return jsonify({
            'success': True,
            'ticket': updated_ticket
        })
        
    except Exception as e:
        print(f"[TICKETS] Error updating ticket status: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500
