from typing import Dict, List
from datetime import datetime, timedelta

class AnalyticsService:
    """Service for generating analytics and reports with ticket system support"""
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
    
    def get_dashboard_stats(self) -> Dict:
        """Get comprehensive dashboard statistics"""
        try:
            # Get base stats
            conversations = self.data_manager.get_conversation_stats()
            users = self.data_manager.get_user_stats()
            messages = self.data_manager.get_message_stats()
            tickets = self.data_manager.get_ticket_stats()
            articles = self.data_manager.get_article_stats()
            
            # Calculate resolution rate
            total_conversations = conversations['total']
            resolved_conversations = conversations['resolved'] + conversations['ai_resolved']
            resolution_rate = (resolved_conversations / total_conversations * 100) if total_conversations > 0 else 0
            
            ai_success_rate = round((conversations['ai_resolved'] / total_conversations * 100), 1) if total_conversations > 0 else 0
            escalation_rate = round((tickets['total'] / total_conversations * 100), 1) if total_conversations > 0 else 0

            return {
                'conversations': conversations,
                'users': users,
                'messages': messages,
                'tickets': tickets,
                'articles': articles,
                'resolution_rate': round(resolution_rate, 2),
                'ai_success_rate': round(ai_success_rate, 1),
                'escalation_rate': round(escalation_rate, 1),
                'avg_rating': conversations['avg_rating']
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting dashboard stats: {e}")
            return {
                'conversations': {'total': 0, 'open': 0, 'resolved': 0},
                'users': {'total': 0, 'online': 0},
                'messages': {'total': 0, 'unread': 0},
                'tickets': {'total': 0, 'open': 0},
                'articles': {'total': 0, 'published': 0},
                'resolution_rate': 0,
                'ai_success_rate': 0,
                'escalation_rate': 0,
                'avg_rating': 0
            }
    
    def get_conversation_analytics(self, days: int = 30) -> Dict:
        """Get conversation analytics for specified time period"""
        try:
            conversations = self.data_manager.get_conversations()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter conversations by date
            recent_conversations = [
                c for c in conversations 
                if self._is_within_period(c.get('created_at'), cutoff_date)
            ]
            
            # Calculate metrics
            total_conversations = len(recent_conversations)
            resolved_by_ai = len([c for c in recent_conversations if c.get('resolved_by') == 'ai_assistant'])
            escalated_to_tickets = len([c for c in recent_conversations if c.get('ticket_id')])
            
            # Daily breakdown
            daily_stats = self._get_daily_conversation_stats(recent_conversations)
            
            # Priority breakdown
            priority_stats = {
                'high': len([c for c in recent_conversations if c.get('priority') == 'high']),
                'medium': len([c for c in recent_conversations if c.get('priority') == 'medium']),
                'low': len([c for c in recent_conversations if c.get('priority') == 'low'])
            }
            
            # Status breakdown
            status_stats = {
                'open': len([c for c in recent_conversations if c.get('status') == 'open']),
                'resolved': len([c for c in recent_conversations if c.get('status') == 'resolved']),
                'escalated': len([c for c in recent_conversations if c.get('status') == 'escalated']),
                'pending': len([c for c in recent_conversations if c.get('status') == 'pending'])
            }
            
            return {
                'total_conversations': total_conversations,
                'resolved_by_ai': resolved_by_ai,
                'escalated_to_tickets': escalated_to_tickets,
                'ai_success_rate': round((resolved_by_ai / total_conversations * 100), 1) if total_conversations > 0 else 0,
                'escalation_rate': round((escalated_to_tickets / total_conversations * 100), 1) if total_conversations > 0 else 0,
                'daily_stats': daily_stats,
                'priority_breakdown': priority_stats,
                'status_breakdown': status_stats
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting conversation analytics: {e}")
            return {
                'total_conversations': 0,
                'resolved_by_ai': 0,
                'escalated_to_tickets': 0,
                'ai_success_rate': 0,
                'escalation_rate': 0,
                'daily_stats': [],
                'priority_breakdown': {'high': 0, 'medium': 0, 'low': 0},
                'status_breakdown': {'open': 0, 'resolved': 0, 'escalated': 0, 'pending': 0}
            }
    
    def get_ticket_analytics(self, days: int = 30) -> Dict:
        """Get ticket analytics for specified time period"""
        try:
            tickets = self.data_manager.get_tickets()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter tickets by date
            recent_tickets = [
                t for t in tickets 
                if self._is_within_period(t.get('created_at'), cutoff_date)
            ]
            
            # Calculate metrics
            total_tickets = len(recent_tickets)
            resolved_tickets = len([t for t in recent_tickets if t.get('status') == 'resolved'])
            
            # Average resolution time
            avg_resolution_time = self._calculate_avg_resolution_time(recent_tickets)
            
            # Priority breakdown
            priority_stats = {
                'urgent': len([t for t in recent_tickets if t.get('priority') == 'urgent']),
                'high': len([t for t in recent_tickets if t.get('priority') == 'high']),
                'medium': len([t for t in recent_tickets if t.get('priority') == 'medium']),
                'low': len([t for t in recent_tickets if t.get('priority') == 'low'])
            }
            
            # Status breakdown
            status_stats = {
                'open': len([t for t in recent_tickets if t.get('status') == 'open']),
                'in_progress': len([t for t in recent_tickets if t.get('status') == 'in_progress']),
                'resolved': len([t for t in recent_tickets if t.get('status') == 'resolved']),
                'closed': len([t for t in recent_tickets if t.get('status') == 'closed'])
            }
            
            # SLA compliance
            sla_breached = len([t for t in recent_tickets if self._is_sla_breached(t)])
            sla_compliance = ((total_tickets - sla_breached) / total_tickets * 100) if total_tickets > 0 else 100
            
            # Daily breakdown
            daily_stats = self._get_daily_ticket_stats(recent_tickets)
            
            return {
                'total_tickets': total_tickets,
                'resolved_tickets': resolved_tickets,
                'resolution_rate': (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0,
                'avg_resolution_time': avg_resolution_time,
                'sla_compliance': round(sla_compliance, 2),
                'sla_breached': sla_breached,
                'priority_breakdown': priority_stats,
                'status_breakdown': status_stats,
                'daily_stats': daily_stats
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting ticket analytics: {e}")
            return {
                'total_tickets': 0,
                'resolved_tickets': 0,
                'resolution_rate': 0,
                'avg_resolution_time': 0,
                'sla_compliance': 100,
                'sla_breached': 0,
                'priority_breakdown': {'urgent': 0, 'high': 0, 'medium': 0, 'low': 0},
                'status_breakdown': {'open': 0, 'in_progress': 0, 'resolved': 0, 'closed': 0},
                'daily_stats': []
            }
    
    def get_user_analytics(self, days: int = 30) -> Dict:
        """Get user analytics for specified time period"""
        try:
            users = self.data_manager.get_users()
            conversations = self.data_manager.get_conversations()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter data by date
            recent_conversations = [
                c for c in conversations 
                if self._is_within_period(c.get('created_at'), cutoff_date)
            ]
            
            # Active users (users with conversations in period)
            active_user_ids = set(c['user_id'] for c in recent_conversations)
            active_users = len(active_user_ids)
            
            # New users in period
            new_users = len([
                u for u in users 
                if self._is_within_period(u.get('created_at'), cutoff_date)
            ])
            
            # User engagement metrics
            user_engagement = {}
            for user_id in active_user_ids:
                user_conversations = [c for c in recent_conversations if c['user_id'] == user_id]
                user_engagement[user_id] = {
                    'conversation_count': len(user_conversations),
                    'tickets_created': len([c for c in user_conversations if c.get('ticket_id')]),
                    'ai_resolved': len([c for c in user_conversations if c.get('resolved_by') == 'ai_assistant'])
                }
            
            # Top active users
            top_users = sorted(
                user_engagement.items(), 
                key=lambda x: x[1]['conversation_count'], 
                reverse=True
            )[:10]
            
            return {
                'total_users': len(users),
                'active_users': active_users,
                'new_users': new_users,
                'engagement_rate': round((active_users / len(users) * 100), 1) if len(users) > 0 else 0,
                'top_active_users': top_users
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting user analytics: {e}")
            return {
                'total_users': 0,
                'active_users': 0,
                'new_users': 0,
                'engagement_rate': 0,
                'top_active_users': []
            }
    
    def get_agent_performance(self, days: int = 30) -> Dict:
        """Get agent performance metrics"""
        try:
            admins = self.data_manager.get_admins()
            tickets = self.data_manager.get_tickets()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter tickets by date
            recent_tickets = [
                t for t in tickets 
                if self._is_within_period(t.get('created_at'), cutoff_date)
            ]
            
            # Calculate agent performance
            agent_performance = {}
            
            for admin in admins:
                agent_id = admin['id']
                agent_tickets = [t for t in recent_tickets if t.get('assigned_agent') == agent_id]
                
                resolved_tickets = [t for t in agent_tickets if t.get('status') == 'resolved']
                avg_resolution_time = self._calculate_avg_resolution_time(resolved_tickets)
                
                agent_performance[agent_id] = {
                    'name': admin['name'],
                    'email': admin['email'],
                    'total_tickets': len(agent_tickets),
                    'resolved_tickets': len(resolved_tickets),
                    'resolution_rate': (len(resolved_tickets) / len(agent_tickets) * 100) if len(agent_tickets) > 0 else 0,
                    'avg_resolution_time': avg_resolution_time,
                    'sla_compliance': self._calculate_sla_compliance(agent_tickets)
                }
            
            # Sort by performance
            sorted_agents = sorted(
                agent_performance.items(), 
                key=lambda x: (x[1]['resolution_rate'], -x[1]['avg_resolution_time']), 
                reverse=True
            )
            
            return {
                'agent_performance': dict(agent_performance),
                'top_performers': sorted_agents[:5]
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting agent performance: {e}")
            return {
                'agent_performance': {},
                'top_performers': []
            }
    
    def get_ai_performance_analytics(self, days: int = 30) -> Dict:
        """Get AI performance analytics"""
        try:
            conversations = self.data_manager.get_conversations()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter conversations by date
            recent_conversations = [
                c for c in conversations 
                if self._is_within_period(c.get('created_at'), cutoff_date)
            ]
            
            # AI performance metrics
            total_conversations = len(recent_conversations)
            ai_resolved = len([c for c in recent_conversations if c.get('resolved_by') == 'ai_assistant'])
            escalated_to_tickets = len([c for c in recent_conversations if c.get('ticket_id')])
            
            # Average AI attempts before escalation
            escalated_conversations = [c for c in recent_conversations if c.get('ticket_id')]
            avg_ai_attempts = sum(c.get('ai_attempts', 0) for c in escalated_conversations) / len(escalated_conversations) if escalated_conversations else 0
            
            # Success rate by attempt
            success_by_attempt = {}
            for i in range(1, 4):  # Up to 3 attempts
                conversations_with_i_attempts = [c for c in recent_conversations if c.get('ai_attempts', 0) == i]
                resolved_with_i_attempts = [c for c in conversations_with_i_attempts if c.get('resolved_by') == 'ai_assistant']
                success_by_attempt[i] = (len(resolved_with_i_attempts) / len(conversations_with_i_attempts) * 100) if conversations_with_i_attempts else 0
            
            return {
                'total_conversations': total_conversations,
                'ai_resolved': ai_resolved,
                'escalated_to_tickets': escalated_to_tickets,
                'ai_success_rate': (ai_resolved / total_conversations * 100) if total_conversations > 0 else 0,
                'escalation_rate': (escalated_to_tickets / total_conversations * 100) if total_conversations > 0 else 0,
                'avg_ai_attempts_before_escalation': round(avg_ai_attempts, 2),
                'success_rate_by_attempt': success_by_attempt
            }
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting AI performance analytics: {e}")
            return {
                'total_conversations': 0,
                'ai_resolved': 0,
                'escalated_to_tickets': 0,
                'ai_success_rate': 0,
                'escalation_rate': 0,
                'avg_ai_attempts_before_escalation': 0,
                'success_rate_by_attempt': {}
            }
    
    def _is_within_period(self, timestamp: str, cutoff_date: datetime) -> bool:
        """Check if timestamp is within the specified period"""
        try:
            if not timestamp:
                return False
            
            # Parse timestamp
            if timestamp.endswith('Z'):
                timestamp = timestamp[:-1]
            
            created_date = datetime.fromisoformat(timestamp)
            return created_date >= cutoff_date
            
        except Exception as e:
            print(f"[ANALYTICS] Error parsing date: {e}")
            return False
    
    def _calculate_avg_resolution_time(self, tickets: List[Dict]) -> float:
        """Calculate average resolution time in hours"""
        try:
            resolved_tickets = [t for t in tickets if t.get('resolved_at') and t.get('created_at')]
            
            if not resolved_tickets:
                return 0.0
            
            total_time = 0
            for ticket in resolved_tickets:
                created = datetime.fromisoformat(ticket['created_at'].replace('Z', ''))
                resolved = datetime.fromisoformat(ticket['resolved_at'].replace('Z', ''))
                total_time += (resolved - created).total_seconds()
            
            return round(total_time / len(resolved_tickets) / 3600, 2)  # Convert to hours
            
        except Exception as e:
            print(f"[ANALYTICS] Error calculating resolution time: {e}")
            return 0.0
    
    def _is_sla_breached(self, ticket: Dict) -> bool:
        """Check if ticket SLA is breached"""
        try:
            if not ticket.get('sla_deadline'):
                return False
            
            deadline = datetime.fromisoformat(ticket['sla_deadline'].replace('Z', ''))
            now = datetime.utcnow()
            
            return now > deadline
            
        except Exception as e:
            print(f"[ANALYTICS] Error checking SLA breach: {e}")
            return False
    
    def _calculate_sla_compliance(self, tickets: List[Dict]) -> float:
        """Calculate SLA compliance percentage"""
        try:
            if not tickets:
                return 100.0
            
            breached = sum(1 for ticket in tickets if self._is_sla_breached(ticket))
            compliance = (len(tickets) - breached) / len(tickets) * 100
            
            return round(compliance, 2)
            
        except Exception as e:
            print(f"[ANALYTICS] Error calculating SLA compliance: {e}")
            return 100.0
    
    def _get_daily_conversation_stats(self, conversations: List[Dict]) -> List[Dict]:
        """Get daily conversation statistics"""
        try:
            daily_stats = {}
            
            for conversation in conversations:
                if not conversation.get('created_at'):
                    continue
                
                date_str = conversation['created_at'][:10]  # Get YYYY-MM-DD
                
                if date_str not in daily_stats:
                    daily_stats[date_str] = {
                        'date': date_str,
                        'total': 0,
                        'ai_resolved': 0,
                        'escalated': 0
                    }
                
                daily_stats[date_str]['total'] += 1
                
                if conversation.get('resolved_by') == 'ai_assistant':
                    daily_stats[date_str]['ai_resolved'] += 1
                
                if conversation.get('ticket_id'):
                    daily_stats[date_str]['escalated'] += 1
            
            return sorted(daily_stats.values(), key=lambda x: x['date'])
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting daily conversation stats: {e}")
            return []
    
    def _get_daily_ticket_stats(self, tickets: List[Dict]) -> List[Dict]:
        """Get daily ticket statistics"""
        try:
            daily_stats = {}
            
            for ticket in tickets:
                if not ticket.get('created_at'):
                    continue
                
                date_str = ticket['created_at'][:10]  # Get YYYY-MM-DD
                
                if date_str not in daily_stats:
                    daily_stats[date_str] = {
                        'date': date_str,
                        'created': 0,
                        'resolved': 0,
                        'sla_breached': 0
                    }
                
                daily_stats[date_str]['created'] += 1
                
                if ticket.get('status') == 'resolved':
                    daily_stats[date_str]['resolved'] += 1
                
                if self._is_sla_breached(ticket):
                    daily_stats[date_str]['sla_breached'] += 1
            
            return sorted(daily_stats.values(), key=lambda x: x['date'])
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting daily ticket stats: {e}")
            return []
    
    def generate_report(self, report_type: str = 'comprehensive', days: int = 30) -> Dict:
        """Generate comprehensive analytics report"""
        try:
            report = {
                'report_type': report_type,
                'period_days': days,
                'generated_at': datetime.utcnow().isoformat() + 'Z'
            }
            
            if report_type == 'comprehensive':
                report.update({
                    'dashboard_stats': self.get_dashboard_stats(),
                    'conversation_analytics': self.get_conversation_analytics(days),
                    'ticket_analytics': self.get_ticket_analytics(days),
                    'user_analytics': self.get_user_analytics(days),
                    'agent_performance': self.get_agent_performance(days),
                    'ai_performance': self.get_ai_performance_analytics(days)
                })
            elif report_type == 'tickets':
                report.update({
                    'ticket_analytics': self.get_ticket_analytics(days),
                    'agent_performance': self.get_agent_performance(days)
                })
            elif report_type == 'ai_performance':
                report.update({
                    'ai_performance': self.get_ai_performance_analytics(days),
                    'conversation_analytics': self.get_conversation_analytics(days)
                })
            
            return report
            
        except Exception as e:
            print(f"[ANALYTICS] Error generating report: {e}")
            return {
                'report_type': report_type,
                'period_days': days,
                'generated_at': datetime.utcnow().isoformat() + 'Z',
                'error': str(e)
            }
    
    def get_trending_topics(self, days: int = 7) -> List[Dict]:
        """Get trending topics from conversations"""
        try:
            conversations = self.data_manager.get_conversations()
            messages = self.data_manager.get_messages()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Filter recent conversations
            recent_conversations = [
                c for c in conversations 
                if self._is_within_period(c.get('created_at'), cutoff_date)
            ]
            
            # Get subjects and analyze frequency
            subjects = [c.get('subject', '').lower() for c in recent_conversations if c.get('subject')]
            
            # Simple keyword extraction
            keywords = {}
            for subject in subjects:
                words = subject.split()
                for word in words:
                    if len(word) > 3:  # Filter out short words
                        keywords[word] = keywords.get(word, 0) + 1
            
            # Sort by frequency
            trending = sorted(keywords.items(), key=lambda x: x[1], reverse=True)[:10]
            
            return [{'topic': topic, 'frequency': freq} for topic, freq in trending]
            
        except Exception as e:
            print(f"[ANALYTICS] Error getting trending topics: {e}")
            return []
