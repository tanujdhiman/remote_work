import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { Button } from '../../components/ui';

const MetricCard = ({ title, value, change, icon, color, subtitle }) => (
    <div className="bg-white rounded-lg shadow-md p-6 border-l-4" style={{ borderLeftColor: color }}>
        <div className="flex items-center justify-between">
            <div className="flex-1">
                <p className="text-sm font-medium text-gray-500 uppercase tracking-wider">{title}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
                {subtitle && <p className="text-sm text-gray-600 mt-1">{subtitle}</p>}
                {change && (
                    <div className={`flex items-center mt-2 ${change > 0 ? 'text-green-600' : 'text-red-600'}`}>
                        <span className="text-sm font-medium">
                            {change > 0 ? '+' : ''}{change}% from last period
                        </span>
                    </div>
                )}
            </div>
            <div className="text-4xl opacity-80" style={{ color }}>{icon}</div>
        </div>
    </div>
);

const ChartCard = ({ title, children, className = "" }) => (
    <div className={`bg-white rounded-lg shadow-md p-6 ${className}`}>
        <h3 className="text-lg font-bold text-gray-900 mb-4">{title}</h3>
        {children}
    </div>
);

const SimpleBarChart = ({ data, dataKey, color = '#3B82F6' }) => (
    <div className="space-y-2">
        {data.map((item, index) => (
            <div key={index} className="flex items-center justify-between">
                <span className="text-sm text-gray-600">{item.label}</span>
                <div className="flex items-center space-x-2">
                    <div className="w-32 bg-gray-200 rounded-full h-2">
                        <div 
                            className="h-2 rounded-full" 
                            style={{ 
                                width: `${(item[dataKey] / Math.max(...data.map(d => d[dataKey]))) * 100}%`,
                                backgroundColor: color
                            }}
                        />
                    </div>
                    <span className="text-sm font-medium text-gray-900 w-8">{item[dataKey]}</span>
                </div>
            </div>
        ))}
    </div>
);

const SimpleLineChart = ({ data, color = '#3B82F6' }) => (
    <div className="space-y-2">
        {data.map((item, index) => (
            <div key={index} className="flex items-center justify-between">
                <span className="text-sm text-gray-600">{item.date}</span>
                <div className="flex items-center space-x-2">
                    <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div 
                            className="h-2 rounded-full" 
                            style={{ 
                                width: `${(item.count / Math.max(...data.map(d => d.count))) * 100}%`,
                                backgroundColor: color
                            }}
                        />
                    </div>
                    <span className="text-sm font-medium text-gray-900 w-8">{item.count}</span>
                </div>
            </div>
        ))}
    </div>
);

const AgentPerformanceTable = ({ agents }) => (
    <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
                <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Agent
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Tickets
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Resolution Rate
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Avg Resolution Time
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        SLA Compliance
                    </th>
                </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
                {agents.map((agent, index) => (
                    <tr key={agent.id || index} className="hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap">
                            <div className="flex items-center">
                                <img 
                                    src={agent.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(agent.name || 'Admin')}`} 
                                    alt={agent.name || 'Admin'}
                                    className="w-10 h-10 rounded-full mr-3"
                                />
                                <div>
                                    <div className="text-sm font-medium text-gray-900">
                                        {agent.name || 'Unknown'}
                                    </div>
                                    <div className="text-sm text-gray-500">
                                        {agent.email || 'No email'}
                                    </div>
                                </div>
                            </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                            {agent.total_tickets || 0}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                            <div className="flex items-center">
                                <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                                    <div 
                                        className="h-2 bg-green-500 rounded-full" 
                                        style={{ width: `${agent.resolution_rate || 0}%` }}
                                    />
                                </div>
                                <span className="text-sm text-gray-900">{agent.resolution_rate || 0}%</span>
                            </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                            {agent.avg_resolution_time || 0}h
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                            <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                                (agent.sla_compliance || 0) >= 90 ? 'bg-green-100 text-green-800' :
                                (agent.sla_compliance || 0) >= 70 ? 'bg-yellow-100 text-yellow-800' :
                                'bg-red-100 text-red-800'
                            }`}>
                                {agent.sla_compliance || 0}%
                            </span>
                        </td>
                    </tr>
                ))}
            </tbody>
        </table>
    </div>
);

