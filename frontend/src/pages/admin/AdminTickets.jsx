import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button, Input, Modal } from '../../components/ui';
import api from '../../services/api';

const StatusBadge = ({ status }) => (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
        status === 'open' 
            ? 'bg-red-100 text-red-800' 
            : status === 'ai_handling'
            ? 'bg-blue-100 text-blue-800'
            : status === 'resolved'
            ? 'bg-green-100 text-green-800'
            : 'bg-gray-100 text-gray-800'
    }`}>
        {status === 'ai_handling' ? 'AI Handling' : status}
    </span>
);

const PriorityBadge = ({ priority }) => (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
        priority === 'urgent' 
            ? 'bg-red-100 text-red-800' 
            : priority === 'high'
            ? 'bg-orange-100 text-orange-800'
            : priority === 'medium'
            ? 'bg-yellow-100 text-yellow-800'
            : 'bg-green-100 text-green-800'
    }`}>
        {priority}
    </span>
);

const TicketCard = ({ ticket, onAssign, onUpdateStatus }) => (
    <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6 hover:shadow-lg transition-shadow">
        <div className="flex items-start justify-between mb-4">
            <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                    <h3 className="text-lg font-semibold text-gray-900">
                        #{ticket.id}
                    </h3>
                    <StatusBadge status={ticket.status} />
                    <PriorityBadge priority={ticket.priority} />
                </div>
                <h4 className="text-md font-medium text-blue-600 mb-2">
                    <Link to={`/chat?conversation_id=${ticket.conversation_id}`} className="hover:text-blue-700">
                        {ticket.subject}
                    </Link>
                </h4>
                <p className="text-sm text-gray-600 mb-2">
                    <strong>User:</strong> {ticket.user?.name} ({ticket.user?.email})
                </p>
                <p className="text-sm text-gray-600 mb-2">
                    <strong>Created:</strong> {new Date(ticket.created_at).toLocaleString()}
                </p>
                {ticket.assigned_agent_info && (
                    <p className="text-sm text-gray-600 mb-2">
                        <strong>Assigned to:</strong> {ticket.assigned_agent_info.name}
                    </p>
                )}
                {ticket.sla_deadline && (
                    <p className={`text-sm mb-2 ${
                        ticket.sla_status === 'breached' ? 'text-red-600' :
                        ticket.sla_status === 'at_risk' ? 'text-orange-600' : 'text-green-600'
                    }`}>
                        <strong>SLA:</strong> {new Date(ticket.sla_deadline).toLocaleString()}
                        {ticket.sla_status === 'breached' && ' (BREACHED)'}
                        {ticket.sla_status === 'at_risk' && ' (AT RISK)'}
                    </p>
                )}
            </div>
        </div>

        <div className="mb-4">
            <p className="text-sm text-gray-700 line-clamp-3">
                {ticket.summary || ticket.last_customer_message}
            </p>
        </div>

        {ticket.tags && ticket.tags.length > 0 && (
            <div className="mb-4">
                <div className="flex flex-wrap gap-1">
                    {ticket.tags.map(tag => (
                        <span key={tag} className="bg-gray-100 text-gray-700 px-2 py-1 text-xs rounded">
                            {tag}
                        </span>
                    ))}
                </div>
            </div>
        )}

        <div className="flex justify-between items-center">
            <div className="text-sm text-gray-500">
                {ticket.message_count} messages
            </div>
            <div className="flex space-x-2">
                {ticket.status === 'ai_handling' && (
                    <Button size="sm" onClick={() => onAssign(ticket)} variant="outline">
                        Take Over
                    </Button>
                )}
                {ticket.status === 'open' && !ticket.assigned_agent && (
                    <Button size="sm" onClick={() => onAssign(ticket)} variant="outline">
                        Assign to Me
                    </Button>
                )}
                <Link to={`/chat?conversation_id=${ticket.conversation_id}`}>
                    <Button size="sm">
                        View Chat
                    </Button>
                </Link>
                {ticket.status !== 'resolved' && (
                    <Button size="sm" onClick={() => onUpdateStatus(ticket.id, 'resolved')} variant="success">
                        Resolve
                    </Button>
                )}
            </div>
        </div>
    </div>
);

