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

  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [activeConversation, setActiveConversation] = useState(null); // ADDED: Track active conversation separately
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

  const messagesEndRef = useRef(null);
  const typingTimeoutRef = useRef(null);

  const scrollToBottom = () =>
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });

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

          // FIXED: Set the active conversation with its current status
          const activeConv = data.conversations?.find(
            (c) => c.id === data.activeConversationId
          );
          if (activeConv) {
            setActiveConversation(activeConv); // Set the full conversation object
            console.log(
              `Active conversation ${data.activeConversationId} status:`,
              activeConv.status
            );
          }

          // Load ticket info if exists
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
          setActiveConversation(firstConv); // ADDED: Set active conversation
          setSearchParams({ conversation_id: firstConv.id });

          try {
            const msgResponse = await api.get(`/chat/${firstConv.id}/messages`);
            if (msgResponse.data.success) {
              setMessages(msgResponse.data.messages);
            }
          } catch (error) {
            console.error("Failed to fetch messages:", error);
          }

          // Load ticket info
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
  }, [searchParams, setSearchParams]);

  // const loadTicketInfo = async (conversationId) => {
  //     try {
  //         const { data } = await api.get(`/chat/${conversationId}/ticket`);
  //         if (data.success) {
  //             setTicketInfo(data.ticket);
  //         } else {
  //             setTicketInfo(null);
  //         }
  //     } catch (error) {
  //         setTicketInfo(null);
  //     }
  // };
  const loadTicketInfo = async (conversationId) => {
    try {
      const { data } = await api.get(`/chat/${conversationId}/ticket`);
      if (data.success) {
        setTicketInfo(data.ticket); // This will be null if no ticket exists
      } else {
        setTicketInfo(null);
      }
    } catch (error) {
      // Only log actual errors, not 404s for missing tickets
      if (error.response?.status !== 404) {
        console.error("Error loading ticket info:", error);
      }
      setTicketInfo(null);
    }
  };

  // FIXED: Handle conversation escalation with proper state updates
  const onConversationEscalated = (data) => {
    if (data.conversation_id === activeConversationId) {
      console.log("Conversation escalated:", data);

      // Update conversation status in both conversations list and active conversation
      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === data.conversation_id
            ? { ...conv, status: "escalated" }
            : conv
        )
      );

      // ADDED: Update the active conversation status
      setActiveConversation((prev) =>
        prev && prev.id === data.conversation_id
          ? { ...prev, status: "escalated" }
          : prev
      );

      // Clear any existing errors
      setConnectionError(null);

      // Add a system message to indicate escalation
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
  };

  // FIXED: Handle conversation status updates with proper state management
  const onConversationStatusUpdated = (data) => {
    if (data.conversation_id === activeConversationId) {
      console.log("Conversation status updated:", data);

      // Update conversation status in conversations list
      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === data.conversation_id
            ? { ...conv, status: data.status }
            : conv
        )
      );

      // ADDED: Update the active conversation status
      setActiveConversation((prev) =>
        prev && prev.id === data.conversation_id
          ? { ...prev, status: data.status }
          : prev
      );

      // Reload ticket info if escalated
      if (data.status === "escalated") {
        loadTicketInfo(data.conversation_id);
      }
    }
  };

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
      // Refresh conversations to show ticket status
      fetchInitialData();
    };

    if (socket.isConnected()) {
      socket.on("new_message", onNewMessage);
      socket.on("admin_typing", onTyping);
      socket.on("new_ticket", onNewTicket);
      socket.on("conversation_escalated", onConversationEscalated);
      socket.on("conversation_status_updated", onConversationStatusUpdated);
    }

    return () => {
      if (socket.isConnected()) {
        socket.off("new_message", onNewMessage);
        socket.off("admin_typing", onTyping);
        socket.off("new_ticket", onNewTicket);
        socket.off("conversation_escalated", onConversationEscalated);
        socket.off("conversation_status_updated", onConversationStatusUpdated);
      }
    };
  }, [user, authLoading, activeConversationId, fetchInitialData]);

  useEffect(scrollToBottom, [messages]);

  useEffect(() => {
    if (activeConversationId && socket.isConnected()) {
      socket.emit("join_conversation", {
        conversation_id: activeConversationId,
      });
    }
  }, [activeConversationId]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || !activeConversationId) return;

    // ADDED: Check if conversation is escalated before sending - Block immediately
    if (!isAdmin && activeConversation?.status === "escalated") {
      console.log("Message blocked: Conversation is escalated");
      setConnectionError(
        "This conversation has been escalated to a human agent. Please wait for their response."
      );
      return;
    }

    // ADDED: Check other non-open statuses
    if (
      !isAdmin &&
      activeConversation?.status &&
      !["open", "assigned"].includes(activeConversation.status)
    ) {
      console.log(
        `Message blocked: Conversation status is ${activeConversation.status}`
      );
      setConnectionError(
        `Cannot send messages. Conversation is ${activeConversation.status}.`
      );
      return;
    }

    const eventName =
      user.userType === "admin" ? "admin_typing" : "user_typing";
    if (socket.isConnected()) {
      socket.emit(eventName, {
        conversation_id: activeConversationId,
        is_typing: false,
      });
    }
    clearTimeout(typingTimeoutRef.current);

    const tempId = `temp-${Date.now()}-${Math.random()
      .toString(36)
      .substr(2, 9)}`;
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
      const response = await api.post(
        `/chat/${activeConversationId}/messages`,
        { content: currentMessage }
      );

      if (response.data.success) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === tempId ? { ...response.data.message, sender: user } : m
          )
        );

        // Clear any connection errors on successful send
        setConnectionError(null);
      }
    } catch (error) {
      console.error("Failed to send message:", error);
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setNewMessage(currentMessage);

      // IMPROVED: Better error messages
      if (error.response?.status === 403) {
        setConnectionError(
          error.response.data.error ||
            "You cannot send messages in this conversation."
        );
      } else {
        setConnectionError(`Send Error: ${error.message}`);
      }
    }
  };

  const handleSatisfactionResponse = async (satisfied) => {
    setShowSatisfactionModal(false);

    try {
      const response = await api.post("/chat/satisfaction-check", {
        conversation_id: activeConversationId,
        satisfied: satisfied,
      });

      if (response.data.success) {
        if (response.data.ticket_created) {
          setTicketInfo(response.data.ticket);
          // Refresh conversations to show ticket status
          fetchInitialData();
        }
      }
    } catch (error) {
      console.error("Failed to handle satisfaction response:", error);
    }
  };

  const handleTypingChange = (e) => {
    setNewMessage(e.target.value);

    // ADDED: Don't send typing indicator if escalated
    if (!isAdmin && activeConversation?.status === "escalated") {
      return;
    }

    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);

    if (socket.isConnected()) {
      const eventName =
        user.userType === "admin" ? "admin_typing" : "user_typing";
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
        setActiveConversation(newConv); // ADDED: Set active conversation
        setSearchParams({ conversation_id: newConv.id });

        try {
          const msgResponse = await api.get(`/chat/${newConv.id}/messages`);
          if (msgResponse.data.success) {
            setMessages(msgResponse.data.messages);
          }
        } catch (error) {
          console.error(
            "Failed to fetch messages for new conversation:",
            error
          );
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

    // ADDED: Set the active conversation from the conversations list
    const selectedConv = conversations.find((c) => c.id === convId);
    if (selectedConv) {
      setActiveConversation(selectedConv);
      console.log(
        `Selected conversation ${convId} with status:`,
        selectedConv.status
      );
    }

    try {
      const { data } = await api.get(`/chat/${convId}/messages`);
      if (data.success) {
        setMessages(data.messages);
      }

      // Load ticket info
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
      const { data } = await api.post(
        `/chat/${activeConversationId}/create-ticket`,
        {
          reason: "manual_admin_escalation",
        }
      );

      if (data.success) {
        setTicketInfo(data.ticket);
        // Refresh conversations to show ticket status
        fetchInitialData();
      }
    } catch (error) {
      console.error("Failed to create ticket:", error);
    }
  };

  const handleUpdateConversationStatus = async (status) => {
    if (!activeConversationId) return;

    try {
      const { data } = await api.put(`/chat/${activeConversationId}/status`, {
        status,
      });
      if (data.success) {
        setConversations((prev) =>
          prev.map((conv) =>
            conv.id === activeConversationId
              ? { ...conv, status: status }
              : conv
          )
        );
        // ADDED: Update active conversation status
        setActiveConversation((prev) =>
          prev ? { ...prev, status: status } : null
        );
      }
    } catch (error) {
      console.error("Failed to update conversation status:", error);
    }
  };

  // REMOVED: const activeConversation = conversations.find(c => c.id === activeConversationId);
  // Now using the activeConversation state directly
  const isAdmin = user?.userType === "admin";

  // ADDED: Helper function to determine if messaging is disabled
  const isMessagingDisabled = () => {
    if (isAdmin) return false; // Admins can always message
    if (!activeConversation) return true;

    // Users cannot message if conversation is escalated or not open
    return !["open", "assigned"].includes(activeConversation.status);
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
      {/* Connection Error Banner */}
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

      {/* Conversations Sidebar */}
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

      {/* Chat Area */}
      <div className="w-2/3 flex flex-col">
        {activeConversation ? (
          <>
            {/* Chat Header */}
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
                      User: {activeConversation.user.name} (
                      {activeConversation.user.email})
                    </p>
                  )}
                  {ticketInfo && ticketInfo.status === "open" && (
                    <p className="text-sm text-orange-600">
                      ⚡ Priority: {ticketInfo.priority} | Escalated to Human
                      Agent
                      {ticketInfo.assigned_agent_info && (
                        <span className="ml-2">
                          • Agent: {ticketInfo.assigned_agent_info.name}
                        </span>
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
                        : "bg-gray-100 text-gray-800"
                    }`}
                  >
                    {activeConversation.status === "escalated"
                      ? "With Agent"
                      : activeConversation.status}
                  </span>

                  {/* Socket Status Indicator */}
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
                          onClick={() =>
                            handleUpdateConversationStatus("resolved")
                          }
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

            {/* Messages Area */}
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

            {/* Message Input - IMPROVED with better disabled state handling */}
            <div className="p-4 border-t bg-white">
              <form onSubmit={handleSendMessage} className="flex gap-2">
                <Input
                  type="text"
                  value={newMessage}
                  onChange={handleTypingChange}
                  placeholder={
                    isMessagingDisabled()
                      ? activeConversation.status === "escalated"
                        ? "Conversation escalated to human agent - Please wait for response..."
                        : `Conversation is ${activeConversation.status} - Cannot send messages`
                      : "Type a message..."
                  }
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

              {/* Enhanced status messages */}
              {isMessagingDisabled() && (
                <div className="mt-2 p-3 bg-gray-50 rounded-lg border-l-4 border-orange-400">
                  {activeConversation.status === "escalated" ? (
                    <div className="text-sm">
                      <div className="flex items-center text-orange-600 mb-1">
                        <span className="mr-2">🔄</span>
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
                  ) : activeConversation.status === "resolved" ? (
                    <div className="text-sm">
                      <div className="flex items-center text-green-600 mb-1">
                        <span className="mr-2">✅</span>
                        <span className="font-medium">
                          Conversation Resolved
                        </span>
                      </div>
                      <p className="text-gray-600">
                        This conversation has been marked as resolved. Contact
                        support if you need further assistance.
                      </p>
                    </div>
                  ) : (
                    <div className="text-sm">
                      <div className="flex items-center text-gray-600 mb-1">
                        <span className="mr-2">⏸️</span>
                        <span className="font-medium">
                          Conversation {activeConversation.status}
                        </span>
                      </div>
                      <p className="text-gray-600">
                        This conversation is currently{" "}
                        <span className="font-medium">
                          {activeConversation.status}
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

      {/* New Chat Modal */}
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

      {/* Satisfaction Check Modal - REMOVED AUTO TRIGGER */}
      {showSatisfactionModal && (
        <Modal
          isOpen={showSatisfactionModal}
          onClose={() => setShowSatisfactionModal(false)}
          title="How was my help?"
        >
          <div className="flex flex-col gap-4">
            <p className="text-gray-600">
              Was I able to resolve your question satisfactorily?
            </p>

            <div className="flex justify-center gap-4">
              <Button
                onClick={() => handleSatisfactionResponse(true)}
                className="bg-green-500 hover:bg-green-600"
              >
                ✅ Yes, resolved
              </Button>
              <Button
                onClick={() => handleSatisfactionResponse(false)}
                className="bg-red-500 hover:bg-red-600"
              >
                ❌ No, need more help
              </Button>
            </div>

            <p className="text-sm text-gray-500 text-center">
              If you need more help, I'll create a support ticket for you.
            </p>
          </div>
        </Modal>
      )}
    </div>
  );
}
