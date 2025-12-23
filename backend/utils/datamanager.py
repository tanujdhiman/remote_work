# type: ignore
from typing import Dict, List, Optional
import uuid
import time
from datetime import datetime

from models.models import (
    User, Admin, Conversation, Message, Ticket, Article, Campaign, DatabaseManager
)

class DataManager:    
    def __init__(self, database_url: str):
        self.db_manager = DatabaseManager(database_url)
        self.db_manager.create_tables()
        print(f"Connected to database: {database_url.split('@')[-1] if '@' in database_url else database_url}")
    
    def _get_session(self):
        """Get database session"""
        return self.db_manager.get_session()
    
    def _close_session(self, session):
        """Close database session"""
        session.close()
    
    def generate_id(self, prefix: str = "") -> str:
        """Generate unique ID"""
        return f"{prefix}_{uuid.uuid4().hex[:8]}" if prefix else uuid.uuid4().hex[:8]
    
    def get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format"""
        return datetime.utcnow().isoformat() + 'Z'
    
    # User operations
    def get_users(self) -> List[Dict]:
        """Get all users"""
        session = self._get_session()
        try:
            users = session.query(User).all()
            return [user.to_dict() for user in users]
        except Exception as e:
            print(f"[DATABASE] Error getting users: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID"""
        session = self._get_session()
        try:
            user = session.query(User).filter(User.id == user_id).first()
            return user.to_dict() if user else None
        except Exception as e:
            print(f"[DATABASE] Error getting user by ID: {e}")
            return None
        finally:
            self._close_session(session)
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email"""
        session = self._get_session()
        try:
            user = session.query(User).filter(User.email == email).first()
            return user.to_dict() if user else None
        except Exception as e:
            print(f"[DATABASE] Error getting user by email: {e}")
            return None
        finally:
            self._close_session(session)
    
    def add_user(self, user_data: Dict) -> Dict:
        """Add new user"""
        session = self._get_session()
        try:
            user = User(
                id=self.generate_id('user'),
                name=user_data.get('name', ''),
                email=user_data.get('email', ''),
                password=user_data.get('password', ''),
                avatar=user_data.get('avatar', ''),
                status=user_data.get('status', 'online'),
                created_at=self.get_current_timestamp(),
                last_seen=self.get_current_timestamp(),
                properties=user_data.get('properties', {}),
                tags=user_data.get('tags', []),
                unread_count=user_data.get('unread_count', 0)
            )
            
            session.add(user)
            session.commit()
            return user.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error adding user: {e}")
            raise
        finally:
            self._close_session(session)
    
    def update_user(self, user_id: str, updates: Dict) -> Optional[Dict]:
        """Update user data"""
        session = self._get_session()
        try:
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                for key, value in updates.items():
                    if hasattr(user, key):
                        setattr(user, key, value)
                
                session.commit()
                return user.to_dict()
            return None
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error updating user: {e}")
            return None
        finally:
            self._close_session(session)
    
    def update_user_status(self, user_id: str, status: str):
        """Update user online status"""
        self.update_user(user_id, {
            'status': status,
            'last_seen': self.get_current_timestamp()
        })
    
    # Admin operations
    def get_admins(self) -> List[Dict]:
        """Get all admin users"""
        session = self._get_session()
        try:
            admins = session.query(Admin).all()
            return [admin.to_dict() for admin in admins]
        except Exception as e:
            print(f"[DATABASE] Error getting admins: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_admin_by_id(self, admin_id: str) -> Optional[Dict]:
        """Get admin by ID"""
        session = self._get_session()
        try:
            admin = session.query(Admin).filter(Admin.id == admin_id).first()
            return admin.to_dict() if admin else None
        except Exception as e:
            print(f"[DATABASE] Error getting admin by ID: {e}")
            return None
        finally:
            self._close_session(session)
    
    def get_admin_by_email(self, email: str) -> Optional[Dict]:
        """Get admin by email"""
        session = self._get_session()
        try:
            admin = session.query(Admin).filter(Admin.email == email).first()
            return admin.to_dict() if admin else None
        except Exception as e:
            print(f"[DATABASE] Error getting admin by email: {e}")
            return None
        finally:
            self._close_session(session)
    
    def add_admin(self, admin_data: Dict) -> Dict:
        """Add new admin"""
        session = self._get_session()
        try:
            admin = Admin(
                id=self.generate_id('admin'),
                name=admin_data.get('name', ''),
                email=admin_data.get('email', ''),
                avatar=admin_data.get('avatar', ''),
                role=admin_data.get('role', 'agent'),
                created_at=self.get_current_timestamp(),
                permissions=admin_data.get('permissions', [])
            )
            
            session.add(admin)
            session.commit()
            return admin.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error adding admin: {e}")
            raise
        finally:
            self._close_session(session)
    
    # Conversation operations
    def get_conversations(self) -> List[Dict]:
        """Get all conversations"""
        session = self._get_session()
        try:
            conversations = session.query(Conversation).all()
            result = []
            for conv in conversations:
                conv_dict = conv.to_dict()
                if not conv_dict.get('status'):
                    conv_dict['status'] = 'open'
                result.append(conv_dict)
            return result
        except Exception as e:
            print(f"[DATABASE] Error getting conversations: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_conversation_by_id(self, conv_id: str) -> Optional[Dict]:
        """Get conversation by ID"""
        session = self._get_session()
        try:
            conversation = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conversation:
                conv_dict = conversation.to_dict()
                if not conv_dict.get('status'):
                    conv_dict['status'] = 'open'
                return conv_dict
            return None
        except Exception as e:
            print(f"[DATABASE] Error getting conversation by ID: {e}")
            return None
        finally:
            self._close_session(session)
    
    def get_user_conversations(self, user_id: str) -> List[Dict]:
        """Get conversations for a user"""
        session = self._get_session()
        try:
            conversations = session.query(Conversation).filter(Conversation.user_id == user_id).all()
            return [conv.to_dict() for conv in conversations]
        except Exception as e:
            print(f"[DATABASE] Error getting user conversations: {e}")
            return []
        finally:
            self._close_session(session)
    
    def create_conversation(self, user_id: str, subject: str, additional_data: Dict = None) -> Dict:
        """Create a new conversation"""
        session = self._get_session()
        try:
            conversation_id = f"conv_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
            
            conversation = Conversation(
                id=conversation_id,
                user_id=user_id,
                subject=subject,
                status='open',
                priority=additional_data.get('priority', 'medium') if additional_data else 'medium',
                created_at=self.get_current_timestamp(),
                updated_at=self.get_current_timestamp(),
                rating=None,
                resolved_at=None,
                resolved_by=None,
                admin_id=None,
                ticket_id=None,
                unread_count=0,
                ai_attempts=additional_data.get('ai_attempts', 0) if additional_data else 0
            )
            
            session.add(conversation)
            session.commit()
            return conversation.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error creating conversation: {e}")
            raise
        finally:
            self._close_session(session)
    
    def update_conversation(self, conv_id: str, updates: Dict) -> bool:
        """Update conversation"""
        session = self._get_session()
        try:
            conversation = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conversation:
                if 'status' in updates:
                    valid_statuses = ['open', 'assigned', 'escalated', 'resolved', 'pending']
                    if updates['status'] not in valid_statuses:
                        updates['status'] = 'open'
                
                for key, value in updates.items():
                    if hasattr(conversation, key):
                        setattr(conversation, key, value)
                
                conversation.updated_at = self.get_current_timestamp()
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error updating conversation {conv_id}: {e}")
            return False
        finally:
            self._close_session(session)
    
    # Message operations
    def get_messages(self) -> List[Dict]:
        """Get all messages"""
        session = self._get_session()
        try:
            messages = session.query(Message).all()
            return [message.to_dict() for message in messages]
        except Exception as e:
            print(f"[DATABASE] Error getting messages: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_conversation_messages(self, conversation_id: str) -> List[Dict]:
        """Get all messages for a conversation"""
        session = self._get_session()
        try:
            messages = session.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at).all()
            
            return [message.to_dict() for message in messages]
        except Exception as e:
            print(f"[DATABASE] Error getting conversation messages: {e}")
            return []
        finally:
            self._close_session(session)
    
    def add_message(self, conv_id: str, sender_id: str, sender_type: str, content: str, 
                    message_type: str = 'text') -> Dict:
        """Add a message to a conversation"""
        session = self._get_session()
        try:
            message_id = f"msg_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
            
            message = Message(
                id=message_id,
                conversation_id=conv_id,
                sender_id=sender_id,
                sender_type=sender_type,
                content=content,
                message_type=message_type,
                created_at=self.get_current_timestamp(),
                read=False,
                attachments=[]
            )
            
            session.add(message)
            session.commit()
            
            self.update_conversation(conv_id, {
                'updated_at': message.created_at,
                'last_message_id': message_id
            })
            
            return message.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error adding message: {e}")
            raise
        finally:
            self._close_session(session)
    
    # Ticket operations
    def get_tickets(self) -> List[Dict]:
        """Get all tickets"""
        session = self._get_session()
        try:
            tickets = session.query(Ticket).all()
            return [ticket.to_dict() for ticket in tickets]
        except Exception as e:
            print(f"[DATABASE] Error getting tickets: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_ticket_by_id(self, ticket_id: str) -> Optional[Dict]:
        """Get ticket by ID"""
        session = self._get_session()
        try:
            ticket = session.query(Ticket).filter(Ticket.id == ticket_id).first()
            return ticket.to_dict() if ticket else None
        except Exception as e:
            print(f"[DATABASE] Error getting ticket by ID: {e}")
            return None
        finally:
            self._close_session(session)
    
    def create_ticket(self, ticket_data: Dict) -> Dict:
        """Create a new ticket"""
        session = self._get_session()
        try:
            ticket = Ticket(
                id=ticket_data.get('id', self.generate_id('ticket')),
                conversation_id=ticket_data['conversation_id'],
                user_id=ticket_data['user_id'],
                assigned_agent=ticket_data.get('assigned_agent'),
                subject=ticket_data['subject'],
                summary=ticket_data.get('summary', ''),
                priority=ticket_data.get('priority', 'medium'),
                status=ticket_data.get('status', 'open'),
                created_at=ticket_data.get('created_at', self.get_current_timestamp()),
                updated_at=ticket_data.get('updated_at', self.get_current_timestamp()),
                tags=ticket_data.get('tags', [])
            )
            
            session.add(ticket)
            session.commit()
            return ticket.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error creating ticket: {e}")
            raise
        finally:
            self._close_session(session)
    
    # Article operations
    def get_articles(self) -> List[Dict]:
        """Get all articles"""
        session = self._get_session()
        try:
            articles = session.query(Article).all()
            return [article.to_dict() for article in articles]
        except Exception as e:
            print(f"[DATABASE] Error getting articles: {e}")
            return []
        finally:
            self._close_session(session)
    
    def get_article_by_id(self, article_id: str) -> Optional[Dict]:
        """Get article by ID"""
        session = self._get_session()
        try:
            article = session.query(Article).filter(Article.id == article_id).first()
            return article.to_dict() if article else None
        except Exception as e:
            print(f"[DATABASE] Error getting article by ID: {e}")
            return None
        finally:
            self._close_session(session)
    
    def create_article(self, article_data: Dict) -> Dict:
        """Create a new article"""
        session = self._get_session()
        try:
            article = Article(
                id=self.generate_id('article'),
                title=article_data['title'],
                content=article_data['content'],
                category=article_data['category'],
                author=article_data['author'],
                created_at=self.get_current_timestamp(),
                updated_at=self.get_current_timestamp(),
                published=article_data.get('published', False),
                views=0,
                tags=article_data.get('tags', [])
            )
            
            session.add(article)
            session.commit()
            return article.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error creating article: {e}")
            raise
        finally:
            self._close_session(session)
    
    # Campaign operations
    def get_campaigns(self) -> List[Dict]:
        """Get all campaigns"""
        session = self._get_session()
        try:
            campaigns = session.query(Campaign).all()
            return [campaign.to_dict() for campaign in campaigns]
        except Exception as e:
            print(f"[DATABASE] Error getting campaigns: {e}")
            return []
        finally:
            self._close_session(session)
    
    def create_campaign(self, campaign_data: Dict) -> Dict:
        """Create a new campaign"""
        session = self._get_session()
        try:
            campaign = Campaign(
                id=self.generate_id('campaign'),
                name=campaign_data['name'],
                campaign_type=campaign_data['type'],
                status=campaign_data.get('status', 'draft'),
                subject=campaign_data.get('subject', ''),
                content=campaign_data.get('content', ''),
                created_at=self.get_current_timestamp(),
                updated_at=self.get_current_timestamp(),
                sent_count=0,
                opened_count=0,
                clicked_count=0
            )
            
            session.add(campaign)
            session.commit()
            return campaign.to_dict()
        except Exception as e:
            session.rollback()
            print(f"[DATABASE] Error creating campaign: {e}")
            raise
        finally:
            self._close_session(session)
    
    # Statistics methods
    def get_conversation_stats(self) -> Dict:
        """Get conversation statistics"""
        session = self._get_session()
        try:
            total = session.query(Conversation).count()
            open_count = session.query(Conversation).filter(Conversation.status == 'open').count()
            resolved = session.query(Conversation).filter(Conversation.status == 'resolved').count()
            
            return {
                'total': total,
                'open': open_count,
                'resolved': resolved
            }
        except Exception as e:
            print(f"[DATABASE] Error getting conversation stats: {e}")
            return {'total': 0, 'open': 0, 'resolved': 0}
        finally:
            self._close_session(session)
    
    def get_system_health(self) -> Dict:
        """Get system health statistics"""
        return {
            'database': 'healthy',
            'status': 'healthy',
            'stats': {
                'conversations': self.get_conversation_stats(),
                'users': {'total': len(self.get_users())},
                'messages': {'total': len(self.get_messages())},
                'tickets': {'total': len(self.get_tickets())}
            }
        }