export default function AdminTickets() {
    const [tickets, setTickets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [statusFilter, setStatusFilter] = useState('all');
    const [priorityFilter, setPriorityFilter] = useState('all');
    const [pagination, setPagination] = useState({ page: 1, per_page: 20, total: 0, pages: 0 });
    const [stats, setStats] = useState({});

    useEffect(() => {
        fetchTickets();
        fetchStats();
    }, [pagination.page, statusFilter, priorityFilter]);

    const fetchTickets = async () => {
        try {
            setLoading(true);
            
            // Use the same pattern as AdminDashboard - with params object
            const response = await api.get('/tickets/', {
                params: {
                    page: pagination.page,
                    per_page: pagination.per_page,
                    status: statusFilter,
                    priority: priorityFilter
                }
            });
            
            if (response.data.success) {
                setTickets(response.data.tickets);
                setPagination(response.data.pagination);
            } else {
                setError('Failed to load tickets');
            }
        } catch (err) {
            console.error('Failed to fetch tickets:', err);
            
            // If it's an auth error, show more specific error
            if (err.response?.status === 401) {
                setError('Authentication required. Please log in as admin.');
            } else {
                setError('An error occurred while loading tickets');
            }
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const response = await api.get('/tickets/stats');
            if (response.data.success) {
                setStats(response.data.stats);
            }
        } catch (err) {
            console.error('Failed to fetch ticket stats:', err);
        }
    };

    const handleAssignTicket = async (ticket) => {
        try {
            // This would assign the ticket to the current admin
            const response = await api.put(`/tickets/${ticket.id}/assign`, {
                admin_id: 'current' // Backend should use current admin from session
            });
            
            if (response.data.success) {
                fetchTickets(); // Refresh the list
            }
        } catch (err) {
            console.error('Failed to assign ticket:', err);
        }
    };

    const handleUpdateStatus = async (ticketId, status) => {
        try {
            const response = await api.put(`/tickets/${ticketId}/status`, { status });
            
            if (response.data.success) {
                fetchTickets(); // Refresh the list
                fetchStats(); // Refresh stats
            }
        } catch (err) {
            console.error('Failed to update ticket status:', err);
        }
    };

    const handlePageChange = (newPage) => {
        setPagination(prev => ({ ...prev, page: newPage }));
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
                        onClick={fetchTickets}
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
                    <h1 className="text-3xl font-bold text-gray-900">Support Tickets</h1>
                    <Button onClick={fetchTickets} variant="outline">
                        Refresh
                    </Button>
                </div>

                {/* Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-blue-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Tickets</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.total_tickets || 0}</p>
                            </div>
                            <div className="text-3xl text-blue-500">🎫</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-red-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Open Tickets</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.open_tickets || 0}</p>
                            </div>
                            <div className="text-3xl text-red-500">🔴</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-green-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Resolved Tickets</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.resolved_tickets || 0}</p>
                            </div>
                            <div className="text-3xl text-green-500">✅</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-orange-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">SLA Breached</p>
                                <p className="text-2xl font-bold text-gray-900">{stats.breached_sla || 0}</p>
                            </div>
                            <div className="text-3xl text-orange-500">⚠️</div>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <div className="flex flex-wrap items-center gap-4">
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Status:</label>
                            <select
                                value={statusFilter}
                                onChange={(e) => {
                                    setStatusFilter(e.target.value);
                                    setPagination(prev => ({ ...prev, page: 1 }));
                                }}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Status</option>
                                <option value="open">Open</option>
                                <option value="ai_handling">AI Handling</option>
                                <option value="resolved">Resolved</option>
                            </select>
                        </div>
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Priority:</label>
                            <select
                                value={priorityFilter}
                                onChange={(e) => {
                                    setPriorityFilter(e.target.value);
                                    setPagination(prev => ({ ...prev, page: 1 }));
                                }}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Priorities</option>
                                <option value="urgent">Urgent</option>
                                <option value="high">High</option>
                                <option value="medium">Medium</option>
                                <option value="low">Low</option>
                            </select>
                        </div>
                        <div className="text-sm text-gray-600">
                            Showing {tickets.length} of {pagination.total} tickets
                        </div>
                    </div>
                </div>
            </div>

            {/* Tickets Grid */}
            <div className="space-y-6">
                {tickets.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">🎫</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No tickets found</h3>
                        <p className="text-gray-500">
                            {statusFilter !== 'all' || priorityFilter !== 'all' 
                                ? "Try adjusting your filter criteria." 
                                : "No support tickets have been created yet."}
                        </p>
                    </div>
                ) : (
                    <>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {tickets.map(ticket => (
                                <TicketCard
                                    key={ticket.id}
                                    ticket={ticket}
                                    onAssign={handleAssignTicket}
                                    onUpdateStatus={handleUpdateStatus}
                                />
                            ))}
                        </div>

                        {/* Pagination */}
                        {pagination.pages > 1 && (
                            <div className="flex items-center justify-between mt-8">
                                <div className="text-sm text-gray-700">
                                    Showing {((pagination.page - 1) * pagination.per_page) + 1} to {Math.min(pagination.page * pagination.per_page, pagination.total)} of {pagination.total} tickets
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
                                    {[...Array(Math.min(5, pagination.pages))].map((_, i) => {
                                        const pageNum = i + 1;
                                        return (
                                            <Button
                                                key={pageNum}
                                                variant={pagination.page === pageNum ? "default" : "outline"}
                                                size="sm"
                                                onClick={() => handlePageChange(pageNum)}
                                            >
                                                {pageNum}
                                            </Button>
                                        );
                                    })}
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
        </div>
    );
}
