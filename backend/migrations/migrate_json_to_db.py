#type: ignore
import os
import json
import argparse
from typing import Dict, Any
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.models import (
    DatabaseManager, User, Admin, Conversation, Message, Ticket, Article, Campaign
)


def load_json_file(path: str) -> Dict[str, Any]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Failed to load {path}: {e}")
        return {}


def upsert_users(session, users_list):
    count = 0
    for u in users_list:
        if not u.get('id'):
            print('Skipping user without id:', u)
            continue
        existing = session.query(User).filter(User.id == u['id']).first()
        # determine allowed keys from the model columns
        allowed = set(User.__table__.columns.keys())
        if existing:
            # update only allowed fields
            for k, v in u.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in u.items() if k in allowed}
            session.add(User(**filtered))
        count += 1
    return count


def upsert_admins(session, admins_list):
    count = 0
    for a in admins_list:
        if not a.get('id'):
            print('Skipping admin without id:', a)
            continue
        existing = session.query(Admin).filter(Admin.id == a['id']).first()
        allowed = set(Admin.__table__.columns.keys())
        if existing:
            for k, v in a.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in a.items() if k in allowed}
            session.add(Admin(**filtered))
        count += 1
    return count


def upsert_conversations(session, conversations_list):
    count = 0
    seen_ids = set()
    for c in conversations_list:
        cid = c.get('id')
        if not cid:
            print('Skipping conversation without id:', c)
            continue

        # skip duplicates in the provided list
        if cid in seen_ids:
            count += 1
            continue

        # prefer session.get when available
        existing = None
        try:
            existing = session.get(Conversation, cid)
        except Exception:
            existing = session.query(Conversation).filter(Conversation.id == cid).first()

        allowed = set(Conversation.__table__.columns.keys())
        if existing:
            for k, v in c.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in c.items() if k in allowed}
            session.add(Conversation(**filtered))

        seen_ids.add(cid)
        count += 1

    return count


def upsert_messages(session, messages_list):
    count = 0
    for m in messages_list:
        if not m.get('id'):
            print('Skipping message without id:', m)
            continue
        existing = session.query(Message).filter(Message.id == m['id']).first()
        allowed = set(Message.__table__.columns.keys())
        if existing:
            for k, v in m.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in m.items() if k in allowed}
            session.add(Message(**filtered))
        count += 1
    return count


def upsert_tickets(session, tickets_list):
    count = 0
    for t in tickets_list:
        if not t.get('id'):
            print('Skipping ticket without id:', t)
            continue
        existing = session.query(Ticket).filter(Ticket.id == t['id']).first()
        allowed = set(Ticket.__table__.columns.keys())
        if existing:
            for k, v in t.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in t.items() if k in allowed}
            session.add(Ticket(**filtered))
        count += 1
    return count


def upsert_articles(session, articles_list):
    count = 0
    for a in articles_list:
        if not a.get('id'):
            print('Skipping article without id:', a)
            continue
        existing = session.query(Article).filter(Article.id == a['id']).first()
        allowed = set(Article.__table__.columns.keys())
        if existing:
            for k, v in a.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in a.items() if k in allowed}
            session.add(Article(**filtered))
        count += 1
    return count


def upsert_campaigns(session, campaigns_list):
    count = 0
    for c in campaigns_list:
        if not c.get('id'):
            print('Skipping campaign without id:', c)
            continue
        
        # Provide default campaign_type if missing
        if not c.get('campaign_type'):
            c['campaign_type'] = 'email'  # or another appropriate default
        
        existing = session.query(Campaign).filter(Campaign.id == c['id']).first()
        allowed = set(Campaign.__table__.columns.keys())
        if existing:
            for k, v in c.items():
                if k in allowed:
                    setattr(existing, k, v)
        else:
            filtered = {k: v for k, v in c.items() if k in allowed}
            session.add(Campaign(**filtered))
        count += 1
    return count


