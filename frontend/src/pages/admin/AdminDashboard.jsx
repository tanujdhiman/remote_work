import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import useAuth from '../../hooks/useAuth';
import api from '../../services/api';

const AdminStatCard = ({ title, value, icon, color, subtitle }) => (
    <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-blue-500">
        <div className="flex items-center justify-between">
            <div className="flex-1">
                <p className="text-sm font-medium text-gray-500 uppercase tracking-wider">{title}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
                {subtitle && <p className="text-sm text-gray-600 mt-1">{subtitle}</p>}
            </div>
            <div className={`text-4xl ${color} opacity-80`}>{icon}</div>
        </div>
    </div>
);

const RecentActivityCard = ({ conversation }) => (
    <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">
        <div className="flex items-center space-x-3">
            <img 
                src={conversation.user?.avatar || 'https://ui-avatars.com/api/?name=?'} 
                alt={conversation.user?.name} 
                className="w-12 h-12 rounded-full border-2 border-gray-200"
            />
            <div>
                <p className="font-semibold text-blue-600 hover:text-blue-700">
                    <Link to={`/chat?conversation_id=${conversation.id}`}>
                        {conversation.subject}
                    </Link>
                </p>
                <p className="text-sm text-gray-500">
                    From: {conversation.user?.name || 'Unknown User'}
                </p>
                <p className="text-xs text-gray-400">
                    {new Date(conversation.updated_at).toLocaleString()}
                </p>
            </div>
        </div>
        <div className="text-right">
            <span className={`px-3 py-1 text-xs font-medium rounded-full ${
                conversation.status === 'open' 
                    ? 'bg-green-100 text-green-800' 
                    : conversation.status === 'pending'
                    ? 'bg-yellow-100 text-yellow-800'
                    : conversation.status === 'escalated'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-gray-100 text-gray-800'
            }`}>
                {conversation.status}
            </span>
            {conversation.priority && (
                <span className={`block mt-1 px-2 py-1 text-xs rounded-full ${
                    conversation.priority === 'high' 
                        ? 'bg-red-100 text-red-800' 
                        : conversation.priority === 'medium'
                        ? 'bg-yellow-100 text-yellow-800'
                        : 'bg-gray-100 text-gray-800'
                }`}>
                    {conversation.priority}
                </span>
            )}
        </div>
    </div>
);

const TicketCard = ({ ticket }) => (
    <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">
        <div className="flex items-center space-x-3">
            <div className={`w-3 h-3 rounded-full ${
                ticket.priority === 'urgent' ? 'bg-red-500' :
                ticket.priority === 'high' ? 'bg-orange-500' :
                ticket.priority === 'medium' ? 'bg-yellow-500' : 'bg-green-500'
            }`}></div>
            <div>
                <p className="font-semibold text-blue-600 hover:text-blue-700">
                    <Link to={`/chat?conversation_id=${ticket.conversation_id}`}>
                        #{ticket.id} - {ticket.subject}
                    </Link>
                </p>
                <p className="text-sm text-gray-500">
                    User: {ticket.user?.name || 'Unknown'}
                </p>
                <p className="text-xs text-gray-400">
                    Created: {new Date(ticket.created_at).toLocaleString()}
                </p>
            </div>
        </div>
        <div className="text-right">
            <span className={`px-3 py-1 text-xs font-medium rounded-full ${
                ticket.status === 'open' 
                    ? 'bg-red-100 text-red-800' 
                    : ticket.status === 'ai_handling'
                    ? 'bg-blue-100 text-blue-800'
                    : 'bg-gray-100 text-gray-800'
            }`}>
                {ticket.status === 'ai_handling' ? 'AI Handling' : ticket.status}
            </span>
            <span className={`block mt-1 px-2 py-1 text-xs rounded-full ${
                ticket.priority === 'urgent' ? 'bg-red-100 text-red-800' :
                ticket.priority === 'high' ? 'bg-orange-100 text-orange-800' :
                ticket.priority === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                'bg-green-100 text-green-800'
            }`}>
                {ticket.priority}
            </span>
        </div>
    </div>
);