export default function AdminAnalytics() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [timeRange, setTimeRange] = useState(30);
    const [activeTab, setActiveTab] = useState('overview');

    useEffect(() => {
        fetchAnalytics();
    }, [timeRange]);

    const fetchAnalytics = async () => {
        try {
            setLoading(true);
            const response = await api.get(`/admin/analytics?days=${timeRange}`);
            if (response.data.success) {
                setData(response.data);
            } else {
                setError('Failed to load analytics data');
            }
        } catch (err) {
            console.error('Failed to fetch analytics:', err);
            setError('An error occurred while loading analytics');
        } finally {
            setLoading(false);
        }
    };

    const exportData = async (format = 'json') => {
        try {
            const response = await api.get(`/admin/analytics/export?format=${format}&days=${timeRange}`);
            if (response.data.success) {
                const blob = new Blob([JSON.stringify(response.data.data, null, 2)], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `analytics_${timeRange}days.${format}`;
                a.click();
                URL.revokeObjectURL(url);
            }
        } catch (err) {
            console.error('Failed to export data:', err);
        }
    };

    if (loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <div className="h-64 bg-gray-200 rounded-lg"></div>
                        <div className="h-64 bg-gray-200 rounded-lg"></div>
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
                        onClick={fetchAnalytics}
                        className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                    >
                        Try Again
                    </button>
                </div>
            </div>
        );
    }

    if (!data) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-6">
                    <p className="text-gray-500 text-center">No analytics data available.</p>
                </div>
            </div>
        );
    }

    const { conversation_analytics, ticket_analytics, user_analytics, agent_performance } = data;

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <div className="flex justify-between items-center mb-4">
                    <h1 className="text-3xl font-bold text-gray-900">Analytics Dashboard</h1>
                    <div className="flex items-center space-x-4">
                        <select 
                            value={timeRange} 
                            onChange={(e) => setTimeRange(parseInt(e.target.value))}
                            className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        >
                            <option value={7}>Last 7 days</option>
                            <option value={30}>Last 30 days</option>
                            <option value={90}>Last 90 days</option>
                        </select>
                        <Button onClick={() => exportData('json')} variant="outline" size="sm">
                            Export Data
                        </Button>
                        <Button onClick={fetchAnalytics} variant="outline" size="sm">
                            Refresh
                        </Button>
                    </div>
                </div>
                
                {/* Tabs */}
                <div className="border-b border-gray-200">
                    <nav className="-mb-px flex space-x-8">
                        {['overview', 'conversations', 'tickets', 'users', 'agents'].map((tab) => (
                            <button
                                key={tab}
                                onClick={() => setActiveTab(tab)}
                                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                                    activeTab === tab
                                        ? 'border-blue-500 text-blue-600'
                                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                }`}
                            >
                                {tab.charAt(0).toUpperCase() + tab.slice(1)}
                            </button>
                        ))}
                    </nav>
                </div>
            </div>

            {/* Overview Tab */}
            {activeTab === 'overview' && (
                <div className="space-y-6">
                    {/* Key Metrics */}
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
                        <MetricCard 
                            title="Total Conversations"
                            value={conversation_analytics?.total_conversations || 0}
                            icon="💬"
                            color="#3B82F6"
                            subtitle={`${conversation_analytics?.ai_success_rate || 0}% AI resolved`}
                        />
                        <MetricCard 
                            title="Support Tickets"
                            value={ticket_analytics?.total_tickets || 0}
                            icon="🎫"
                            color="#EF4444"
                            subtitle={`${ticket_analytics?.resolution_rate || 0}% resolved`}
                        />
                        <MetricCard 
                            title="Active Users"
                            value={user_analytics?.active_users || 0}
                            icon="👥"
                            color="#10B981"
                            subtitle={`${user_analytics?.engagement_rate || 0}% engagement`}
                        />
                        <MetricCard 
                            title="SLA Compliance"
                            value={`${ticket_analytics?.sla_compliance || 100}%`}
                            icon="⏰"
                            color="#8B5CF6"
                            subtitle="within deadline"
                        />
                        <MetricCard 
                            title="Avg Resolution"
                            value={`${ticket_analytics?.avg_resolution_time || 0}h`}
                            icon="⚡"
                            color="#F59E0B"
                            subtitle="ticket resolution"
                        />
                    </div>

                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {/* Conversations vs Tickets Trend */}
                        <ChartCard title="Conversations vs Tickets Trend">
                            <div className="space-y-4">
                                <div className="flex items-center justify-between">
                                    <span className="text-sm text-gray-600">AI Resolution Rate</span>
                                    <span className="text-lg font-bold text-green-600">
                                        {conversation_analytics?.ai_success_rate || 0}%
                                    </span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2">
                                    <div 
                                        className="h-2 bg-green-500 rounded-full" 
                                        style={{ width: `${conversation_analytics?.ai_success_rate || 0}%` }}
                                    />
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-sm text-gray-600">Escalation Rate</span>
                                    <span className="text-lg font-bold text-orange-600">
                                        {conversation_analytics?.escalation_rate || 0}%
                                    </span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2">
                                    <div 
                                        className="h-2 bg-orange-500 rounded-full" 
                                        style={{ width: `${conversation_analytics?.escalation_rate || 0}%` }}
                                    />
                                </div>
                            </div>
                        </ChartCard>

                        {/* Ticket Priority Distribution */}
                        <ChartCard title="Ticket Priority Distribution">
                            <SimpleBarChart 
                                data={[
                                    { label: 'Urgent', value: ticket_analytics?.priority_breakdown?.urgent || 0 },
                                    { label: 'High', value: ticket_analytics?.priority_breakdown?.high || 0 },
                                    { label: 'Medium', value: ticket_analytics?.priority_breakdown?.medium || 0 },
                                    { label: 'Low', value: ticket_analytics?.priority_breakdown?.low || 0 }
                                ]}
                                dataKey="value"
                                color="#EF4444"
                            />
                        </ChartCard>
                    </div>
                </div>
            )}

            {/* Conversations Tab */}
            {activeTab === 'conversations' && (
                <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <MetricCard 
                            title="Total Conversations"
                            value={conversation_analytics?.total_conversations || 0}
                            icon="💬"
                            color="#3B82F6"
                        />
                        <MetricCard 
                            title="AI Resolved"
                            value={conversation_analytics?.resolved_by_ai || 0}
                            icon="🤖"
                            color="#10B981"
                        />
                        <MetricCard 
                            title="Escalated to Tickets"
                            value={conversation_analytics?.escalated_to_tickets || 0}
                            icon="⬆️"
                            color="#EF4444"
                        />
                        <MetricCard 
                            title="AI Success Rate"
                            value={`${conversation_analytics?.ai_success_rate || 0}%`}
                            icon="✅"
                            color="#8B5CF6"
                        />
                    </div>

                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <ChartCard title="Daily Conversation Volume">
                            <SimpleLineChart 
                                data={conversation_analytics?.daily_stats?.map(d => ({
                                    date: d.date,
                                    count: d.total
                                })) || []} 
                                color="#3B82F6"
                            />
                        </ChartCard>

                        <ChartCard title="Status Breakdown">
                            <SimpleBarChart 
                                data={[
                                    { label: 'Open', value: conversation_analytics?.status_breakdown?.open || 0 },
                                    { label: 'Resolved', value: conversation_analytics?.status_breakdown?.resolved || 0 },
                                    { label: 'Escalated', value: conversation_analytics?.status_breakdown?.escalated || 0 },
                                    { label: 'Pending', value: conversation_analytics?.status_breakdown?.pending || 0 }
                                ]}
                                dataKey="value"
                                color="#10B981"
                            />
                        </ChartCard>
                    </div>
                </div>
            )}

            {/* Tickets Tab */}
            {activeTab === 'tickets' && (
                <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <MetricCard 
                            title="Total Tickets"
                            value={ticket_analytics?.total_tickets || 0}
                            icon="🎫"
                            color="#3B82F6"
                        />
                        <MetricCard 
                            title="Resolved Tickets"
                            value={ticket_analytics?.resolved_tickets || 0}
                            icon="✅"
                            color="#10B981"
                        />
                        <MetricCard 
                            title="SLA Breached"
                            value={ticket_analytics?.sla_breached || 0}
                            icon="⚠️"
                            color="#EF4444"
                        />
                        <MetricCard 
                            title="Avg Resolution Time"
                            value={`${ticket_analytics?.avg_resolution_time || 0}h`}
                            icon="⏱️"
                            color="#F59E0B"
                        />
                    </div>

                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <ChartCard title="Daily Ticket Volume">
                            <SimpleLineChart 
                                data={ticket_analytics?.daily_stats?.map(d => ({
                                    date: d.date,
                                    count: d.created
                                })) || []} 
                                color="#EF4444"
                            />
                        </ChartCard>

                        <ChartCard title="Ticket Status Distribution">
                            <SimpleBarChart 
                                data={[
                                    { label: 'Open', value: ticket_analytics?.status_breakdown?.open || 0 },
                                    { label: 'In Progress', value: ticket_analytics?.status_breakdown?.in_progress || 0 },
                                    { label: 'Resolved', value: ticket_analytics?.status_breakdown?.resolved || 0 },
                                    { label: 'Closed', value: ticket_analytics?.status_breakdown?.closed || 0 }
                                ]}
                                dataKey="value"
                                color="#8B5CF6"
                            />
                        </ChartCard>
                    </div>

                    <ChartCard title="SLA Performance">
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                            <div className="text-center">
                                <div className="text-3xl font-bold text-green-600">
                                    {ticket_analytics?.sla_compliance || 100}%
                                </div>
                                <div className="text-sm text-gray-500">SLA Compliance</div>
                            </div>
                            <div className="text-center">
                                <div className="text-3xl font-bold text-orange-600">
                                    {ticket_analytics?.sla_breached || 0}
                                </div>
                                <div className="text-sm text-gray-500">Breached SLAs</div>
                            </div>
                            <div className="text-center">
                                <div className="text-3xl font-bold text-blue-600">
                                    {ticket_analytics?.avg_resolution_time || 0}h
                                </div>
                                <div className="text-sm text-gray-500">Avg Resolution</div>
                            </div>
                        </div>
                    </ChartCard>
                </div>
            )}

            {/* Users Tab */}
            {activeTab === 'users' && (
                <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <MetricCard 
                            title="Total Users"
                            value={user_analytics?.total_users || 0}
                            icon="👥"
                            color="#3B82F6"
                        />
                        <MetricCard 
                            title="Active Users"
                            value={user_analytics?.active_users || 0}
                            icon="🟢"
                            color="#10B981"
                        />
                        <MetricCard 
                            title="New Users"
                            value={user_analytics?.new_users || 0}
                            icon="🆕"
                            color="#8B5CF6"
                        />
                        <MetricCard 
                            title="Engagement Rate"
                            value={`${user_analytics?.engagement_rate || 0}%`}
                            icon="📊"
                            color="#F59E0B"
                        />
                    </div>

                    <ChartCard title="Most Active Users">
                        <div className="overflow-x-auto">
                            <table className="min-w-full">
                                <thead>
                                    <tr className="border-b">
                                        <th className="text-left py-2">User</th>
                                        <th className="text-left py-2">Conversations</th>
                                        <th className="text-left py-2">Tickets</th>
                                        <th className="text-left py-2">Activity</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {user_analytics?.top_active_users?.slice(0, 5).map((item, index) => (
                                        <tr key={index} className="border-b">
                                            <td className="py-3">
                                                <div className="flex items-center">
                                                    <img 
                                                        src={`https://ui-avatars.com/api/?name=${encodeURIComponent(item[1]?.name || 'User')}`}
                                                        alt={item[1]?.name || 'User'}
                                                        className="w-8 h-8 rounded-full mr-3"
                                                    />
                                                    <div>
                                                        <div className="font-medium">{item[1]?.name || 'Unknown'}</div>
                                                        <div className="text-sm text-gray-500">ID: {item[0]}</div>
                                                    </div>
                                                </div>
                                            </td>
                                            <td className="py-3">{item[1]?.conversation_count || 0}</td>
                                            <td className="py-3">{item[1]?.tickets_created || 0}</td>
                                            <td className="py-3">
                                                <div className="w-16 bg-gray-200 rounded-full h-2">
                                                    <div 
                                                        className="h-2 bg-blue-500 rounded-full" 
                                                        style={{ width: `${Math.min(100, (item[1]?.conversation_count || 0) * 10)}%` }}
                                                    />
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </ChartCard>
                </div>
            )}

            {/* Agents Tab */}
            {activeTab === 'agents' && (
                <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <MetricCard 
                            title="Total Agents"
                            value={Object.keys(agent_performance?.agent_performance || {}).length}
                            icon="👨‍💼"
                            color="#3B82F6"
                        />
                        <MetricCard 
                            title="Avg Resolution Rate"
                            value={`${Math.round(Object.values(agent_performance?.agent_performance || {}).reduce((sum, agent) => sum + (agent.resolution_rate || 0), 0) / Math.max(1, Object.keys(agent_performance?.agent_performance || {}).length))}%`}
                            icon="🎯"
                            color="#10B981"
                        />
                        <MetricCard 
                            title="Top Performer"
                            value={agent_performance?.top_performers?.[0]?.[1]?.name || 'N/A'}
                            icon="🏆"
                            color="#F59E0B"
                        />
                    </div>

                    <ChartCard title="Agent Performance">
                        {agent_performance?.agent_performance && Object.keys(agent_performance.agent_performance).length > 0 ? (
                            <AgentPerformanceTable agents={Object.values(agent_performance.agent_performance)} />
                        ) : (
                            <div className="text-center py-8 text-gray-500">
                                <div className="text-4xl mb-2">👨‍💼</div>
                                <p>No agent performance data available</p>
                            </div>
                        )}
                    </ChartCard>
                </div>
            )}
        </div>
    );
}
