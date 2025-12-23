import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { Button } from '../../components/ui';

const StatusBadge = ({ status }) => {
    const statusStyles = {
        'open': 'bg-green-100 text-green-800',
        'pending': 'bg-yellow-100 text-yellow-800',
        'resolved': 'bg-gray-100 text-gray-800',
        'assigned': 'bg-blue-100 text-blue-800'
    };

    return (
        <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${statusStyles[status] || 'bg-gray-100 text-gray-800'}`}>
            {status}
        </span>
    );
};

const PriorityBadge = ({ priority }) => {
    const priorityStyles = {
        'high': 'bg-red-100 text-red-800',
        'medium': 'bg-yellow-100 text-yellow-800',
        'low': 'bg-green-100 text-green-800'
    };

    return (
        <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${priorityStyles[priority] || 'bg-gray-100 text-gray-800'}`}>
            {priority}
        </span>
    );
};

const ConversationRow = ({ conversation, onStatusUpdate }) => {
    const [isUpdating, setIsUpdating] = useState(false);

    const handleStatusChange = async (newStatus) => {
        setIsUpdating(true);
        try {
            const response = await api.put(`/admin/conversations/${conversation.id}/status`, { status: newStatus });
            if (response.data.success) {
                onStatusUpdate(conversation.id, newStatus);
            }
        } catch (error) {
            console.error("Failed to update conversation status", error);
        } finally {
            setIsUpdating(false);
        }
    };

    return (
        <tr className="hover:bg-gray-50">
            <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex items-center">
                    <img 
                        className="h-10 w-10 rounded-full" 
                        src={conversation.user?.avatar || 'https://ui-avatars.com/api/?name=?'} 
                        alt={conversation.user?.name || 'Unknown'} 
                    />
                    <div className="ml-4">
                        <div className="text-sm font-medium text-gray-900">
                            {conversation.user?.name || 'Unknown User'}
                        </div>
                        <div className="text-sm text-gray-500">
                            {conversation.user?.email || 'No email'}
                        </div>
                    </div>
                </div>
            </td>
            <td className="px-6 py-4">
                <div className="text-sm text-gray-900 font-medium">
                    <Link 
                        to={`/chat?conversation_id=${conversation.id}`}
                        className="hover:text-blue-600"
                    >
                        {conversation.subject}
                    </Link>
                </div>
                {conversation.last_message && (
                    <div className="text-sm text-gray-500 mt-1 truncate max-w-xs">
                        {conversation.last_message.content}
                    </div>
                )}
            </td>
            <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex flex-col gap-1">
                    <StatusBadge status={conversation.status} />
                    {conversation.priority && (
                        <PriorityBadge priority={conversation.priority} />
                    )}
                </div>
            </td>
            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                <div className="flex flex-col">
                    <span>{new Date(conversation.updated_at).toLocaleDateString()}</span>
                    <span className="text-xs">{new Date(conversation.updated_at).toLocaleTimeString()}</span>
                </div>
            </td>
            <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex gap-2">
                    <Link to={`/chat?conversation_id=${conversation.id}`}>
                        <Button size="sm" variant="outline">
                            View
                        </Button>
                    </Link>
                    {conversation.status !== 'resolved' && (
                        <Button 
                            size="sm" 
                            variant="outline"
                            onClick={() => handleStatusChange('resolved')}
                            disabled={isUpdating}
                        >
                            {isUpdating ? 'Updating...' : 'Resolve'}
                        </Button>
                    )}
                    {conversation.status === 'resolved' && (
                        <Button 
                            size="sm" 
                            variant="outline"
                            onClick={() => handleStatusChange('open')}
                            disabled={isUpdating}
                        >
                            {isUpdating ? 'Updating...' : 'Reopen'}
                        </Button>
                    )}
                </div>
            </td>
        </tr>
    );
};

