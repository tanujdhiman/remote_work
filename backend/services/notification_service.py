#type: ignore
from typing import Dict, List
from datetime import datetime

class NotificationService:
    """Service for handling notifications"""
    
    def __init__(self):
        self.in_app_notifications = []  # Store in-app notifications
        self.notification_preferences = {}  # User notification preferences
    
    def send_message_notification(self, message: Dict, sender: Dict, conversation: Dict):
        """Send notification for new message"""
        notification = {
            'id': self._generate_notification_id(),
            'type': 'new_message',
            'title': f"New message from {sender['name']}",
            'message': message['content'][:100] + "..." if len(message['content']) > 100 else message['content'],
            'sender': sender,
            'conversation_id': conversation['id'],
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False
        }
        
        self.in_app_notifications.append(notification)
        
        return notification
    
    def send_assignment_notification(self, conversation: Dict, admin: Dict, user: Dict):
        """Send notification when conversation is assigned"""
        # Notify admin
        admin_notification = {
            'id': self._generate_notification_id(),
            'type': 'conversation_assigned',
            'title': f"Conversation assigned to you",
            'message': f"You have been assigned conversation: {conversation['subject']}",
            'conversation_id': conversation['id'],
            'user': user,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False,
            'recipient_id': admin['id'],
            'recipient_type': 'admin'
        }
        
        # Notify user
        user_notification = {
            'id': self._generate_notification_id(),
            'type': 'conversation_assigned',
            'title': f"Your conversation has been assigned",
            'message': f"{admin['name']} will help you with: {conversation['subject']}",
            'conversation_id': conversation['id'],
            'admin': admin,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False,
            'recipient_id': user['id'],
            'recipient_type': 'user'
        }
        
        self.in_app_notifications.extend([admin_notification, user_notification])
        
        return [admin_notification, user_notification]
    
    def send_resolution_notification(self, conversation: Dict, user: Dict, admin: Dict):
        """Send notification when conversation is resolved"""
        notification = {
            'id': self._generate_notification_id(),
            'type': 'conversation_resolved',
            'title': f"Your conversation has been resolved",
            'message': f"Your conversation '{conversation['subject']}' has been marked as resolved. Please rate your experience!",
            'conversation_id': conversation['id'],
            'admin': admin,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False,
            'recipient_id': user['id'],
            'recipient_type': 'user'
        }
        
        self.in_app_notifications.append(notification)
        return notification
    
    def send_campaign_notification(self, campaign: Dict, user: Dict, variables: Dict = None):
        """Send campaign notification"""
        # Render campaign content with variables
        content = campaign['content']
        subject = campaign['subject']
        
        if variables:
            for key, value in variables.items():
                content = content.replace(f'{{{{{key}}}}}', str(value))
                subject = subject.replace(f'{{{{{key}}}}}', str(value))
        
        notification = {
            'id': self._generate_notification_id(),
            'type': 'campaign',
            'campaign_type': campaign['type'],
            'title': subject,
            'message': content,
            'campaign_id': campaign['id'],
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False,
            'recipient_id': user['id'],
            'recipient_type': 'user'
        }
        
        self.in_app_notifications.append(notification)
        return notification
    
    def send_system_notification(self, title: str, message: str, recipient_id: str, recipient_type: str = 'user'):
        """Send system notification"""
        notification = {
            'id': self._generate_notification_id(),
            'type': 'system',
            'title': title,
            'message': message,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'read': False,
            'recipient_id': recipient_id,
            'recipient_type': recipient_type
        }
        
        self.in_app_notifications.append(notification)
        return notification
    
    def get_notifications(self, recipient_id: str, recipient_type: str = 'user', unread_only: bool = False) -> List[Dict]:
        """Get notifications for recipient"""
        notifications = [
            n for n in self.in_app_notifications
            if n.get('recipient_id') == recipient_id and 
               n.get('recipient_type', 'user') == recipient_type
        ]
        
        if unread_only:
            notifications = [n for n in notifications if not n['read']]
        
        # Sort by creation time (newest first)
        notifications.sort(key=lambda x: x['created_at'], reverse=True)
        
        return notifications
    
    def mark_notification_read(self, notification_id: str) -> bool:
        """Mark notification as read"""
        for notification in self.in_app_notifications:
            if notification['id'] == notification_id:
                notification['read'] = True
                return True
        return False
    
    def mark_all_notifications_read(self, recipient_id: str, recipient_type: str = 'user') -> int:
        """Mark all notifications as read for recipient"""
        count = 0
        for notification in self.in_app_notifications:
            if (notification.get('recipient_id') == recipient_id and 
                notification.get('recipient_type', 'user') == recipient_type and 
                not notification['read']):
                notification['read'] = True
                count += 1
        return count
    
    def delete_notification(self, notification_id: str) -> bool:
        """Delete notification"""
        for i, notification in enumerate(self.in_app_notifications):
            if notification['id'] == notification_id:
                del self.in_app_notifications[i]
                return True
        return False
    
    def get_unread_count(self, recipient_id: str, recipient_type: str = 'user') -> int:
        """Get unread notification count"""
        return len([
            n for n in self.in_app_notifications
            if n.get('recipient_id') == recipient_id and 
               n.get('recipient_type', 'user') == recipient_type and 
               not n['read']
        ])
    
    def set_notification_preferences(self, user_id: str, preferences: Dict):
        """Set notification preferences for user"""
        self.notification_preferences[user_id] = {
            'email_enabled': preferences.get('email_enabled', True),
            'push_enabled': preferences.get('push_enabled', True),
            'sms_enabled': preferences.get('sms_enabled', False),
            'in_app_enabled': preferences.get('in_app_enabled', True),
            'message_notifications': preferences.get('message_notifications', True),
            'assignment_notifications': preferences.get('assignment_notifications', True),
            'resolution_notifications': preferences.get('resolution_notifications', True),
            'campaign_notifications': preferences.get('campaign_notifications', True),
            'updated_at': datetime.utcnow().isoformat() + 'Z'
        }
    
    def get_notification_preferences(self, user_id: str) -> Dict:
        """Get notification preferences for user"""
        return self.notification_preferences.get(user_id, {
            'email_enabled': True,
            'push_enabled': True,
            'sms_enabled': False,
            'in_app_enabled': True,
            'message_notifications': True,
            'assignment_notifications': True,
            'resolution_notifications': True,
            'campaign_notifications': True
        })
    
    def should_send_notification(self, user_id: str, notification_type: str, channel: str = 'in_app') -> bool:
        """Check if notification should be sent based on user preferences"""
        preferences = self.get_notification_preferences(user_id)
        
        # Check if channel is enabled
        channel_key = f"{channel}_enabled"
        if not preferences.get(channel_key, True):
            return False
        
        # Check if notification type is enabled
        type_key = f"{notification_type}_notifications"
        if not preferences.get(type_key, True):
            return False
        
        return True
    
    def get_notification_stats(self) -> Dict:
        """Get notification statistics"""
        total = len(self.in_app_notifications)
        unread = len([n for n in self.in_app_notifications if not n['read']])
        
        # Count by type
        type_counts = {}
        for notification in self.in_app_notifications:
            notif_type = notification['type']
            type_counts[notif_type] = type_counts.get(notif_type, 0) + 1
        
        # Count by recipient type
        recipient_counts = {}
        for notification in self.in_app_notifications:
            recipient_type = notification.get('recipient_type', 'user')
            recipient_counts[recipient_type] = recipient_counts.get(recipient_type, 0) + 1
        
        return {
            'total': total,
            'unread': unread,
            'read': total - unread,
            'by_type': type_counts,
            'by_recipient_type': recipient_counts
        }
    
    def cleanup_old_notifications(self, days: int = 30):
        """Clean up notifications older than specified days"""
        cutoff_date = datetime.utcnow().timestamp() - (days * 24 * 60 * 60)
        
        initial_count = len(self.in_app_notifications)
        
        self.in_app_notifications = [
            n for n in self.in_app_notifications
            if datetime.fromisoformat(n['created_at'].replace('Z', '+00:00')).timestamp() > cutoff_date
        ]
        
        cleaned_count = initial_count - len(self.in_app_notifications)
        return cleaned_count
    
    def _generate_notification_id(self) -> str:
        """Generate unique notification ID"""
        import uuid
        return f"notif_{uuid.uuid4().hex[:8]}"
