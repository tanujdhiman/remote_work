#type: ignore
from typing import Dict, List, Optional
from datetime import datetime
import logging
from dataclasses import dataclass

class CampaignService:
    """Service for managing campaigns with WhatsApp and user selection"""
    
    def __init__(self, data_manager, email_service=None, whatsapp_service=None, notification_service=None):
        self.data_manager = data_manager
        self.email_service = email_service
        self.whatsapp_service = whatsapp_service
        self.notification_service = notification_service
        self.logger = logging.getLogger(__name__)
    
    def create_campaign(self, campaign_data: Dict) -> Dict:
        """Create a new campaign with enhanced features"""
        try:
            # Validate required fields
            required_fields = ['name', 'type', 'subject', 'content']
            for field in required_fields:
                if field not in campaign_data:
                    raise ValueError(f"Missing required field: {field}")
            
            # Set default values
            campaign_data.setdefault('status', 'draft')
            campaign_data.setdefault('trigger', 'manual')
            campaign_data.setdefault('target_audience', 'selected_users')
            campaign_data.setdefault('selected_users', [])
            campaign_data.setdefault('audience_filters', {})
            campaign_data.setdefault('tags', [])
            campaign_data.setdefault('priority', 'medium')
            campaign_data.setdefault('send_immediately', False)
            campaign_data.setdefault('schedule_datetime', None)
            
            # Create campaign through data manager
            campaign = self.data_manager.create_campaign(campaign_data)
            
            self.logger.info(f"Campaign created: {campaign['id']}")
            return campaign
            
        except Exception as e:
            self.logger.error(f"Error creating campaign: {str(e)}")
            raise
    
    def update_campaign(self, campaign_id: str, updates: Dict) -> Optional[Dict]:
        """Update campaign with validation"""
        try:
            campaign = self.data_manager.get_campaign_by_id(campaign_id)
            if not campaign:
                raise ValueError(f"Campaign not found: {campaign_id}")
            
            # Prevent updating sent campaigns
            if campaign.get('status') == 'sent':
                raise ValueError("Cannot update a campaign that has already been sent")
            
            updated_campaign = self.data_manager.update_campaign(campaign_id, updates)
            
            if updated_campaign:
                self.logger.info(f"Campaign updated: {campaign_id}")
            
            return updated_campaign
            
        except Exception as e:
            self.logger.error(f"Error updating campaign: {str(e)}")
            raise
    
    def get_target_users(self, campaign: Dict) -> List[Dict]:
        """Get target users based on campaign audience settings"""
        try:
            target_audience = campaign.get('target_audience', 'all_users')
            selected_users = campaign.get('selected_users', [])
            audience_filters = campaign.get('audience_filters', {})
            
            all_users = self.data_manager.get_users()
            
            if target_audience == 'selected_users':
                # Use specifically selected users
                return [user for user in all_users if user['id'] in selected_users]
            
            elif target_audience == 'filtered_users':
                # Use audience filters
                return self._apply_audience_filters(all_users, audience_filters)
            
            elif target_audience == 'all_users':
                return all_users
            
            elif target_audience == 'new_users':
                # Users created in the last 30 days
                cutoff_date = datetime.utcnow().timestamp() - (30 * 24 * 60 * 60)
                return [user for user in all_users 
                       if datetime.fromisoformat(user['created_at'].replace('Z', '+00:00')).timestamp() > cutoff_date]
            
            elif target_audience == 'active_users':
                # Users who have been active in the last 7 days
                cutoff_date = datetime.utcnow().timestamp() - (7 * 24 * 60 * 60)
                return [user for user in all_users 
                       if user.get('last_seen') and 
                       datetime.fromisoformat(user['last_seen'].replace('Z', '+00:00')).timestamp() > cutoff_date]
            
            else:
                return all_users
                
        except Exception as e:
            self.logger.error(f"Error getting target users: {str(e)}")
            return []
    
    def _apply_audience_filters(self, users: List[Dict], filters: Dict) -> List[Dict]:
        """Apply audience filters to user list"""
        filtered_users = users
        
        # Filter by status
        if 'status' in filters and filters['status']:
            filtered_users = [u for u in filtered_users if u.get('status') == filters['status']]
        
        # Filter by tags
        if 'tags' in filters and filters['tags']:
            filter_tags = filters['tags']
            filtered_users = [u for u in filtered_users 
                            if any(tag in u.get('tags', []) for tag in filter_tags)]
        
        # Filter by properties
        if 'properties' in filters and filters['properties']:
            for prop_key, prop_value in filters['properties'].items():
                filtered_users = [u for u in filtered_users 
                                if u.get('properties', {}).get(prop_key) == prop_value]
        
        # Filter by registration date
        if 'registration_date_from' in filters and filters['registration_date_from']:
            from_date = datetime.fromisoformat(filters['registration_date_from']).timestamp()
            filtered_users = [u for u in filtered_users 
                            if datetime.fromisoformat(u['created_at'].replace('Z', '+00:00')).timestamp() >= from_date]
        
        if 'registration_date_to' in filters and filters['registration_date_to']:
            to_date = datetime.fromisoformat(filters['registration_date_to']).timestamp()
            filtered_users = [u for u in filtered_users 
                            if datetime.fromisoformat(u['created_at'].replace('Z', '+00:00')).timestamp() <= to_date]
        
        return filtered_users
    
    def send_campaign(self, campaign_id: str) -> Dict:
        """Send campaign to target users"""
        try:
            campaign = self.data_manager.get_campaign_by_id(campaign_id)
            if not campaign:
                raise ValueError(f"Campaign not found: {campaign_id}")
            
            if campaign.get('status') == 'sent':
                raise ValueError("Campaign has already been sent")
            
            # Get target users
            target_users = self.get_target_users(campaign)
            
            if not target_users:
                raise ValueError("No target users found for this campaign")
            
            results = {
                'campaign_id': campaign_id,
                'total_users': len(target_users),
                'sent_count': 0,
                'failed_count': 0,
                'errors': [],
                'sent_users': [],
                'failed_users': []
            }
            
            # Send based on campaign type
            campaign_type = campaign.get('type', 'email')
            
            if campaign_type == 'email':
                results = self._send_email_campaign(campaign, target_users)
            elif campaign_type == 'whatsapp':
                results = self._send_whatsapp_campaign(campaign, target_users)
            elif campaign_type == 'in_app':
                results = self._send_in_app_campaign(campaign, target_users)
            else:
                raise ValueError(f"Unsupported campaign type: {campaign_type}")
            
            # Update campaign status
            self.data_manager.update_campaign(campaign_id, {
                'status': 'sent',
                'sent_count': results['sent_count'],
                'sent_at': datetime.utcnow().isoformat() + 'Z',
                'last_sent_results': results
            })
            
            self.logger.info(f"Campaign sent: {campaign_id}, Success: {results['sent_count']}, Failed: {results['failed_count']}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error sending campaign: {str(e)}")
            # Update campaign status to failed
            self.data_manager.update_campaign(campaign_id, {
                'status': 'failed',
                'error_message': str(e),
                'failed_at': datetime.utcnow().isoformat() + 'Z'
            })
            raise
    
    def _send_email_campaign(self, campaign: Dict, users: List[Dict]) -> Dict:
        """Send email campaign"""
        results = {
            'campaign_id': campaign['id'],
            'total_users': len(users),
            'sent_count': 0,
            'failed_count': 0,
            'errors': [],
            'sent_users': [],
            'failed_users': []
        }
        
        if not self.email_service:
            raise ValueError("Email service not configured")
        
        for user in users:
            try:
                # Skip users without email
                if not user.get('email'):
                    results['failed_count'] += 1
                    results['failed_users'].append({
                        'user_id': user['id'],
                        'error': 'No email address'
                    })
                    continue
                
                # Prepare template variables
                variables = {
                    'name': user.get('name', 'User'),
                    'email': user.get('email', ''),
                    'company': user.get('properties', {}).get('company', 'Interactly'),
                    'first_name': user.get('name', '').split(' ')[0] if user.get('name') else 'User'
                }
                
                # Render content
                subject = self._render_template(campaign['subject'], variables)
                content = self._render_template(campaign['content'], variables)
                html_content = content.replace('\n', '<br>')
                
                # Send email
                success = self.email_service.send_email(
                    to_email=user['email'],
                    subject=subject,
                    body=content,
                    html_body=html_content,
                    from_name=campaign.get('from_name', 'Interactly Support')
                )
                
                if success:
                    results['sent_count'] += 1
                    results['sent_users'].append({
                        'user_id': user['id'],
                        'email': user['email'],
                        'sent_at': datetime.utcnow().isoformat() + 'Z'
                    })
                else:
                    results['failed_count'] += 1
                    results['failed_users'].append({
                        'user_id': user['id'],
                        'error': 'Email delivery failed'
                    })
                    
            except Exception as e:
                results['failed_count'] += 1
                results['failed_users'].append({
                    'user_id': user['id'],
                    'error': str(e)
                })
                results['errors'].append(f"User {user['id']}: {str(e)}")
        
        return results
    
    def _send_whatsapp_campaign(self, campaign: Dict, users: List[Dict]) -> Dict:
        """Send WhatsApp campaign"""
        results = {
            'campaign_id': campaign['id'],
            'total_users': len(users),
            'sent_count': 0,
            'failed_count': 0,
            'errors': [],
            'sent_users': [],
            'failed_users': []
        }
        
        if not self.whatsapp_service:
            raise ValueError("WhatsApp service not configured")
        
        for user in users:
            try:
                # Skip users without phone number
                phone = user.get('phone') or user.get('properties', {}).get('phone')
                if not phone:
                    results['failed_count'] += 1
                    results['failed_users'].append({
                        'user_id': user['id'],
                        'error': 'No phone number'
                    })
                    continue
                
                # Prepare template variables
                variables = {
                    'name': user.get('name', 'User'),
                    'phone': phone,
                    'company': user.get('properties', {}).get('company', 'Interactly'),
                    'first_name': user.get('name', '').split(' ')[0] if user.get('name') else 'User'
                }
                
                # Render content
                content = self._render_template(campaign['content'], variables)
                
                # Send WhatsApp message
                success = self.whatsapp_service.send_message(
                    phone_number=phone,
                    message=content,
                    campaign_id=campaign['id']
                )
                
                if success:
                    results['sent_count'] += 1
                    results['sent_users'].append({
                        'user_id': user['id'],
                        'phone': phone,
                        'sent_at': datetime.utcnow().isoformat() + 'Z'
                    })
                else:
                    results['failed_count'] += 1
                    results['failed_users'].append({
                        'user_id': user['id'],
                        'error': 'WhatsApp delivery failed'
                    })
                    
            except Exception as e:
                results['failed_count'] += 1
                results['failed_users'].append({
                    'user_id': user['id'],
                    'error': str(e)
                })
                results['errors'].append(f"User {user['id']}: {str(e)}")
        
        return results
    
    def _send_in_app_campaign(self, campaign: Dict, users: List[Dict]) -> Dict:
        """Send in-app campaign"""
        results = {
            'campaign_id': campaign['id'],
            'total_users': len(users),
            'sent_count': 0,
            'failed_count': 0,
            'errors': [],
            'sent_users': [],
            'failed_users': []
        }
        
        if not self.notification_service:
            raise ValueError("Notification service not configured")
        
        for user in users:
            try:
                # Prepare template variables
                variables = {
                    'name': user.get('name', 'User'),
                    'company': user.get('properties', {}).get('company', 'Interactly'),
                    'first_name': user.get('name', '').split(' ')[0] if user.get('name') else 'User'
                }
                
                # Render content
                subject = self._render_template(campaign['subject'], variables)
                content = self._render_template(campaign['content'], variables)
                
                # Send notification
                notification = self.notification_service.send_campaign_notification(
                    campaign={'id': campaign['id'], 'type': 'in_app', 'subject': subject, 'content': content},
                    user=user,
                    variables=variables
                )
                
                if notification:
                    results['sent_count'] += 1
                    results['sent_users'].append({
                        'user_id': user['id'],
                        'notification_id': notification['id'],
                        'sent_at': datetime.utcnow().isoformat() + 'Z'
                    })
                else:
                    results['failed_count'] += 1
                    results['failed_users'].append({
                        'user_id': user['id'],
                        'error': 'Notification delivery failed'
                    })
                    
            except Exception as e:
                results['failed_count'] += 1
                results['failed_users'].append({
                    'user_id': user['id'],
                    'error': str(e)
                })
                results['errors'].append(f"User {user['id']}: {str(e)}")
        
        return results
    
    def _render_template(self, template: str, variables: Dict) -> str:
        """Render template with variables"""
        rendered = template
        for key, value in variables.items():
            rendered = rendered.replace(f'{{{{{key}}}}}', str(value))
        return rendered
    
    def get_campaign_analytics(self, campaign_id: str) -> Dict:
        """Get campaign analytics"""
        try:
            campaign = self.data_manager.get_campaign_by_id(campaign_id)
            if not campaign:
                raise ValueError(f"Campaign not found: {campaign_id}")
            
            analytics = {
                'campaign_id': campaign_id,
                'campaign_name': campaign['name'],
                'campaign_type': campaign['type'],
                'status': campaign['status'],
                'sent_count': campaign.get('sent_count', 0),
                'opened_count': campaign.get('opened_count', 0),
                'clicked_count': campaign.get('clicked_count', 0),
                'delivery_rate': 0,
                'open_rate': 0,
                'click_rate': 0,
                'click_to_open_rate': 0,
                'created_at': campaign['created_at'],
                'sent_at': campaign.get('sent_at'),
                'last_sent_results': campaign.get('last_sent_results', {})
            }
            
            # Calculate rates
            if campaign.get('sent_count', 0) > 0:
                analytics['delivery_rate'] = (campaign['sent_count'] / campaign.get('sent_count', 1)) * 100
                analytics['open_rate'] = (campaign.get('opened_count', 0) / campaign['sent_count']) * 100
                analytics['click_rate'] = (campaign.get('clicked_count', 0) / campaign['sent_count']) * 100
            
            if campaign.get('opened_count', 0) > 0:
                analytics['click_to_open_rate'] = (campaign.get('clicked_count', 0) / campaign['opened_count']) * 100
            
            return analytics
            
        except Exception as e:
            self.logger.error(f"Error getting campaign analytics: {str(e)}")
            raise
    
    def get_user_selection_criteria(self) -> Dict:
        """Get available user selection criteria"""
        try:
            users = self.data_manager.get_users()
            
            # Get unique tags
            all_tags = set()
            for user in users:
                all_tags.update(user.get('tags', []))
            
            # Get unique property keys
            all_properties = set()
            for user in users:
                all_properties.update(user.get('properties', {}).keys())
            
            # Get unique statuses
            all_statuses = set(user.get('status', 'offline') for user in users)
            
            return {
                'available_tags': list(all_tags),
                'available_properties': list(all_properties),
                'available_statuses': list(all_statuses),
                'total_users': len(users),
                'audience_types': [
                    {'value': 'all_users', 'label': 'All Users'},
                    {'value': 'selected_users', 'label': 'Selected Users'},
                    {'value': 'filtered_users', 'label': 'Filtered Users'},
                    {'value': 'new_users', 'label': 'New Users (Last 30 Days)'},
                    {'value': 'active_users', 'label': 'Active Users (Last 7 Days)'},
                ]
            }
            
        except Exception as e:
            self.logger.error(f"Error getting user selection criteria: {str(e)}")
            raise
    
    def preview_campaign_audience(self, audience_config: Dict) -> Dict:
        """Preview campaign audience based on configuration"""
        try:
            # Create a temporary campaign object for audience calculation
            temp_campaign = {
                'target_audience': audience_config.get('target_audience', 'all_users'),
                'selected_users': audience_config.get('selected_users', []),
                'audience_filters': audience_config.get('audience_filters', {})
            }
            
            target_users = self.get_target_users(temp_campaign)
            
            return {
                'total_users': len(target_users),
                'users_preview': target_users[:10],  # First 10 users for preview
                'has_more': len(target_users) > 10,
                'breakdown': {
                    'with_email': len([u for u in target_users if u.get('email')]),
                    'with_phone': len([u for u in target_users if u.get('phone') or u.get('properties', {}).get('phone')]),
                    'active': len([u for u in target_users if u.get('status') == 'online']),
                    'new': len([u for u in target_users if self._is_new_user(u)])
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error previewing campaign audience: {str(e)}")
            raise
    
    def _is_new_user(self, user: Dict) -> bool:
        """Check if user is new (created in last 30 days)"""
        try:
            cutoff_date = datetime.utcnow().timestamp() - (30 * 24 * 60 * 60)
            user_created = datetime.fromisoformat(user['created_at'].replace('Z', '+00:00')).timestamp()
            return user_created > cutoff_date
        except:
            return False
    
    def get_campaign_stats(self) -> Dict:
        """Get overall campaign statistics"""
        try:
            campaigns = self.data_manager.get_campaigns()
            
            stats = {
                'total_campaigns': len(campaigns),
                'active_campaigns': len([c for c in campaigns if c.get('status') == 'active']),
                'draft_campaigns': len([c for c in campaigns if c.get('status') == 'draft']),
                'sent_campaigns': len([c for c in campaigns if c.get('status') == 'sent']),
                'failed_campaigns': len([c for c in campaigns if c.get('status') == 'failed']),
                'total_sent': sum(c.get('sent_count', 0) for c in campaigns),
                'total_opened': sum(c.get('opened_count', 0) for c in campaigns),
                'total_clicked': sum(c.get('clicked_count', 0) for c in campaigns),
                'by_type': {},
                'recent_campaigns': []
            }
            
            # Group by type
            for campaign in campaigns:
                campaign_type = campaign.get('type', 'email')
                if campaign_type not in stats['by_type']:
                    stats['by_type'][campaign_type] = {
                        'count': 0,
                        'sent': 0,
                        'opened': 0,
                        'clicked': 0
                    }
                stats['by_type'][campaign_type]['count'] += 1
                stats['by_type'][campaign_type]['sent'] += campaign.get('sent_count', 0)
                stats['by_type'][campaign_type]['opened'] += campaign.get('opened_count', 0)
                stats['by_type'][campaign_type]['clicked'] += campaign.get('clicked_count', 0)
            
            # Get recent campaigns
            recent_campaigns = sorted(campaigns, key=lambda x: x.get('updated_at', ''), reverse=True)[:5]
            stats['recent_campaigns'] = recent_campaigns
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting campaign stats: {str(e)}")
            raise
