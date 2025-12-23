import React from 'react';

const Message = ({ message, isOwnMessage, showAIBadge = false, showSystemBadge = false }) => {
    const formatTime = (timestamp) => {
        return new Date(timestamp).toLocaleTimeString([], { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    };

    const getAvatarUrl = (sender) => {
        if (showAIBadge) {
            return '/interactly.jpg';
        }
        if (showSystemBadge) {
            return '/system-avatar.png';
        }
        return sender?.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(sender?.name || 'User')}&background=random`;
    };

    const getSenderName = (sender) => {
        if (showAIBadge) {
            return 'Ari';
        }
        if (showSystemBadge) {
            return 'System';
        }
        return sender?.name || 'User';
    };

    // ADDED: Function to render markdown-style bold text
    const renderTextWithBold = (text) => {
        if (!text) return '';
        
        // Split text by **bold** patterns
        const parts = text.split(/(\*\*[^*]+\*\*)/g);
        
        return parts.map((part, index) => {
            // Check if this part is bold (surrounded by **)
            if (part.startsWith('**') && part.endsWith('**')) {
                const boldText = part.slice(2, -2); // Remove ** from both ends
                return <strong key={index} className="font-bold">{boldText}</strong>;
            }
            return part;
        });
    };

    // Function to handle file attachments
    const renderAttachments = () => {
        if (!message.attachments || message.attachments.length === 0) return null;

        return (
            <div className="mt-2 space-y-2">
                {message.attachments.map((file, index) => (
                    <div key={index} className="flex items-center space-x-2 p-2 bg-gray-100 rounded-md">
                        <div className="flex-shrink-0">
                            {file.type?.startsWith('image/') ? (
                                <img 
                                    src={file.url} 
                                    alt={file.name}
                                    className="w-12 h-12 object-cover rounded"
                                    onClick={() => window.open(file.url, '_blank')}
                                    style={{ cursor: 'pointer' }}
                                />
                            ) : (
                                <div className="w-12 h-12 bg-blue-100 rounded flex items-center justify-center">
                                    <span className="text-xl">
                                        {file.type === 'application/pdf' ? '📄' : 
                                         file.type?.includes('word') ? '📝' : 
                                         file.type === 'text/plain' ? '📋' : '📎'}
                                    </span>
                                </div>
                            )}
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-gray-900 truncate">{file.name}</p>
                            <p className="text-xs text-gray-500">
                                {file.size ? `${(file.size / 1024).toFixed(1)} KB` : 'File'}
                            </p>
                        </div>
                        <a
                            href={file.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="flex-shrink-0 text-blue-600 hover:text-blue-700"
                            title="Download"
                        >
                            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                            </svg>
                        </a>
                    </div>
                ))}
            </div>
        );
    };

    // Function to detect and render file mentions in message content
    const renderContentWithFiles = (content) => {
        if (!content) return '';
        
        // Detect file attachment patterns like "📎 filename.ext"
        const filePattern = /📎\s+([^\n]+)/g;
        const parts = content.split(filePattern);
        
        if (parts.length === 1) {
            // No file patterns found, return content with bold text processing
            return renderTextWithBold(content);
        }
        
        // Render content with file references highlighted and bold text
        return parts.map((part, index) => {
            if (index % 2 === 1) {
                // This is a filename
                return (
                    <span key={index} className="inline-flex items-center px-2 py-1 bg-blue-100 text-blue-800 rounded-full text-xs font-medium mr-1">
                        📎 {part}
                    </span>
                );
            }
            // Process bold text in regular content parts
            return <span key={index}>{renderTextWithBold(part)}</span>;
        });
    };

    return (
        <div className={`flex gap-3 mb-4 ${isOwnMessage ? 'justify-end' : 'justify-start'}`}>
            {!isOwnMessage && (
                <div className="flex-shrink-0">
                    <img 
                        src={getAvatarUrl(message.sender)} 
                        alt={getSenderName(message.sender)}
                        className="w-8 h-8 rounded-full"
                    />
                </div>
            )}
            
            <div className={`max-w-xs lg:max-w-md ${isOwnMessage ? 'order-1' : 'order-2'}`}>
                <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium text-gray-700">
                        {getSenderName(message.sender)}
                    </span>
                    
                    {showAIBadge && (
                        <span className="bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded-full font-medium flex items-center">
                            🤖 AI Assistant
                        </span>
                    )}
                    
                    {showSystemBadge && (
                        <span className="bg-gray-100 text-gray-800 text-xs px-2 py-1 rounded-full font-medium flex items-center">
                            ⚙️ System
                        </span>
                    )}
                    
                    <span className="text-xs text-gray-500">
                        {formatTime(message.created_at)}
                    </span>
                </div>
                
                <div className={`px-4 py-2 rounded-lg ${
                    isOwnMessage 
                        ? 'bg-blue-500 text-white' 
                        : showAIBadge 
                        ? 'bg-blue-50 text-blue-900 border border-blue-200' 
                        : showSystemBadge
                        ? 'bg-gray-100 text-gray-900 border border-gray-300'
                        : 'bg-gray-100 text-gray-900'
                }`}>
                    <div className="text-sm whitespace-pre-wrap">
                        {renderContentWithFiles(message.content)}
                    </div>
                    
                    {/* Render file attachments */}
                    {renderAttachments()}
                </div>
                
                {message.message_type && message.message_type !== 'text' && (
                    <div className="mt-1">
                        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">
                            {message.message_type}
                        </span>
                    </div>
                )}
            </div>
            
            {isOwnMessage && (
                <div className="flex-shrink-0 order-2">
                    <img 
                        src={getAvatarUrl(message.sender)} 
                        alt={getSenderName(message.sender)}
                        className="w-8 h-8 rounded-full"
                    />
                </div>
            )}
        </div>
    );
};

export default Message;
