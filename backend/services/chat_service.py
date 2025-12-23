#type: ignore
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import threading
import time
from flask import current_app
import os

class ChatService:
    """Service for handling chat operations with AI-first approach and enhanced satisfaction checks"""
    
    def __init__(self, data_manager, gemini_service=None, ticket_service=None, app=None):
        self.data_manager = data_manager
        self.gemini_service = gemini_service
        self.ticket_service = ticket_service
        self.app = app
        self.active_sessions = {}
        self.typing_users = {}
        self.ai_pending_responses = {}
        self.processing_lock = threading.Lock()
        self.ai_response_lock = threading.Lock()

        self.ai_processing_conversations = set()
        
        # Enhanced AI settings
        self.max_ai_attempts = 5
        self.ai_response_timeout = 15
        self.create_ticket_always = False
        self.escalate_only_on_request = True
        self.satisfaction_check_delay = 5  # REDUCED: Check satisfaction after 5 seconds
        self.min_attempts_before_offer = 1
        
        # FIXED: Updated predefined responses with consistent language
        # self.predefined_responses = {
        #     'spanish': {
        #         'no_teacher_audio': {
        #             'triggers': ['no escucho', 'sin audio', 'problema sonido', 'audio profesor', 'no suena'],
        #             'response': '🔊 ¡Los problemas de audio pueden ser frustrantes! Aquí tienes soluciones rápidas:\n\n• Verifica que el volumen de tu dispositivo esté alto\n• Intenta refrescar la página (F5 o Ctrl+R)\n• Asegúrate de que tu navegador permita acceso al micrófono\n• Prueba con auriculares si tienes disponibles\n\n💡 Si el problema persiste, intenta cambiar a otro navegador o dispositivo.'
        #         },
        #         'class_not_working': {
        #             'triggers': ['no me funciona la clase', 'no puedo entrar', 'no carga', 'clase no funciona'],
        #             'response': '📚 ¡Problemas de acceso a la clase - vamos a solucionarlo rápidamente!\n\n• Limpia la caché y cookies de tu navegador\n• Desactiva las extensiones del navegador temporalmente\n• Prueba en una ventana de incógnito/privada\n• Verifica tu conexión a internet\n\n🔧 ¡Estos pasos deberían resolver la mayoría de problemas de acceso!'
        #         },
        #         'payment_issues': {
        #             'triggers': ['pago', 'facturación', 'cobro', 'reembolso', 'factura', 'recibo'],
        #             'response': '💳 Entiendo que las cuestiones de pago son importantes. Para problemas de facturación y pagos, te conectaré directamente con nuestro especialista en facturación que puede acceder a tu cuenta de forma segura.'
        #         },
        #         'schedule_issues': {
        #             'triggers': ['horario', 'reserva', 'cita', 'hora', 'calendario', 'reprogramar'],
        #             'response': '📅 ¡Preguntas sobre horarios y reservas - puedo ayudarte con eso!\n\n• Puedes reprogramar clases hasta 2 horas antes del inicio\n• Revisa tu panel para ver horarios disponibles\n• Las zonas horarias se ajustan automáticamente a tu ubicación\n\n🕐 ¿Necesitas hacer cambios a una reserva existente? ¡Usa la opción de reprogramar en tu panel!'
        #         },
        #         'technical_general': {
        #             'triggers': ['técnico', 'error', 'fallo', 'no funciona', 'problema'],
        #             'response': '🔧 ¡Los problemas técnicos ocurren - vamos a solucionarlo!\n\n• Intenta refrescar la página primero\n• Limpia la caché de tu navegador\n• Verifica si otros sitios web funcionan normalmente\n• Prueba con un navegador diferente\n\n💻 ¡Estos pasos básicos resuelven la mayoría de problemas técnicos!'
        #         }
        #     },
        #     'english': {
        #         'no_teacher_audio': {
        #             'triggers': ['cant hear', 'no audio', 'sound problem', 'teacher audio', 'no sound'],
        #             'response': '🔊 Audio issues can be frustrating! Here are quick solutions:\n\n• Check your device volume is turned up\n• Try refreshing the page (F5 or Ctrl+R)\n• Make sure your browser allows microphone access\n• Try with headphones if available\n\n💡 If the issue persists, try switching to a different browser or device.'
        #         },
        #         'class_not_working': {
        #             'triggers': ['class not working', 'cant join class', 'wont load'],
        #             'response': '📚 Class access issues - let\'s fix this quickly!\n\n• Clear your browser cache and cookies\n• Disable browser extensions temporarily\n• Try an incognito/private browsing window\n• Check your internet connection\n\n🔧 These steps should resolve most access issues!'
        #         },
        #         'payment_issues': {
        #             'triggers': ['payment', 'billing', 'charge', 'refund', 'invoice', 'receipt'],
        #             'response': '💳 I understand payment concerns are important. For billing and payment issues, I\'ll connect you directly with our billing specialist who can access your account securely.'
        #         },
        #         'schedule_issues': {
        #             'triggers': ['schedule', 'booking', 'appointment', 'time', 'calendar', 'reschedule'],
        #             'response': '📅 Schedule and booking questions - I can help with that!\n\n• You can reschedule classes up to 2 hours before start time\n• Check your dashboard for available time slots\n• Time zones are automatically adjusted to your location\n\n🕐 Need to make changes to an existing booking? Use the reschedule option in your dashboard!'
        #         },
        #         'technical_general': {
        #             'triggers': ['technical', 'bug', 'error', 'not working', 'problem', 'issue'],
        #             'response': '🔧 Technical issues happen - let\'s get this sorted!\n\n• Try refreshing the page first\n• Clear your browser cache\n• Check if other websites work normally\n• Try a different browser\n\n💻 These basic steps resolve most technical issues!'
        #         }
        #     }
        # }
        self.predefined_responses = {
            'spanish': {
                'no_teacher_audio': {
                    'triggers': ['no escucho', 'sin audio', 'problema sonido', 'audio profesor', 'no suena'],
                    'response': '🔊 ¡Los problemas de audio pueden ser frustrantes! Aquí tienes soluciones rápidas:\n\n• Verifica que el volumen de tu dispositivo esté alto\n• Intenta refrescar la página (F5 o Ctrl+R)\n• Asegúrate de que tu navegador permita acceso al micrófono\n• Prueba con auriculares si tienes disponibles\n\n💡 Si el problema persiste, intenta cambiar a otro navegador o dispositivo.'
                },
                'class_not_working': {
                    'triggers': ['no me funciona la clase', 'no puedo entrar', 'no carga', 'clase no funciona'],
                    'response': '📚 ¡Problemas de acceso a la clase - vamos a solucionarlo rápidamente!\n\n• Limpia la caché y cookies de tu navegador\n• Desactiva las extensiones del navegador temporalmente\n• Prueba en una ventana de incógnito/privada\n• Verifica tu conexión a internet\n\n🔧 ¡Estos pasos deberían resolver la mayoría de problemas de acceso!'
                },
                'payment_issues': {
                    'triggers': ['pago', 'facturación', 'cobro', 'reembolso', 'factura', 'recibo'],
                    'response': '💳 Entiendo que las cuestiones de pago son importantes. Para problemas de facturación y pagos, te conectaré directamente con nuestro especialista en facturación que puede acceder a tu cuenta de forma segura.'
                },
                'schedule_issues': {
                    'triggers': ['horario', 'reserva', 'cita', 'hora', 'calendario', 'reprogramar'],
                    'response': '📅 ¡Preguntas sobre horarios y reservas - puedo ayudarte con eso!\n\n• Puedes reprogramar clases hasta 2 horas antes del inicio\n• Revisa tu panel para ver horarios disponibles\n• Las zonas horarias se ajustan automáticamente a tu ubicación\n\n🕐 ¿Necesitas hacer cambios a una reserva existente? ¡Usa la opción de reprogramar en tu panel!'
                },
                'technical_general': {
                    'triggers': ['técnico', 'error', 'fallo', 'no funciona', 'problema'],
                    'response': '🔧 ¡Los problemas técnicos ocurren - vamos a solucionarlo!\n\n• Intenta refrescar la página primero\n• Limpia la caché de tu navegador\n• Verifica si otros sitios web funcionan normalmente\n• Prueba con un navegador diferente\n\n💻 ¡Estos pasos básicos resuelven la mayoría de problemas técnicos!'
                }
            },
            'english': {
                'no_teacher_audio': {
                    'triggers': ['cant hear', 'no audio', 'sound problem', 'teacher audio', 'no sound'],
                    'response': '🔊 Audio issues can be frustrating! Here are quick solutions:\n\n• Check your device volume is turned up\n• Try refreshing the page (F5 or Ctrl+R)\n• Make sure your browser allows microphone access\n• Try with headphones if available\n\n💡 If the issue persists, try switching to a different browser or device.'
                },
                'class_not_working': {
                    'triggers': ['class not working', 'cant join class', 'wont load'],
                    'response': '📚 Class access issues - let\'s fix this quickly!\n\n• Clear your browser cache and cookies\n• Disable browser extensions temporarily\n• Try an incognito/private browsing window\n• Check your internet connection\n\n🔧 These steps should resolve most access issues!'
                },
                'payment_issues': {
                    'triggers': ['payment', 'billing', 'charge', 'refund', 'invoice', 'receipt'],
                    'response': '💳 I understand payment concerns are important. For billing and payment issues, I\'ll connect you directly with our billing specialist who can access your account securely.'
                },
                'schedule_issues': {
                    'triggers': ['schedule', 'booking', 'appointment', 'time', 'calendar', 'reschedule'],
                    'response': '📅 Schedule and booking questions - I can help with that!\n\n• You can reschedule classes up to 2 hours before start time\n• Check your dashboard for available time slots\n• Time zones are automatically adjusted to your location\n\n🕐 Need to make changes to an existing booking? Use the reschedule option in your dashboard!'
                },
                'technical_general': {
                    'triggers': ['technical', 'bug', 'error', 'not working', 'problem', 'issue'],
                    'response': '🔧 Technical issues happen - let\'s get this sorted!\n\n• Try refreshing the page first\n• Clear your browser cache\n• Check if other websites work normally\n• Try a different browser\n\n💻 These basic steps resolve most technical issues!'
                }
            }
        }
    
    def start_chat_session(self, user_id: str, initial_message: str, subject: str, language: str = 'spanish', admin_id: str = None) -> Dict:
        """Start a new chat session for both users and admins."""
        try:
            with self.processing_lock:
                # FIXED: Use Gemini's language detection instead of passed language
                detected_language = 'spanish'  # Default to Spanish
                if self.gemini_service:
                    detected_language = self.gemini_service.detect_language(initial_message)
                    print(f"[CHAT] Language detected from message: {detected_language} (provided: {language})")
                    language = detected_language  # Always use detected language
                    print(f"[CHAT] Using detected language: {language}")
                
                conversation_data = {
                    'subject': subject, 
                    'status': 'open', 
                    'priority': 'medium', 
                    'language': language,
                    'ai_attempts': 0,
                    'escalation_level': 0,
                    'started_at': datetime.utcnow().isoformat() + 'Z',
                    'last_user_interaction': datetime.utcnow().isoformat() + 'Z',
                    'ai_first_approach': True,
                    'last_ai_help_offer': None,
                    'last_satisfaction_check': None,
                    'satisfaction_responses': [],
                    'auto_resolved': False
                }
                
                # CHANGE 1: If admin starts, set admin_id and status to 'assigned', AI will not respond initially.
                if admin_id:
                    conversation_data['admin_id'] = admin_id
                    conversation_data['status'] = 'assigned' 
                    print(f"[CHAT] Admin {admin_id} starting chat, setting status to 'assigned'")

                conversation = self.data_manager.create_conversation(user_id, subject, conversation_data)
                
                sender_type = 'admin' if admin_id else 'user'
                sender_id_val = admin_id if admin_id else user_id
                
                message = self.data_manager.add_message(
                    conv_id=conversation['id'], 
                    sender_id=sender_id_val, 
                    sender_type=sender_type, 
                    content=initial_message
                )
                conversation['last_message'] = message
                
                # CHANGE 1: AI should respond only if it's a user chat AND no admin has initiated/been assigned.
                if self.gemini_service and not admin_id:
                    print(f"[CHAT] Starting AI response for user conversation {conversation['id']}")
                    self._handle_ai_interaction(conversation['id'], user_id, initial_message)
                else:
                    print(f"[CHAT] AI will not respond to admin-initiated chat {conversation['id']} or if Gemini is not enabled.")
                
                self.active_sessions[user_id] = {
                    'conversation_id': conversation['id'], 
                    'last_activity': datetime.utcnow().isoformat()
                }
                
                return conversation
                
        except Exception as e:
            print(f"[CHAT] Error starting chat session: {e}")
            # Return a clear error dict instead of a malformed conversation structure
            return {
                'success': False,
                'error': f'Service temporarily unavailable: {str(e)}'
            }

    def send_message(self, sender_id: str, sender_type: str, conversation_id: str, content: str, message_type: str = 'text') -> Dict:
        """Send a message with AI-first response approach and enhanced language detection"""
        try:
            # Prevent AI messages from being processed
            if sender_id == 'ai_assistant':
                return None
            
            # CRITICAL FIX: Get conversation and check status BEFORE allowing any message processing
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                print(f"[CHAT] Conversation {conversation_id} not found")
                raise Exception("Conversation not found")
            
            # CRITICAL FIX: NEVER allow automatic reopening of escalated conversations
            if conversation.get('status') == 'escalated':
                print(f"[CHAT] BLOCKING message - Conversation {conversation_id} is escalated (status: {conversation.get('status')})")
                if sender_type == 'user':
                    raise Exception("Cannot send messages to escalated conversations. Please wait for an agent to respond.")
                elif sender_type == 'admin':
                    print(f"[CHAT] Admin {sender_id} sending message to escalated conversation {conversation_id}")
                    # Allow admin to send message but don't change status automatically
            
            # Add the message to database
            message = self.data_manager.add_message(
                conv_id=conversation_id, 
                sender_id=sender_id, 
                sender_type=sender_type, 
                content=content, 
                message_type=message_type
            )
            
            # Update last user interaction time
            if sender_type == 'user':
                self.data_manager.update_conversation(conversation_id, {
                    'last_user_interaction': datetime.utcnow().isoformat() + 'Z'
                })
            
            # CHANGE: If an admin sends a message to an "open" (AI-handled) conversation,
            # it should immediately become "assigned" to that admin.
            if sender_type == 'admin' and conversation and \
               conversation.get('status') == 'open' and not conversation.get('assigned_admin'):
                
                print(f"[CHAT] Admin {sender_id} replied to unassigned conversation {conversation_id}. Assigning conversation.")
                self.data_manager.update_conversation(conversation_id, {
                    'assigned_admin': sender_id,
                    'status': 'assigned'
                })
                # Refresh the conversation object to reflect the new status and assignment
                conversation = self.data_manager.get_conversation_by_id(conversation_id)
                # Emit status update to frontend
                socketio = current_app.extensions.get('socketio')
                if socketio:
                    socketio.emit('conversation_status_updated', {
                        'conversation_id': conversation_id,
                        'status': 'assigned',
                        'assigned_admin': sender_id,
                        'message': 'Conversation assigned to admin'
                    }, room=f"conversation_{conversation_id}")

            # CRITICAL FIX: If an admin sends a message to an escalated conversation, change status to 'assigned'
            if sender_type == 'admin' and conversation.get('status') == 'escalated':
                print(f"[CHAT] Admin {sender_id} responding to escalated conversation {conversation_id}. Changing status to assigned.")
                self.data_manager.update_conversation(conversation_id, {
                    'assigned_admin': sender_id,
                    'status': 'assigned',
                    'escalation_resolved_at': datetime.utcnow().isoformat() + 'Z'
                })
                # Refresh the conversation object
                conversation = self.data_manager.get_conversation_by_id(conversation_id)
                # Emit status update to frontend
                socketio = current_app.extensions.get('socketio')
                if socketio:
                    socketio.emit('conversation_status_updated', {
                        'conversation_id': conversation_id,
                        'status': 'assigned',
                        'assigned_admin': sender_id,
                        'message': 'Admin has taken over this escalated conversation'
                    }, room=f"conversation_{conversation_id}")

            # FIXED: Auto-detect and update language from user message
            if self.gemini_service and conversation and sender_type == 'user':
                detected_language = self.gemini_service.detect_language(content)
                current_language = conversation.get('language', 'spanish')
                
                if detected_language != current_language:
                    print(f"[CHAT] Language switch detected: {current_language} -> {detected_language}")
                    self.data_manager.update_conversation(conversation_id, {
                        'language': detected_language
                    })
                    conversation['language'] = detected_language
            
            # CRITICAL FIX: Only reopen auto-resolved conversations, NEVER escalated ones
            if conversation and conversation.get('status') == 'resolved' and conversation.get('auto_resolved') and sender_type == 'user':
                print(f"[CHAT] Reopening auto-resolved conversation {conversation_id}")
                self.data_manager.update_conversation(conversation_id, {
                    'status': 'open',
                    'auto_resolved': False,
                    'reopened_at': datetime.utcnow().isoformat() + 'Z'
                })
                conversation['status'] = 'open'
            
            # Emit message via socket.io
            self._emit_message_to_participants(conversation_id, message, sender_type)
            
            # AI should not respond if an admin has taken over or initiated the chat
            # This check now benefits from the `assigned_admin` being set above when admin replies.
            if sender_type == 'user' and self.gemini_service and conversation:
                if conversation.get('admin_id') or conversation.get('assigned_admin'):
                    print(f"[CHAT] Admin is involved in conversation {conversation_id} (admin_id: {conversation.get('admin_id')}, assigned_admin: {conversation.get('assigned_admin')}), AI will not respond to user message.")
                elif conversation.get('status') in ['escalated', 'resolved', 'assigned']:
                    print(f"[CHAT] Conversation {conversation_id} is {conversation.get('status')}, AI will not respond.")
                else:
                    print(f"[CHAT] User message received, triggering AI response for conversation {conversation['id']}")
                    self._handle_ai_interaction(conversation_id, sender_id, content)
            
            return message
            
        except Exception as e:
            print(f"[CHAT] Error sending message: {e}")
            return None
    
    def _handle_ai_interaction(self, conversation_id: str, user_id: str, user_message: str):
        """Enhanced AI interaction with duplicate prevention and proper escalation"""
        try:
            # CRITICAL FIX: Prevent duplicate AI processing for same conversation
            with self.ai_response_lock:
                if conversation_id in self.ai_processing_conversations:
                    print(f"[CHAT] AI is already processing conversation {conversation_id}, skipping duplicate request")
                    return
                self.ai_processing_conversations.add(conversation_id)
            
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                print(f"[CHAT] Conversation {conversation_id} not found")
                self.ai_processing_conversations.discard(conversation_id)
                return
            
            # Check if conversation is already escalated or resolved
            if conversation.get('admin_id') or conversation.get('assigned_admin') or conversation.get('status') in ['escalated', 'resolved']:
                print(f"[CHAT] Admin is involved or conversation is {conversation.get('status')}, AI will not respond to user message in conversation {conversation_id}.")
                self.ai_processing_conversations.discard(conversation_id)
                return
            
            ai_attempts = conversation.get('ai_attempts', 0)
            language = conversation.get('language', 'spanish')  # Default to Spanish
            
            # Quick analysis of user message
            analysis = self._analyze_user_message(user_message, language)
            
            # FIXED: Escalate immediately if user explicitly requests human agent
            if analysis.get('explicit_human_request'):
                print(f"[CHAT] User explicitly requested human agent")
                self._escalate_to_human(conversation_id, "explicit_human_request")
                self.ai_processing_conversations.discard(conversation_id)
                return
            
            print(f"[CHAT] Processing AI response for conversation {conversation_id}")
            
            self.data_manager.update_conversation(conversation_id, {
                'ai_attempts': ai_attempts + 1,
                'last_ai_interaction': datetime.utcnow().isoformat() + 'Z'
            })
            
            response_key = f"{conversation_id}_{user_id}_{int(time.time())}"
            self._schedule_ai_response(conversation_id, user_id, response_key, analysis)
            
        except Exception as e:
            print(f"[CHAT] Error in AI interaction: {e}")
            self.ai_processing_conversations.discard(conversation_id)
            import traceback
            traceback.print_exc()

    def _analyze_user_message(self, message: str, language: str = 'spanish') -> Dict:
        """Enhanced analysis with predefined response detection"""
        try:
            message_lower = message.lower().strip()
            
            # Check for predefined responses first
            predefined_response = self._get_predefined_response(message_lower, language)
            
            # FIXED: More specific human agent requests
            explicit_human_requests = [
                'human agent', 'real person', 'speak to someone', 'connect me to',
                'talk to human', 'escalate', 'supervisor', 'manager',
                'hablar con humano', 'agente real', 'persona real', 
                'conectar con', 'supervisor', 'gerente',
                'i want to talk to a person', 'i need human help',
                'quiero hablar con una persona', 'necesito ayuda humana',
                'transfer to human', 'get a human', 'human support',
                'transferir a humano', 'conseguir un humano', 'soporte humano',
                'can i speak to someone', 'puedo hablar con alguien',
                'i need to speak to a representative', 'necesito hablar con un representante',
                'connect me with a human', 'conectarme con un humano',
                'i want a real person', 'quiero una persona real',
                'get me a human agent', 'consigueme un agente humano',
                'transfer me to support', 'transferirme a soporte',
                'i need human assistance', 'necesito asistencia humana'
            ]
            
            explicit_human_request = any(phrase in message_lower for phrase in explicit_human_requests)
            
            # Check for simple greetings
            simple_greetings = ['hi', 'hello', 'hey', 'hola', 'buenos dias', 'buenas tardes', 'good morning', 'good afternoon']
            is_simple_greeting = any(greeting == message_lower for greeting in simple_greetings)
            
            return {
                'explicit_human_request': explicit_human_request,
                'user_frustrated': False,
                'is_simple_greeting': is_simple_greeting,
                'has_technical_issue': False,
                'should_escalate': explicit_human_request,
                'can_handle_with_ai': not explicit_human_request,
                'predefined_response': predefined_response,
                'language': language
            }
            
        except Exception as e:
            print(f"[CHAT] Error analyzing message: {e}")
            return {
                'explicit_human_request': False,
                'user_frustrated': False,
                'is_simple_greeting': True,
                'has_technical_issue': False,
                'should_escalate': False,
                'can_handle_with_ai': True,
                'predefined_response': None,
                'language': language
            }
    
    def _get_predefined_response(self, message_lower: str, language: str) -> Optional[str]:
        """Get predefined response with exact matching for your predefined questions"""
        try:
            # FIXED: Updated predefined questions to match frontend
            predefined_questions = {
                'spanish': {
                    "no escucho bien al profesor, ¿qué hago?": "no_teacher_audio",
                    "no puedo acceder a mi clase, ¿cómo soluciono esto?": "class_not_working", 
                    "¿necesito cambiar el horario de mi clase?": "schedule_issues",
                    "tengo una duda sobre mi pago o créditos": "payment_issues",
                    "¿cómo puedo ver mi progreso y estadísticas?": "technical_general",
                    "olvidé mi contraseña, ¿cómo la recupero?": "technical_general"
                },
                'english': {
                    "i can't hear the teacher clearly, what should i do?": "no_teacher_audio",
                    "i'm having trouble accessing my class, how can i fix it?": "class_not_working",
                    "i need to reschedule my class, how does that work?": "schedule_issues", 
                    "i have a question about my payment or credits.": "payment_issues",
                    "how can i check my learning progress and stats?": "technical_general",
                    "i forgot my password, how can i reset it?": "technical_general"
                }
            }
            
            responses = self.predefined_responses.get(language, self.predefined_responses['spanish'])
            questions = predefined_questions.get(language, predefined_questions['spanish'])
            
            # First, try exact matching
            for question, response_key in questions.items():
                if question.lower() in message_lower and response_key in responses:
                    print(f"[CHAT] Exact match found for predefined question: {response_key}")
                    return responses[response_key]['response']
            
            # Then try keyword matching as fallback
            keyword_mappings = {
                'spanish': {
                    'pago': 'payment_issues',
                    'créditos': 'payment_issues',
                    'credito': 'payment_issues',
                    'reprogramar': 'schedule_issues',
                    'horario': 'schedule_issues',
                    'reserva': 'schedule_issues',
                    'clase': 'schedule_issues',
                    'audio': 'no_teacher_audio', 
                    'escucho': 'no_teacher_audio',
                    'sonido': 'no_teacher_audio',
                    'acceder': 'class_not_working',
                    'contraseña': 'technical_general',
                    'progreso': 'technical_general'
                },
                'english': {
                    'payment': 'payment_issues',
                    'billing': 'payment_issues',
                    'credits': 'payment_issues',
                    'credit': 'payment_issues',
                    'reschedule': 'schedule_issues',
                    'schedule': 'schedule_issues', 
                    'booking': 'schedule_issues',
                    'class': 'schedule_issues',
                    'audio': 'no_teacher_audio',
                    'hear': 'no_teacher_audio',
                    'sound': 'no_teacher_audio',
                    'access': 'class_not_working',
                    'login': 'technical_general',
                    'password': 'technical_general',
                    'progress': 'technical_general'
                }
            }
            
            mappings = keyword_mappings.get(language, keyword_mappings['spanish'])
            
            for keyword, response_key in mappings.items():
                if keyword in message_lower and response_key in responses:
                    print(f"[CHAT] Keyword match found: '{keyword}' -> {response_key}")
                    return responses[response_key]['response']
            
            return None
            
        except Exception as e:
            print(f"[CHAT] Error getting predefined response: {e}")
            return None
    
    def _escalate_to_human(self, conversation_id: str, reason: str):
        """Escalate conversation to human agent - ONLY when explicitly requested or AI fails"""
        try:
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                print(f"[CHAT] Cannot escalate - conversation {conversation_id} not found")
                return
            
            # Avoid re-escalating if already escalated
            if conversation.get('status') == 'escalated':
                print(f"[CHAT] Conversation {conversation_id} is already escalated.")
                return
            
            print(f"[CHAT] Escalating conversation {conversation_id} - Current status: {conversation.get('status')}")
            
            # Update conversation status
            update_success = self.data_manager.update_conversation(conversation_id, {
                'status': 'escalated',
                'escalated_at': datetime.utcnow().isoformat() + 'Z',
                'escalation_reason': reason,
                'auto_resolved': False
            })
            
            if not update_success:
                print(f"[CHAT] FAILED to update conversation {conversation_id} status to escalated")
                return
            
            print(f"[CHAT] Successfully escalated conversation {conversation_id}")
            
            # Create ticket since user explicitly requested human help or AI failed
            ticket = None
            if self.ticket_service:
                result = self.ticket_service.create_ticket_from_conversation(conversation_id, reason)
                if result.get('success'):
                    ticket = result.get('ticket')
                    conversation_for_email = self.data_manager.get_conversation_by_id(conversation_id)
                    
                    ticket_update_success = self.data_manager.update_ticket(ticket['id'], {
                        'status': 'open',
                        'priority': 'high',
                        'escalation_reason': reason,
                        'escalated_at': datetime.utcnow().isoformat() + 'Z'
                    })
                    print(f"[CHAT] Ticket {ticket['id']} created and updated (success: {ticket_update_success})")
            
            # FIXED: Send escalation message - AI will NOT respond after this
            self._send_escalation_message(conversation_id, reason)
            
            # Notify admins via Socket.IO
            self._notify_admins_escalation(conversation_id, reason)

            # Email notification for escalated tickets
            if self.app and hasattr(self.app, 'email_service') and self.app.email_service and ticket:
                user_info = self.data_manager.get_user_by_id(conversation['user_id'])
                if user_info and conversation_for_email:
                    try:
                        messages = self.data_manager.get_conversation_messages(conversation_id)
                        last_user_message = next((m for m in reversed(messages) if m.get('sender_type') == 'user'), None)
                        if last_user_message:
                            conversation_for_email['last_message'] = last_user_message
                        
                        self.app.email_service.send_escalated_ticket_notification(conversation_for_email, ticket, user_info)
                        print(f"[CHAT] Email notification sent for escalated ticket {ticket['id']}")
                    except Exception as email_e:
                        print(f"[CHAT] Error sending email notification for escalated ticket: {email_e}")
                else:
                    print(f"[CHAT] User info or conversation details not found for conversation {conversation_id}, cannot send email notification.")
            elif not ticket:
                print(f"[CHAT] No ticket created, skipping email notification.")
            else:
                print(f"[CHAT] Email service not available, skipping email notification.")
            
        except Exception as e:
            print(f"[CHAT] Error escalating to human: {e}")
            import traceback
            traceback.print_exc()

    def _send_escalation_message(self, conversation_id: str, reason: str):
        """Send escalation message - AI STOPS responding after this"""
        try:
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                return
            
            user_language = conversation.get('language', 'spanish')
            
            # FIXED: Use the escalation message from Gemini service
            message = self.gemini_service._get_concise_fallback_response(user_language)
                
            self._send_ai_message(conversation_id, message)
            
        except Exception as e:
            print(f"[CHAT] Error sending escalation message: {e}")
    
    def _notify_admins_escalation(self, conversation_id: str, reason: str):
        """Notify admins about escalation"""
        try:
            socketio = current_app.extensions.get('socketio')
            if socketio:
                socketio.emit('conversation_escalated', {
                    'conversation_id': conversation_id,
                    'reason': reason,
                    'message': f"User requested human agent - Reason: {reason}"
                }, room="admins")
                
                socketio.emit('conversation_status_updated', {
                    'conversation_id': conversation_id,
                    'reason': reason,
                    'status': 'escalated',
                    'message': f"Connected to human agent as requested"
                }, room=f"conversation_{conversation_id}")
                
        except Exception as e:
            print(f"[CHAT] Error notifying escalation: {e}")

    def _schedule_ai_response(self, conversation_id: str, user_id: str, response_key: str, analysis: Dict):
        """Schedule AI response"""
        with self.ai_response_lock:
            self.ai_pending_responses[conversation_id] = {
                'response_key': response_key, 
                'timestamp': datetime.utcnow(),
                'user_id': user_id,
                'analysis': analysis
            }
        
        thread = threading.Thread(
            target=self._generate_ai_response_async, 
            args=(conversation_id, user_id, analysis),
            daemon=True
        )
        thread.start()

    def _generate_ai_response_async(self, conversation_id: str, user_id: str, analysis: Dict):
        """Generate AI response with predefined response bypass and proper escalation"""
        try:
            with self.app.app_context():
                print(f"[AI] Generating response for conversation {conversation_id}")
                
                # Check if conversation still exists
                conversation = self.data_manager.get_conversation_by_id(conversation_id)
                if not conversation:
                    self.ai_processing_conversations.discard(conversation_id)
                    return
                
                # Check if admin has taken over
                if conversation.get('admin_id') or conversation.get('assigned_admin') or conversation.get('status') in ['escalated', 'resolved', 'assigned']:
                    print(f"[AI] Admin is involved or conversation is {conversation.get('status')}, AI will not send response")
                    self.ai_processing_conversations.discard(conversation_id)
                    return

                # CRITICAL FIX: Handle predefined responses FIRST, bypass Gemini entirely
                predefined_response = analysis.get('predefined_response')
                if predefined_response and predefined_response.strip():
                    print(f"[AI] Using predefined response directly, bypassing Gemini AI")
                    
                    # Show typing indicator
                    self._show_typing_indicator(conversation_id, user_id)
                    time.sleep(1.5)  # Simulate realistic typing time
                    self._hide_typing_indicator(conversation_id, user_id)
                    
                    # Send predefined response directly
                    self._send_ai_message(conversation_id, predefined_response)
                    
                    # Schedule satisfaction check for predefined responses
                    language = analysis.get('language', 'spanish')
                    self._schedule_satisfaction_check(conversation_id, user_id, language)
                    
                    print(f"[AI] Predefined response sent successfully for conversation {conversation_id}")
                    return  # Exit early - don't call Gemini at all
                
                # Only proceed with Gemini AI if no predefined response was found
                print(f"[AI] No predefined response found, proceeding with Gemini AI")
                
                # Get messages for context
                messages = self.data_manager.get_conversation_messages(conversation_id)
                if not messages:
                    self._hide_typing_indicator(conversation_id, user_id)
                    self.ai_processing_conversations.discard(conversation_id)
                    return
                
                # Get the last user message
                last_user_message = None
                for msg in reversed(messages):
                    if msg['sender_type'] == 'user':
                        last_user_message = msg
                        break
                
                if not last_user_message:
                    self._hide_typing_indicator(conversation_id, user_id)
                    self.ai_processing_conversations.discard(conversation_id)
                    return
                
                # Show typing indicator for Gemini processing
                self._show_typing_indicator(conversation_id, user_id)
                time.sleep(0.5)
                
                # Extract file content from message attachments
                file_content = self._extract_file_content_from_message(last_user_message)
                has_file_content = bool(file_content and file_content.strip())
                
                # Generate appropriate response using Gemini
                user = self.data_manager.get_user_by_id(user_id)
                language = conversation.get('language', 'spanish')  # Default to Spanish
                
                print(f"[AI] Calling Gemini AI for conversation language: {language}")
                print(f"[AI] User message: {last_user_message['content'][:100]}...")
                
                ai_response = None
                ai_error = None

                def ai_response_thread_target():
                    nonlocal ai_response, ai_error
                    try:
                        conversation_context = self._format_conversation_for_ai(messages)
                        ai_response = self.gemini_service.generate_response(
                            last_user_message['content'], 
                            conversation_context, 
                            user,
                            file_content=file_content,
                            user_language=language,
                            analysis=analysis
                        )
                    except Exception as e:
                        ai_error = e
                
                ai_thread = threading.Thread(target=ai_response_thread_target)
                ai_thread.daemon = True
                ai_thread.start()
                ai_thread.join(timeout=self.ai_response_timeout)
                
                # Handle Gemini AI response or fallback
                if ai_thread.is_alive() or ai_error or not (ai_response and ai_response.strip()):
                    print(f"[AI] Gemini AI failed, escalating to human")
                    # FIXED: Don't send fallback AI message, just escalate directly
                    self._hide_typing_indicator(conversation_id, user_id)
                    self._escalate_to_human(conversation_id, "ai_failed_to_respond")
                    return
                
                # Hide typing indicator
                self._hide_typing_indicator(conversation_id, user_id)
                
                # Check for satisfaction trigger
                should_trigger_satisfaction = False
                if ai_response and "__TRIGGER_SATISFACTION_CHECK__" in ai_response:
                    should_trigger_satisfaction = True
                    ai_response = ai_response.replace("__TRIGGER_SATISFACTION_CHECK__", "").strip()
                
                # Send response
                if ai_response and ai_response.strip():
                    print(f"[AI] Sending Gemini response: {ai_response[:100]}...")
                    self._send_ai_message(conversation_id, ai_response)
                    
                    if should_trigger_satisfaction:
                        self._schedule_satisfaction_check(conversation_id, user_id, language)
                        
        except Exception as e:
            print(f"[AI] Error generating response: {e}")
            self._hide_typing_indicator(conversation_id, user_id)
            
            # FIXED: Don't send fallback message, just escalate
            language = analysis.get('language', 'spanish')
            self._escalate_to_human(conversation_id, "ai_system_failure")

        finally:
            # Always clean up
            self.ai_processing_conversations.discard(conversation_id)
            
            with self.ai_response_lock:
                if conversation_id in self.ai_pending_responses:
                    del self.ai_pending_responses[conversation_id]

    def _extract_file_content_from_message(self, message: Dict) -> Optional[str]:
        """Extract file content from message attachments"""
        try:
            attachments = message.get('attachments', [])
            if not attachments:
                return None
            
            # Get file processing service
            file_processor = getattr(self.app, 'file_processing_service', None)
            if not file_processor:
                return None
            
            file_contents = []
            
            for attachment in attachments:
                try:
                    # Get file path
                    filename = attachment.get('stored_name') or attachment.get('filename')
                    if not filename:
                        continue
                    
                    upload_path = os.path.join(self.app.root_path, 'uploads')
                    file_path = os.path.join(upload_path, filename)
                    
                    if not os.path.exists(file_path):
                        continue
                    
                    # Process file
                    file_metadata = {
                        'original_name': attachment.get('original_name', filename),
                        'filename': filename,
                        'category': attachment.get('category', 'unknown'),
                        'extension': attachment.get('extension', ''),
                        'mime_type': attachment.get('mime_type', '')
                    }
                    
                    result = file_processor.process_file(file_path, file_metadata)
                    
                    if result.get('success'):
                        content = result.get('content', '')
                        if content.strip():
                            file_info = f"File: {attachment.get('original_name', filename)}\n"
                            file_info += f"Type: {result.get('file_type', 'unknown')}\n"
                            file_info += f"Content:\n{content}\n"
                            file_contents.append(file_info)
                    
                except Exception as e:
                    print(f"[AI] Error processing attachment: {e}")
                    continue
            
            return "\n\n".join(file_contents) if file_contents else None
            
        except Exception as e:
            print(f"[AI] Error extracting file content: {e}")
            return None

    def _schedule_satisfaction_check(self, conversation_id: str, user_id: str, language: str):
        """ENHANCED: Schedule satisfaction check after AI response"""
        def satisfaction_check():
            try:
                time.sleep(self.satisfaction_check_delay)
                
                conversation = self.data_manager.get_conversation_by_id(conversation_id)
                if not conversation or conversation.get('status') in ['escalated', 'resolved', 'assigned']:
                    return
                
                # Check if user responded recently (don't interrupt active conversation)
                messages = self.data_manager.get_conversation_messages(conversation_id)
                recent_user_messages = [
                    msg for msg in messages 
                    if msg['sender_type'] == 'user' and 
                    datetime.fromisoformat(msg['created_at'].replace('Z', '')) > 
                    datetime.utcnow() - timedelta(seconds=self.satisfaction_check_delay + 10)
                ]
                
                if recent_user_messages:
                    return  # User is still active, don't send satisfaction check
                
                # Update last satisfaction check time
                self.data_manager.update_conversation(conversation_id, {
                    'last_satisfaction_check': datetime.utcnow().isoformat() + 'Z'
                })
                
                # Send satisfaction check message
                if language == 'spanish':
                    satisfaction_msg = "¿Respondí tu pregunta correctamente? 🤔\n\n**Sí, resuelto** - Perfecto, me alegra haber ayudado\n**Hablar con humano** - Te conectaré con un agente"
                else:
                    satisfaction_msg = "Did I answer your question correctly? 🤔\n\n**Yes, resolved** - Perfect, glad I could help\n**Talk to human** - I'll connect you with an agent"
                
                # Send as special satisfaction check message
                satisfaction_message = self.data_manager.add_message(
                    conv_id=conversation_id,
                    sender_id='ai_assistant',
                    sender_type='admin',
                    content=satisfaction_msg,
                    message_type='satisfaction_check'
                )
                
                # Emit via socket
                socketio = current_app.extensions.get('socketio')
                if socketio:
                    enhanced_message = {**satisfaction_message}
                    enhanced_message['sender'] = {
                        'id': 'ai_assistant', 
                        'name': 'Ari', 
                        'avatar': '/interactly.jpg'
                    }
                    
                    socketio.emit('new_message', enhanced_message, room=f"conversation_{conversation_id}")
                    socketio.emit('satisfaction_check', {
                        'conversation_id': conversation_id,
                        'language': language
                    }, room=f"conversation_{conversation_id}")
                
            except Exception as e:
                print(f"[AI] Error in satisfaction check: {e}")
        
        thread = threading.Thread(target=satisfaction_check, daemon=True)
        thread.start()

    def handle_satisfaction_response(self, conversation_id: str, response: str, user_id: str) -> bool:
        """ENHANCED: Handle satisfaction response from user with auto-resolution"""
        try:
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if not conversation:
                return False
            
            language = conversation.get('language', 'spanish')
            
            # Get existing satisfaction responses
            satisfaction_responses = conversation.get('satisfaction_responses', [])
            satisfaction_responses.append({
                'response': response,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'user_id': user_id
            })
            
            # Update conversation with response
            self.data_manager.update_conversation(conversation_id, {
                'satisfaction_responses': satisfaction_responses
            })
            
            # Handle response
            if response.lower() in ['yes', 'resolved', 'sí', 'si', 'resuelto', 'solved']:
                # Mark as resolved by AI with auto-resolution flag
                self.data_manager.update_conversation(conversation_id, {
                    'status': 'resolved',
                    'resolved_by': 'ai_assistant',
                    'resolved_at': datetime.utcnow().isoformat() + 'Z',
                    'auto_resolved': True
                })
                
                # Send thank you message and disable input
                if language == 'spanish':
                    thanks_msg = "¡Perfecto! Me alegra haber podido ayudarte. Si necesitas algo más, no dudes en escribir un nuevo mensaje. 😊"
                else:
                    thanks_msg = "Perfect! I'm glad I could help you. If you need anything else, don't hesitate to send a new message. 😊"
                
                self._send_ai_message(conversation_id, thanks_msg)
                
                # Emit conversation resolved event
                socketio = current_app.extensions.get('socketio')
                if socketio:
                    socketio.emit('conversation_status_updated', {
                        'conversation_id': conversation_id,
                        'status': 'resolved',
                        'message': 'Conversation resolved by AI',
                        'auto_resolved': True
                    }, room=f"conversation_{conversation_id}")
                
                return True
                
            elif response.lower() in ['no', 'human', 'agent', 'hablar con humano', 'talk to human']:
                # Escalate to human
                self._escalate_to_human(conversation_id, "user_satisfaction_escalation")
                return True
            
            return False
            
        except Exception as e:
            print(f"[CHAT] Error handling satisfaction response: {e}")
            return False

    def _show_typing_indicator(self, conversation_id: str, user_id: str):
        """Show typing indicator"""
        try:
            socketio = current_app.extensions.get('socketio')
            if socketio:
                socketio.emit('admin_typing', {
                    'conversation_id': conversation_id, 
                    'is_typing': True,
                    'admin_id': 'ai_assistant',
                    'admin_name': 'Ari'
                }, room=f"conversation_{conversation_id}")
        except Exception as e:
            print(f"[AI] Error showing typing indicator: {e}")

    def _hide_typing_indicator(self, conversation_id: str, user_id: str):
        """Hide typing indicator"""
        try:
            socketio = current_app.extensions.get('socketio')
            if socketio:
                socketio.emit('admin_typing', {
                    'conversation_id': conversation_id, 
                    'is_typing': False,
                    'admin_id': 'ai_assistant',
                    'admin_name': 'Ari'
                }, room=f"conversation_{conversation_id}")
        except Exception as e:
            print(f"[AI] Error hiding typing indicator: {e}")

    def _send_ai_message(self, conversation_id: str, content: str):
        """Send AI message"""
        try:
            message = self.data_manager.add_message(
                conv_id=conversation_id, 
                sender_id='ai_assistant', 
                sender_type='admin', 
                content=content
            )
            
            socketio = current_app.extensions.get('socketio')
            if socketio:
                enhanced_message = {**message}
                enhanced_message['sender'] = {
                    'id': 'ai_assistant', 
                    'name': 'Ari', 
                    'avatar': '/interactly.jpg'
                }
                
                socketio.emit('new_message', enhanced_message, room=f"conversation_{conversation_id}")
            
            return message
                
        except Exception as e:
            print(f"[AI] Error sending AI message: {e}")
            return None
    
    def _emit_message_to_participants(self, conversation_id: str, message: Dict, sender_type: str):
        """Emit message to all participants"""
        if message.get('sender_id') == 'ai_assistant':
            return
            
        try:
            socketio = current_app.extensions.get('socketio')
            if socketio:
                conversation = self.data_manager.get_conversation_by_id(conversation_id)
                if conversation:
                    enhanced_message = {**message}
                    
                    if sender_type == 'user':
                        user = self.data_manager.get_user_by_id(message['sender_id'])
                        enhanced_message['sender'] = user
                    elif sender_type == 'admin':
                        admin = self.data_manager.get_admin_by_id(message['sender_id'])
                        enhanced_message['sender'] = admin
                    
                    socketio.emit('new_message', enhanced_message, room=f"conversation_{conversation_id}")
                    
        except Exception as e:
            print(f"[CHAT] Error emitting message: {e}")
    
    def _format_conversation_for_ai(self, messages: List[Dict]) -> List[Dict]:
        """Format conversation for AI"""
        formatted = []
        for msg in messages[-6:]:
            formatted.append({
                'content': msg.get('content', ''), 
                'sender_type': msg.get('sender_type')
            })
        return formatted

    def get_predefined_questions(self, language: str = 'spanish') -> List[Dict]:
        """FIXED: Get predefined questions for quick access with Spanish as default"""
        if language == 'spanish':
            return [
                { 'id': 'audio_problem_es', 'question': '🔊 No escucho bien al profesor, ¿qué hago?', 'category': 'technical' },
                { 'id': 'class_access_es', 'question': '📚 No puedo acceder a mi clase, ¿cómo soluciono esto?', 'category': 'technical' },
                { 'id': 'schedule_help_es', 'question': '📅 ¿Necesito cambiar el horario de mi clase?', 'category': 'scheduling' },
                { 'id': 'payment_question_es', 'question': '💳 Tengo una duda sobre mi pago o créditos', 'category': 'billing' },
                { 'id': 'progress_check_es', 'question': '📈 ¿Cómo puedo ver mi progreso y estadísticas?', 'category': 'general' },
                { 'id': 'reset_password_es', 'question': '🔑 Olvidé mi contraseña, ¿cómo la recupero?', 'category': 'account' },
                { 'id': 'contact_human_es', 'question': '🗣️ Quiero hablar con un agente humano directamente', 'category': 'escalation' }
            ]
        else: # English
            return [
                { 'id': 'audio_problem_en', 'question': "🔊 I can't hear the teacher clearly, what should I do?", 'category': 'technical' },
                { 'id': 'class_access_en', 'question': "📚 I'm having trouble accessing my class, how can I fix it?", 'category': 'technical' },
                { 'id': 'schedule_help_en', 'question': '📅 I need to reschedule my class, how does that work?', 'category': 'scheduling' },
                { 'id': 'payment_question_en', 'question': '💳 I have a question about my payment or credits.', 'category': 'billing' },
                { 'id': 'progress_check_en', 'question': '📈 How can I check my learning progress and stats?', 'category': 'general' },
                { 'id': 'reset_password_en', 'question': '🔑 I forgot my password, how can I reset it?', 'category': 'account' },
                { 'id': 'contact_human_en', 'question': '🗣️ I want to speak to a human agent directly.', 'category': 'escalation' }
            ]

    # Additional methods for compatibility...
    def get_user_conversations(self, user_id: str):
        """Get user conversations with ticket info"""
        try:
            conversations = self.data_manager.get_user_conversations(user_id)
            
            for conv in conversations:
                messages = self.data_manager.get_conversation_messages(conv['id'])
                if messages:
                    conv['last_message'] = max(messages, key=lambda x: x['created_at'])
                
                # Add ticket info if exists
                if conv.get('ticket_id'):
                    ticket = self.data_manager.get_ticket_by_id(conv['ticket_id'])
                    conv['ticket'] = ticket
            
            conversations.sort(key=lambda x: x.get('updated_at', x.get('created_at', '')), reverse=True)
            return conversations
            
        except Exception as e:
            print(f"[CHAT] Error getting conversations: {e}")
            return []

    def get_conversation_history(self, conversation_id: str, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get conversation history"""
        try:
            messages = self.data_manager.get_conversation_messages(conversation_id)
            messages.sort(key=lambda x: x['created_at'])
            
            enhanced_messages = []
            for msg in messages:
                enhanced_msg = {**msg}
                
                if msg['sender_type'] == 'user':
                    user = self.data_manager.get_user_by_id(msg['sender_id'])
                    enhanced_msg['sender'] = user
                elif msg['sender_type'] == 'admin':
                    if msg['sender_id'] == 'ai_assistant':
                        enhanced_msg['sender'] = {
                            'id': 'ai_assistant', 
                            'name': 'Ari', 
                            'avatar': '/interactly.jpg'
                        }
                    else:
                        admin = self.data_manager.get_admin_by_id(msg['sender_id'])
                        enhanced_msg['sender'] = admin
                
                enhanced_messages.append(enhanced_msg)
            
            start = offset
            end = offset + limit
            return enhanced_messages[start:end]
            
        except Exception as e:
            print(f"[CHAT] Error getting conversation history: {e}")
            return []

    def assign_conversation_to_admin(self, conversation_id: str, admin_id: str) -> bool:
        """Assign conversation to admin"""
        try:
            self.data_manager.update_conversation(conversation_id, {
                'assigned_admin': admin_id,
                'status': 'assigned'
            })
            return True
        except Exception as e:
            print(f"[CHAT] Error assigning conversation: {e}")
            return False

    def update_conversation_status(self, conversation_id: str, status: str) -> bool:
        """Update conversation status"""
        try:
            update_data = {'status': status}
            if status == 'resolved':
                update_data['auto_resolved'] = False  # Manual resolution
            self.data_manager.update_conversation(conversation_id, update_data)
            return True
        except Exception as e:
            print(f"[CHAT] Error updating conversation status: {e}")
            return False

    def mark_conversation_resolved_on_close(self, conversation_id: str):
        """Mark a conversation as resolved when a user logs out or closes a session."""
        try:
            conversation = self.data_manager.get_conversation_by_id(conversation_id)
            if conversation and conversation.get('status') in ['open', 'assigned']:
                self.data_manager.update_conversation(conversation_id, {
                    'status': 'resolved',
                    'resolved_by': 'system_on_logout',
                    'resolved_at': datetime.utcnow().isoformat() + 'Z',
                    'auto_resolved': True # Mark as auto-resolved by system
                })
                print(f"[CHAT] Conversation {conversation_id} auto-resolved on user logout.")
        except Exception as e:
            print(f"[CHAT] Error auto-resolving conversation {conversation_id} on logout: {e}")

    def get_ai_metrics(self) -> Dict:
        """Get AI performance metrics"""
        try:
            conversations = self.data_manager.get_conversations()
            
            total_conversations = len(conversations)
            ai_resolved = len([c for c in conversations if c.get('resolved_by') == 'ai_assistant'])
            escalated_conversations = len([c for c in conversations if c.get('status') == 'escalated'])
            auto_resolved = len([c for c in conversations if c.get('auto_resolved') == True])
            
            ai_success_rate = (ai_resolved / total_conversations * 100) if total_conversations > 0 else 0
            escalation_rate = (escalated_conversations / total_conversations * 100) if total_conversations > 0 else 0
            auto_resolution_rate = (auto_resolved / total_conversations * 100) if total_conversations > 0 else 0
            
            return {
                'total_conversations': total_conversations,
                'ai_resolved': ai_resolved,
                'escalated_conversations': escalated_conversations,
                'auto_resolved': auto_resolved,
                'ai_success_rate': round(ai_success_rate, 2),
                'escalation_rate': round(escalation_rate, 2),
                'auto_resolution_rate': round(auto_resolution_rate, 2)
            }
            
        except Exception as e:
            print(f"[CHAT] Error getting AI metrics: {e}")
            return {
                'total_conversations': 0,
                'ai_resolved': 0,
                'escalated_conversations': 0,
                'auto_resolved': 0,
                'ai_success_rate': 0,
                'escalation_rate': 0,
                'auto_resolution_rate': 0
            }