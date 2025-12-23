import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button, Input, Modal } from '../../components/ui';
import api from '../../services/api';

const StatusBadge = ({ status }) => (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
        status === 'online' 
            ? 'bg-green-100 text-green-800' 
            : 'bg-gray-100 text-gray-800'
    }`}>
        {status}
    </span>
);

const UserCard = ({ user, onViewDetails }) => (
    <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6 hover:shadow-lg transition-shadow">
        <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-3">
                <img 
                    src={user.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.name)}`}
                    alt={user.name}
                    className="w-12 h-12 rounded-full border-2 border-gray-200"
                />
                <div>
                    <h3 className="text-lg font-semibold text-gray-900">{user.name}</h3>
                    <p className="text-sm text-gray-500">{user.email}</p>
                </div>
            </div>
            <StatusBadge status={user.status} />
        </div>
        
        <div className="grid grid-cols-3 gap-4 mb-4">
            <div className="text-center">
                <div className="text-lg font-bold text-gray-900">{user.conversation_count}</div>
                <div className="text-xs text-gray-500">Conversations</div>
            </div>
            <div className="text-center">
                <div className="text-lg font-bold text-green-600">{user.open_conversations}</div>
                <div className="text-xs text-gray-500">Open</div>
            </div>
            <div className="text-center">
                <div className="text-lg font-bold text-blue-600">{user.resolved_conversations}</div>
                <div className="text-xs text-gray-500">Resolved</div>
            </div>
        </div>

        <div className="flex items-center justify-between mb-4">
            <div className="text-sm text-gray-600">
                <span className="font-medium">Plan:</span> {user.properties?.plan || 'Basic'}
            </div>
            <div className="text-sm text-gray-600">
                <span className="font-medium">Joined:</span> {new Date(user.created_at).toLocaleDateString()}
            </div>
        </div>

        <div className="flex justify-end space-x-2">
            <Button size="sm" variant="outline" onClick={() => onViewDetails(user)}>
                View Details
            </Button>
            <Link to={`/chat?user_id=${user.id}`}>
                <Button size="sm">
                    Chat
                </Button>
            </Link>
        </div>
    </div>
);