def migrate(database_url: str, data_dir: str, dry_run: bool = False):
    dm = DatabaseManager(database_url)
    dm.create_tables()
    session = dm.get_session()

    try:
        total = 0

        # Users and Admins
        users = load_json_file(os.path.join(data_dir, 'users.json')).get('users', [])
        admins = load_json_file(os.path.join(data_dir, 'users.json')).get('admins', [])
        print(f'Loaded {len(users)} users and {len(admins)} admins')

        if not dry_run:
            ucount = upsert_users(session, users)
            acount = upsert_admins(session, admins)
            session.commit()
            print(f'Inserted/updated {ucount} users and {acount} admins')
        else:
            print('[dry-run] would insert/update users/admins')

        # Conversations
        conversations = load_json_file(os.path.join(data_dir, 'conversations.json')).get('conversations', [])
        messages = load_json_file(os.path.join(data_dir, 'messages.json')).get('messages', [])
        print(f'Loaded {len(conversations)} conversations and {len(messages)} messages')

        if not dry_run:
            ccount = upsert_conversations(session, conversations)
            # flush so newly-added Conversation objects are persisted to DB and visible in subsequent queries
            session.flush()

            # Ensure conversations referenced by messages exist before inserting messages
            # Collect conversation ids present in DB
            existing_conv_ids = set(r[0] for r in session.query(Conversation.id).all())

            # Find conversation ids referenced by messages that are missing
            missing_conv_ids = set(m.get('conversation_id') for m in messages if m.get('conversation_id')) - existing_conv_ids

            # Build mapping from missing_conv_id -> candidate user_id from messages
            conv_to_user = {}
            for m in messages:
                cid = m.get('conversation_id')
                if not cid or cid not in missing_conv_ids:
                    continue
                # Prefer a message from a 'user' sender as the conversation owner
                if m.get('sender_type') == 'user' and m.get('sender_id'):
                    conv_to_user.setdefault(cid, m.get('sender_id'))

            # Try to create placeholder conversations for missing conv ids when we can determine a user
            created_placeholders = 0
            for cid in list(missing_conv_ids):
                user_id = conv_to_user.get(cid)
                if user_id:
                    # Verify user exists
                    user_exists = session.query(User.id).filter(User.id == user_id).first()
                    if user_exists:
                        placeholder = {
                            'id': cid,
                            'user_id': user_id,
                            'subject': 'Migrated placeholder',
                            'status': 'open',
                            'priority': 'low',
                            'created_at': None,
                            'updated_at': None,
                            'unread_count': 0
                        }
                        try:
                            session.add(Conversation(**placeholder))
                            created_placeholders += 1
                            missing_conv_ids.remove(cid)
                        except Exception as e:
                            print(f"Failed to create placeholder conversation {cid}: {e}")
                    else:
                        print(f"Cannot create placeholder conversation {cid}: user {user_id} not found")
                else:
                    print(f"No user sender found for missing conversation {cid}; messages referencing this conversation will be skipped")

            if created_placeholders:
                session.commit()
                print(f'Created {created_placeholders} placeholder conversations for missing parents')

            # Now insert messages, skipping any whose conversation_id still isn't present
            # Filter out messages referencing conversations that remain missing
            filtered_messages = []
            existing_conv_ids = set(r[0] for r in session.query(Conversation.id).all())
            skipped_messages = 0
            for m in messages:
                cid = m.get('conversation_id')
                if cid and cid not in existing_conv_ids:
                    skipped_messages += 1
                    continue
                filtered_messages.append(m)

            mcount = upsert_messages(session, filtered_messages)
            session.commit()
            print(f'Inserted/updated {ccount} conversations and {mcount} messages (skipped {skipped_messages} messages with missing conversation parents)')
        else:
            print('[dry-run] would insert/update conversations/messages')

        # Tickets
        tickets = load_json_file(os.path.join(data_dir, 'tickets.json')).get('tickets', [])
        print(f'Loaded {len(tickets)} tickets')
        if not dry_run:
            tcount = upsert_tickets(session, tickets)
            session.commit()
            print(f'Inserted/updated {tcount} tickets')
        else:
            print('[dry-run] would insert/update tickets')

        # Articles
        articles = load_json_file(os.path.join(data_dir, 'articles.json')).get('articles', [])
        print(f'Loaded {len(articles)} articles')
        if not dry_run:
            acount = upsert_articles(session, articles)
            session.commit()
            print(f'Inserted/updated {acount} articles')
        else:
            print('[dry-run] would insert/update articles')

        # Campaigns
        campaigns = load_json_file(os.path.join(data_dir, 'campaigns.json')).get('campaigns', [])
        print(f'Loaded {len(campaigns)} campaigns')
        if not dry_run:
            camcount = upsert_campaigns(session, campaigns)
            session.commit()
            print(f'Inserted/updated {camcount} campaigns')
        else:
            print('[dry-run] would insert/update campaigns')

        print('Migration completed')

    except Exception as e:
        session.rollback()
        print('Migration failed:', e)
        raise
    finally:
        session.close()


def main():
    parser = argparse.ArgumentParser(description='Migrate JSON files in data dir to SQL DB')
    parser.add_argument('--database-url', help='SQLAlchemy database URL to connect to')
    # Default data directory: prefer script's sibling 'data', then backend/data
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_data_dir = os.path.join(script_dir, 'data')
    if not os.path.exists(default_data_dir):
        # try parent backend/data
        parent_backend_data = os.path.join(os.path.dirname(script_dir), 'data')
        if os.path.exists(parent_backend_data):
            default_data_dir = parent_backend_data
        else:
            # try ../data
            alt = os.path.join(script_dir, '..', 'data')
            default_data_dir = os.path.normpath(alt)

    parser.add_argument('--data-dir', default=default_data_dir, help='Path to data directory')
    parser.add_argument('--dry-run', action='store_true', help='Do not modify the database; just report')

    args = parser.parse_args()

    database_url = args.database_url
    if not database_url:
        # Try to load from backend config
        try:
            from config import Config
            database_url = Config.DATABASE_URL
        except Exception:
            database_url = None

    if not database_url:
        parser.error('No database URL provided and Config.DATABASE_URL not available')

    print(f"Using data directory: {args.data_dir}")
    migrate(database_url, args.data_dir, dry_run=args.dry_run)


if __name__ == '__main__':
    main()
