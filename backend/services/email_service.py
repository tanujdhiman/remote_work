import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List
import os
import logging
from datetime import datetime

class EmailService:
    """Service for sending emails"""
    
    def __init__(self, config):
        self.config = config
        self.smtp_server = config.get('MAIL_SERVER', 'smtp.gmail.com')
        self.smtp_port = config.get('MAIL_PORT', 587)
        self.username = config.get('MAIL_USERNAME')
        self.password = config.get('MAIL_PASSWORD')
        self.use_tls = config.get('MAIL_USE_TLS', True)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Don't validate on initialization to avoid startup issues
        self._validated = False
    
    def send_email(self, to_email: str, subject: str, body: str, 
                   html_body: str = None, attachments: List[str] = None,
                   from_name: str = "Support Team") -> bool:
        """Send email"""
        try:
            # Check if email is configured
            if not self.username or not self.password:
                self.logger.warning("Email credentials not configured")
                return False
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = f"{from_name} <{self.username}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add plain text body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add HTML body if provided
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            # Add attachments if provided
            if attachments:
                for file_path in attachments:
                    if os.path.isfile(file_path):
                        with open(file_path, 'rb') as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                        
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {os.path.basename(file_path)}'
                        )
                        msg.attach(part)
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            
            if self.use_tls:
                server.starttls()
            
            server.login(self.username, self.password)
            server.send_message(msg)
            server.quit()
            
            self.logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def send_welcome_email(self, user: Dict) -> bool:
        """Send welcome email to new user"""
        subject = "Welcome to Our Platform!"
        
        body = f"""
        Hi {user['name']},
        
        Welcome to our platform! We're excited to have you on board.
        
        Here's what you can do next:
        1. Complete your profile
        2. Explore our features
        3. Contact support if you need help
        
        If you have any questions, don't hesitate to reach out to our support team.
        
        Best regards,
        The Support Team
        """
        
        html_body = f"""
        <html>
        <body>
            <h2>Welcome to Our Platform!</h2>
            <p>Hi {user['name']},</p>
            <p>Welcome to our platform! We're excited to have you on board.</p>
            
            <h3>Here's what you can do next:</h3>
            <ol>
                <li>Complete your profile</li>
                <li>Explore our features</li>
                <li>Contact support if you need help</li>
            </ol>
            
            <p>If you have any questions, don't hesitate to reach out to our support team.</p>
            
            <p>Best regards,<br>The Support Team</p>
        </body>
        </html>
        """
        
        return self.send_email(user['email'], subject, body, html_body)
    
    def send_message_notification_email(self, user: Dict, message: Dict, sender: Dict) -> bool:
        """Send email notification for new message"""
        subject = f"New message from {sender['name']}"
        
        body = f"""
        Hi {user['name']},
        
        You have received a new message from {sender['name']}:
        
        "{message['content']}"
        
        Please log in to your account to reply.
        
        Best regards,
        The Support Team
        """
        
        html_body = f"""
        <html>
        <body>
            <h2>New Message</h2>
            <p>Hi {user['name']},</p>
            <p>You have received a new message from <strong>{sender['name']}</strong>:</p>
            
            <blockquote style="border-left: 4px solid #ccc; margin: 1em 0; padding: 1em;">
                {message['content']}
            </blockquote>
            
            <p><a href="#" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reply to Message</a></p>
            
            <p>Best regards,<br>The Support Team</p>
        </body>
        </html>
        """
        
        return self.send_email(user['email'], subject, body, html_body)
    
    def send_campaign_email(self, user: Dict, campaign: Dict, variables: Dict = None) -> bool:
        """Send campaign email"""
        # Render subject and content with variables
        subject = campaign['subject']
        content = campaign['content']
        
        if variables:
            for key, value in variables.items():
                subject = subject.replace(f'{{{{{key}}}}}', str(value))
                content = content.replace(f'{{{{{key}}}}}', str(value))
        
        # Convert content to HTML if needed
        html_content = content.replace('\n', '<br>')
        
        return self.send_email(user['email'], subject, content, html_content)
    
    def send_password_reset_email(self, user: Dict, reset_token: str) -> bool:
        """Send password reset email"""
        subject = "Password Reset Request"
        
        reset_url = f"https://yourapp.com/reset-password?token={reset_token}"
        
        body = f"""
        Hi {user['name']},
        
        You have requested to reset your password. Click the link below to reset it:
        
        {reset_url}
        
        If you didn't request this, please ignore this email.
        
        This link will expire in 1 hour.
        
        Best regards,
        The Support Team
        """
        
        html_body = f"""
        <html>
        <body>
            <h2>Password Reset Request</h2>
            <p>Hi {user['name']},</p>
            <p>You have requested to reset your password. Click the button below to reset it:</p>
            
            <p><a href="{reset_url}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a></p>
            
            <p>If you didn't request this, please ignore this email.</p>
            <p><small>This link will expire in 1 hour.</small></p>
            
            <p>Best regards,<br>The Support Team</p>
        </body>
        </html>
        """
        
        return self.send_email(user['email'], subject, body, html_body)
    
    def send_conversation_resolved_email(self, user: Dict, conversation: Dict, admin: Dict) -> bool:
        """Send email when conversation is resolved"""
        subject = f"Your conversation has been resolved"
        
        body = f"""
        Hi {user['name']},
        
        Your conversation "{conversation['subject']}" has been resolved by {admin['name']}.
        
        We hope we were able to help you successfully. If you have any additional questions, please don't hesitate to start a new conversation.
        
        Please take a moment to rate your experience with our support.
        
        Best regards,
        The Support Team
        """
        
        html_body = f"""
        <html>
        <body>
            <h2>Conversation Resolved</h2>
            <p>Hi {user['name']},</p>
            <p>Your conversation "<strong>{conversation['subject']}</strong>" has been resolved by {admin['name']}.</p>
            
            <p>We hope we were able to help you successfully. If you have any additional questions, please don't hesitate to start a new conversation.</p>
            
            <p><a href="#" style="background-color: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Rate Your Experience</a></p>
            
            <p>Best regards,<br>The Support Team</p>
        </body>
        </html>
        """
        
        return self.send_email(user['email'], subject, body, html_body)
    
    def send_bulk_email(self, recipients: List[Dict], subject: str, body: str, 
                       html_body: str = None, template_variables: Dict = None) -> Dict:
        """Send bulk email to multiple recipients"""
        results = {
            'sent': 0,
            'failed': 0,
            'errors': []
        }
        
        for recipient in recipients:
            try:
                # Personalize content if template variables provided
                personalized_subject = subject
                personalized_body = body
                personalized_html_body = html_body
                
                if template_variables:
                    # Replace common variables
                    variables = {
                        'name': recipient.get('name', ''),
                        'email': recipient.get('email', ''),
                        **template_variables
                    }
                    
                    for key, value in variables.items():
                        placeholder = f'{{{{{key}}}}}'
                        personalized_subject = personalized_subject.replace(placeholder, str(value))
                        personalized_body = personalized_body.replace(placeholder, str(value))
                        if personalized_html_body:
                            personalized_html_body = personalized_html_body.replace(placeholder, str(value))
                
                # Send email
                success = self.send_email(
                    recipient['email'],
                    personalized_subject,
                    personalized_body,
                    personalized_html_body
                )
                
                if success:
                    results['sent'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f"Failed to send to {recipient['email']}")
                    
            except Exception as e:
                results['failed'] += 1
                results['errors'].append(f"Error sending to {recipient['email']}: {str(e)}")
        
        return results
    
    def send_escalated_ticket_notification(self, conversation: Dict, ticket: Dict, user_info: Dict) -> bool:
        """Send email notification to admin about an escalated ticket."""
        admin_email = self.config.get('ADMIN_EMAIL')
        if not admin_email:
            self.logger.error("ADMIN_EMAIL not configured in settings, cannot send escalation notification.")
            return False
            
        subject = f"[Ticket Escalado] Nueva Solicitud de Soporte #{ticket['id']}"
        
        # Ensure 'last_message' is available in the conversation dict for the email body
        last_user_message_content = conversation.get('last_message', {}).get('content', 'N/A')
        
        body = f"""
        Hola Equipo de Soporte,
        
        Se ha escalado una nueva solicitud de soporte a un agente humano.
        
        Detalles del Ticket:
        ID del Ticket: {ticket['id']}
        Asunto: {ticket['subject']}
        Prioridad: {ticket['priority']}
        Estado: {ticket['status']}
        Razón de Escalada: {conversation.get('escalation_reason', 'Desconocida')}
        Fecha de Creación: {datetime.fromisoformat(ticket['created_at'].replace('Z', '')).strftime('%Y-%m-%d %H:%M:%S UTC')}
        
        Detalles del Usuario:
        Nombre: {user_info.get('name', 'N/A')}
        Email: {user_info.get('email', 'N/A')}
        
        Detalles de la Conversación:
        ID de Conversación: {conversation['id']}
        Asunto de la Conversación: {conversation['subject']}
        Último mensaje del usuario: "{last_user_message_content}"
        
        Por favor, revisa el ticket en el panel de administración lo antes posible.
        
        Saludos,
        El Equipo de Interactly Support Tool
        """
        
        html_body = f"""
        <html>
        <body>
            <h2>🚨 Ticket Escalado: Nueva Solicitud de Soporte #{ticket['id']} 🚨</h2>
            <p>Hola Equipo de Soporte,</p>
            <p>Se ha escalado una nueva solicitud de soporte a un agente humano.</p>
            
            <h3>Detalles del Ticket:</h3>
            <ul>
                <li><strong>ID del Ticket:</strong> {ticket['id']}</li>
                <li><strong>Asunto:</strong> {ticket['subject']}</li>
                <li><strong>Prioridad:</strong> <span style="color: {'red' if ticket['priority'] == 'high' else 'orange' if ticket['priority'] == 'medium' else 'green'}; font-weight: bold;">{ticket['priority'].capitalize()}</span></li>
                <li><strong>Estado:</strong> <span style="color: {'red' if ticket['status'] == 'open' else 'green'}; font-weight: bold;">{ticket['status'].capitalize()}</span></li>
                <li><strong>Razón de Escalada:</strong> {conversation.get('escalation_reason', 'Desconocida')}</li>
                <li><strong>Fecha de Creación:</strong> {datetime.fromisoformat(ticket['created_at'].replace('Z', '')).strftime('%Y-%m-%d %H:%M:%S UTC')}</li>
            </ul>
            
            <h3>Detalles del Usuario:</h3>
            <ul>
                <li><strong>Nombre:</strong> {user_info.get('name', 'N/A')}</li>
                <li><strong>Email:</strong> {user_info.get('email', 'N/A')}</li>
            </ul>
            
            <h3>Detalles de la Conversación:</h3>
            <ul>
                <li><strong>ID de Conversación:</strong> {conversation['id']}</li>
                <li><strong>Asunto de la Conversación:</strong> {conversation['subject']}</li>
                <li><strong>Último mensaje del usuario:</strong> "{last_user_message_content}"</li>
            </ul>
            
            <p>Por favor, revisa el ticket en el <a href="https://your-admin-panel-url.com/tickets/{ticket['id']}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">panel de administración</a> lo antes posible.</p>
            
            <p>Saludos,<br>El Equipo de Interactly Support Tool</p>
        </body>
        </html>
        """
        
        # NOTE: The above URL "https://your-admin-panel-url.com/tickets/{ticket['id']}" is a placeholder.
        # You MUST replace it with the actual URL to your admin panel's ticket view.

        return self.send_email(admin_email, subject, body, html_body, from_name="Interactly Support Bot")
    
    def validate_email_config(self) -> bool:
        """Validate email configuration"""
        if not self.username or not self.password:
            self.logger.warning("Email credentials not configured")
            return False
        
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            if self.use_tls:
                server.starttls()
            server.login(self.username, self.password)
            server.quit()
            self._validated = True
            return True
        except Exception as e:
            self.logger.error(f"Email configuration validation failed: {str(e)}")
            return False
    
    def is_configured(self) -> bool:
        """Check if email service is configured"""
        return bool(self.username and self.password)
    
    def get_status(self) -> str:
        """Get email service status"""
        if not self.is_configured():
            return 'not_configured'
        if self._validated:
            return 'configured'
        # Try to validate if not already done
        if self.validate_email_config():
            return 'configured'
        return 'error'
