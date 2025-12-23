import { useState, useEffect, useRef, useCallback } from 'react';
import { Button, Input, LoadingSpinner, Badge } from './ui';
import useAuth from '../hooks/useAuth';
import api from '../services/api';
import { socket } from '../services/socket';
import Message from './Message';
import TypingIndicator from './TypingIndicator';

const FloatingChat = ({ isAnonymous = false }) => {
  const { user, loading: authLoading } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [currentConversation, setCurrentConversation] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [socketConnected, setSocketConnected] = useState(false);
  const [isStartingNewChat, setIsStartingNewChat] = useState(false);
  const [showPredefinedQuestions, setShowPredefinedQuestions] = useState(false);
  const [predefinedQuestions, setPredefinedQuestions] = useState([]);
  const [showSatisfactionCheck, setShowSatisfactionCheck] = useState(false);
  
  // ENHANCED: Add conversation status tracking
  const [conversationStatus, setConversationStatus] = useState('open');
  const [isInputDisabled, setIsInputDisabled] = useState(false);
  const [disabledReason, setDisabledReason] = useState('');
  
  // File attachment states
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [isUploadingFiles, setIsUploadingFiles] = useState(false);
  const [showFilePreview, setShowFilePreview] = useState(false);
  
  const messagesEndRef = useRef(null);
  const chatInputRef = useRef(null);
  const typingTimeoutRef = useRef(null);
  const fileInputRef = useRef(null);

  // FIXED: Keep English UI text (AI will detect language from messages)
  const messages_text = {
  welcomeTitle: 'Welcome to Interactly Support!',
    welcomeMessage: (name) => `Hi ${name}! How can we help you today?`,
    anonymousWelcome: 'Welcome! How can we help you today?',
    helpTopics: '💡 Ask me anything about:',
    topics: [
      '• Class schedules & bookings',
      '• Technical issues',
      '• Account settings', 
      '• General questions'
    ],
    placeholderWithConv: 'Type your message...',
    placeholderNewConv: 'Start a new conversation...',
    placeholderDisabled: 'Conversation resolved - Start new conversation to continue...',
    placeholderEscalated: 'Human agent will respond soon...',
    connecting: '🔴 Connecting...',
    connected: '🟢 Connected',
    connectionLost: '⚠️ Connection lost. Trying to reconnect...',
    newChat: 'New Chat',
    startingNewChat: 'Starting new conversation...',
    loading: 'Loading...',
    chatId: 'Chat #',
  supportTitle: 'Interactly Support',
  supportSubtitle: "We're here to help!",
    minimize: 'Minimize',
    maximize: 'Maximize', 
    close: 'Close',
    startNewConversation: 'Start New Conversation',
    attachFile: 'Attach File',
    uploadFiles: 'Upload Files',
    removeFile: 'Remove file',
    fileSelected: 'file selected',
    filesSelected: 'files selected',
    maxFileSize: 'Max file size: 10MB',
    allowedFiles: 'Allowed: Images, PDFs, Documents',
    quickQuestions: 'Quick Questions',
    satisfactionYes: 'Yes, resolved',
    satisfactionNo: 'Talk to human',
    satisfactionQuestion: 'Did I answer your question correctly?',
    conversationResolved: 'Issue resolved! Start a new conversation if you need more help.',
    conversationEscalated: 'Connected to human agent. Please wait for their response.',
    restartConversation: 'Start New Conversation'
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
      setUnreadCount(0);
    }
  }, [messages, isOpen]);

  useEffect(() => {
    if (isOpen && chatInputRef.current && !isInputDisabled) {
      chatInputRef.current.focus();
    }
  }, [isOpen, isInputDisabled]);

  // Load predefined questions when component mounts
  useEffect(() => {
    const loadPredefinedQuestions = async () => {
      // Only load for logged-in users who are not anonymous
      if (!user || isAnonymous) return;
      
      try {
        // Backend will provide questions in appropriate language based on detection
        const response = await api.get('/chat/predefined-questions');
        if (response.data.success) {
          setPredefinedQuestions(response.data.questions);
          
          // Show predefined questions if chat is open and no conversation
          if (isOpen && !currentConversation) {
            setShowPredefinedQuestions(true);
          }
        }
      } catch (error) {
        console.error('Failed to load predefined questions:', error);
      }
    };

    loadPredefinedQuestions();
  }, [user, isAnonymous, isOpen, currentConversation]);

  // ENHANCED: Conversation status management
  const updateConversationStatus = useCallback((status, autoResolved = false) => {
    setConversationStatus(status);
    
    if (status === 'resolved') {
      setIsInputDisabled(true);
      if (autoResolved) {
        setDisabledReason(messages_text.conversationResolved);
      } else {
        setDisabledReason(messages_text.conversationResolved);
      }
    } else if (status === 'escalated') {
      setIsInputDisabled(true);
      setDisabledReason(messages_text.conversationEscalated);
    } else {
      setIsInputDisabled(false);
      setDisabledReason('');
    }
  }, [messages_text]);

  // Socket connection management
  useEffect(() => {
    // Only connect socket if user is not anonymous
    if (isAnonymous || authLoading || !user) return;

    const initializeSocket = async () => {
      try {
        console.log('🔌 Initializing socket connection...');
        await socket.connect();
        console.log('✅ Socket connected successfully');
        setSocketConnected(true);
      } catch (error) {
        console.error('❌ Socket connection failed:', error);
        setSocketConnected(false);
        setTimeout(initializeSocket, 3000);
      }
    };

    initializeSocket();

    const handleConnect = () => {
      console.log('✅ Socket connected');
      setSocketConnected(true);
    };

    const handleDisconnect = () => {
      console.log('❌ Socket disconnected');
      setSocketConnected(false);
    };

    const handleConnectError = (error) => {
      console.error('❌ Socket connection error:', error);
      setSocketConnected(false);
    };

    if (socket.socket) {
      socket.socket.on('connect', handleConnect);
      socket.socket.on('disconnect', handleDisconnect);
      socket.socket.on('connect_error', handleConnectError);
    }

    return () => {
      if (socket.socket) {
        socket.socket.off('connect', handleConnect);
        socket.socket.off('disconnect', handleDisconnect);
        socket.socket.off('connect_error', handleConnectError);
      }
    };
  }, [isAnonymous, authLoading, user]);

  // ENHANCED: Message event handlers with conversation status updates
  useEffect(() => {
    // Only set up listeners if socket is connected and user is not anonymous
    if (!socketConnected || isAnonymous || authLoading || !user) return;

    const handleNewMessage = (data) => {
      console.log('📨 Received new message:', data);
      
      // Ensure the message is for the current active conversation
      if (currentConversation && data.conversation_id === currentConversation.id) {
        setMessages(prev => {
          const existingMessage = prev.find(m => m.id === data.id);
          if (existingMessage) {
            console.log('🔍 Message already exists, skipping');
            return prev;
          }
          
          // Filter out temporary optimistic messages, ensuring consistency
          const filteredMessages = prev.filter(m => !m.id.toString().startsWith('temp-'));
          console.log('📬 Adding new message to conversation');
          return [...filteredMessages, data];
        });

        // Increment unread count only if chat is not open
        if (!isOpen) {
          setUnreadCount(prev => prev + 1);
        }
      } else {
        console.log('🔭 Message not for current conversation or no conversation active');
      }
      setIsTyping(false); // Stop typing indicator after any new message
    };

    const handleTyping = (data) => {
      if (currentConversation && data.conversation_id === currentConversation.id) {
        setIsTyping(data.is_typing);
      }
    };

    const handleSatisfactionCheck = (data) => {
      if (currentConversation && data.conversation_id === currentConversation.id) {
        console.log('📋 Received satisfaction check');
        setShowSatisfactionCheck(true);
      }
    };

    const handleConversationStatusUpdate = (data) => {
      if (currentConversation && data.conversation_id === currentConversation.id) {
        console.log('🔄 Conversation status updated:', data);
        updateConversationStatus(data.status, data.auto_resolved);
        
        // Update current conversation object
        setCurrentConversation(prev => ({
          ...prev,
          status: data.status,
          auto_resolved: data.auto_resolved
        }));
      }
    };

    // Register socket listeners
    socket.on('new_message', handleNewMessage);
    socket.on('admin_typing', handleTyping); // Admin typing indicator
    socket.on('satisfaction_check', handleSatisfactionCheck);
    socket.on('conversation_status_updated', handleConversationStatusUpdate);

    // Cleanup function to unregister listeners
    return () => {
      socket.off('new_message', handleNewMessage);
      socket.off('admin_typing', handleTyping);
      socket.off('satisfaction_check', handleSatisfactionCheck);
      socket.off('conversation_status_updated', handleConversationStatusUpdate);
    };
  }, [currentConversation, isOpen, socketConnected, isAnonymous, authLoading, user, updateConversationStatus]);

  const [joinedConversations, setJoinedConversations] = useState(new Set());

  // Modified useEffect
  useEffect(() => {
    if (currentConversation && socketConnected && !isAnonymous && !authLoading && user) {
      // Only join if we haven't already joined this specific conversation
      if (!joinedConversations.has(currentConversation.id)) {
        console.log('🔌 Joining conversation room on conversation change:', currentConversation.id);
        socket.emit('join_conversation', { conversation_id: currentConversation.id });
        
        // Mark this conversation as joined
        setJoinedConversations(prev => new Set(prev.add(currentConversation.id)));
      } else {
        console.log('🔌 Already joined room for conversation:', currentConversation.id);
      }
      
      // Update status based on current conversation
      updateConversationStatus(
        currentConversation.status || 'open', 
        currentConversation.auto_resolved
      );
    }
  }, [currentConversation, socketConnected, isAnonymous, authLoading, user, updateConversationStatus, joinedConversations]);

  // Always start with new conversation on page refresh
  useEffect(() => {
    // Only perform this if a user is logged in (not anonymous) and chat is open
    if (!isAnonymous && isOpen && socketConnected && !authLoading && user) {
      console.log('🆕 Starting fresh chat session in FloatingChat');
      setMessages([]);
      setCurrentConversation(null);
      setIsInputDisabled(false);
      setDisabledReason('');
      setConversationStatus('open');
    }
  }, [isOpen, socketConnected, isAnonymous, authLoading, user]);

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
    }
  }, [messages, isOpen]);

  // File handling functions
  const handleFileSelect = (event) => {
    const files = Array.from(event.target.files);
    const validFiles = files.filter(file => {
      if (file.size > 10 * 1024 * 1024) {
        alert(`File ${file.name} is too large. Maximum size is 10MB.`);
        return false;
      }
      
      const allowedTypes = [
        'image/jpeg', 'image/png', 'image/gif', 'image/webp',
        'application/pdf',
        'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain'
      ];
      
      if (!allowedTypes.includes(file.type)) {
        alert(`File type ${file.type} is not allowed.`);
        return false;
      }
      
      return true;
    });
    
    setSelectedFiles(prev => [...prev, ...validFiles]);
    setShowFilePreview(true);
    
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const removeFile = (index) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
    if (selectedFiles.length === 1) {
      setShowFilePreview(false);
    }
  };

  const uploadFiles = async () => {
    if (selectedFiles.length === 0) return [];
    
    setIsUploadingFiles(true);
    const uploadedFiles = [];
    
    try {
      for (const file of selectedFiles) {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await api.post('/upload', formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        });
        
        if (response.data.success) {
          uploadedFiles.push({
            name: file.name,
            url: response.data.url,
            type: file.type,
            size: file.size
          });
        }
      }
    } catch (error) {
      console.error('Error uploading files:', error);
      alert('Failed to upload some files. Please try again.');
    } finally {
      setIsUploadingFiles(false);
    }
    
    return uploadedFiles;
  };

  const handlePredefinedQuestion = async (question) => {
    setShowPredefinedQuestions(false);
    
    if (!currentConversation) {
      // If there's no chat, start a new conversation with this question
      await startNewConversation(question.question);
    } else {
      // If a chat already exists, populate the input field
      setNewMessage(question.question);
      chatInputRef.current?.focus();
    }
  };

  // ENHANCED: Handle satisfaction response with proper UI updates
  const handleSatisfactionResponse = async (response) => {
    if (!currentConversation) return;
    
    try {
      const apiResponse = await api.post('/chat/satisfaction-response', {
        conversation_id: currentConversation.id,
        response: response
      });
      
      setShowSatisfactionCheck(false);
      
      if (apiResponse.data.success) {
        const { action, conversation_status, auto_resolved } = apiResponse.data;
        
        if (action === 'resolved') {
          // Conversation was resolved
          updateConversationStatus('resolved', auto_resolved);
          setCurrentConversation(prev => ({
            ...prev,
            status: 'resolved',
            auto_resolved: auto_resolved
          }));
        } else if (action === 'escalated') {
          // Conversation was escalated
          updateConversationStatus('escalated');
          setCurrentConversation(prev => ({
            ...prev,
            status: 'escalated'
          }));
        }
      }
      
    } catch (error) {
      console.error('Failed to send satisfaction response:', error);
    }
  };

  // FIXED: Backend will auto-detect language from message content and default to Spanish
  const startNewConversation = async (initialMessage = null) => {
    if (isAnonymous) {
      alert('Please log in to start a conversation with our support team.');
      return;
    }
    
    if (!user) {
      alert('Authentication required to start a conversation.');
      return;
    }

    if (!initialMessage && !newMessage.trim() && selectedFiles.length === 0) return;
    
    try {
      setIsStartingNewChat(true);
      setIsLoading(true);
      
      const uploadedFiles = await uploadFiles();
      
      let messageContent = initialMessage || newMessage.trim();
      
      if (uploadedFiles.length > 0) {
        const fileList = uploadedFiles.map(f => `📎 ${f.name}`).join('\n');
        messageContent = messageContent ? `${messageContent}\n\n${fileList}` : fileList;
      }
      
      console.log('🚀 Starting new conversation with message:', messageContent);
      
      // Backend will auto-detect language from messageContent and default to Spanish
      const payload = {
        subject: 'Quick Help', // Keep English subject for consistency
        initial_message: messageContent,
        attachments: uploadedFiles,
      };

      const response = await api.post('/chat/start', payload);

      if (response.data.success) {
        const newConv = response.data.conversation;
        setCurrentConversation(newConv);
        
        // Reset conversation state
        updateConversationStatus('open');
        
        // Join the socket room immediately
        if (socketConnected) {
          console.log('🔌 Joining conversation room immediately:', newConv.id);
          socket.emit('join_conversation', { conversation_id: newConv.id });
          await new Promise(resolve => setTimeout(resolve, 200));
        }
        
        setMessages([]);
        setNewMessage('');
        setSelectedFiles([]);
        setShowFilePreview(false);
        setShowPredefinedQuestions(false);
        setShowSatisfactionCheck(false);
        
        // Load initial messages
        const msgResponse = await api.get(`/chat/${newConv.id}/messages`);
        if (msgResponse.data.success) {
          setMessages(msgResponse.data.messages);
          console.log('📬 Loaded initial messages:', msgResponse.data.messages.length);
        }
        
        console.log('✅ New conversation started and room joined:', newConv.id);
      } else {
        console.error('❌ Backend reported failure to start new conversation:', response.data.error);
        const errorMsg = response.data.error || 'Failed to start new conversation. Please try again.';
        alert(errorMsg);
      }
    } catch (error) {
      console.error('❌ Failed to start new conversation (API error):', error);
      const errorMsg = error.response?.data?.error || 'Connection error starting new conversation. Please try again.';
      alert(errorMsg);
    } finally {
      setIsLoading(false);
      setIsStartingNewChat(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    
    if (isAnonymous) {
      alert('Please log in to send messages.');
      return;
    }
    
    if (!user) {
      alert('Authentication required to send messages.');
      return;
    }

    if (isInputDisabled) {
      console.log('Message blocked: Input is disabled');
      return;
    }
    
    if (!newMessage.trim() && selectedFiles.length === 0) return;

    const currentMessage = newMessage.trim();

    // If no current conversation, start a new one with the message
    if (!currentConversation) {
      await startNewConversation(currentMessage);
      return;
    }

    // Ensure we're in the room before sending message
    if (socketConnected) {
      socket.emit('join_conversation', { conversation_id: currentConversation.id });
    }

    const uploadedFiles = await uploadFiles();
    
    let messageContent = currentMessage;
    if (uploadedFiles.length > 0) {
      const fileList = uploadedFiles.map(f => `📎 ${f.name}`).join('\n');
      messageContent = messageContent ? `${messageContent}\n\n${fileList}` : fileList;
    }

    setNewMessage('');
    setSelectedFiles([]);
    setShowFilePreview(false);

    if (socketConnected) {
      socket.emit('user_typing', { 
        conversation_id: currentConversation.id, 
        is_typing: false 
      });
    }
    clearTimeout(typingTimeoutRef.current);

    const tempId = `temp-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    const optimisticMessage = {
      id: tempId,
      content: messageContent,
      sender_type: user.userType === 'admin' ? 'admin' : 'user',
      sender_id: user.id,
      created_at: new Date().toISOString(),
      sender: user,
      attachments: uploadedFiles
    };

    setMessages(prev => [...prev, optimisticMessage]);

    try {
      const response = await api.post(`/chat/${currentConversation.id}/messages`, {
        content: messageContent,
        attachments: uploadedFiles
      });

      if (response.data.success) {
        // Replace optimistic message with actual message
        setMessages(prev => prev.map(m => 
          m.id === tempId 
            ? { ...response.data.message, sender: user }
            : m
        ));
        
      } else {
        console.error('❌ Backend reported failure to send message:', response.data.error);
        setMessages(prev => prev.filter(m => m.id !== tempId));
        setNewMessage(currentMessage);
        const errorMsg = response.data.error || 'Failed to send message. Please try again.';
        alert(errorMsg);
      }
    } catch (error) {
      console.error('❌ Failed to send message (API error):', error);
      setMessages(prev => prev.filter(m => m.id !== tempId));
      setNewMessage(currentMessage);
      
      if (error.response?.status === 403 && error.response?.data?.status === 'escalated') {
        updateConversationStatus('escalated');
      } else {
        const errorMsg = error.response?.data?.error || 'Connection error sending message. Please try again.';
        alert(errorMsg);
      }
    }
  };

  const handleTypingChange = (e) => {
    setNewMessage(e.target.value);
    
    // Only send typing indicator if there's a current conversation, socket is connected, not anonymous, and input is not disabled
    if (!currentConversation || !socketConnected || isAnonymous || isInputDisabled) return;
    
    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);
    
    socket.emit('user_typing', { 
      conversation_id: currentConversation.id, 
      is_typing: true 
    });
    
    typingTimeoutRef.current = setTimeout(() => {
      socket.emit('user_typing', { 
        conversation_id: currentConversation.id, 
        is_typing: false 
      });
    }, 3000);
  };

  const toggleChat = () => {
    setIsOpen(!isOpen);
    if (!isOpen) {
      setUnreadCount(0);
      setIsMinimized(false);
      
      // Show predefined questions immediately when chat opens (for logged-in non-anonymous users)
      if (!isAnonymous && !currentConversation && user) {
        setShowPredefinedQuestions(true);
      }
    }
  };

  const minimizeChat = () => {
    setIsMinimized(true);
  };

  const maximizeChat = () => {
    setIsMinimized(false);
  };

  const handleStartNewChat = () => {
    setMessages([]);
    setCurrentConversation(null);
    setNewMessage('');
    setSelectedFiles([]);
    setShowFilePreview(false);
    setShowSatisfactionCheck(false);
    setJoinedConversations(new Set()); // Clear joined conversations
    
    // Show predefined questions when starting new chat
    if (!isAnonymous && predefinedQuestions.length > 0 && user) {
      setShowPredefinedQuestions(true);
    }
    
    // Reset conversation status
    updateConversationStatus('open');
    
    if (chatInputRef.current) {
      chatInputRef.current.focus();
    }
  };

  // Do not render if user is loading or is anonymous
  if (authLoading) return null;
  if (isAnonymous && !user) {
    // If it's the anonymous version, and no anonymous user is set up, it will eventually prompt login
    // For now, just ensure it doesn't break if user is null for anonymous
    // This case should be handled by an anonymous session endpoint before rendering
  } else if (!isAnonymous && !user) {
    // If it's the non-anonymous version and no user is logged in, don't render.
    return null;
  }

  const userName = isAnonymous ? 'Guest' : (user?.name || 'User');

  // ENHANCED: Determine placeholder text based on conversation status
  const getPlaceholderText = () => {
    if (isAnonymous) {
      return "Please log in to send messages...";
    }
    
    if (conversationStatus === 'resolved') {
      return messages_text.placeholderDisabled;
    }
    
    if (conversationStatus === 'escalated') {
      return messages_text.placeholderEscalated;
    }
    
    return currentConversation ? messages_text.placeholderWithConv : messages_text.placeholderNewConv;
  };

  return (
    <>
      {/* Floating Chat Button */}
      {!isOpen && (
        <div className="fixed bottom-6 right-6 z-50">
          <button
            onClick={toggleChat}
            className="relative bg-blue-600 hover:bg-blue-700 text-white rounded-full p-4 shadow-lg transition-all duration-200 transform hover:scale-105 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
            
            {unreadCount > 0 && (
              <Badge 
                variant="danger" 
                size="sm"
                className="absolute -top-2 -right-2 min-w-[1.5rem] h-6 flex items-center justify-center"
              >
                {unreadCount > 9 ? '9+' : unreadCount}
              </Badge>
            )}
          </button>
        </div>
      )}

      {/* Chat Window */}
      {isOpen && (
        <div className={`fixed bottom-6 right-6 z-50 bg-white rounded-lg shadow-2xl border transition-all duration-200 ${
          isMinimized ? 'w-80 h-16' : 'w-96 h-[600px]'
        }`}>
          {/* Chat Header */}
          <div className="bg-blue-600 text-white p-4 rounded-t-lg flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <img 
                src="/interactly.jpg" 
                alt="Clasing Support" 
                className="w-8 h-8 rounded-full bg-white p-1"
              />
              <div>
                <h3 className="font-semibold text-sm">{messages_text.supportTitle}</h3>
                <p className="text-xs text-blue-100">{messages_text.supportSubtitle}</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-1">
              {!isMinimized && (
                <>
                  {/* Quick Questions Button */}
                  {!isAnonymous && predefinedQuestions.length > 0 && (
                    <button
                      onClick={() => setShowPredefinedQuestions(!showPredefinedQuestions)}
                      className="text-blue-100 hover:text-white transition-colors p-1 rounded"
                      title={messages_text.quickQuestions}
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </button>
                  )}
                  
                  <button
                    onClick={handleStartNewChat}
                    className="text-blue-100 hover:text-white transition-colors p-1 rounded"
                    title={messages_text.newChat}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                    </svg>
                  </button>
                  
                  <button
                    onClick={minimizeChat}
                    className="text-blue-100 hover:text-white transition-colors p-1 rounded"
                    title={messages_text.minimize}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 12H4" />
                    </svg>
                  </button>
                </>
              )}
              
              {isMinimized && (
                <button
                  onClick={maximizeChat}
                  className="text-blue-100 hover:text-white transition-colors p-1 rounded"
                  title={messages_text.maximize}
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                  </svg>
                </button>
              )}
              
              <button
                onClick={toggleChat}
                className="text-blue-100 hover:text-white transition-colors p-1 rounded"
                title={messages_text.close}
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Chat Content */}
          {!isMinimized && (
            <>
              {/* Messages Area */}
              <div className="h-96 overflow-y-auto p-4 bg-gray-50">
                {isLoading ? (
                  <div className="flex items-center justify-center h-full">
                    <div className="text-center">
                      <LoadingSpinner size="lg" className="mx-auto mb-3" />
                      <p className="text-sm text-gray-600">
                        {isStartingNewChat ? messages_text.startingNewChat : messages_text.loading}
                      </p>
                    </div>
                  </div>
                ) : messages.length === 0 ? (
                  <div className="text-center py-8">
                    <div className="text-4xl mb-3">👋</div>
                    <h4 className="font-semibold text-gray-800 mb-2">{messages_text.welcomeTitle}</h4>
                    <p className="text-sm text-gray-600 mb-4">
                      {isAnonymous ? messages_text.anonymousWelcome : messages_text.welcomeMessage(userName)}
                    </p>
                    
                    {/* Show predefined questions for logged-in users */}
                    {!isAnonymous && predefinedQuestions.length > 0 ? (
                      <div className="mt-4 space-y-2">
                        <div className="flex items-center justify-between mb-3">
                          <p className="text-xs font-medium text-gray-700">{messages_text.quickQuestions}</p>
                          <button
                            onClick={() => setShowPredefinedQuestions(!showPredefinedQuestions)}
                            className="text-xs text-blue-600 hover:text-blue-700"
                          >
                            {showPredefinedQuestions ? 'Hide Questions' : 'Show Questions'}
                          </button>
                        </div>
                        
                        {showPredefinedQuestions ? (
                          <div className="space-y-2">
                            {predefinedQuestions.map((q) => (
                              <button
                                key={q.id}
                                onClick={() => handlePredefinedQuestion(q)}
                                className="block w-full text-left p-3 bg-white rounded-lg border border-gray-200 hover:border-blue-300 hover:bg-blue-50 transition-colors text-sm"
                              >
                                {q.question}
                              </button>
                            ))}
                          </div>
                        ) : (
                          <div className="text-xs text-gray-500">
                            <p>{messages_text.helpTopics}</p>
                            {messages_text.topics.map((topic, index) => (
                              <p key={index}>{topic}</p>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : !isAnonymous && !predefinedQuestions.length && !isLoading ? (
                      <div className="mt-4">
                        <p className="text-xs text-gray-500">No quick questions available.</p>
                      </div>
                    ) : (
                      // Anonymous user help topics
                      <div className="text-xs text-gray-500">
                        <p>{messages_text.helpTopics}</p>
                        {messages_text.topics.map((topic, index) => (
                          <p key={index}>{topic}</p>
                        ))}
                      </div>
                    )}
                    
                    {isAnonymous && (
                      <div className="mt-4 p-3 bg-blue-50 rounded-lg border border-blue-200">
                        <p className="text-sm text-blue-800">
                          Please <a href="/login" className="font-medium underline">log in</a> to start a conversation with our support team.
                        </p>
                      </div>
                    )}
                  </div>
                ) : (
                  // Existing messages display
                  <>
                    {messages.map((msg, index) => (
                      <Message 
                        key={msg.id || index} 
                        message={msg} 
                        isOwnMessage={msg.sender_type === 'user'}
                        showAIBadge={msg.sender_id === 'ai_assistant'}
                      />
                    ))}
                    {isTyping && <TypingIndicator />}
                    <div ref={messagesEndRef} />
                  </>
                )}
              </div>

              {/* Satisfaction Check Modal */}
              {showSatisfactionCheck && (
                <div className="absolute inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 rounded-lg">
                  <div className="bg-white p-6 rounded-lg shadow-xl max-w-sm mx-4">
                    <div className="text-center">
                      <div className="text-2xl mb-3">🤔</div>
                      <h3 className="font-semibold text-gray-800 mb-3">{messages_text.satisfactionQuestion}</h3>
                      <div className="flex space-x-3">
                        <button
                          onClick={() => handleSatisfactionResponse('yes')}
                          className="flex-1 bg-green-500 hover:bg-green-600 text-white px-4 py-2 rounded-md text-sm font-medium"
                        >
                          ✅ {messages_text.satisfactionYes}
                        </button>
                        <button
                          onClick={() => handleSatisfactionResponse('no')}
                          className="flex-1 bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium"
                        >
                          👨‍💼 {messages_text.satisfactionNo}
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* File Preview Section */}
              {showFilePreview && selectedFiles.length > 0 && !isAnonymous && (
                <div className="px-4 py-2 bg-blue-50 border-t border-blue-200">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-blue-800">
                      📎 {selectedFiles.length} {selectedFiles.length === 1 ? messages_text.fileSelected : messages_text.filesSelected}
                    </span>
                    <button
                      onClick={() => {
                        setSelectedFiles([]);
                        setShowFilePreview(false);
                      }}
                      className="text-blue-600 hover:text-blue-800 text-xs"
                    >
                      Clear All
                    </button>
                  </div>
                  <div className="space-y-1 max-h-20 overflow-y-auto">
                    {selectedFiles.map((file, index) => (
                      <div key={index} className="flex items-center justify-between bg-white rounded px-2 py-1 text-xs">
                        <div className="flex items-center space-x-2 flex-1 min-w-0">
                          <span className="text-blue-600">
                            {file.type.startsWith('image/') ? '🖼️' : 
                             file.type === 'application/pdf' ? '📄' : '📋'}
                          </span>
                          <span className="truncate text-gray-700">{file.name}</span>
                          <span className="text-gray-500">({(file.size / 1024).toFixed(1)}KB)</span>
                        </div>
                        <button
                          onClick={() => removeFile(index)}
                          className="text-red-500 hover:text-red-700 ml-2"
                          title={messages_text.removeFile}
                        >
                          ✕
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Message Input with Status-Based Disabling */}
              <div className="p-4 border-t bg-white rounded-b-lg">
                {/* Status Banner */}
                {isInputDisabled && (
                  <div className="mb-3 p-3 bg-gradient-to-r from-blue-50 to-green-50 rounded-lg border-l-4 border-blue-400">
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="flex items-center text-blue-700 mb-1">
                          <span className="mr-2">
                            {conversationStatus === 'resolved' ? '✅' : '🔄'}
                          </span>
                          <span className="font-medium">
                            {conversationStatus === 'resolved' ? 'Issue Resolved!' : 'Escalated to Human Agent'}
                          </span>
                        </div>
                        <p className="text-sm text-gray-600">
                          {disabledReason}
                        </p>
                      </div>
                      <button
                        onClick={handleStartNewChat}
                        className="ml-3 bg-blue-500 hover:bg-blue-600 text-white px-3 py-1 rounded-md text-sm font-medium"
                      >
                        {messages_text.restartConversation}
                      </button>
                    </div>
                  </div>
                )}

                <form onSubmit={handleSendMessage} className="flex gap-2">
                  {!isAnonymous && !isInputDisabled && (
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="flex-shrink-0 p-2 text-gray-500 hover:text-blue-600 hover:bg-blue-50 rounded-md transition-colors"
                      title={messages_text.attachFile}
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
                      </svg>
                    </button>
                  )}
                  
                  <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    accept="image/*,.pdf,.doc,.docx,.txt"
                    onChange={handleFileSelect}
                    className="hidden"
                  />
                  
                  <Input
                    ref={chatInputRef}
                    type="text"
                    value={newMessage}
                    onChange={handleTypingChange}
                    placeholder={getPlaceholderText()}
                    className={`flex-grow text-sm ${
                      isInputDisabled ? 'bg-gray-100 cursor-not-allowed text-gray-500' : ''
                    }`}
                    disabled={isLoading || isUploadingFiles || isAnonymous || isInputDisabled}
                  />
                  <Button 
                    type="submit" 
                    disabled={(!newMessage.trim() && selectedFiles.length === 0) || isLoading || isUploadingFiles || isAnonymous || isInputDisabled}
                    size="sm"
                  >
                    {isLoading || isUploadingFiles ? (
                      <LoadingSpinner size="sm" />
                    ) : (
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                      </svg>
                    )}
                  </Button>
                </form>
                
                <div className="flex items-center justify-between mt-2">
                  <div className="flex items-center space-x-2">
                    {!isAnonymous && (
                      <>
                        <span className={`text-xs px-2 py-1 rounded ${
                          socketConnected 
                            ? 'bg-green-100 text-green-600' 
                            : 'bg-red-100 text-red-600'
                        }`}>
                          {socketConnected ? messages_text.connected : messages_text.connecting}
                        </span>
                        
                        {currentConversation && (
                          <Badge variant="secondary" size="sm">
                            {messages_text.chatId}{currentConversation.id.slice(-6)}
                          </Badge>
                        )}

                        {/* Status indicator */}
                        <Badge 
                          variant={conversationStatus === 'resolved' ? 'success' : conversationStatus === 'escalated' ? 'warning' : 'primary'} 
                          size="sm" 
                          className="flex items-center space-x-1"
                        >
                          <span>
                            {conversationStatus === 'resolved' ? '✅' : 
                             conversationStatus === 'escalated' ? '🔄' : '💬'}
                          </span>
                          <span className="capitalize">{conversationStatus}</span>
                        </Badge>
                      </>
                    )}
                  </div>
                  
                  {currentConversation && !isAnonymous && !isInputDisabled && (
                    <button
                      onClick={handleStartNewChat}
                      className="text-xs text-blue-600 hover:text-blue-700 transition-colors flex items-center space-x-1"
                    >
                      <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                      </svg>
                      <span>{messages_text.newChat}</span>
                    </button>
                  )}
                </div>
                
                {!isAnonymous && (
                  <div className="mt-1 text-xs text-gray-500">
                    <p>{messages_text.maxFileSize}</p>
                    <p>{messages_text.allowedFiles}</p>
                  </div>
                )}
                
                {!socketConnected && !isAnonymous && (
                  <div className="mt-2 p-2 bg-yellow-50 border-l-4 border-yellow-400 rounded">
                    <p className="text-xs text-yellow-700">
                      {messages_text.connectionLost}
                    </p>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
};

export default FloatingChat;