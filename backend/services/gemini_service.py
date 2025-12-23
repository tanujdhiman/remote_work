#type: ignore
import google.generativeai as genai
from typing import Dict, List, Optional
import json
import os
import re
import traceback
from datetime import datetime
import requests
import time

class GeminiService:
    """Service for integrating with Google's Gemini AI with enhanced language consistency"""
    
    def __init__(self, api_key: str, model: str):
        """Initialize Gemini service with API key"""
        if not api_key:
            raise ValueError("Gemini API key is required")
        self.api_key = api_key
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        print(api_key, model)
        
        # Initialize the model
        self.model = genai.GenerativeModel(model)
        
        # Enhanced configuration for concise responses
        self.generation_config = {
            'temperature': 0.3,
            'top_p': 0.7,
            'top_k': 15,
            'max_output_tokens': 150,
        }
        
        # Configuration for file analysis
        self.file_analysis_config = {
            'temperature': 0.2,
            'top_p': 0.7,
            'top_k': 15,
            'max_output_tokens': 250,
        }
        
        # Configuration for intent analysis
        self.intent_config = {
            'temperature': 0.1,
            'top_p': 0.6,
            'top_k': 10,
            'max_output_tokens': 100,
        }
        
        # Wiki knowledge base
        self.wiki_knowledge = self._load_wiki_knowledge()
        
        # Safety settings
        self.safety_settings = [
            {
                "category": "HARM_CATEGORY_HARASSMENT",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
            },
            {
                "category": "HARM_CATEGORY_HATE_SPEECH",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
            },
            {
                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
            },
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
            }
        ]
    
    def _load_wiki_knowledge(self) -> Dict:
        """Load knowledge base from Interactly wiki"""
        return {
            "portal_estudiante": {
                "acceso": "Ingresa con tu email y contraseña. Si olvidaste la contraseña, usa 'Olvidé mi contraseña'.",
                "reservar_clases": "Ve a 'Clases' > 'Reservar Nueva Clase' > selecciona profesor y horario.",
                "cancelar_clases": "Ve a 'Mis Clases' > 'Cancelar'. Debe ser 2+ horas antes.",
                "creditos": "Tus créditos aparecen en el dashboard. Se renuevan según tu plan.",
                "horarios": "Profesores disponibles 24/7. Filtra por zona horaria.",
                "progreso": "Ve a 'Mi Progreso' para estadísticas y áreas de mejora."
            },
            "problemas_comunes": {
                "no_puedo_acceder": "Verifica email/contraseña. Usa 'Recuperar contraseña' o contacta soporte.",
                "clase_no_aparece": "Verifica 'Mis Clases'. Puede tomar unos minutos aparecer.",
                "profesor_no_llego": "Espera 5 min. Si no aparece, reporta para crédito de reembolso.",
                "problemas_audio": "Verifica micrófono/parlantes. Usa Chrome/Firefox.",
                "cambiar_horario": "Cancela clase actual (2+ horas antes) y reserva nueva."
            }
        }
    
    def _get_response_text(self, response) -> str:
        """Safely extract text from Gemini response"""
        try:
            if hasattr(response, 'text') and response.text:
                return response.text
        except ValueError:
            pass
        
        try:
            if hasattr(response, 'parts') and response.parts:
                return ''.join(part.text for part in response.parts if hasattr(part, 'text'))
        except (AttributeError, ValueError):
            pass
        
        try:
            if (hasattr(response, 'candidates') and response.candidates and 
                len(response.candidates) > 0 and 
                hasattr(response.candidates[0], 'content') and
                hasattr(response.candidates[0].content, 'parts')):
                
                parts = response.candidates[0].content.parts
                return ''.join(part.text for part in parts if hasattr(part, 'text'))
        except (AttributeError, ValueError, IndexError):
            pass
        
        return ""
    
    def detect_language_from_conversation(self, conversation_context: List[Dict], current_message: str) -> str:
        """Detect language from conversation context and current message"""
        try:
            # Prioritize current message for language detection
            current_language = self.detect_language(current_message)
            
            # If current message detection is confident, use it
            text_lower = current_message.lower().strip()
            has_clear_english = any(phrase in text_lower for phrase in [
                'how are you', 'thank you', 'hello', 'good morning', 'please help', 'hi', 'hey'
            ])
            has_clear_spanish = any(phrase in text_lower for phrase in [
                'cómo estás', 'gracias', 'hola', 'buenos días', 'ayuda por favor'
            ])
            
            if has_clear_english or has_clear_spanish:
                print(f"[GEMINI] Clear language indicators in current message: {current_language}")
                return current_language
            
            # If current message is ambiguous, check conversation history
            if conversation_context:
                all_text = current_message + " "
                for msg in conversation_context[-3:]:
                    content = msg.get('content', '')
                    all_text += content + " "
                
                context_language = self.detect_language(all_text)
                print(f"[GEMINI] Context-based language detection: {context_language}")
                return context_language
            
            print(f"[GEMINI] Final language decision: {current_language}")
            return current_language
            
        except Exception as e:
            print(f"[GEMINI] Language detection error: {e}")
            return 'spanish'
    
    def detect_language(self, text: str) -> str:
        """Detect language with proper English greeting recognition"""
        try:
            text_lower = text.lower().strip()
            
            print(f"[GEMINI] Analyzing text: '{text}' (length: {len(text_lower)})")
            
            # Handle very short messages first - common greetings
            short_english_greetings = ['hi', 'hey', 'hello', 'sup', 'yo', 'howdy']
            short_spanish_greetings = ['hola', 'ey', 'oye', 'qué tal']
            
            # For very short messages, check exact matches first
            if len(text_lower.split()) <= 2:
                if text_lower in short_english_greetings:
                    print(f"[GEMINI] Short English greeting detected: '{text}'")
                    return 'english'
                elif text_lower in short_spanish_greetings:
                    print(f"[GEMINI] Short Spanish greeting detected: '{text}'")
                    return 'spanish'
                
                # Check for single word matches
                words = text_lower.split()
                if len(words) == 1 and words[0] in short_english_greetings:
                    print(f"[GEMINI] Single English greeting word detected: '{text}'")
                    return 'english'
                elif len(words) == 1 and words[0] in short_spanish_greetings:
                    print(f"[GEMINI] Single Spanish greeting word detected: '{text}'")
                    return 'spanish'
            
            # Check for Spanish characters (strongest indicator)
            spanish_chars = ['ñ', 'á', 'é', 'í', 'ó', 'ú', '¿', '¡']
            has_spanish_chars = any(char in text for char in spanish_chars)
            
            if has_spanish_chars:
                print(f"[GEMINI] Spanish characters detected in: '{text}'")
                return 'spanish'
            
            # Strong language-specific words
            spanish_strong_indicators = [
                'hola', 'cómo', 'qué', 'dónde', 'cuándo', 'por qué', 'gracias',
                'buenos días', 'buenas tardes', 'buenas noches', 'ayuda', 'problema', 
                'necesito', 'clase', 'profesor', 'no puedo', 'español', 'sí', 'también',
                'quiero', 'hacer', 'favor', 'disculpa', 'perdón', 'muchas gracias',
                'está', 'estoy', 'tengo', 'puedo', 'aquí', 'ahí', 'allí',
                'mañana', 'tarde', 'noche', 'bien', 'mal', 'mejor', 'peor'
            ]
            
            english_strong_indicators = [
                'hello', 'how', 'what', 'where', 'when', 'why', 'thanks', 'thank you',
                'good morning', 'good afternoon', 'good evening', 'help', 'problem', 
                'need', 'class', 'teacher', 'cannot', 'can\'t', 'english', 'yes', 'also',
                'want', 'please', 'sorry', 'excuse me', 'you\'re welcome',
                'have', 'make', 'here', 'there', 'tomorrow', 'today', 'yesterday',
                'good', 'bad', 'better', 'worse', 'morning', 'afternoon', 'evening',
                'hi', 'hey'
            ]
            
            # Count strong indicators
            spanish_strong_count = sum(1 for word in spanish_strong_indicators if word in text_lower)
            english_strong_count = sum(1 for word in english_strong_indicators if word in text_lower)
            
            # Check for English-specific patterns
            english_patterns = [
                r"\bI\s+am\b", r"\bI\s+have\b", r"\bI\s+can\b", r"\bI\s+need\b",
                r"\bthis\s+is\b", r"\bthat\s+is\b", r"\bdo\s+you\b", r"\bcan\s+you\b",
                r"\bhow\s+are\s+you\b", r"\bI'm\b", r"\byou're\b", r"\bwe're\b", r"\bthey're\b",
                r"\bhi\b", r"\bhey\b", r"\bhello\b"
            ]
            has_english_patterns = any(re.search(pattern, text, re.IGNORECASE) for pattern in english_patterns)
            
            # Spanish patterns
            spanish_patterns = [
                r"\bestoy\b", r"\btengo\b", r"\bpuedo\b", r"\bnecesito\b",
                r"\besto\s+es\b", r"\beso\s+es\b", r"\b¿puedes\b", r"\b¿tienes\b",
                r"\b¿cómo\s+estás\b", r"\b¿qué\s+tal\b", r"\bhola\b"
            ]
            has_spanish_patterns = any(re.search(pattern, text, re.IGNORECASE) for pattern in spanish_patterns)
            
            # Calculate scores with pattern weighting
            spanish_score = spanish_strong_count + (2 if has_spanish_patterns else 0)
            english_score = english_strong_count + (2 if has_english_patterns else 0)
            
            print(f"[GEMINI] Language detection for '{text}': Spanish={spanish_score}, English={english_score}")
            print(f"[GEMINI] Spanish indicators found: {[word for word in spanish_strong_indicators if word in text_lower]}")
            print(f"[GEMINI] English indicators found: {[word for word in english_strong_indicators if word in text_lower]}")
            
            # Decision logic
            if english_score > spanish_score:
                print(f"[GEMINI] English wins with score {english_score} vs {spanish_score}")
                return 'english'
            elif spanish_score > english_score:
                print(f"[GEMINI] Spanish wins with score {spanish_score} vs {english_score}")
                return 'spanish'
            else:
                print(f"[GEMINI] Scores tied at Spanish={spanish_score}, English={english_score}, analyzing common words")
                
                # Check common words
                common_english = ['the', 'and', 'you', 'are', 'is', 'it', 'to', 'of', 'in', 'for', 'with', 'on', 'at', 'by']
                common_spanish = ['el', 'la', 'de', 'que', 'y', 'es', 'en', 'un', 'se', 'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 'para']
                
                english_common_count = sum(1 for word in common_english if f' {word} ' in f' {text_lower} ')
                spanish_common_count = sum(1 for word in common_spanish if f' {word} ' in f' {text_lower} ')
                
                print(f"[GEMINI] Common word count: English={english_common_count}, Spanish={spanish_common_count}")
                
                if english_common_count > spanish_common_count:
                    print(f"[GEMINI] English wins on common words")
                    return 'english'
                elif spanish_common_count > english_common_count:
                    print(f"[GEMINI] Spanish wins on common words")
                    return 'spanish'
                else:
                    # Final fallback
                    words = text_lower.split()
                    print(f"[GEMINI] Final fallback analysis for {len(words)} words")
                    
                    if len(words) <= 2:
                        # For very short messages, check common English words
                        single_word_english = ['hi', 'hey', 'hello', 'thanks', 'yes', 'no', 'ok', 'okay']
                        if text_lower in single_word_english:
                            print(f"[GEMINI] Recognized as common English word: '{text_lower}'")
                            return 'english'
                        else:
                            print(f"[GEMINI] Defaulting short ambiguous message to Spanish: '{text_lower}'")
                            return 'spanish'
                    else:
                        print(f"[GEMINI] Defaulting longer ambiguous message to English")
                        return 'english'
            
        except Exception as e:
            print(f"[GEMINI] Language detection error: {e}")
            traceback.print_exc()
            return 'spanish'
    
    def generate_response(self, user_message: str, conversation_context: List[Dict] = None, 
                        user_info: Dict = None, file_content: str = None, user_language: str = None, analysis: Dict = None) -> str:
        """Generate response with consistent language and proper escalation"""
        try:
            # Always detect language from the current message and context
            conversation_language = self.detect_language_from_conversation(conversation_context or [], user_message)
            print(f"[GEMINI] Detected language: {conversation_language} for message: {user_message[:50]}...")
            
            should_trigger_satisfaction = self._should_trigger_satisfaction_check(user_message, conversation_context)
            has_file_content = bool(file_content and file_content.strip())
            
            if self._is_simple_greeting(user_message) and not has_file_content:
                return self._generate_greeting_response(user_info, conversation_language)
            
            # Check if user explicitly requested human agent
            if self._user_wants_human_agent(user_message):
                print(f"[GEMINI] User requested human agent, returning escalation message")
                return self._get_concise_fallback_response(conversation_language)
            
            # Use predefined response as context if available
            predefined_response_content = analysis.get('predefined_response') if analysis and analysis.get('predefined_response') else None

            system_prompt = self._build_concise_system_prompt(
                user_info, conversation_language, has_file_content, file_content, predefined_response_content
            )
            
            conversation_history = self._build_minimal_conversation_history(conversation_context, max_messages=2)
            
            # Strict language enforcement
            if conversation_language == 'spanish':
                language_enforcement = "\n\nCRÍTICO: RESPONDE ÚNICAMENTE EN ESPAÑOL. Prohibido usar inglés. Si no sabes la respuesta en español, di que no tienes información suficiente."
            else:
                language_enforcement = "\n\nCRITICAL: RESPOND ONLY IN ENGLISH. Do not use Spanish. If you don't know the answer in English, say you don't have enough information."
            
            full_prompt = f"{system_prompt}{language_enforcement}\n\n{conversation_history}\n\n"
            if has_file_content:
                full_prompt += f"ARCHIVO/FILE: {file_content[:500]}...\n\n"
            full_prompt += f"Usuario/User: {user_message}\n\nRespuesta concisa/Concise response:"

            config = self.file_analysis_config if has_file_content else self.generation_config
            
            # Retry logic
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    response = self.model.generate_content(full_prompt, generation_config=config, safety_settings=self.safety_settings)
                    response_text = self._get_response_text(response)
                    
                    if response_text and response_text.strip() and len(response_text.strip()) > 10:
                        ai_response = self._post_process_response(response_text, conversation_language, has_file_content)
                        
                        # Validate language consistency
                        if self._validate_language_consistency(ai_response, conversation_language):
                            if should_trigger_satisfaction:
                                ai_response += "\n\n__TRIGGER_SATISFACTION_CHECK__"
                            print(f"[GEMINI] Generated response in {conversation_language} ({len(ai_response)} chars): {ai_response[:80]}...")
                            return ai_response
                        else:
                            print(f"[GEMINI] Response failed language validation, using fallback")
                            return self._get_concise_fallback_response(conversation_language)
                    else:
                        print(f"[GEMINI] Attempt {attempt + 1}: Empty or too short response, retrying")
                        full_prompt = full_prompt.replace("Respuesta concisa", f"Respuesta útil (intento {attempt + 2})")
                        full_prompt = full_prompt.replace("Concise response", f"Helpful response (attempt {attempt + 2})")
                        
                except Exception as e:
                    print(f"[GEMINI] Attempt {attempt + 1} failed: {e}")
                    if attempt == max_retries - 1:
                        break
                    time.sleep(0.5)
            
            # Fallback if all attempts failed
            print(f"[GEMINI] All attempts failed, using fallback response")
            return self._get_concise_fallback_response(conversation_language)
                
        except Exception as e:
            print(f"[GEMINI] Error in generate_response: {e}")
            return self._get_concise_fallback_response(user_language or 'spanish')

    def _user_wants_human_agent(self, message: str) -> bool:
        """Check if user explicitly wants human agent"""
        message_lower = message.lower().strip()
        
        human_requests = [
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
        
        return any(request in message_lower for request in human_requests)

    def _validate_language_consistency(self, response: str, expected_language: str) -> bool:
        """Validate that response is in the expected language"""
        try:
            response_lower = response.lower()
            
            if expected_language == 'spanish':
                # Check for English contamination
                english_words = ['the', 'and', 'or', 'but', 'for', 'you', 'your', 'this', 'that', 'with', 'have', 'can', 'will', 'file', 'email', 'please', 'help', 'problem', 'sorry', 'thanks', 'thank you']
                english_count = sum(1 for word in english_words if f' {word} ' in response_lower or response_lower.startswith(f'{word} ') or response_lower.endswith(f' {word}'))
                
                if english_count > 1:
                    print(f"[GEMINI] Too much English contamination in Spanish response: {english_count} words")
                    return False
                    
            elif expected_language == 'english':
                # Check for Spanish contamination  
                spanish_words = ['el', 'la', 'de', 'que', 'y', 'es', 'en', 'un', 'por', 'con', 'tu', 'para', 'hola', 'ayuda', 'problema', 'archivo', 'correo', 'gracias', 'sí', 'no']
                spanish_count = sum(1 for word in spanish_words if f' {word} ' in response_lower or response_lower.startswith(f'{word} ') or response_lower.endswith(f' {word}'))
                
                if spanish_count > 1:
                    print(f"[GEMINI] Too much Spanish contamination in English response: {spanish_count} words")
                    return False
            
            return True
            
        except Exception as e:
            print(f"[GEMINI] Error validating language consistency: {e}")
            return True

    def _should_trigger_satisfaction_check(self, user_message: str, conversation_context: List[Dict] = None) -> bool:
        """Determine if this query should trigger satisfaction check"""
        try:
            message_lower = user_message.lower().strip()
            
            if self._is_simple_greeting(user_message):
                return False
            
            if len(user_message.strip()) < 10:
                return False
            
            # Don't trigger if user wants human agent
            if self._user_wants_human_agent(user_message):
                return False
            
            trigger_indicators = [
                'problem', 'issue', 'error', 'help', 'can\'t', 'cannot', 'not working', 
                'how to', 'how do', 'why', 'what', 'where', 'when', 'trouble',
                'broken', 'fix', 'solve', 'support', 'assistance', 'question',
                'problema', 'error', 'ayuda', 'no puedo', 'no funciona', 'cómo',
                'por qué', 'qué', 'dónde', 'cuándo', 'dificultad', 'roto',
                'arreglar', 'solucionar', 'soporte', 'asistencia', 'pregunta'
            ]
            
            has_help_indicators = any(indicator in message_lower for indicator in trigger_indicators)
            conversation_length = len(conversation_context or [])
            
            return has_help_indicators and conversation_length >= 0
            
        except Exception as e:
            print(f"[GEMINI] Error checking satisfaction trigger: {e}")
            return False
    
    def _build_concise_system_prompt(self, user_info: Dict = None, user_language: str = 'spanish', 
                                   has_file_content: bool = False, file_content: str = '', predefined_response_content: str = None) -> str:
        """Build concise system prompt with strict language rules and context"""
        
        if user_info:
            user_name = user_info.get('name', 'usuario' if user_language == 'spanish' else 'there')
        else:
            user_name = 'usuario' if user_language == 'spanish' else 'there'
        
        if user_language == 'spanish':
            base_prompt = """Eres Ari, asistente de Interactly. RESPONDE ÚNICAMENTE EN ESPAÑOL.
REGLAS: MÁXIMO 2-3 oraciones. Respuestas directas y útiles. Sin introducciones largas. Ve directo al punto.
INTERACTLY: Clases de inglés 1-a-1, portal estudiante, créditos, 24/7.
TONO: Amigable pero eficiente."""
            if has_file_content:
                base_prompt += "\n\nINSTRUCCIÓN: Analiza el contenido del archivo y da 2-3 puntos clave."
            if predefined_response_content:
                base_prompt += f"\n\nCONTEXTO: Una respuesta común para un problema similar es: \"{predefined_response_content}\". Usa esta información para formular tu respuesta de manera natural, pero NO la copies directamente."
        else:
            base_prompt = """You are Ari, an Interactly assistant. RESPOND ONLY IN ENGLISH.
RULES: MAXIMUM 2-3 sentences. Direct and helpful answers. No long introductions. Get straight to the point.
INTERACTLY: 1-on-1 English classes, student portal, credits, 24/7.
TONE: Friendly but efficient."""
            if has_file_content:
                base_prompt += "\n\nINSTRUCTION: Analyze the file content and give 2-3 key points."
            if predefined_response_content:
                base_prompt += f"\n\nCONTEXT: A common response for a similar issue is: \"{predefined_response_content}\". Use this information to formulate your response naturally, but DO NOT copy it directly."
        
        return base_prompt

    def _post_process_response(self, response_text: str, language: str, has_file_content: bool) -> str:
        """Enhanced post-processing with strict language enforcement"""
        ai_response = response_text.strip()
        
        # Remove AI prefixes
        prefixes_to_remove = ["Ari:", "Assistant:", "AI:", "Response:", "Asistente:", "Respuesta concisa:", "Concise response:"]
        for prefix in prefixes_to_remove:
            if ai_response.startswith(prefix):
                ai_response = ai_response[len(prefix):].strip()
        
        sentences = re.split(r'[.!?]+', ai_response)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        max_sentences = 3 if has_file_content else 2
        if len(sentences) > max_sentences:
            sentences = sentences[:max_sentences]
        
        ai_response = '. '.join(sentences)
        if ai_response and not ai_response.endswith(('.', '!', '?')):
            ai_response += '.'
        
        max_chars = 200 if has_file_content else 150
        if len(ai_response) > max_chars:
            truncate_at = ai_response.rfind('.', 0, max_chars-20)
            if truncate_at > 50:
                ai_response = ai_response[:truncate_at + 1]
            else:
                ai_response = ai_response[:max_chars-3] + "..."
        
        return ai_response
    
    def _is_simple_greeting(self, message: str) -> bool:
        """Detect simple greetings"""
        message_lower = message.lower().strip()
        simple_greetings = [
            'hi', 'hello', 'hey', 'hola', 'buenos dias', 'buenas tardes', 
            'good morning', 'good afternoon', 'hi there', 'hello there'
        ]
        
        words = message_lower.split()
        if len(words) <= 3:
            return any(greeting in message_lower for greeting in simple_greetings)
        return False
    
    def _generate_greeting_response(self, user_info: Dict, user_language: str) -> str:
        """Generate ultra-concise greeting in correct language"""
        if user_info:
            user_name = user_info.get('name', 'usuario' if user_language == 'spanish' else 'there')
        else:
            user_name = 'usuario' if user_language == 'spanish' else 'there'
        
        if user_language == 'spanish':
            return f"¡Hola {user_name}! Soy Ari. ¿En qué te ayudo?"
        else:
            return f"Hi {user_name}! I'm Ari. How can I help?"
    
    def _build_minimal_conversation_history(self, conversation_context: List[Dict] = None, max_messages: int = 2) -> str:
        """Build minimal conversation history"""
        if not conversation_context or len(conversation_context) < 2:
            return ""
        
        recent_messages = conversation_context[-max_messages:]
        
        history = "Context:\n"
        for msg in recent_messages:
            sender = "User" if msg.get('sender_type') == 'user' else "Ari"
            content = msg.get('content', '')[:100]
            history += f"{sender}: {content}\n"
        
        return history
    
    def _get_concise_fallback_response(self, user_language: str) -> str:
        """Escalation message - AI will NOT respond after this"""
        if user_language == 'spanish':
            return "Lo siento, no tengo suficiente información para responder a tu pregunta. Te conectaré con un agente de servicio al cliente para resolver tu consulta de inmediato. 👨‍💼"
        else:
            return "I apologize, I don't have enough information to answer your question. I will connect you with a customer service agent to resolve your query immediately. 👨‍💼"
    
    def analyze_message_intent(self, user_message: str, has_file_content: bool = False) -> Dict:
        """Enhanced intent analysis with concise prompts"""
        try:
            user_language = self.detect_language(user_message)
            
            if user_language == 'spanish':
                prompt = f"""Mensaje: "{user_message}"
Archivos: {has_file_content}

JSON respuesta:
{{
    "intent": "saludo|pregunta_simple|problema_tecnico|analisis_archivo",
    "urgency": "baja|media|alta",
    "category": "general|clases|archivos|tecnico",
    "can_resolve_with_ai": true,
    "requires_ticket": false,
    "is_file_analysis": {str(has_file_content).lower()}
}}"""
            else:
                prompt = f"""Message: "{user_message}"
Files: {has_file_content}

JSON response:
{{
    "intent": "greeting|simple_question|technical_issue|file_analysis",
    "urgency": "low|medium|high",
    "category": "general|classes|files|technical",
    "can_resolve_with_ai": true,
    "requires_ticket": false,
    "is_file_analysis": {str(has_file_content).lower()}
}}"""
            
            response = self.model.generate_content(
                prompt,
                generation_config=self.intent_config
            )
            
            response_text = self._get_response_text(response)
            if response_text:
                json_match = re.search(r'\{[^}]*\}', response_text, re.DOTALL)
                if json_match:
                    analysis = json.loads(json_match.group(0))
                    return self._apply_enhanced_ticket_logic(user_message, analysis, has_file_content)
            
            return self._get_fallback_analysis(user_message, has_file_content)
                
        except Exception as e:
            print(f"[GEMINI] Intent analysis error: {e}")
            return self._get_fallback_analysis(user_message, has_file_content)
    
    def _apply_enhanced_ticket_logic(self, message: str, analysis: Dict, has_file_content: bool = False) -> Dict:
        """Apply business logic for ticket creation"""
        message_lower = message.lower()
        
        if has_file_content:
            analysis.update({
                'can_resolve_with_ai': True,
                'requires_ticket': False,
                'intent': 'file_analysis',
                'category': 'files',
                'is_file_analysis': True
            })
            return analysis
        
        simple_greetings = ['hola', 'hello', 'hi', 'buenas', 'hey']
        if any(greeting in message_lower for greeting in simple_greetings) and len(message.split()) <= 3:
            analysis.update({
                'can_resolve_with_ai': True,
                'requires_ticket': False,
                'intent': 'greeting'
            })
            return analysis
        
        # Check if user wants human agent
        if self._user_wants_human_agent(message):
            analysis.update({
                'requires_ticket': True,
                'can_resolve_with_ai': False,
                'urgency': 'high'
            })
        
        return analysis
    
    def _get_fallback_analysis(self, message: str, has_file_content: bool = False) -> Dict:
        """Get fallback analysis"""
        analysis = {
            "intent": "file_analysis" if has_file_content else "simple_question",
            "urgency": "low",
            "category": "files" if has_file_content else "general",
            "can_resolve_with_ai": True,
            "requires_ticket": False,
            "is_file_analysis": has_file_content
        }
        return self._apply_enhanced_ticket_logic(message, analysis, has_file_content)
    
    def generate_ticket_summary(self, messages: List[Dict]) -> str:
        """Generate concise ticket summary"""
        try:
            if not messages:
                return "No messages to summarize."
            
            user_messages = [msg for msg in messages if msg.get('sender_type') == 'user']
            if not user_messages:
                return "No user messages found."
            
            recent_messages = user_messages[-2:]
            conversation_text = ""
            
            for msg in recent_messages:
                content = msg.get('content', '')[:200]
                conversation_text += f"User: {content}\n"
            
            language = self.detect_language(conversation_text)
            
            if language == 'spanish':
                prompt = f"Resume en 1 oración:\n{conversation_text}\nResumen:"
            else:
                prompt = f"Summarize in 1 sentence:\n{conversation_text}\nSummary:"
            
            response = self.model.generate_content(
                prompt,
                generation_config={'temperature': 0.3, 'max_output_tokens': 50}
            )
            
            response_text = self._get_response_text(response)
            return response_text.strip() if response_text else "Unable to generate summary."
            
        except Exception as e:
            print(f"[GEMINI] Summary generation error: {e}")
            return "Error generating summary."
    
    def test_connection(self) -> bool:
        """Test the Gemini API connection"""
        print("[GEMINI] Testing connection...")
        try:
            response = self.model.generate_content(
                "Test. Reply: OK",
                generation_config={'temperature': 0.1, 'max_output_tokens': 5}
            )
            
            response_text = self._get_response_text(response)
            return "OK" in response_text.upper() if response_text else False
            
        except Exception as e:
            print(f"[GEMINI] Connection test failed: {e}")
            return False