#type: ignore
import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime
from twilio.rest import Client
from twilio.base.exceptions import TwilioException

class WhatsAppService:
    """Service for sending WhatsApp messages using WhatsApp Business API or Twilio"""
    
    def __init__(self, config):
        self.config = config
        self.api_url = config.get('WHATSAPP_API_URL', 'https://graph.facebook.com/v18.0')
        self.access_token = config.get('WHATSAPP_ACCESS_TOKEN')
        self.phone_number_id = config.get('WHATSAPP_PHONE_NUMBER_ID')
        self.business_account_id = config.get('WHATSAPP_BUSINESS_ACCOUNT_ID')
        self.verify_token = config.get('WHATSAPP_VERIFY_TOKEN')
        
        # Twilio configuration
        self.twilio_account_sid = config.get('TWILIO_ACCOUNT_SID')
        self.twilio_auth_token = config.get('TWILIO_AUTH_TOKEN')
        self.twilio_phone_number = config.get('TWILIO_PHONE_NUMBER')
        self.twilio_whatsapp_number = config.get('TWILIO_WHATSAPP_NUMBER')  # Format: whatsapp:+1234567890
        
        # Initialize Twilio client if configured
        self.twilio_client = None
        if self.twilio_account_sid and self.twilio_auth_token:
            try:
                self.twilio_client = Client(self.twilio_account_sid, self.twilio_auth_token)
                self.logger = logging.getLogger(__name__)
                self.logger.info("Twilio client initialized successfully")
            except Exception as e:
                self.logger = logging.getLogger(__name__)
                self.logger.error(f"Failed to initialize Twilio client: {str(e)}")
                self.twilio_client = None
        else:
            self.logger = logging.getLogger(__name__)
        
        # Message templates
        self.templates = {
            'welcome': 'Hello {{1}}, welcome to Interactly! We are excited to have you on board.',
            'notification': 'Hi {{1}}, {{2}}',
            'support': 'Hello {{1}}, our support team will get back to you shortly regarding: {{2}}',
            'campaign': '{{1}}'  # General campaign message
        }
    
    def send_message(self, phone_number: str, message: str, campaign_id: str = None, 
                    template_name: str = None, template_params: List[str] = None, 
                    use_twilio: bool = None) -> bool:
        """Send WhatsApp message using either Facebook API or Twilio"""
        try:
            # Auto-determine which service to use if not specified
            if use_twilio is None:
                use_twilio = self._should_use_twilio()
            
            # Clean phone number
            phone_number = self._clean_phone_number(phone_number)
            
            if use_twilio and self.twilio_client:
                return self._send_twilio_message(phone_number, message, campaign_id)
            else:
                # Use original Facebook WhatsApp API
                if template_name and template_params:
                    return self._send_template_message(phone_number, template_name, template_params, campaign_id)
                else:
                    return self._send_text_message(phone_number, message, campaign_id)
                
        except Exception as e:
            self.logger.error(f"Failed to send WhatsApp message to {phone_number}: {str(e)}")
            return False
    
    def send_sms(self, phone_number: str, message: str, campaign_id: str = None) -> bool:
        """Send SMS message using Twilio"""
        try:
            if not self.twilio_client:
                self.logger.error("Twilio client not configured")
                return False
            
            if not self.twilio_phone_number:
                self.logger.error("Twilio phone number not configured")
                return False
            
            # Clean phone number
            phone_number = self._clean_phone_number(phone_number)
            
            # Add country code if missing
            if not phone_number.startswith('+'):
                phone_number = '+' + phone_number
            
            # Send SMS
            message_obj = self.twilio_client.messages.create(
                body=message,
                from_=self.twilio_phone_number,
                to=phone_number
            )
            
            self.logger.info(f"SMS sent successfully to {phone_number}, SID: {message_obj.sid}")
            return True
            
        except TwilioException as e:
            self.logger.error(f"Twilio SMS error: {str(e)}")
            return False
        except Exception as e:
            self.logger.error(f"Error sending SMS: {str(e)}")
            return False
    
    def _send_twilio_message(self, phone_number: str, message: str, campaign_id: str = None) -> bool:
        """Send WhatsApp message using Twilio"""
        try:
            if not self.twilio_whatsapp_number:
                # Fallback to SMS if WhatsApp not configured
                return self.send_sms(phone_number, message, campaign_id)
            
            # Format phone number for WhatsApp
            if not phone_number.startswith('+'):
                phone_number = '+' + phone_number
            whatsapp_to = f"whatsapp:{phone_number}"
            
            # Send WhatsApp message
            message_obj = self.twilio_client.messages.create(
                body=message,
                from_=self.twilio_whatsapp_number,
                to=whatsapp_to
            )
            
            self.logger.info(f"Twilio WhatsApp message sent successfully to {phone_number}, SID: {message_obj.sid}")
            return True
            
        except TwilioException as e:
            self.logger.error(f"Twilio WhatsApp error: {str(e)}")
            # Fallback to SMS
            self.logger.info(f"Falling back to SMS for {phone_number}")
            return self.send_sms(phone_number, message, campaign_id)
        except Exception as e:
            self.logger.error(f"Error sending Twilio WhatsApp message: {str(e)}")
            return False
    
    def _send_text_message(self, phone_number: str, message: str, campaign_id: str = None) -> bool:
        """Send a text message via Facebook WhatsApp API"""
        try:
            url = f"{self.api_url}/{self.phone_number_id}/messages"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'messaging_product': 'whatsapp',
                'recipient_type': 'individual',
                'to': phone_number,
                'type': 'text',
                'text': {
                    'preview_url': True,
                    'body': message
                }
            }
            
            # Add campaign context if provided
            if campaign_id:
                payload['context'] = {
                    'campaign_id': campaign_id
                }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                message_id = result.get('messages', [{}])[0].get('id')
                self.logger.info(f"Facebook WhatsApp message sent successfully to {phone_number}, Message ID: {message_id}")
                return True
            else:
                self.logger.error(f"Facebook WhatsApp API error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error sending Facebook WhatsApp text message: {str(e)}")
            return False
    
    def _send_template_message(self, phone_number: str, template_name: str, 
                             template_params: List[str], campaign_id: str = None) -> bool:
        """Send a template message via Facebook WhatsApp API"""
        try:
            url = f"{self.api_url}/{self.phone_number_id}/messages"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            # Build template components
            components = []
            if template_params:
                components.append({
                    'type': 'body',
                    'parameters': [{'type': 'text', 'text': param} for param in template_params]
                })
            
            payload = {
                'messaging_product': 'whatsapp',
                'recipient_type': 'individual',
                'to': phone_number,
                'type': 'template',
                'template': {
                    'name': template_name,
                    'language': {
                        'code': 'en'
                    },
                    'components': components
                }
            }
            
            # Add campaign context if provided
            if campaign_id:
                payload['context'] = {
                    'campaign_id': campaign_id
                }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                message_id = result.get('messages', [{}])[0].get('id')
                self.logger.info(f"Facebook WhatsApp template message sent successfully to {phone_number}, Message ID: {message_id}")
                return True
            else:
                self.logger.error(f"Facebook WhatsApp API error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error sending Facebook WhatsApp template message: {str(e)}")
            return False
    
    def send_bulk_messages(self, recipients: List[Dict], message: str, template_name: str = None, 
                          use_twilio: bool = None, message_type: str = 'whatsapp') -> Dict:
        """Send bulk WhatsApp/SMS messages"""
        results = {
            'sent': 0,
            'failed': 0,
            'errors': [],
            'sent_to': [],
            'failed_to': []
        }
        
        # Auto-determine which service to use if not specified
        if use_twilio is None:
            use_twilio = self._should_use_twilio()
        
        for recipient in recipients:
            try:
                phone_number = recipient.get('phone')
                if not phone_number:
                    results['failed'] += 1
                    results['failed_to'].append({
                        'phone': 'N/A',
                        'error': 'No phone number provided'
                    })
                    continue
                
                # Personalize message if template variables provided
                personalized_message = message
                if 'name' in recipient:
                    personalized_message = message.replace('{{name}}', recipient['name'])
                if 'first_name' in recipient:
                    personalized_message = personalized_message.replace('{{first_name}}', recipient['first_name'])
                
                # Send message based on type
                success = False
                if message_type == 'sms' or (use_twilio and not self.twilio_whatsapp_number):
                    success = self.send_sms(phone_number, personalized_message)
                else:
                    success = self.send_message(phone_number, personalized_message, use_twilio=use_twilio)
                
                if success:
                    results['sent'] += 1
                    results['sent_to'].append({
                        'phone': phone_number,
                        'name': recipient.get('name', 'Unknown'),
                        'sent_at': datetime.utcnow().isoformat() + 'Z',
                        'method': 'sms' if message_type == 'sms' else 'whatsapp',
                        'service': 'twilio' if use_twilio else 'facebook'
                    })
                else:
                    results['failed'] += 1
                    results['failed_to'].append({
                        'phone': phone_number,
                        'error': 'Failed to send message'
                    })
                    
            except Exception as e:
                results['failed'] += 1
                results['failed_to'].append({
                    'phone': recipient.get('phone', 'N/A'),
                    'error': str(e)
                })
                results['errors'].append(f"Error sending to {recipient.get('phone', 'N/A')}: {str(e)}")
        
        return results
    
    def send_welcome_message(self, phone_number: str, user_name: str, use_twilio: bool = None) -> bool:
        """Send welcome message to new user"""
        message = f"Hello {user_name}, welcome to Interactly! We are excited to have you on board. If you have any questions, feel free to reach out to our support team."
        return self.send_message(phone_number, message, use_twilio=use_twilio)
    
    def send_support_notification(self, phone_number: str, user_name: str, subject: str, use_twilio: bool = None) -> bool:
        """Send support notification"""
        message = f"Hello {user_name}, our support team will get back to you shortly regarding: {subject}"
        return self.send_message(phone_number, message, use_twilio=use_twilio)
    
    def send_campaign_message(self, phone_number: str, content: str, campaign_id: str = None, 
                            use_twilio: bool = None, message_type: str = 'whatsapp') -> bool:
        """Send campaign message"""
        if message_type == 'sms':
            return self.send_sms(phone_number, content, campaign_id)
        else:
            return self.send_message(phone_number, content, campaign_id, use_twilio=use_twilio)
    
    def _should_use_twilio(self) -> bool:
        """Determine whether to use Twilio based on configuration"""
        # Prefer Twilio if configured and Facebook API is not
        if self.twilio_client and not self._is_facebook_configured():
            return True
        # Use Facebook API if configured
        if self._is_facebook_configured():
            return False
        # Default to Twilio if available
        return self.twilio_client is not None
    
    def _is_facebook_configured(self) -> bool:
        """Check if Facebook WhatsApp API is configured"""
        return bool(self.access_token and self.phone_number_id and self.business_account_id)
    
    def _is_twilio_configured(self) -> bool:
        """Check if Twilio is configured"""
        return bool(self.twilio_client and (self.twilio_phone_number or self.twilio_whatsapp_number))
    
    def _clean_phone_number(self, phone_number: str) -> str:
        """Clean and format phone number"""
        # Remove all non-digit characters
        cleaned = ''.join(filter(str.isdigit, phone_number))
        
        # Add country code if missing (assuming +1 for US/Canada)
        if len(cleaned) == 10:
            cleaned = '1' + cleaned
        
        return cleaned
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """Validate phone number format"""
        try:
            cleaned = self._clean_phone_number(phone_number)
            # Basic validation: should be 10-15 digits
            return 10 <= len(cleaned) <= 15
        except:
            return False
    
    def get_message_status(self, message_id: str, service: str = 'facebook') -> Dict:
        """Get message delivery status"""
        try:
            if service == 'twilio' and self.twilio_client:
                return self._get_twilio_message_status(message_id)
            else:
                return self._get_facebook_message_status(message_id)
        except Exception as e:
            self.logger.error(f"Error getting message status: {str(e)}")
            return {}
    
    def _get_twilio_message_status(self, message_sid: str) -> Dict:
        """Get Twilio message status"""
        try:
            message = self.twilio_client.messages(message_sid).fetch()
            return {
                'sid': message.sid,
                'status': message.status,
                'error_code': message.error_code,
                'error_message': message.error_message,
                'date_sent': message.date_sent.isoformat() if message.date_sent else None,
                'date_updated': message.date_updated.isoformat() if message.date_updated else None,
                'price': message.price,
                'price_unit': message.price_unit
            }
        except Exception as e:
            self.logger.error(f"Error getting Twilio message status: {str(e)}")
            return {}
    
    def _get_facebook_message_status(self, message_id: str) -> Dict:
        """Get Facebook message status"""
        try:
            url = f"{self.api_url}/{message_id}"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"Error getting Facebook message status: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Facebook message status: {str(e)}")
            return {}
    
    def create_template(self, template_name: str, template_body: str, category: str = 'MARKETING') -> bool:
        """Create a message template (Facebook API only)"""
        try:
            if not self._is_facebook_configured():
                self.logger.error("Facebook API not configured for template creation")
                return False
            
            url = f"{self.api_url}/{self.business_account_id}/message_templates"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'name': template_name,
                'category': category,
                'language': 'en',
                'components': [
                    {
                        'type': 'BODY',
                        'text': template_body
                    }
                ]
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                self.logger.info(f"Template created successfully: {template_name}")
                return True
            else:
                self.logger.error(f"Error creating template: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error creating template: {str(e)}")
            return False
    
    def get_templates(self) -> List[Dict]:
        """Get all message templates (Facebook API only)"""
        try:
            if not self._is_facebook_configured():
                return []
            
            url = f"{self.api_url}/{self.business_account_id}/message_templates"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data', [])
            else:
                self.logger.error(f"Error getting templates: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            self.logger.error(f"Error getting templates: {str(e)}")
            return []
    
    def handle_webhook(self, webhook_data: Dict) -> Dict:
        """Handle WhatsApp webhook for message status updates"""
        try:
            response = {'status': 'success', 'processed': []}
            
            # Extract webhook data
            entry = webhook_data.get('entry', [])
            for entry_item in entry:
                changes = entry_item.get('changes', [])
                for change in changes:
                    if change.get('field') == 'messages':
                        value = change.get('value', {})
                        
                        # Process message status updates
                        statuses = value.get('statuses', [])
                        for status in statuses:
                            message_id = status.get('id')
                            status_type = status.get('status')
                            timestamp = status.get('timestamp')
                            
                            # Log status update
                            self.logger.info(f"Message {message_id} status: {status_type}")
                            
                            response['processed'].append({
                                'message_id': message_id,
                                'status': status_type,
                                'timestamp': timestamp
                            })
                        
                        # Process incoming messages
                        messages = value.get('messages', [])
                        for message in messages:
                            message_id = message.get('id')
                            from_number = message.get('from')
                            message_type = message.get('type')
                            
                            # Log incoming message
                            self.logger.info(f"Incoming message from {from_number}: {message_type}")
                            
                            response['processed'].append({
                                'type': 'incoming_message',
                                'message_id': message_id,
                                'from': from_number,
                                'message_type': message_type
                            })
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error handling webhook: {str(e)}")
            return {'status': 'error', 'error': str(e)}
    
    def verify_webhook(self, hub_mode: str, hub_verify_token: str, hub_challenge: str) -> Optional[str]:
        """Verify webhook subscription"""
        try:
            if hub_mode == 'subscribe' and hub_verify_token == self.verify_token:
                self.logger.info("Webhook verified successfully")
                return hub_challenge
            else:
                self.logger.error("Webhook verification failed")
                return None
                
        except Exception as e:
            self.logger.error(f"Error verifying webhook: {str(e)}")
            return None
    
    def is_configured(self) -> bool:
        """Check if any messaging service is configured"""
        return self._is_facebook_configured() or self._is_twilio_configured()
    
    def test_connection(self) -> bool:
        """Test messaging service connections"""
        try:
            facebook_ok = False
            twilio_ok = False
            
            # Test Facebook API if configured
            if self._is_facebook_configured():
                facebook_ok = self._test_facebook_connection()
            
            # Test Twilio if configured
            if self._is_twilio_configured():
                twilio_ok = self._test_twilio_connection()
            
            # Return true if at least one service works
            result = facebook_ok or twilio_ok
            if result:
                self.logger.info("Messaging service connection successful")
            else:
                self.logger.error("All messaging service connections failed")
            
            return result
                
        except Exception as e:
            self.logger.error(f"Error testing connections: {str(e)}")
            return False
    
    def _test_facebook_connection(self) -> bool:
        """Test Facebook WhatsApp API connection"""
        try:
            url = f"{self.api_url}/{self.phone_number_id}"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                self.logger.info("Facebook WhatsApp API connection successful")
                return True
            else:
                self.logger.error(f"Facebook WhatsApp API connection failed: {response.status_code}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error testing Facebook WhatsApp connection: {str(e)}")
            return False
    
    def _test_twilio_connection(self) -> bool:
        """Test Twilio connection"""
        try:
            if not self.twilio_client:
                return False
            
            # Test by fetching account info
            account = self.twilio_client.api.accounts(self.twilio_account_sid).fetch()
            
            if account.status == 'active':
                self.logger.info("Twilio connection successful")
                return True
            else:
                self.logger.error(f"Twilio account not active: {account.status}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error testing Twilio connection: {str(e)}")
            return False
    
    def get_account_info(self) -> Dict:
        """Get account information from all configured services"""
        info = {}
        
        # Get Facebook info
        if self._is_facebook_configured():
            info['facebook'] = self._get_facebook_account_info()
        
        # Get Twilio info
        if self._is_twilio_configured():
            info['twilio'] = self._get_twilio_account_info()
        
        return info
    
    def _get_facebook_account_info(self) -> Dict:
        """Get Facebook WhatsApp Business Account information"""
        try:
            url = f"{self.api_url}/{self.business_account_id}"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"Error getting Facebook account info: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Facebook account info: {str(e)}")
            return {}
    
    def _get_twilio_account_info(self) -> Dict:
        """Get Twilio account information"""
        try:
            if not self.twilio_client:
                return {}
            
            account = self.twilio_client.api.accounts(self.twilio_account_sid).fetch()
            
            return {
                'sid': account.sid,
                'friendly_name': account.friendly_name,
                'status': account.status,
                'type': account.type,
                'date_created': account.date_created.isoformat() if account.date_created else None,
                'date_updated': account.date_updated.isoformat() if account.date_updated else None
            }
                
        except Exception as e:
            self.logger.error(f"Error getting Twilio account info: {str(e)}")
            return {}
    
    def get_phone_number_info(self) -> Dict:
        """Get phone number information"""
        info = {}
        
        # Get Facebook phone info
        if self._is_facebook_configured():
            info['facebook'] = self._get_facebook_phone_info()
        
        # Get Twilio phone info
        if self._is_twilio_configured():
            info['twilio'] = self._get_twilio_phone_info()
        
        return info
    
    def _get_facebook_phone_info(self) -> Dict:
        """Get Facebook phone number information"""
        try:
            url = f"{self.api_url}/{self.phone_number_id}"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"Error getting Facebook phone number info: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Facebook phone number info: {str(e)}")
            return {}
    
    def _get_twilio_phone_info(self) -> Dict:
        """Get Twilio phone number information"""
        try:
            if not self.twilio_client:
                return {}
            
            info = {}
            
            if self.twilio_phone_number:
                try:
                    phone = self.twilio_client.incoming_phone_numbers.list(phone_number=self.twilio_phone_number)[0]
                    info['sms_number'] = {
                        'phone_number': phone.phone_number,
                        'friendly_name': phone.friendly_name,
                        'capabilities': phone.capabilities
                    }
                except:
                    info['sms_number'] = {'phone_number': self.twilio_phone_number, 'status': 'configured'}
            
            if self.twilio_whatsapp_number:
                info['whatsapp_number'] = {'phone_number': self.twilio_whatsapp_number, 'status': 'configured'}
            
            return info
                
        except Exception as e:
            self.logger.error(f"Error getting Twilio phone number info: {str(e)}")
            return {}
    
    def get_service_status(self) -> Dict:
        """Get comprehensive messaging service status"""
        facebook_configured = self._is_facebook_configured()
        twilio_configured = self._is_twilio_configured()
        
        return {
            'configured': self.is_configured(),
            'services': {
                'facebook': {
                    'configured': facebook_configured,
                    'connection_test': self._test_facebook_connection() if facebook_configured else False,
                    'account_info': self._get_facebook_account_info() if facebook_configured else {},
                    'phone_info': self._get_facebook_phone_info() if facebook_configured else {},
                    'templates_count': len(self.get_templates()) if facebook_configured else 0
                },
                'twilio': {
                    'configured': twilio_configured,
                    'connection_test': self._test_twilio_connection() if twilio_configured else False,
                    'account_info': self._get_twilio_account_info() if twilio_configured else {},
                    'phone_info': self._get_twilio_phone_info() if twilio_configured else {},
                    'has_sms': bool(self.twilio_phone_number),
                    'has_whatsapp': bool(self.twilio_whatsapp_number)
                }
            },
            'preferred_service': 'twilio' if self._should_use_twilio() else 'facebook'
        }
