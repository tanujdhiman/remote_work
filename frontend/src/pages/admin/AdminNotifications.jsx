import { useState, useEffect } from 'react';
import { Button } from '../../components/ui';
import api from '../../services/api';

const NotificationTypeIcon = ({ type }) => {
    const icons = {
        'new_message': '💬',
        'conversation_assigned': '📋',
        'conversation_resolved': '✅',
        'campaign': '📧',
        'system': '⚙️',
        'user_signup': '👤',
        'feedback': '📝'
    };
    
    return <span className="text-lg">{icons[type] || '📢'}</span>;
};

const NotificationCard = ({ notification, onMarkRead, onDelete }) => {
    const timeAgo = (dateString) => {
        const now = new Date();
        const notificationTime = new Date(dateString);
        const diffInMinutes = Math.floor((now - notificationTime) / (1000 * 60));
        
        if (diffInMinutes < 1) return 'Just now';
        if (diffInMinutes < 60) return `${diffInMinutes}m ago`;
        if (diffInMinutes < 1440) return `${Math.floor(diffInMinutes / 60)}h ago`;
        return `${Math.floor(diffInMinutes / 1440)}d ago`;
    };

    return (
        <div className={`p-4 rounded-lg border ${
            notification.read 
                ? 'bg-white border-gray-200' 
                : 'bg-blue-50 border-blue-200'
        } hover:shadow-md transition-shadow`}>
            <div className="flex items-start justify-between">
                <div className="flex items-start space-x-3 flex-1">
                    <div className="flex-shrink-0">
                        <NotificationTypeIcon type={notification.type} />
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center space-x-2 mb-1">
                            <h4 className={`text-sm font-medium ${
                                notification.read ? 'text-gray-900' : 'text-blue-900'
                            }`}>
                                {notification.title}
                            </h4>
                            {!notification.read && (
                                <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                                    New
                                </span>
                            )}
                        </div>
                        <p className={`text-sm ${
                            notification.read ? 'text-gray-600' : 'text-gray-700'
                        } mb-2`}>
                            {notification.message}
                        </p>
                        <div className="flex items-center space-x-4 text-xs text-gray-500">
                            <span>{timeAgo(notification.created_at)}</span>
                            <span className="capitalize">{notification.type.replace('_', ' ')}</span>
                        </div>
                    </div>
                </div>
                <div className="flex items-center space-x-2 ml-4">
                    {!notification.read && (
                        <Button 
                            size="sm" 
                            variant="outline"
                            onClick={() => onMarkRead(notification.id)}
                        >
                            Mark Read
                        </Button>
                    )}
                    <Button 
                        size="sm" 
                        variant="outline"
                        onClick={() => onDelete(notification.id)}
                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                    >
                        Delete
                    </Button>
                </div>
            </div>
        </div>
    );
};

const NotificationStats = ({ notifications }) => {
    const stats = {
        total: notifications.length,
        unread: notifications.filter(n => !n.read).length,
        byType: notifications.reduce((acc, n) => {
            acc[n.type] = (acc[n.type] || 0) + 1;
            return acc;
        }, {})
    };

    return (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-blue-500">
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-sm text-gray-500">Total Notifications</p>
                        <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
                    </div>
                    <div className="text-3xl text-blue-500">📢</div>
                </div>
            </div>
            <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-red-500">
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-sm text-gray-500">Unread</p>
                        <p className="text-2xl font-bold text-gray-900">{stats.unread}</p>
                    </div>
                    <div className="text-3xl text-red-500">🔴</div>
                </div>
            </div>
            <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-green-500">
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-sm text-gray-500">Messages</p>
                        <p className="text-2xl font-bold text-gray-900">{stats.byType.new_message || 0}</p>
                    </div>
                    <div className="text-3xl text-green-500">💬</div>
                </div>
            </div>
            <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-purple-500">
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-sm text-gray-500">System</p>
                        <p className="text-2xl font-bold text-gray-900">{stats.byType.system || 0}</p>
                    </div>
                    <div className="text-3xl text-purple-500">⚙️</div>
                </div>
            </div>
        </div>
    );
};

