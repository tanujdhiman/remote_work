import useAuth from '../hooks/useAuth';

export default function ConversationItem({ conversation, isActive, onClick }) {
    const { user: currentUser } = useAuth();
    const isAdmin = currentUser?.userType === 'admin';
    
    // Get the conversation user (for admins) or use current user (for regular users)
    const conversationUser = isAdmin ? conversation.user : currentUser;
    
    // Get last message content, handling AI messages properly
    const lastMessage = conversation.last_message;
    let lastMessageContent = 'No messages yet.';
    let lastMessageSender = '';
    
    if (lastMessage) {
        lastMessageContent = lastMessage.content || 'No content';
        
        // Determine who sent the last message
        if (lastMessage.sender_id === 'ai_assistant') {
            lastMessageSender = 'Gem AI: ';
        } else if (lastMessage.sender_type === 'user') {
            lastMessageSender = isAdmin ? `${conversationUser?.name || 'User'}: ` : 'You: ';
        } else if (lastMessage.sender_type === 'admin') {
            lastMessageSender = isAdmin ? 'You: ' : 'Admin: ';
        }
    }
    
    const lastMessageTime = conversation.updated_at 
        ? new Date(conversation.updated_at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
        : '';

    // Determine display name for conversation
    let displayName = conversation.subject;
    if (isAdmin && conversationUser) {
        displayName = `${conversationUser.name} - ${conversation.subject}`;
    }

    // Get appropriate avatar - prioritize actual user avatar over generated one
    const getAvatarUrl = () => {
        if (conversationUser?.avatar && conversationUser.avatar !== '' && !conversationUser.avatar.includes('ui-avatars.com')) {
            return conversationUser.avatar;
        }
        
        // If no real avatar, use a proper default or generate one
        if (conversationUser?.name) {
            return `https://ui-avatars.com/api/?name=${encodeURIComponent(conversationUser.name)}&background=3B82F6&color=ffffff&size=48&rounded=true`;
        }
        
        // Final fallback
        return `https://ui-avatars.com/api/?name=User&background=6B7280&color=ffffff&size=48&rounded=true`;
    };

    const avatarUrl = getAvatarUrl();

    return (
        <div
            onClick={onClick}
            className={`flex items-center gap-3 p-3 cursor-pointer border-l-4 transition-colors ${
                isActive 
                    ? 'border-blue-500 bg-blue-50' 
                    : 'border-transparent hover:bg-gray-100'
            }`}
        >
            <div className="relative">
                <img
                    src={avatarUrl}
                    alt={conversationUser?.name || 'User'}
                    className="w-12 h-12 rounded-full object-cover border-2 border-gray-200"
                    onError={(e) => {
                        // Fallback to a better default avatar on error
                        e.target.src = `https://ui-avatars.com/api/?name=${encodeURIComponent(conversationUser?.name || 'User')}&background=3B82F6&color=ffffff&size=48&rounded=true`;
                    }}
                />
                {/* Status indicator for online users */}
                {conversationUser?.status === 'online' && (
                    <span className="absolute bottom-0 right-0 block h-3 w-3 rounded-full bg-green-400 ring-2 ring-white"></span>
                )}
                {/* Priority indicator */}
                {conversation.priority === 'high' && (
                    <span className="absolute -top-1 -right-1 block h-4 w-4 rounded-full bg-red-500 ring-2 ring-white"></span>
                )}
            </div>
            
            <div className="flex-grow overflow-hidden">
                <div className="flex justify-between items-center mb-1">
                    <h3 className="font-semibold text-sm truncate text-gray-900">
                        {displayName}
                    </h3>
                    <div className="flex items-center gap-1">
                        {lastMessageTime && (
                            <span className="text-xs text-gray-500">{lastMessageTime}</span>
                        )}
                        {/* Status badge */}
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                            conversation.status === 'open' 
                                ? 'bg-green-100 text-green-800' 
                                : conversation.status === 'pending'
                                ? 'bg-yellow-100 text-yellow-800'
                                : 'bg-gray-100 text-gray-800'
                        }`}>
                            {conversation.status}
                        </span>
                    </div>
                </div>
                
                <div className="flex items-center gap-1">
                    {/* Show user info for admins */}
                    {isAdmin && conversationUser && (
                        <span className="text-xs text-gray-600 font-medium">
                            {conversationUser.name}
                        </span>
                    )}
                    
                    <p className="text-xs text-gray-500 truncate flex-grow">
                        {lastMessageSender}{lastMessageContent}
                    </p>
                </div>
                
                {/* Additional info for admins */}
                {isAdmin && conversationUser && (
                    <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-gray-400">
                            {conversationUser.email}
                        </span>
                        {conversation.language && (
                            <span className="text-xs bg-gray-100 text-gray-600 px-1 rounded">
                                {conversation.language}
                            </span>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
