import { useState, useEffect, useRef, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import useAuth from "../../hooks/useAuth";
import api from "../../services/api";
import { socket } from "../../services/socket";
import { Button, Input, Textarea, Modal } from "../../components/ui";
import Message from "../../components/Message";
import ConversationItem from "../../components/ConversationItem";
import TypingIndicator from "../../components/TypingIndicator";
import TicketBadge from "../../components/TicketBadge";

export default function ChatPage() {
  const { user, loading: authLoading } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const isAdmin = user?.userType === "admin";

  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isTyping, setIsTyping] = useState(false);
  const [isNewChatModalOpen, setIsNewChatModalOpen] = useState(false);
  const [newChatSubject, setNewChatSubject] = useState("");
  const [newChatMessage, setNewChatMessage] = useState("");
  const [newChatLanguage, setNewChatLanguage] = useState("english");
  const [connectionError, setConnectionError] = useState(null);
  const [showSatisfactionModal, setShowSatisfactionModal] = useState(false);
  const [ticketInfo, setTicketInfo] = useState(null);

  // ENHANCED: Add conversation status tracking like FloatingChat
  const [conversationStatus, setConversationStatus] = useState('open');
  const [isInputDisabled, setIsInputDisabled] = useState(false);
  const [disabledReason, setDisabledReason] = useState('');

  const messagesEndRef = useRef(null);
  const typingTimeoutRef = useRef(null);

  const scrollToBottom = () =>
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });

  const loadTicketInfo = useCallback(async (conversationId) => {
    try {
      const { data } = await api.get(`/chat/${conversationId}/ticket`);
      if (data.success) {
        setTicketInfo(data.ticket);
      } else {
        setTicketInfo(null);
      }
    } catch (error) {
      if (error.response?.status !== 404) {
        console.error("Error loading ticket info:", error);
      }
      setTicketInfo(null);
    }
  }, []);

  // ENHANCED: Conversation status management like FloatingChat
  const updateConversationStatus = useCallback((status, autoResolved = false) => {
    console.log(`[CHAT PAGE] Updating conversation status to: ${status}, autoResolved: ${autoResolved}`);
    setConversationStatus(status);
    
    if (status === 'resolved') {
      setIsInputDisabled(true);
      if (autoResolved) {
        setDisabledReason('Issue resolved! Start a new conversation if you need more help.');
      } else {
        setDisabledReason('This conversation has been marked as resolved. Contact support if you need further assistance.');
      }
    } else if (status === 'escalated') {
      // CRITICAL FIX: Always disable input for escalated conversations for non-admin users
      if (!isAdmin) {
        setIsInputDisabled(true);
        setDisabledReason('This conversation has been escalated to a human agent. Please wait for their response.');
      }
    } else if (status === 'assigned') {
      // ENHANCED: Disable input if conversation is assigned to another admin
      if (!isAdmin) {
        setIsInputDisabled(true);
        setDisabledReason('This conversation is being handled by an admin agent.');
      }
    } else {
      setIsInputDisabled(false);
      setDisabledReason('');
    }
  }, [isAdmin]);

  const fetchInitialData = useCallback(async () => {
    setIsLoading(true);
    try {
      const conversationIdFromUrl = searchParams.get("conversation_id");
      const { data } = await api.get(
        `/chat/initial-data?conversation_id=${conversationIdFromUrl || ""}`
      );

      if (data.success) {
        console.log("Loading initial data:", data);

        setConversations(data.conversations || []);
        setMessages(data.messages || []);

        if (data.activeConversationId) {
          setActiveConversationId(data.activeConversationId);

          const activeConv = data.conversations?.find(
            (c) => c.id === data.activeConversationId
          );
          if (activeConv) {
            setActiveConversation(activeConv);
            console.log(
              `Active conversation ${data.activeConversationId} status:`,
              activeConv.status
            );
            // ENHANCED: Update conversation status
            updateConversationStatus(
              activeConv.status || 'open', 
              activeConv.auto_resolved
            );
          }

          loadTicketInfo(data.activeConversationId);
        } else if (
          data.conversations &&
          data.conversations.length > 0 &&
          !conversationIdFromUrl
        ) {
          const firstConv = data.conversations[0];
          console.log(
            `Setting first conversation ${firstConv.id} with status:`,
            firstConv.status
          );

          setActiveConversationId(firstConv.id);
          setActiveConversation(firstConv);
          // ENHANCED: Update conversation status
          updateConversationStatus(
            firstConv.status || 'open', 
            firstConv.auto_resolved
          );
          
          if (searchParams.get("conversation_id") !== firstConv.id) {
            console.log("Updating search params for first conversation:", firstConv.id);
            setSearchParams({ conversation_id: firstConv.id });
          }

          try {
            const msgResponse = await api.get(`/chat/${firstConv.id}/messages`);
            if (msgResponse.data.success) {
              setMessages(msgResponse.data.messages);
            }
          } catch (error) {
            console.error("Failed to fetch messages:", error);
          }

          loadTicketInfo(firstConv.id);
        }
        setConnectionError(null);
      } else {
        setConnectionError(`Data Error: ${data.error}`);
      }
    } catch (error) {
      console.error("Failed to fetch initial chat data:", error);
      setConnectionError(`Fetch Error: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  }, [searchParams, setSearchParams, loadTicketInfo, updateConversationStatus]);

  const onConversationEscalated = useCallback((data) => {
    if (data.conversation_id === activeConversationId) {
      console.log("Conversation escalated:", data);

      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === data.conversation_id
            ? { ...conv, status: "escalated" }
            : conv
        )
      );

      setActiveConversation((prev) =>
        prev && prev.id === data.conversation_id
          ? { ...prev, status: "escalated" }
          : prev
      );

      // ENHANCED: Update status management
      updateConversationStatus('escalated');

      setConnectionError(null);

      const escalationMessage = {
        id: `escalation-${Date.now()}`,
        conversation_id: data.conversation_id,
        sender_type: "system",
        content:
          data.message ||
          "Your conversation has been escalated to a human agent.",
        created_at: new Date().toISOString(),
        sender: {
          id: "system",
          name: "System",
          avatar: "/system-avatar.png",
        },
      };

      setMessages((prev) => [...prev, escalationMessage]);
    }
  }, [activeConversationId, setConversations, setActiveConversation, setMessages, setConnectionError, updateConversationStatus]);

  const onConversationStatusUpdated = useCallback((data) => {
    if (data.conversation_id === activeConversationId) {
      console.log("Conversation status updated:", data);

      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === data.conversation_id
            ? { ...conv, status: data.status, auto_resolved: data.auto_resolved }
            : conv
        )
      );

      setActiveConversation((prev) =>
        prev && prev.id === data.conversation_id
          ? { ...prev, status: data.status, auto_resolved: data.auto_resolved }
          : prev
      );

      // ENHANCED: Update status management
      updateConversationStatus(data.status, data.auto_resolved);

      if (data.status === "escalated") {
        loadTicketInfo(data.conversation_id);
      }
    }
  }, [activeConversationId, setConversations, setActiveConversation, loadTicketInfo, updateConversationStatus]);

  useEffect(() => {
    if (authLoading || !user) return;

    const initializeConnections = async () => {
      try {
        await socket.connect();
        console.log("Socket connected successfully");
      } catch (error) {
        console.error("Socket connection failed:", error);
      }

      await fetchInitialData();
    };

    initializeConnections();

    const onNewMessage = (data) => {
      if (data.conversation_id === activeConversationId) {
        setMessages((prev) => {
          const existingMessage = prev.find((m) => m.id === data.id);
          if (existingMessage) return prev;

          const filteredMessages = prev.filter(
            (m) => !m.id.toString().startsWith("temp-")
          );
          return [...filteredMessages, data];
        });
      }

      setIsTyping(false);

      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === data.conversation_id
            ? { ...conv, last_message: data, updated_at: data.created_at }
            : conv
        )
      );
    };

    const onTyping = (data) => {
      if (data.conversation_id === activeConversationId) {
        setIsTyping(data.is_typing);
      }
    };

    const onNewTicket = (data) => {
      fetchInitialData();
    };

    // ENHANCED: Handle satisfaction check like FloatingChat
    const onSatisfactionCheck = (data) => {
      if (data.conversation_id === activeConversationId) {
        console.log('Satisfaction check received');
        setShowSatisfactionModal(true);
      }
    };

    if (socket.isConnected()) {
      socket.on("new_message", onNewMessage);
      socket.on("admin_typing", onTyping);
      socket.on("new_ticket", onNewTicket);
      socket.on("conversation_escalated", onConversationEscalated);
      socket.on("conversation_status_updated", onConversationStatusUpdated);
      socket.on("satisfaction_check", onSatisfactionCheck);
    }

    return () => {
      if (socket.isConnected()) {
        socket.off("new_message", onNewMessage);
        socket.off("admin_typing", onTyping);
        socket.off("new_ticket", onNewTicket);
        socket.off("conversation_escalated", onConversationEscalated);
        socket.off("conversation_status_updated", onConversationStatusUpdated);
        socket.off("satisfaction_check", onSatisfactionCheck);
      }
    };
  }, [
    user,
    authLoading,
    activeConversationId,
    fetchInitialData,
    onConversationEscalated,
    onConversationStatusUpdated,
  ]);

  // CRITICAL FIX: Additional useEffect to ensure status is checked whenever activeConversation changes
  useEffect(() => {
    if (activeConversation) {
      console.log('[CHAT PAGE ESCALATION CHECK] Active conversation changed:', {
        id: activeConversation.id,
        status: activeConversation.status,
        auto_resolved: activeConversation.auto_resolved,
        isAdmin: isAdmin
      });
      
      // Immediately update the conversation status when activeConversation changes
      updateConversationStatus(
        activeConversation.status || 'open',
        activeConversation.auto_resolved || false
      );
    }
  }, [activeConversation, updateConversationStatus, isAdmin]);

  useEffect(scrollToBottom, [messages]);

  useEffect(() => {
    if (activeConversationId && socket.isConnected()) {
      socket.emit("join_conversation", {
        conversation_id: activeConversationId,
      });
    }
  }, [activeConversationId]);

  // CRITICAL FIX: Enhanced handleSendMessage with comprehensive blocking for escalated conversations
  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || !activeConversationId) return;

    // CRITICAL FIX 1: Primary blocking mechanism - check current state
    if (isInputDisabled && !isAdmin) {
      console.log("[CHAT PAGE BLOCK] Message blocked: Input is disabled due to status:", conversationStatus);
      setConnectionError(disabledReason);
      return;
    }

    // CRITICAL FIX 2: Check conversation status directly from activeConversation
    if (!isAdmin && activeConversation) {
      const currentStatus = activeConversation.status;
      
      if (currentStatus === "escalated") {
        console.log("[CHAT PAGE BLOCK] Message blocked: Conversation is escalated");
        setConnectionError("This conversation has been escalated to a human agent. Please wait for their response.");
        return;
      }
      
      if (currentStatus === "resolved") {
        console.log("[CHAT PAGE BLOCK] Message blocked: Conversation is resolved");
        setConnectionError("This conversation has been resolved. Start a new conversation if you need more help.");
        return;
      }

      if (currentStatus === "assigned" && activeConversation.assigned_admin !== user.id) {
        console.log("[CHAT PAGE BLOCK] Message blocked: Conversation is assigned to another admin");
        setConnectionError("This conversation is being handled by an admin agent.");
        return;
      }
    }

    // CRITICAL FIX 3: Additional safety check - fetch latest conversation status
    try {
      const { data: convCheck } = await api.get(`/chat/${activeConversationId}/messages`);
      if (convCheck.success && convCheck.conversation_status) {
        const latestStatus = convCheck.conversation_status;
        
        if (!isAdmin && (latestStatus === 'escalated' || latestStatus === 'resolved')) {
          console.log(`[CHAT PAGE BLOCK] Message blocked: Latest status is ${latestStatus}`);
          setConnectionError(`Cannot send messages. Conversation is ${latestStatus}.`);
          
          // Update local state to match server
          if (activeConversation) {
            setActiveConversation(prev => ({ ...prev, status: latestStatus }));
            updateConversationStatus(latestStatus);
          }
          return;
        }
      }
    } catch (statusCheckError) {
      console.error("Error checking conversation status:", statusCheckError);
      // Continue with message sending if status check fails
    }

    // Legacy check for backward compatibility
    if (!isAdmin && activeConversation?.status && !["open", "assigned"].includes(activeConversation.status)) {
      console.log(`[CHAT PAGE BLOCK] Message blocked: Conversation status is ${activeConversation.status}`);
      setConnectionError(`Cannot send messages. Conversation is ${activeConversation.status}.`);
      return;
    }

    const eventName = user.userType === "admin" ? "admin_typing" : "user_typing";
    if (socket.isConnected()) {
      socket.emit(eventName, {
        conversation_id: activeConversationId,
        is_typing: false,
      });
    }
    clearTimeout(typingTimeoutRef.current);

    const tempId = `temp-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    const optimisticMessage = {
      id: tempId,
      content: newMessage,
      sender_type: user.userType === "admin" ? "admin" : "user",
      sender_id: user.id,
      created_at: new Date().toISOString(),
      sender: user,
    };

    setMessages((prev) => [...prev, optimisticMessage]);
    const currentMessage = newMessage;
    setNewMessage("");

    try {
      const response = await api.post(`/chat/${activeConversationId}/messages`, { content: currentMessage });

      if (response.data.success) {
        setMessages((prev) =>
          prev.map((m) => (m.id === tempId ? { ...response.data.message, sender: user } : m))
        );
        setConnectionError(null);
      }
    } catch (error) {
      console.error("Failed to send message:", error);
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setNewMessage(currentMessage);

      if (error.response?.status === 403) {
        if (error.response?.data?.status === 'escalated') {
          updateConversationStatus('escalated');
        }
        setConnectionError(
          error.response.data.error || "You cannot send messages in this conversation."
        );
      } else {
        setConnectionError(`Send Error: ${error.message}`);
      }
    }
  };

  // ENHANCED: Handle satisfaction response like FloatingChat
  const handleSatisfactionResponse = async (satisfied) => {
    setShowSatisfactionModal(false);

    try {
      const response = await api.post("/chat/satisfaction-response", {
        conversation_id: activeConversationId,
        response: satisfied ? 'yes' : 'no',
      });

      if (response.data.success) {
        console.log("Satisfaction response processed:", response.data.action);
        
        const { action, conversation_status, auto_resolved } = response.data;
        
        if (action === 'resolved') {
          updateConversationStatus('resolved', auto_resolved);
          setActiveConversation(prev => ({
            ...prev,
            status: 'resolved',
            auto_resolved: auto_resolved
          }));
        } else if (action === 'escalated') {
          updateConversationStatus('escalated');
          setActiveConversation(prev => ({
            ...prev,
            status: 'escalated'
          }));
        }
      }
    } catch (error) {
      console.error("Failed to handle satisfaction response:", error);
    }
  };

  const handleTypingChange = (e) => {
    setNewMessage(e.target.value);
    
    // ENHANCED: Don't send typing indicator if input is disabled
    if (isInputDisabled && !isAdmin) {
      return;
    }

    if (!isAdmin && activeConversation?.status === "escalated") {
      return;
    }

    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);

    if (socket.isConnected()) {
      const eventName = user.userType === "admin" ? "admin_typing" : "user_typing";
      socket.emit(eventName, {
        conversation_id: activeConversationId,
        is_typing: true,
      });

      typingTimeoutRef.current = setTimeout(() => {
        socket.emit(eventName, {
          conversation_id: activeConversationId,
          is_typing: false,
        });
      }, 3000);
    }
  };

  const handleStartNewChat = async () => {
    if (!newChatSubject.trim() || !newChatMessage.trim()) return;

    try {
      const { data } = await api.post("/chat/start", {
        subject: newChatSubject,
        initial_message: newChatMessage,
        language: newChatLanguage,
      });

      if (data.success) {
        const newConv = data.conversation;
        setConversations((prev) => [newConv, ...prev]);
        setIsNewChatModalOpen(false);
        setNewChatSubject("");
        setNewChatMessage("");
        setActiveConversationId(newConv.id);
        setActiveConversation(newConv);
        // ENHANCED: Reset conversation status for new chat
        updateConversationStatus('open');
        setSearchParams({ conversation_id: newConv.id });

        try {
          const msgResponse = await api.get(`/chat/${newConv.id}/messages`);
          if (msgResponse.data.success) {
            setMessages(msgResponse.data.messages);
          }
        } catch (error) {
          console.error("Failed to fetch messages for new conversation:", error);
        }
      }
    } catch (error) {
      console.error("Failed to start new chat:", error);
      setConnectionError(`New Chat Error: ${error.message}`);
    }
  };

  const handleSelectConversation = async (convId) => {
    setActiveConversationId(convId);
    setSearchParams({ conversation_id: convId });
    setMessages([]);
    setTicketInfo(null);
    setIsLoading(true);

    const selectedConv = conversations.find((c) => c.id === convId);
    if (selectedConv) {
      setActiveConversation(selectedConv);
      console.log(`Selected conversation ${convId} with status:`, selectedConv.status);
      // ENHANCED: Update conversation status when selecting conversation
      updateConversationStatus(
        selectedConv.status || 'open', 
        selectedConv.auto_resolved
      );
    }

    try {
      const { data } = await api.get(`/chat/${convId}/messages`);
      if (data.success) {
        setMessages(data.messages);
      }

      loadTicketInfo(convId);
    } catch (error) {
      console.error("Failed to fetch messages:", error);
      setConnectionError(`Load Messages Error: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateTicket = async () => {
    if (!activeConversationId) return;

    try {
      const { data } = await api.post(`/chat/${activeConversationId}/create-ticket`, {
        reason: "manual_admin_escalation",
      });

      if (data.success) {
        setTicketInfo(data.ticket);
        fetchInitialData();
      }
    } catch (error) {
      console.error("Failed to create ticket:", error);
    }
  };

  const handleUpdateConversationStatus = async (status) => {
    if (!activeConversationId) return;

    try {
      const { data } = await api.put(`/chat/${activeConversationId}/status`, { status });
      if (data.success) {
        setConversations((prev) =>
          prev.map((conv) =>
            conv.id === activeConversationId ? { ...conv, status: status } : conv
          )
        );
        setActiveConversation((prev) =>
          prev ? { ...prev, status: status } : null
        );
        // ENHANCED: Update local status management
        updateConversationStatus(status, false);
      }
    } catch (error) {
      console.error("Failed to update conversation status:", error);
    }
  };

  // CRITICAL FIX: Enhanced messaging disabled check with multiple conditions
  const isMessagingDisabled = () => {
    if (isAdmin) return false;
    
    // Primary check: state-based blocking
    if (isInputDisabled) {
      console.log('[CHAT PAGE DISABLE CHECK] Input disabled via state-based blocking');
      return true;
    }
    
    // Secondary check: conversation-based blocking
    if (activeConversation) {
      const status = activeConversation.status;
      if (status === 'escalated' || status === 'resolved') {
        console.log('[CHAT PAGE DISABLE CHECK] Input disabled due to conversation status:', status);
        return true;
      }

      // Check if conversation is assigned to a different admin
      if (status === 'assigned' && activeConversation.assigned_admin && activeConversation.assigned_admin !== user.id) {
        console.log('[CHAT PAGE DISABLE CHECK] Input disabled - assigned to different admin');
        return true;
      }
    }
    
    return false;
  };

  // ENHANCED: Get placeholder text based on status like FloatingChat
  const getPlaceholderText = () => {
    if (conversationStatus === 'resolved') {
      return "Conversation resolved - Start new conversation to continue...";
    }
    
    if (conversationStatus === 'escalated') {
      return "Human agent will respond soon...";
    }

    if (conversationStatus === 'assigned') {
      return "Admin is handling this conversation...";
    }
    
    if (isMessagingDisabled()) {
      return `Conversation is ${activeConversation?.status} - Cannot send messages`;
    }
    
    return "Type a message...";
  };

  if (authLoading) {
    return (
      <div className="p-8 text-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
        <div>Authenticating...</div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="p-8 text-center">
        <div className="text-red-500 mb-4">Authentication required</div>
        <button
          onClick={() => (window.location.href = "/login")}
          className="mt-4 bg-blue-500 text-white px-4 py-2 rounded"
        >
          Go to Login
        </button>
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-120px)] border rounded-lg shadow-lg bg-white">
      {connectionError && (
        <div className="absolute top-0 left-0 right-0 bg-red-500 text-white p-2 text-sm z-50">
          <div className="flex justify-between items-center">
            <span>{connectionError}</span>
            <button
              onClick={() => setConnectionError(null)}
              className="bg-red-600 px-2 py-1 rounded text-xs"
            >
              ×
            </button>
          </div>
        </div>
      )}

      <div className="w-1/3 border-r flex flex-col">
        <div className="p-4 border-b flex justify-between items-center">
          <h2 className="text-lg font-semibold">
            {isAdmin ? "All Conversations" : "Conversations"}
          </h2>
          <div className="flex gap-2">
            {!isAdmin && (
              <Button onClick={() => setIsNewChatModalOpen(true)} size="sm">
                New Chat
              </Button>
            )}
          </div>
        </div>

        <div className="flex-grow overflow-y-auto">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
              <p className="mt-2 text-gray-500">Loading conversations...</p>
            </div>
          ) : conversations.length > 0 ? (
            conversations.map((conv) => (
              <ConversationItem
                key={conv.id}
                conversation={conv}
                isActive={conv.id === activeConversationId}
                onClick={() => handleSelectConversation(conv.id)}
                showTicketBadge={!!conv.ticket_id}
              />
            ))
          ) : (
            <div className="p-8 text-center text-gray-500">
              <div className="text-4xl mb-2">💬</div>
              <p>No conversations yet</p>
              {!isAdmin && (
                <Button
                  onClick={() => setIsNewChatModalOpen(true)}
                  className="mt-4"
                  size="sm"
                >
                  Start Your First Chat
                </Button>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="w-2/3 flex flex-col">
        {activeConversation ? (
          <>
            <div className="p-4 border-b bg-gray-50">
              <div className="flex justify-between items-center">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold">
                      {activeConversation.subject}
                    </h3>
                    {ticketInfo && (
                      <div className="flex items-center gap-1">
                        <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full">
                          🎫 #{ticketInfo.id}
                        </span>
                        {ticketInfo.status === "ai_handling" && (
                          <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded-full">
                            AI Handling
                          </span>
                        )}
                        {ticketInfo.status === "open" && (
                          <span className="text-xs bg-yellow-100 text-yellow-800 px-2 py-1 rounded-full">
                            Escalated
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                  {isAdmin && activeConversation.user && (
                    <p className="text-sm text-gray-500">
                      User: {activeConversation.user.name} ({activeConversation.user.email})
                    </p>
                  )}
                  {ticketInfo && ticketInfo.status === "open" && (
                    <p className="text-sm text-orange-600">
                      ⚡ Priority: {ticketInfo.priority} | Escalated to Human Agent
                      {ticketInfo.assigned_agent_info && (
                        <span className="ml-2">• Agent: {ticketInfo.assigned_agent_info.name}</span>
                      )}
                    </p>
                  )}
                  {ticketInfo && ticketInfo.status === "ai_handling" && (
                    <p className="text-sm text-blue-600">
                      🤖 AI is working on your request (Ticket #{ticketInfo.id})
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`text-xs capitalize font-medium px-3 py-1 rounded-full ${
                      activeConversation.status === "open"
                        ? "bg-green-100 text-green-800"
                        : activeConversation.status === "escalated"
                        ? "bg-orange-100 text-orange-800"
                        : activeConversation.status === "pending"
                        ? "bg-yellow-100 text-yellow-800"
                        : activeConversation.status === "resolved"
                        ? "bg-blue-100 text-blue-800"
                        : "bg-gray-100 text-gray-800"
                    }`}
                  >
                    {activeConversation.status === "escalated"
                      ? "With Agent"
                      : activeConversation.status}
                  </span>

                  <span
                    className={`text-xs px-2 py-1 rounded ${
                      socket.isConnected()
                        ? "bg-green-100 text-green-800"
                        : "bg-red-100 text-red-800"
                    }`}
                  >
                    {socket.isConnected() ? "🟢 Live" : "🔴 Offline"}
                  </span>

                  {isAdmin && (
                    <div className="flex gap-1">
                      {activeConversation.status === "escalated" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleUpdateConversationStatus("open")}
                        >
                          Take Over
                        </Button>
                      )}
                      {activeConversation.status !== "resolved" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleUpdateConversationStatus("resolved")}
                        >
                          Resolve
                        </Button>
                      )}
                      {activeConversation.status === "resolved" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleUpdateConversationStatus("open")}
                        >
                          Reopen
                        </Button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div className="flex-grow p-4 overflow-y-auto bg-gray-50">
              {isLoading ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                  <p className="mt-2 text-gray-500">Loading messages...</p>
                </div>
              ) : messages.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <div className="text-4xl mb-2">💬</div>
                  <p>No messages yet. Start the conversation!</p>
                </div>
              ) : (
                <>
                  {messages.map((msg, index) => (
                    <Message
                      key={msg.id || index}
                      message={msg}
                      isOwnMessage={
                        isAdmin
                          ? msg.sender_type === "admin" &&
                            msg.sender_id !== "ai_assistant"
                          : msg.sender_type === "user"
                      }
                      showAIBadge={msg.sender_id === "ai_assistant"}
                      showSystemBadge={msg.sender_type === "system"}
                    />
                  ))}
                  {isTyping && <TypingIndicator />}
                  <div ref={messagesEndRef} />
                </>
              )}
            </div>

            {/* ENHANCED: Status Banner like FloatingChat */}
            <div className="p-4 border-t bg-white">
              {isInputDisabled && !isAdmin && (
                <div className="mb-3 p-3 bg-gradient-to-r from-blue-50 to-green-50 rounded-lg border-l-4 border-blue-400">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center text-blue-700 mb-1">
                        <span className="mr-2">
                          {conversationStatus === 'resolved' ? '✅' : '📄'}
                        </span>
                        <span className="font-medium">
                          {conversationStatus === 'resolved' ? 'Issue Resolved!' : 'Escalated to Human Agent'}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600">
                        {disabledReason}
                      </p>
                    </div>
                    {conversationStatus === 'resolved' && (
                      <Button
                        onClick={() => setIsNewChatModalOpen(true)}
                        className="ml-3 bg-blue-500 hover:bg-blue-600 text-white px-3 py-1 rounded-md text-sm font-medium"
                      >
                        Start New Conversation
                      </Button>
                    )}
                  </div>
                </div>
              )}

              <form onSubmit={handleSendMessage} className="flex gap-2">
                <Input
                  type="text"
                  value={newMessage}
                  onChange={handleTypingChange}
                  placeholder={getPlaceholderText()}
                  className={`flex-grow ${
                    isMessagingDisabled()
                      ? "bg-gray-100 cursor-not-allowed text-gray-500"
                      : ""
                  }`}
                  disabled={isMessagingDisabled()}
                />
                <Button
                  type="submit"
                  disabled={!newMessage.trim() || isMessagingDisabled()}
                  className={
                    isMessagingDisabled()
                      ? "bg-gray-300 cursor-not-allowed"
                      : ""
                  }
                >
                  Send
                </Button>
              </form>

              {/* ENHANCED: Status-specific messaging like FloatingChat */}
              {isMessagingDisabled() && !isAdmin && (
                <div className="mt-2 p-3 bg-gray-50 rounded-lg border-l-4 border-orange-400">
                  {activeConversation?.status === "escalated" ? (
                    <div className="text-sm">
                      <div className="flex items-center text-orange-600 mb-1">
                        <span className="mr-2">📄</span>
                        <span className="font-medium">
                          Escalated to Human Agent
                        </span>
                      </div>
                      <p className="text-gray-600">
                        A support agent will respond to you soon. You cannot
                        send messages until they respond.
                        {ticketInfo && (
                          <span className="text-blue-600 ml-1">
                            Ticket #{ticketInfo.id} created.
                          </span>
                        )}
                      </p>
                    </div>
                  ) : activeConversation?.status === "resolved" ? (
                    <div className="text-sm">
                      <div className="flex items-center text-green-600 mb-1">
                        <span className="mr-2">✅</span>
                        <span className="font-medium">
                          Conversation Resolved
                        </span>
                      </div>
                      <p className="text-gray-600">
                        This conversation has been marked as resolved. 
                        {activeConversation?.auto_resolved ? 
                          " Start a new conversation if you need more help." :
                          " Contact support if you need further assistance."
                        }
                      </p>
                    </div>
                  ) : (
                    <div className="text-sm">
                      <div className="flex items-center text-gray-600 mb-1">
                        <span className="mr-2">⏸️</span>
                        <span className="font-medium">
                          Conversation {activeConversation?.status}
                        </span>
                      </div>
                      <p className="text-gray-600">
                        This conversation is currently{" "}
                        <span className="font-medium">
                          {activeConversation?.status}
                        </span>
                        . You cannot send messages at this time.
                      </p>
                    </div>
                  )}
                </div>
              )}

              {connectionError && (
                <div className="mt-2 p-2 bg-red-50 border-l-4 border-red-400 rounded">
                  <p className="text-sm text-red-700 flex items-center">
                    <span className="mr-2">⚠️</span>
                    {connectionError}
                  </p>
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="flex items-center justify-center h-full text-gray-500">
            <div className="text-center">
              <div className="text-6xl mb-4">💬</div>
              <p className="text-lg">
                {conversations.length === 0
                  ? "Start your first conversation"
                  : "Select a conversation to start chatting"}
              </p>
              {!isAdmin && (
                <Button
                  onClick={() => setIsNewChatModalOpen(true)}
                  className="mt-4"
                >
                  Start New Conversation
                </Button>
              )}
            </div>
          </div>
        )}
      </div>

      {!isAdmin && (
        <Modal
          isOpen={isNewChatModalOpen}
          onClose={() => setIsNewChatModalOpen(false)}
          title="Start a New Conversation"
        >
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">Language</label>
              <select
                value={newChatLanguage}
                onChange={(e) => setNewChatLanguage(e.target.value)}
                className="border border-gray-300 rounded-md p-2 w-full focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="english">English</option>
                <option value="spanish">Spanish</option>
              </select>
            </div>

            <Input
              label="Subject"
              value={newChatSubject}
              onChange={(e) => setNewChatSubject(e.target.value)}
              placeholder="e.g., Problem with my class schedule"
            />

            <Textarea
              label="Message"
              value={newChatMessage}
              onChange={(e) => setNewChatMessage(e.target.value)}
              placeholder="Please describe your issue in detail..."
              rows={4}
            />

            <div className="flex justify-end gap-2">
              <Button
                variant="ghost"
                onClick={() => setIsNewChatModalOpen(false)}
              >
                Cancel
              </Button>
              <Button
                onClick={handleStartNewChat}
                disabled={!newChatSubject.trim() || !newChatMessage.trim()}
              >
                Start Chat
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* ENHANCED: Satisfaction Modal like FloatingChat */}
      {showSatisfactionModal && (
        <Modal
          isOpen={showSatisfactionModal}
          onClose={() => setShowSatisfactionModal(false)}
          title="How was my help?"
        >
          <div className="flex flex-col gap-4">
            <div className="text-center">
              <div className="text-2xl mb-3">🤔</div>
              <p className="text-gray-600 mb-4">
                Did I answer your question correctly?
              </p>
            </div>

            <div className="flex justify-center gap-4">
              <Button
                onClick={() => handleSatisfactionResponse(true)}
                className="bg-green-500 hover:bg-green-600 text-white px-6 py-2"
              >
                ✅ Yes, resolved
              </Button>
              <Button
                onClick={() => handleSatisfactionResponse(false)}
                className="bg-blue-500 hover:bg-blue-600 text-white px-6 py-2"
              >
                👨‍💼 Talk to human
              </Button>
            </div>

            <p className="text-sm text-gray-500 text-center">
              If you need more help, I'll connect you with a support agent.
            </p>
          </div>
        </Modal>
      )}
    </div>
  );
}