export default function AdminNotifications() {
    const [notifications, setNotifications] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [filter, setFilter] = useState('all');
    const [selectedNotifications, setSelectedNotifications] = useState([]);

    useEffect(() => {
        fetchNotifications();
    }, []);

    const fetchNotifications = async () => {
        try {
            setLoading(true);
            const response = await api.get('/admin/notifications');
            if (response.data.success) {
                setNotifications(response.data.notifications);
            } else {
                setError('Failed to load notifications');
            }
        } catch (err) {
            console.error('Failed to fetch notifications:', err);
            setError('An error occurred while loading notifications');
        } finally {
            setLoading(false);
        }
    };

    const handleMarkRead = async (notificationId) => {
        try {
            const response = await api.put(`/admin/notifications/${notificationId}/read`);
            if (response.data.success) {
                setNotifications(notifications.map(n => 
                    n.id === notificationId ? { ...n, read: true } : n
                ));
            }
        } catch (err) {
            console.error('Failed to mark notification as read:', err);
        }
    };

    const handleMarkAllRead = async () => {
        try {
            const response = await api.put('/admin/notifications/read-all');
            if (response.data.success) {
                setNotifications(notifications.map(n => ({ ...n, read: true })));
            }
        } catch (err) {
            console.error('Failed to mark all notifications as read:', err);
        }
    };

    const handleDelete = async (notificationId) => {
        if (!confirm('Are you sure you want to delete this notification?')) return;

        try {
            const response = await api.delete(`/admin/notifications/${notificationId}`);
            if (response.data.success) {
                setNotifications(notifications.filter(n => n.id !== notificationId));
            }
        } catch (err) {
            console.error('Failed to delete notification:', err);
        }
    };

    const handleBulkAction = async (action) => {
        if (selectedNotifications.length === 0) return;

        if (action === 'delete') {
            if (!confirm(`Are you sure you want to delete ${selectedNotifications.length} notifications?`)) return;
            
            // In a real app, you'd make a bulk delete API call
            setNotifications(notifications.filter(n => !selectedNotifications.includes(n.id)));
            setSelectedNotifications([]);
        } else if (action === 'mark_read') {
            // In a real app, you'd make a bulk mark read API call
            setNotifications(notifications.map(n => 
                selectedNotifications.includes(n.id) ? { ...n, read: true } : n
            ));
            setSelectedNotifications([]);
        }
    };

    const toggleNotificationSelection = (notificationId) => {
        setSelectedNotifications(prev => 
            prev.includes(notificationId) 
                ? prev.filter(id => id !== notificationId)
                : [...prev, notificationId]
        );
    };

    const toggleSelectAll = () => {
        const filteredNotificationIds = filteredNotifications.map(n => n.id);
        setSelectedNotifications(
            selectedNotifications.length === filteredNotificationIds.length 
                ? [] 
                : filteredNotificationIds
        );
    };

    const filteredNotifications = notifications.filter(notification => {
        if (filter === 'all') return true;
        if (filter === 'unread') return !notification.read;
        if (filter === 'read') return notification.read;
        return notification.type === filter;
    });

    if (loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-20 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="space-y-4">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="h-24 bg-gray-200 rounded-lg"></div>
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
                        onClick={fetchNotifications}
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
                    <h1 className="text-3xl font-bold text-gray-900">Notifications</h1>
                    <div className="flex space-x-3">
                        <Button 
                            variant="outline" 
                            onClick={handleMarkAllRead}
                            disabled={notifications.filter(n => !n.read).length === 0}
                        >
                            Mark All Read
                        </Button>
                        <Button onClick={fetchNotifications} variant="outline">
                            Refresh
                        </Button>
                    </div>
                </div>

                {/* Stats */}
                <NotificationStats notifications={notifications} />

                {/* Filters and Bulk Actions */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                        <div className="flex items-center space-x-4">
                            <div className="flex items-center space-x-2">
                                <input
                                    type="checkbox"
                                    checked={selectedNotifications.length === filteredNotifications.length && filteredNotifications.length > 0}
                                    onChange={toggleSelectAll}
                                    className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                                />
                                <label className="text-sm font-medium text-gray-700">
                                    Select All ({selectedNotifications.length})
                                </label>
                            </div>
                            
                            {selectedNotifications.length > 0 && (
                                <div className="flex items-center space-x-2">
                                    <Button 
                                        size="sm" 
                                        variant="outline"
                                        onClick={() => handleBulkAction('mark_read')}
                                    >
                                        Mark Read
                                    </Button>
                                    <Button 
                                        size="sm" 
                                        variant="outline"
                                        onClick={() => handleBulkAction('delete')}
                                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                                    >
                                        Delete
                                    </Button>
                                </div>
                            )}
                        </div>

                        <div className="flex items-center space-x-4">
                            <div className="flex items-center space-x-2">
                                <label className="text-sm font-medium text-gray-700">Filter:</label>
                                <select
                                    value={filter}
                                    onChange={(e) => setFilter(e.target.value)}
                                    className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                >
                                    <option value="all">All Notifications</option>
                                    <option value="unread">Unread</option>
                                    <option value="read">Read</option>
                                    <option value="new_message">Messages</option>
                                    <option value="system">System</option>
                                    <option value="campaign">Campaigns</option>
                                </select>
                            </div>
                            <div className="text-sm text-gray-500">
                                {filteredNotifications.length} notification{filteredNotifications.length !== 1 ? 's' : ''}
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Notifications List */}
            <div className="space-y-4">
                {filteredNotifications.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">🔔</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No notifications found</h3>
                        <p className="text-gray-500 mb-4">
                            {filter === 'all' 
                                ? "You don't have any notifications yet." 
                                : `No ${filter} notifications found.`}
                        </p>
                        {filter !== 'all' && (
                            <Button onClick={() => setFilter('all')} variant="outline">
                                Show All Notifications
                            </Button>
                        )}
                    </div>
                ) : (
                    filteredNotifications.map(notification => (
                        <div key={notification.id} className="flex items-center space-x-3">
                            <input
                                type="checkbox"
                                checked={selectedNotifications.includes(notification.id)}
                                onChange={() => toggleNotificationSelection(notification.id)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <div className="flex-1">
                                <NotificationCard
                                    notification={notification}
                                    onMarkRead={handleMarkRead}
                                    onDelete={handleDelete}
                                />
                            </div>
                        </div>
                    ))
                )}
            </div>

            {/* Load More Button (if needed) */}
            {filteredNotifications.length > 0 && (
                <div className="text-center mt-8">
                    <Button variant="outline" onClick={fetchNotifications}>
                        Load More
                    </Button>
                </div>
            )}
        </div>
    );
}