const UserDetailsModal = ({ user, onClose }) => {
    if (!user) return null;

    return (
        <Modal isOpen={true} onClose={onClose} title="User Details" size="lg">
            <div className="space-y-6">
                {/* User Info */}
                <div className="flex items-center space-x-4">
                    <img 
                        src={user.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.name)}`}
                        alt={user.name}
                        className="w-16 h-16 rounded-full border-2 border-gray-200"
                    />
                    <div>
                        <h3 className="text-xl font-semibold text-gray-900">{user.name}</h3>
                        <p className="text-gray-600">{user.email}</p>
                        <StatusBadge status={user.status} />
                    </div>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="bg-gray-50 rounded-lg p-4 text-center">
                        <div className="text-2xl font-bold text-gray-900">{user.stats?.total_conversations || 0}</div>
                        <div className="text-sm text-gray-500">Total Conversations</div>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-4 text-center">
                        <div className="text-2xl font-bold text-green-600">{user.stats?.open_conversations || 0}</div>
                        <div className="text-sm text-gray-500">Open</div>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-4 text-center">
                        <div className="text-2xl font-bold text-blue-600">{user.stats?.resolved_conversations || 0}</div>
                        <div className="text-sm text-gray-500">Resolved</div>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-4 text-center">
                        <div className="text-2xl font-bold text-red-600">{user.stats?.unread_notifications || 0}</div>
                        <div className="text-sm text-gray-500">Unread</div>
                    </div>
                </div>

                {/* User Properties */}
                <div>
                    <h4 className="text-lg font-semibold text-gray-900 mb-3">Account Information</h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Plan</label>
                            <p className="mt-1 text-sm text-gray-900">{user.properties?.plan || 'Basic'}</p>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Company</label>
                            <p className="mt-1 text-sm text-gray-900">{user.properties?.company || 'N/A'}</p>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Signup Date</label>
                            <p className="mt-1 text-sm text-gray-900">{new Date(user.created_at).toLocaleDateString()}</p>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Last Activity</label>
                            <p className="mt-1 text-sm text-gray-900">{new Date(user.updated_at || user.created_at).toLocaleDateString()}</p>
                        </div>
                    </div>
                </div>

                {/* Recent Conversations */}
                <div>
                    <h4 className="text-lg font-semibold text-gray-900 mb-3">Recent Conversations</h4>
                    <div className="space-y-3 max-h-64 overflow-y-auto">
                        {user.conversations?.slice(0, 5).map(conversation => (
                            <div key={conversation.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                                <div>
                                    <h5 className="font-medium text-gray-900">{conversation.subject}</h5>
                                    <p className="text-sm text-gray-600">{new Date(conversation.created_at).toLocaleDateString()}</p>
                                </div>
                                <div className="flex items-center space-x-2">
                                    <StatusBadge status={conversation.status} />
                                    <Link to={`/chat?conversation_id=${conversation.id}`}>
                                        <Button size="sm" variant="outline">View</Button>
                                    </Link>
                                </div>
                            </div>
                        )) || (
                            <p className="text-gray-500 text-center py-4">No conversations yet</p>
                        )}
                    </div>
                </div>

                {/* Actions */}
                <div className="flex justify-end space-x-3">
                    <Button variant="outline" onClick={onClose}>
                        Close
                    </Button>
                    <Link to={`/chat?user_id=${user.id}`}>
                        <Button>
                            Start Chat
                        </Button>
                    </Link>
                </div>
            </div>
        </Modal>
    );
};

export default function AdminUsers() {
    const [users, setUsers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [searchTerm, setSearchTerm] = useState('');
    const [statusFilter, setStatusFilter] = useState('all');
    const [selectedUser, setSelectedUser] = useState(null);
    const [showUserDetails, setShowUserDetails] = useState(false);
    const [pagination, setPagination] = useState({ page: 1, per_page: 20, total: 0, pages: 0 });

    useEffect(() => {
        fetchUsers();
    }, [pagination.page, statusFilter]);

    const fetchUsers = async () => {
        try {
            setLoading(true);
            const params = new URLSearchParams({
                page: pagination.page.toString(),
                per_page: pagination.per_page.toString(),
                status: statusFilter,
                search: searchTerm
            });

            const response = await api.get(`/admin/users?${params}`);
            if (response.data.success) {
                setUsers(response.data.users);
                setPagination(response.data.pagination);
            } else {
                setError('Failed to load users');
            }
        } catch (err) {
            console.error('Failed to fetch users:', err);
            setError('An error occurred while loading users');
        } finally {
            setLoading(false);
        }
    };

    const handleSearch = (e) => {
        e.preventDefault();
        setPagination(prev => ({ ...prev, page: 1 }));
        fetchUsers();
    };

    const handleViewDetails = async (user) => {
        try {
            const response = await api.get(`/admin/users/${user.id}`);
            if (response.data.success) {
                setSelectedUser(response.data.user);
                setShowUserDetails(true);
            }
        } catch (err) {
            console.error('Failed to fetch user details:', err);
        }
    };

    const handlePageChange = (newPage) => {
        setPagination(prev => ({ ...prev, page: newPage }));
    };

    const stats = {
        total: users.length > 0 ? pagination.total : 0,
        online: users.filter(u => u.status === 'online').length,
        offline: users.filter(u => u.status === 'offline').length,
        totalConversations: users.reduce((sum, u) => sum + (u.conversation_count || 0), 0)
    };

    if (loading && pagination.page === 1) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-20 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {[...Array(6)].map((_, i) => (
                            <div key={i} className="h-48 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Error</div>
                    <p className="text-red-600">{error}</p>
                    <button 
                        onClick={fetchUsers}
                        className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                    >
                        Try Again
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <div className="flex justify-between items-center mb-4">
                    <h1 className="text-3xl font-bold text-gray-900">User Management</h1>
                    <Button onClick={fetchUsers} variant="outline">
                        Refresh
                    </Button>
                </div>

                {/* Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-blue-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Users</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
                            </div>
                            <div className="text-3xl text-blue-500">👥</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-green-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Online Users</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.online}</p>
                            </div>
                            <div className="text-3xl text-green-500">🟢</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-gray-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Offline Users</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.offline}</p>
                            </div>
                            <div className="text-3xl text-gray-500">⚫</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-purple-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Conversations</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.totalConversations}</p>
                            </div>
                            <div className="text-3xl text-purple-500">💬</div>
                        </div>
                    </div>
                </div>

                {/* Search and Filters */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <form onSubmit={handleSearch} className="flex flex-wrap items-center gap-4">
                        <div className="flex-1 min-w-64">
                            <Input
                                placeholder="Search users by name or email..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="w-full"
                            />
                        </div>
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Status:</label>
                            <select
                                value={statusFilter}
                                onChange={(e) => setStatusFilter(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Status</option>
                                <option value="online">Online</option>
                                <option value="offline">Offline</option>
                            </select>
                        </div>
                        <Button type="submit">
                            Search
                        </Button>
                    </form>
                </div>
            </div>

            {/* Users Grid */}
            <div className="space-y-6">
                {users.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">👥</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No users found</h3>
                        <p className="text-gray-500">
                            {searchTerm || statusFilter !== 'all' 
                                ? "Try adjusting your search or filter criteria." 
                                : "No users have registered yet."}
                        </p>
                    </div>
                ) : (
                    <>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {users.map(user => (
                                <UserCard
                                    key={user.id}
                                    user={user}
                                    onViewDetails={handleViewDetails}
                                />
                            ))}
                        </div>

                        {/* Pagination */}
                        {pagination.pages > 1 && (
                            <div className="flex items-center justify-between mt-8">
                                <div className="text-sm text-gray-700">
                                    Showing {((pagination.page - 1) * pagination.per_page) + 1} to {Math.min(pagination.page * pagination.per_page, pagination.total)} of {pagination.total} users
                                </div>
                                <div className="flex items-center space-x-2">
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => handlePageChange(pagination.page - 1)}
                                        disabled={pagination.page === 1}
                                    >
                                        Previous
                                    </Button>
                                    {[...Array(pagination.pages)].map((_, i) => (
                                        <Button
                                            key={i}
                                            variant={pagination.page === i + 1 ? "default" : "outline"}
                                            size="sm"
                                            onClick={() => handlePageChange(i + 1)}
                                        >
                                            {i + 1}
                                        </Button>
                                    ))}
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => handlePageChange(pagination.page + 1)}
                                        disabled={pagination.page === pagination.pages}
                                    >
                                        Next
                                    </Button>
                                </div>
                            </div>
                        )}
                    </>
                )}
            </div>

            {/* User Details Modal */}
            {showUserDetails && selectedUser && (
                <UserDetailsModal 
                    user={selectedUser} 
                    onClose={() => {
                        setShowUserDetails(false);
                        setSelectedUser(null);
                    }}
                />
            )}
        </div>
    );
}
