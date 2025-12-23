import { useState, useEffect } from 'react';
import useAuth from '../hooks/useAuth';
import api from '../services/api';
import { Button } from '../components/ui';
import { Link } from 'react-router-dom';

const StatCard = ({ title, value, icon }) => (
    <div className="bg-white p-6 rounded-lg shadow-md flex items-center">
        <div className="text-3xl text-blue-500 mr-4">{icon}</div>
        <div>
            <p className="text-sm text-gray-500">{title}</p>
            <p className="text-2xl font-bold text-gray-800">{value}</p>
        </div>
    </div>
);

export default function Dashboard() {
    const { user } = useAuth();
    const [dashboardData, setDashboardData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    useEffect(() => {
        const fetchData = async () => {
            // Do not fetch if there is no user
            if (!user) {
                setLoading(false);
                return;
            }
            try {
                const { data } = await api.get('/chat/dashboard-data');
                if (data.success) {
                    setDashboardData(data);
                } else {
                    setError(data.error || 'Failed to load data.');
                }
            } catch (err) {
                console.error("Failed to fetch dashboard data", err);
                setError('An error occurred while fetching dashboard data.');
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, [user]);

    if (loading) {
        return <div className="p-8 text-center">Loading dashboard...</div>;
    }

    if (error) {
        return <div className="p-8 text-center text-red-500">{error}</div>;
    }

    if (!dashboardData) {
        return <div className="p-8 text-center text-gray-500">Could not load dashboard data. Please try again.</div>;
    }

    const { stats, recent_conversations } = dashboardData;

    return (
        <div className="p-8 max-w-7xl mx-auto">
            <h1 className="text-3xl font-bold text-gray-800">Welcome back, {user?.name}!</h1>
            <p className="text-gray-600 mt-2">Here's a quick overview of your support activity.</p>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
                <StatCard title="Total Conversations" value={stats.total_conversations} icon="💬" />
                <StatCard title="Open Conversations" value={stats.open_conversations} icon="📖" />
                <StatCard title="Resolved Conversations" value={stats.resolved_conversations} icon="✅" />
            </div>

            <div className="mt-10">
                <div className="flex justify-between items-center mb-4">
                    <h2 className="text-2xl font-bold text-gray-800">Recent Conversations</h2>
                     <Link to="/chat">
                        <Button variant="outline">View All</Button>
                    </Link>
                </div>
                <div className="bg-white rounded-lg shadow-md overflow-hidden">
                    <ul className="divide-y divide-gray-200">
                        {recent_conversations.length > 0 ? (
                            recent_conversations.map(convo => (
                                <li key={convo.id} className="p-4 hover:bg-gray-50 transition-colors duration-200">
                                    <Link to={`/chat?conversation_id=${convo.id}`} className="block">
                                        <div className="flex justify-between items-center">
                                            <p className="font-semibold text-blue-600 truncate">{convo.subject}</p>
                                            <span className={`text-xs capitalize font-medium px-2 py-1 rounded-full ${convo.status === 'open' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}`}>
                                                {convo.status}
                                            </span>
                                        </div>
                                        <p className="text-sm text-gray-500 mt-1">
                                            Last update: {new Date(convo.updated_at).toLocaleString()}
                                        </p>
                                    </Link>
                                </li>
                            ))
                        ) : (
                            <p className="p-4 text-center text-gray-500">You have no conversations yet.</p>
                        )}
                    </ul>
                </div>
            </div>
        </div>
    );
}
