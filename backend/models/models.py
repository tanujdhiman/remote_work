#type: ignore
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Boolean, ForeignKey, JSON
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from typing import Dict

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    avatar = Column(String(500))
    password = Column(String(200))
    status = Column(String(50), default='offline')
    created_at = Column(String(50))
    last_seen = Column(String(50))
    properties = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    unread_count = Column(Integer, default=0)

    # Password reset fields
    password_reset_token = Column(String(200))
    password_reset_expires = Column(String(50))
    password_reset_requested_at = Column(String(50))
    password_reset_completed_at = Column(String(50))

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'avatar': self.avatar,
            'status': self.status,
            'created_at': self.created_at,
            'last_seen': self.last_seen,
            'properties': self.properties or {},
            'tags': self.tags or [],
            'unread_count': self.unread_count
        }


class Admin(Base):
    __tablename__ = 'admins'
    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    avatar = Column(String(500))
    role = Column(String(50), default='agent')
    created_at = Column(String(50))
    permissions = Column(JSON, default=list)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'avatar': self.avatar,
            'role': self.role,
            'created_at': self.created_at,
            'permissions': self.permissions or []
        }


class Conversation(Base):
    __tablename__ = 'conversations'
    id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey('users.id'), nullable=False)
    admin_id = Column(String(50), ForeignKey('admins.id'))
    subject = Column(String(500), default='New Conversation')
    status = Column(String(50), default='open')
    priority = Column(String(50), default='medium')
    created_at = Column(String(50))
    updated_at = Column(String(50))
    last_message_id = Column(String(50))
    unread_count = Column(Integer, default=0)
    tags = Column(JSON, default=list)
    rating = Column(Integer)
    resolved_at = Column(String(50))
    resolved_by = Column(String(50))
    ticket_id = Column(String(50))
    language = Column(String(20), default='english')
    ai_attempts = Column(Integer, default=0)
    escalation_level = Column(Integer, default=0)
    started_at = Column(String(50))
    last_user_interaction = Column(String(50))
    ai_first_approach = Column(Boolean, default=True)
    last_ai_help_offer = Column(String(50))
    last_satisfaction_check = Column(String(50))
    satisfaction_responses = Column(JSON, default=list)
    auto_resolved = Column(Boolean, default=False)

    user = relationship('User', backref='conversations')

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'user_id': self.user_id,
            'admin_id': self.admin_id,
            'subject': self.subject,
            'status': self.status,
            'priority': self.priority,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'last_message_id': self.last_message_id,
            'unread_count': self.unread_count,
            'tags': self.tags or [],
            'rating': self.rating,
            'resolved_at': self.resolved_at,
            'resolved_by': self.resolved_by,
            'ticket_id': self.ticket_id,
            'language': self.language,
            'ai_attempts': self.ai_attempts,
            'escalation_level': self.escalation_level,
            'started_at': self.started_at,
            'last_user_interaction': self.last_user_interaction,
            'ai_first_approach': self.ai_first_approach,
            'last_ai_help_offer': self.last_ai_help_offer,
            'last_satisfaction_check': self.last_satisfaction_check,
            'satisfaction_responses': self.satisfaction_responses or [],
            'auto_resolved': self.auto_resolved
        }


class Message(Base):
    __tablename__ = 'messages'
    id = Column(String(50), primary_key=True)
    conversation_id = Column(String(50), ForeignKey('conversations.id'), nullable=False)
    sender_id = Column(String(50), nullable=False)
    sender_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    message_type = Column(String(50), default='text')
    created_at = Column(String(50))
    read = Column(Boolean, default=False)
    attachments = Column(JSON, default=list)
    has_attachments = Column(Boolean, default=False)
    updated_at = Column(String(50))

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'sender_id': self.sender_id,
            'sender_type': self.sender_type,
            'content': self.content,
            'message_type': self.message_type,
            'created_at': self.created_at,
            'read': self.read,
            'attachments': self.attachments or [],
            'has_attachments': self.has_attachments,
            'updated_at': self.updated_at
        }