export default function AdminDashboard() {
    const { user, loading: authLoading, refreshSession } = useAuth();
    const [data, setData] = useState(null);
    const [tickets, setTickets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [ticketsLoading, setTicketsLoading] = useState(true);
    const [error, setError] = useState('');

    const fetchTickets = async () => {
        try {
            console.log('🎫 Fetching tickets for dashboard...');
            
            // Use params for better URL handling
            const response = await api.get('/tickets/', {
                params: {
                    status: 'open',
                    per_page: 5
                }
            });
            
            if (response.data.success) {
                console.log('✅ Tickets loaded:', response.data.tickets.length);
                setTickets(response.data.tickets);
            } else {
                console.log('❌ Failed to load tickets:', response.data.error);
            }
        } catch (error) {
            console.error('🚨 Failed to fetch tickets:', error);
            
            // If it's an auth error, try refreshing session
            if (error.response?.status === 401) {
                console.log('🔄 Auth error, refreshing session...');
                await refreshSession();
            }
        } finally {
            setTicketsLoading(false);
        }
    };

    useEffect(() => {
        const fetchData = async () => {
            if (user?.userType !== 'admin') {
                setLoading(false);
                return;
            }
            
            try {
                console.log('📊 Fetching admin dashboard data...');
                
                const response = await api.get('/admin/dashboard-data');
                if(response.data.success) {
                    console.log('✅ Dashboard data loaded');
                    setData(response.data);
                } else {
                    console.log('❌ Dashboard data failed:', response.data.error);
                    setError(response.data.error || "Failed to load admin data.");
                }
                
                // Fetch tickets separately
                await fetchTickets();
                
            } catch (err) {
                console.error("🚨 Failed to fetch admin dashboard data", err);
                
                // If it's an auth error, try refreshing session
                if (err.response?.status === 401) {
                    console.log('🔄 Auth error, refreshing session...');
                    await refreshSession();
                } else {
                    setError("An error occurred while fetching admin data.");
                }
            } finally {
                setLoading(false);
            }
        };
        
        // Only fetch if user is loaded and is admin
        if (!authLoading && user) {
            fetchData();
        } else if (!authLoading && !user) {
            setLoading(false);
        }
    }, [user, authLoading, refreshSession]);

    // Show loading if auth is still loading
    if (authLoading || loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="h-64 bg-gray-200 rounded-lg"></div>
                </div>
            </div>
        );
    }
    
    // Check if user is admin
    if (user?.userType !== 'admin') {
        return (
            <div className="p-8 text-center">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Access Denied</div>
                    <p className="text-red-600">You must be an admin to access this page.</p>
                    <p className="text-sm text-gray-600 mt-2">Current user type: {user?.userType || 'Not logged in'}</p>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8 text-center">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Error</div>
                    <p className="text-red-600">{error}</p>
                    <button 
                        onClick={() => window.location.reload()} 
                        className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
                    >
                        Retry
                    </button>
                </div>
            </div>
        );
    }
    
    const { stats, recent_conversations } = data;

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900">Admin Dashboard</h1>
                <p className="text-gray-600 mt-2">Welcome back, {user.name}! Here's your overview for today.</p>
            </div>
            
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                <AdminStatCard 
                    title="Total Conversations" 
                    value={stats.conversations.total} 
                    icon="💬" 
                    color="text-blue-500"
                    subtitle={`${stats.conversations.open} open`}
                />
                <AdminStatCard 
                    title="Active Users" 
                    value={stats.users.total} 
                    icon="👥" 
                    color="text-green-500"
                    subtitle="registered users"
                />
                <AdminStatCard 
                    title="Resolution Rate" 
                    value={`${stats.resolution_rate}%`} 
                    icon="✅" 
                    color="text-purple-500"
                    subtitle="conversations resolved"
                />
                <AdminStatCard 
                    title="Average Rating" 
                    value={stats.avg_rating.toFixed(1)} 
                    icon="⭐" 
                    color="text-yellow-500"
                    subtitle="user satisfaction"
                />
            </div>

            {/* Main Content Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Recent Conversations */}
                <div>
                    <div className="bg-white rounded-lg shadow-md p-6">
                        <div className="flex justify-between items-center mb-6">
                            <h2 className="text-xl font-bold text-gray-900">Recent Conversations</h2>
                            <Link 
                                to="/admin/conversations" 
                                className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                            >
                                View All →
                            </Link>
                        </div>
                        
                        <div className="space-y-4">
                            {recent_conversations && recent_conversations.length > 0 ? (
                                recent_conversations.map(convo => (
                                    <RecentActivityCard key={convo.id} conversation={convo} />
                                ))
                            ) : (
                                <div className="text-center py-8 text-gray-500">
                                    <div className="text-4xl mb-2">📭</div>
                                    <p>No recent conversations</p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>

                {/* Open Support Tickets */}
                <div>
                    <div className="bg-white rounded-lg shadow-md p-6">
                        <div className="flex justify-between items-center mb-6">
                            <h2 className="text-xl font-bold text-gray-900">Open Support Tickets</h2>
                            <Link 
                                to="/admin/tickets" 
                                className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                            >
                                View All Tickets →
                            </Link>
                        </div>
                        
                        <div className="space-y-4">
                            {ticketsLoading ? (
                                <div className="text-center py-8">
                                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                                    <p className="mt-2 text-gray-500">Loading tickets...</p>
                                </div>
                            ) : tickets.length > 0 ? (
                                tickets.map(ticket => (
                                    <TicketCard key={ticket.id} ticket={ticket} />
                                ))
                            ) : (
                                <div className="text-center py-8 text-gray-500">
                                    <div className="text-4xl mb-2">🎫</div>
                                    <p>No open tickets</p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* Quick Actions and System Status */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mt-8">
                {/* Quick Actions */}
                <div className="lg:col-span-2">
                    <div className="bg-white rounded-lg shadow-md p-6">
                        <h3 className="text-lg font-bold text-gray-900 mb-4">Quick Actions</h3>
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            <Link 
                                to="/chat" 
                                className="block w-full p-4 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">💬</span>
                                    <div>
                                        <p className="font-medium text-blue-900">Live Chat</p>
                                        <p className="text-sm text-blue-700">Respond to messages</p>
                                    </div>
                                </div>
                            </Link>
                            
                            <Link 
                                to="/admin/conversations" 
                                className="block w-full p-4 bg-green-50 hover:bg-green-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">📋</span>
                                    <div>
                                        <p className="font-medium text-green-900">Manage Conversations</p>
                                        <p className="text-sm text-green-700">View all conversations</p>
                                    </div>
                                </div>
                            </Link>
                            
                            <Link 
                                to="/admin/tickets" 
                                className="block w-full p-4 bg-orange-50 hover:bg-orange-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">🎫</span>
                                    <div>
                                        <p className="font-medium text-orange-900">Support Tickets</p>
                                        <p className="text-sm text-orange-700">Manage CS tickets</p>
                                    </div>
                                </div>
                            </Link>
                            
                            <Link 
                                to="/admin/analytics" 
                                className="block w-full p-4 bg-purple-50 hover:bg-purple-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">📊</span>
                                    <div>
                                        <p className="font-medium text-purple-900">Analytics</p>
                                        <p className="text-sm text-purple-700">View detailed reports</p>
                                    </div>
                                </div>
                            </Link>
                            
                            <Link 
                                to="/admin/users" 
                                className="block w-full p-4 bg-indigo-50 hover:bg-indigo-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">👥</span>
                                    <div>
                                        <p className="font-medium text-indigo-900">User Management</p>
                                        <p className="text-sm text-indigo-700">Manage users</p>
                                    </div>
                                </div>
                            </Link>
                            
                            <Link 
                                to="/admin/knowledge-base" 
                                className="block w-full p-4 bg-teal-50 hover:bg-teal-100 rounded-lg transition-colors"
                            >
                                <div className="flex items-center">
                                    <span className="text-2xl mr-3">📚</span>
                                    <div>
                                        <p className="font-medium text-teal-900">Knowledge Base</p>
                                        <p className="text-sm text-teal-700">Manage articles</p>
                                    </div>
                                </div>
                            </Link>
                        </div>
                    </div>
                </div>

                {/* System Status */}
                <div>
                    <div className="bg-white rounded-lg shadow-md p-6">
                        <h3 className="text-lg font-bold text-gray-900 mb-4">System Status</h3>
                        <div className="space-y-3">
                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">AI Assistant</span>
                                <span className="flex items-center">
                                    <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                                    <span className="text-sm text-green-600">Online</span>
                                </span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">Database</span>
                                <span className="flex items-center">
                                    <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                                    <span className="text-sm text-green-600">Connected</span>
                                </span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">Real-time Chat</span>
                                <span className="flex items-center">
                                    <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                                    <span className="text-sm text-green-600">Active</span>
                                </span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">Ticket System</span>
                                <span className="flex items-center">
                                    <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                                    <span className="text-sm text-green-600">Running</span>
                                </span>
                            </div>
                        </div>
                    </div>

                    {/* Quick Stats */}
                    <div className="bg-white rounded-lg shadow-md p-6 mt-6">
                        <h3 className="text-lg font-bold text-gray-900 mb-4">Today's Overview</h3>
                        <div className="space-y-3">
                            <div className="flex justify-between">
                                <span className="text-sm text-gray-600">New Conversations</span>
                                <span className="text-sm font-semibold text-gray-900">
                                    {stats.conversations.today || 0}
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-sm text-gray-600">Open Tickets</span>
                                <span className="text-sm font-semibold text-gray-900">
                                    {tickets.length}
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-sm text-gray-600">AI Success Rate</span>
                                <span className="text-sm font-semibold text-green-600">
                                    {stats.ai_success_rate || 85}%
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-sm text-gray-600">Avg Response Time</span>
                                <span className="text-sm font-semibold text-gray-900">
                                    {stats.avg_response_time || '2m 30s'}
                                </span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