export default function AdminConversations() {
    const [conversations, setConversations] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [filter, setFilter] = useState('all');
    const [sortBy, setSortBy] = useState('updated_at');
    const [sortOrder, setSortOrder] = useState('desc');

    useEffect(() => {
        fetchConversations();
    }, []);

    const fetchConversations = async () => {
        try {
            setLoading(true);
            const response = await api.get('/admin/conversations');
            if (response.data.success) {
                setConversations(response.data.conversations);
            } else {
                setError('Failed to load conversations');
            }
        } catch (error) {
            console.error("Failed to fetch conversations", error);
            setError('An error occurred while loading conversations');
        } finally {
            setLoading(false);
        }
    };

    const handleStatusUpdate = (conversationId, newStatus) => {
        setConversations(prev => 
            prev.map(conv => 
                conv.id === conversationId 
                    ? { ...conv, status: newStatus }
                    : conv
            )
        );
    };

    const filteredConversations = conversations.filter(conv => {
        if (filter === 'all') return true;
        return conv.status === filter;
    });

    const sortedConversations = [...filteredConversations].sort((a, b) => {
        let aValue = a[sortBy];
        let bValue = b[sortBy];
        
        if (sortBy === 'updated_at' || sortBy === 'created_at') {
            aValue = new Date(aValue);
            bValue = new Date(bValue);
        }
        
        if (sortOrder === 'asc') {
            return aValue > bValue ? 1 : -1;
        } else {
            return aValue < bValue ? 1 : -1;
        }
    });

    if (loading) {
        return (
            <div className="p-8">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
                    <div className="bg-white shadow rounded-lg p-6">
                        <div className="space-y-4">
                            {[...Array(5)].map((_, i) => (
                                <div key={i} className="flex items-center space-x-4">
                                    <div className="w-10 h-10 bg-gray-200 rounded-full"></div>
                                    <div className="flex-1">
                                        <div className="h-4 bg-gray-200 rounded w-1/4 mb-2"></div>
                                        <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Error</div>
                    <p className="text-red-600">{error}</p>
                    <button 
                        onClick={fetchConversations}
                        className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                    >
                        Retry
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900 mb-2">All Conversations</h1>
                <p className="text-gray-600">Manage and respond to user conversations</p>
            </div>

            {/* Filters and Actions */}
            <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Filter:</label>
                            <select 
                                value={filter} 
                                onChange={(e) => setFilter(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Status</option>
                                <option value="open">Open</option>
                                <option value="pending">Pending</option>
                                <option value="resolved">Resolved</option>
                            </select>
                        </div>
                        
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Sort:</label>
                            <select 
                                value={sortBy} 
                                onChange={(e) => setSortBy(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="updated_at">Last Updated</option>
                                <option value="created_at">Created</option>
                                <option value="subject">Subject</option>
                            </select>
                            
                            <button
                                onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
                                className="px-2 py-1 text-sm border border-gray-300 rounded hover:bg-gray-50"
                            >
                                {sortOrder === 'asc' ? '↑' : '↓'}
                            </button>
                        </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                        <span className="text-sm text-gray-500">
                            {sortedConversations.length} conversation{sortedConversations.length !== 1 ? 's' : ''}
                        </span>
                        <Button onClick={fetchConversations} variant="outline" size="sm">
                            Refresh
                        </Button>
                    </div>
                </div>
            </div>

            {/* Conversations Table */}
            <div className="bg-white shadow-md rounded-lg overflow-hidden">
                {sortedConversations.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">📭</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No conversations found</h3>
                        <p className="text-gray-500">
                            {filter === 'all' 
                                ? "No conversations have been created yet." 
                                : `No conversations with status "${filter}" found.`}
                        </p>
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="min-w-full divide-y divide-gray-200">
                            <thead className="bg-gray-50">
                                <tr>
                                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        User
                                    </th>
                                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        Subject & Last Message
                                    </th>
                                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        Status
                                    </th>
                                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        Last Update
                                    </th>
                                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        Actions
                                    </th>
                                </tr>
                            </thead>
                            <tbody className="bg-white divide-y divide-gray-200">
                                {sortedConversations.map(conversation => (
                                    <ConversationRow 
                                        key={conversation.id} 
                                        conversation={conversation} 
                                        onStatusUpdate={handleStatusUpdate}
                                    />
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {/* Quick Stats */}
            <div className="mt-8 grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-white rounded-lg shadow p-4">
                    <div className="flex items-center">
                        <div className="text-2xl mr-3">📊</div>
                        <div>
                            <p className="text-sm text-gray-500">Total</p>
                            <p className="text-xl font-bold">{conversations.length}</p>
                        </div>
                    </div>
                </div>
                <div className="bg-white rounded-lg shadow p-4">
                    <div className="flex items-center">
                        <div className="text-2xl mr-3">🟢</div>
                        <div>
                            <p className="text-sm text-gray-500">Open</p>
                            <p className="text-xl font-bold">{conversations.filter(c => c.status === 'open').length}</p>
                        </div>
                    </div>
                </div>
                <div className="bg-white rounded-lg shadow p-4">
                    <div className="flex items-center">
                        <div className="text-2xl mr-3">🟡</div>
                        <div>
                            <p className="text-sm text-gray-500">Pending</p>
                            <p className="text-xl font-bold">{conversations.filter(c => c.status === 'pending').length}</p>
                        </div>
                    </div>
                </div>
                <div className="bg-white rounded-lg shadow p-4">
                    <div className="flex items-center">
                        <div className="text-2xl mr-3">✅</div>
                        <div>
                            <p className="text-sm text-gray-500">Resolved</p>
                            <p className="text-xl font-bold">{conversations.filter(c => c.status === 'resolved').length}</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
