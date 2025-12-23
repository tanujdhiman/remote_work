#type: ignore
from typing import Dict, List
from datetime import datetime, timedelta
import uuid

class TicketService:
    """Service for managing support tickets and CS assignment"""
    
    def __init__(self, data_manager, gemini_service=None):
        self.data_manager = data_manager
        self.gemini_service = gemini_service
        
        # Ticket priorities and SLA times (in hours)
        self.sla_times = {
            'low': 24,      # 24 hours
            'medium': 12,   # 12 hours
            'high': 4,      # 4 hours
            'urgent': 1     # 1 hour
        }
    
    def create_ticket_from_conversation(self, conversation_id: str, reason: str = "ai_escalation") -> Dict:
        """Convert a conversation to a ticket"""
        try:
            # Get conversation and messages
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                return {"success": False, "error": "Conversation not found"}
            
            messages = self.data_manager.get_conversation_messages(conversation_id)
            
            # Generate ticket summary
            summary = self._generate_simple_summary(messages)
            
            # Determine priority
            priority = self._determine_ticket_priority(messages, conversation)
            
            # Create new ticket
            ticket_data = {
                'id': f"ticket_{uuid.uuid4().hex[:8]}",
                'conversation_id': conversation_id,
                'user_id': conversation['user_id'],
                'subject': conversation['subject'],
                'summary': summary,
                'priority': priority,
                'status': 'ai_handling',  # Start with ai_handling instead of open
                'created_at': datetime.utcnow().isoformat() + 'Z',
                'updated_at': datetime.utcnow().isoformat() + 'Z',
                'sla_deadline': self._calculate_sla_deadline(priority),
                'assigned_agent': None,
                'escalation_reason': reason,
                'message_count': len(messages),
                'last_customer_message': self._get_last_customer_message(messages),
                'tags': self._extract_tags_from_messages(messages),
                'notes': 'AI is attempting to resolve this issue'
            }
            
            # Save ticket
            ticket = self.data_manager.create_ticket(ticket_data)
            
            # Update conversation to link with ticket (but keep status as open, not escalated)
            self.data_manager.update_conversation(conversation_id, {
                'ticket_id': ticket['id'],
                'status': 'open'  # Keep as open since AI is still handling
            })
            
            print(f"[TICKET] Created ticket {ticket['id']} from conversation {conversation_id}")
            return {"success": True, "ticket": ticket}
            
        except Exception as e:
            print(f"[TICKET] Error creating ticket: {e}")
            return {"success": False, "error": str(e)}
    
    def _generate_simple_summary(self, messages: List[Dict]) -> str:
        """Generate a simple summary for ticket creation"""
        try:
            if not messages:
                return "No messages to summarize."
            
            # Get user messages only
            user_messages = [msg for msg in messages if msg.get('sender_type') == 'user']
            
            if not user_messages:
                return "No user messages found."
            
            # Just use the first user message as summary
            return user_messages[0].get('content', '')[:200] + "..." if len(user_messages[0].get('content', '')) > 200 else user_messages[0].get('content', '')
            
        except Exception as e:
            print(f"[TICKET] Error generating summary: {e}")
            return "Error generating summary."
    
    def _determine_ticket_priority(self, messages: List[Dict], conversation: Dict) -> str:
        """Determine ticket priority based on conversation content"""
        try:
            if not messages:
                return 'low'
            
            # Check for urgent keywords
            urgent_keywords = [
                'urgent', 'emergency', 'critical', 'immediately', 'asap',
                'urgente', 'emergencia', 'critico', 'inmediatamente'
            ]
            
            high_keywords = [
                'angry', 'furious', 'terrible', 'awful', 'unacceptable',
                'enojado', 'furioso', 'terrible', 'awful', 'inaceptable'
            ]
            
            # Get last user messages
            user_messages = [msg for msg in messages if msg.get('sender_type') == 'user']
            recent_content = " ".join([msg.get('content', '') for msg in user_messages[-3:]])
            
            recent_content_lower = recent_content.lower()
            
            if any(keyword in recent_content_lower for keyword in urgent_keywords):
                return 'urgent'
            elif any(keyword in recent_content_lower for keyword in high_keywords):
                return 'high'
            elif conversation.get('priority') == 'high':
                return 'high'
            elif len(user_messages) > 5:  # Many messages indicate escalation
                return 'medium'
            else:
                return 'low'
                
        except Exception as e:
            print(f"[TICKET] Error determining priority: {e}")
            return 'low'
    
    def _calculate_sla_deadline(self, priority: str) -> str:
        """Calculate SLA deadline based on priority"""
        hours = self.sla_times.get(priority, 24)
        deadline = datetime.utcnow() + timedelta(hours=hours)
        return deadline.isoformat() + 'Z'
    
    def _get_last_customer_message(self, messages: List[Dict]) -> str:
        """Get the last message from customer"""
        user_messages = [msg for msg in messages if msg.get('sender_type') == 'user']
        if user_messages:
            return user_messages[-1].get('content', '')
        return ''
    
    def _extract_tags_from_messages(self, messages: List[Dict]) -> List[str]:
        """Extract relevant tags from messages"""
        tags = []
        all_content = " ".join([msg.get('content', '') for msg in messages]).lower()
        
        # Define tag mappings
        tag_mappings = {
            'payment': ['pago', 'payment', 'factura', 'invoice', 'cobro', 'charge'],
            'technical': ['error', 'bug', 'no funciona', 'not working', 'problema tecnico'],
            'class': ['clase', 'class', 'profesor', 'teacher', 'lesson'],
            'schedule': ['horario', 'schedule', 'tiempo', 'time', 'fecha', 'date'],
            'access': ['acceso', 'access', 'login', 'password', 'contraseña'],
            'credits': ['credito', 'credit', 'saldo', 'balance']
        }
        
        for tag, keywords in tag_mappings.items():
            if any(keyword in all_content for keyword in keywords):
                tags.append(tag)
        
        return tags
    
    def _calculate_sla_status(self, ticket: Dict) -> str:
        """Calculate SLA status for ticket"""
        try:
            if not ticket.get('sla_deadline'):
                return 'unknown'
            
            deadline = datetime.fromisoformat(ticket['sla_deadline'].replace('Z', ''))
            now = datetime.utcnow()
            
            if now > deadline:
                return 'breached'
            elif now > deadline - timedelta(hours=2):
                return 'at_risk'
            else:
                return 'on_track'
                
        except Exception as e:
            print(f"[TICKET] Error calculating SLA: {e}")
            return 'unknown'
    
    def update_ticket_status(self, ticket_id: str, status: str, agent_id: str = None) -> Dict:
        """Update ticket status"""
        try:
            updates = {
                'status': status,
                'updated_at': datetime.utcnow().isoformat() + 'Z'
            }
            
            if status == 'resolved':
                updates['resolved_at'] = datetime.utcnow().isoformat() + 'Z'
            elif status == 'in_progress' and agent_id:
                updates['assigned_agent'] = agent_id
            
            ticket = self.data_manager.update_ticket(ticket_id, updates)
            
            # Update related conversation
            if ticket and ticket.get('conversation_id'):
                conv_status = 'resolved' if status == 'resolved' else 'assigned'
                self.data_manager.update_conversation(ticket['conversation_id'], {
                    'status': conv_status
                })
            
            return {"success": True, "ticket": ticket}
            
        except Exception as e:
            print(f"[TICKET] Error updating ticket: {e}")
            return {"success": False, "error": str(e)}
    
    def get_ticket_metrics(self) -> Dict:
        """Get ticket metrics for dashboard"""
        try:
            tickets = self.data_manager.get_tickets()
            
            # Calculate metrics
            total_tickets = len(tickets)
            open_tickets = len([t for t in tickets if t.get('status') in ['open', 'in_progress']])
            resolved_tickets = len([t for t in tickets if t.get('status') == 'resolved'])
            breached_sla = len([t for t in tickets if self._calculate_sla_status(t) == 'breached'])
            
            # Calculate average resolution time
            resolved_with_time = [t for t in tickets if t.get('resolved_at') and t.get('created_at')]
            avg_resolution_time = 0
            
            if resolved_with_time:
                total_time = 0
                for ticket in resolved_with_time:
                    created = datetime.fromisoformat(ticket['created_at'].replace('Z', ''))
                    resolved = datetime.fromisoformat(ticket['resolved_at'].replace('Z', ''))
                    total_time += (resolved - created).total_seconds()
                
                avg_resolution_time = total_time / len(resolved_with_time) / 3600  # Convert to hours
            
            return {
                'total_tickets': total_tickets,
                'open_tickets': open_tickets,
                'resolved_tickets': resolved_tickets,
                'breached_sla': breached_sla,
                'avg_resolution_time': round(avg_resolution_time, 2),
                'sla_compliance': round((1 - breached_sla/total_tickets)*100, 2) if total_tickets > 0 else 100
            }
            
        except Exception as e:
            print(f"[TICKET] Error getting metrics: {e}")
            return {
                'total_tickets': 0,
                'open_tickets': 0,
                'resolved_tickets': 0,
                'breached_sla': 0,
                'avg_resolution_time': 0,
                'sla_compliance': 100
            }