class Ticket(Base):
    __tablename__ = 'tickets'
    id = Column(String(50), primary_key=True)
    conversation_id = Column(String(50), nullable=False)
    user_id = Column(String(50), ForeignKey('users.id'), nullable=False)
    assigned_agent = Column(String(50), ForeignKey('admins.id'))
    subject = Column(String(500), nullable=False)
    summary = Column(Text)
    priority = Column(String(50), default='medium')
    status = Column(String(50), default='open')
    created_at = Column(String(50))
    updated_at = Column(String(50))
    resolved_at = Column(String(50))
    resolved_by = Column(String(50))
    sla_deadline = Column(String(50))
    escalation_reason = Column(String(500))
    escalated_at = Column(String(50))
    message_count = Column(Integer, default=0)
    tags = Column(JSON, default=list)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'user_id': self.user_id,
            'assigned_agent': self.assigned_agent,
            'subject': self.subject,
            'summary': self.summary,
            'priority': self.priority,
            'status': self.status,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'resolved_at': self.resolved_at,
            'resolved_by': self.resolved_by,
            'sla_deadline': self.sla_deadline,
            'escalation_reason': self.escalation_reason,
            'escalated_at': self.escalated_at,
            'message_count': self.message_count,
            'tags': self.tags or []
        }


class Article(Base):
    __tablename__ = 'articles'
    id = Column(String(50), primary_key=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(200), nullable=False)
    author = Column(String(50), nullable=False)
    created_at = Column(String(50))
    updated_at = Column(String(50))
    published = Column(Boolean, default=False)
    views = Column(Integer, default=0)
    upvotes = Column(Integer, default=0)
    downvotes = Column(Integer, default=0)
    tags = Column(JSON, default=list)
    featured = Column(Boolean, default=False)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'category': self.category,
            'author': self.author,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'published': self.published,
            'views': self.views,
            'upvotes': self.upvotes,
            'downvotes': self.downvotes,
            'tags': self.tags or [],
            'featured': self.featured
        }


class Campaign(Base):
    __tablename__ = 'campaigns'
    id = Column(String(50), primary_key=True)
    name = Column(String(500), nullable=False)
    campaign_type = Column(String(50), nullable=False)
    status = Column(String(50), default='draft')
    subject = Column(String(500))
    content = Column(Text)
    trigger = Column(String(100), default='manual')
    target_audience = Column(String(100), default='all_users')
    created_at = Column(String(50))
    updated_at = Column(String(50))
    sent_count = Column(Integer, default=0)
    opened_count = Column(Integer, default=0)
    clicked_count = Column(Integer, default=0)
    schedule_datetime = Column(String(50))
    tags = Column(JSON, default=list)
    selected_users = Column(JSON, default=list)
    audience_filters = Column(JSON, default=dict)
    priority = Column(String(50), default='medium')
    send_immediately = Column(Boolean, default=False)
    sent_at = Column(String(50))
    failed_at = Column(String(50))
    error_message = Column(Text)
    last_sent_results = Column(JSON, default=dict)
    from_name = Column(String(200))

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'type': self.campaign_type,
            'status': self.status,
            'subject': self.subject,
            'content': self.content,
            'trigger': self.trigger,
            'target_audience': self.target_audience,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'sent_count': self.sent_count,
            'opened_count': self.opened_count,
            'clicked_count': self.clicked_count,
            'schedule': self.schedule_datetime,
            'tags': self.tags or [],
            'selected_users': self.selected_users or [],
            'audience_filters': self.audience_filters or {},
            'priority': self.priority,
            'send_immediately': self.send_immediately,
            'sent_at': self.sent_at,
            'failed_at': self.failed_at,
            'error_message': self.error_message,
            'last_sent_results': self.last_sent_results or {},
            'from_name': self.from_name
        }


class DatabaseManager:
    """Generic DatabaseManager that works for most SQLAlchemy connection strings."""
    def __init__(self, database_url: str):
        # For Postgres URLs that use the old prefix
        if isinstance(database_url, str) and database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)

        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def create_tables(self):
        Base.metadata.create_all(bind=self.engine)

    def get_session(self):
        return self.SessionLocal()

    def close_session(self, session):
        session.close()