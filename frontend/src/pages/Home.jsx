import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui';
import useAuth from '../hooks/useAuth';
import api from '../services/api';

// Admin Analytics Component
const AdminAnalytics = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await api.get('/admin/dashboard-data');
        if (response.data.success) {
          setData(response.data);
        } else {
          setError(response.data.error || "Failed to load admin data.");
        }
      } catch (err) {
        console.error("Failed to fetch admin dashboard data", err);
        setError("An error occurred while fetching admin data.");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-20 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="text-red-500 text-center">{error}</div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="text-gray-500 text-center">Could not load analytics data.</div>
      </div>
    );
  }

  const { stats, recent_conversations } = data;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-6">Admin Analytics Overview</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-gradient-to-r from-blue-500 to-blue-600 text-white p-6 rounded-lg">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-blue-100 text-sm">Total Conversations</p>
                <p className="text-2xl font-bold">{stats.conversations.total}</p>
              </div>
              <div className="text-3xl opacity-80">💬</div>
            </div>
          </div>
          
          <div className="bg-gradient-to-r from-yellow-500 to-yellow-600 text-white p-6 rounded-lg">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-yellow-100 text-sm">Open Conversations</p>
                <p className="text-2xl font-bold">{stats.conversations.open}</p>
              </div>
              <div className="text-3xl opacity-80">📖</div>
            </div>
          </div>
          
          <div className="bg-gradient-to-r from-green-500 to-green-600 text-white p-6 rounded-lg">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-green-100 text-sm">Total Users</p>
                <p className="text-2xl font-bold">{stats.users.total}</p>
              </div>
              <div className="text-3xl opacity-80">👥</div>
            </div>
          </div>
          
          <div className="bg-gradient-to-r from-purple-500 to-purple-600 text-white p-6 rounded-lg">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-purple-100 text-sm">Average Rating</p>
                <p className="text-2xl font-bold">{stats.avg_rating.toFixed(2)}</p>
              </div>
              <div className="text-3xl opacity-80">⭐</div>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-xl font-bold text-gray-800">Recent Activity</h3>
          <Link to="/admin/conversations" className="text-blue-600 hover:text-blue-700 text-sm">
            View All →
          </Link>
        </div>
        
        <div className="space-y-3">
          {recent_conversations && recent_conversations.length > 0 ? (
            recent_conversations.map(convo => (
              <div key={convo.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <img 
                    src={convo.user?.avatar || 'https://ui-avatars.com/api/?name=?'} 
                    alt={convo.user?.name} 
                    className="w-10 h-10 rounded-full"
                  />
                  <div>
                    <p className="font-semibold text-blue-600">{convo.subject}</p>
                    <p className="text-sm text-gray-500">
                      From: {convo.user?.name || 'Unknown User'}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <span className={`px-2 py-1 text-xs rounded-full ${
                    convo.status === 'open' 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-gray-100 text-gray-800'
                  }`}>
                    {convo.status}
                  </span>
                  <p className="text-xs text-gray-500 mt-1">
                    {new Date(convo.updated_at).toLocaleDateString()}
                  </p>
                </div>
              </div>
            ))
          ) : (
            <div className="text-center text-gray-500 py-8">
              No recent conversations
            </div>
          )}
        </div>
      </div>

      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-4">Quick Actions</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link to="/admin/conversations" className="block">
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center hover:border-blue-500 hover:bg-blue-50 transition-colors">
              <div className="text-2xl mb-2">💬</div>
              <p className="font-semibold">Manage Conversations</p>
              <p className="text-sm text-gray-500">View and respond to user messages</p>
            </div>
          </Link>
          
          <Link to="/chat" className="block">
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center hover:border-blue-500 hover:bg-blue-50 transition-colors">
              <div className="text-2xl mb-2">🚀</div>
              <p className="font-semibold">Live Chat</p>
              <p className="text-sm text-gray-500">Real-time chat interface</p>
            </div>
          </Link>
          
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center opacity-50">
            <div className="text-2xl mb-2">📊</div>
            <p className="font-semibold">Analytics</p>
            <p className="text-sm text-gray-500">Coming soon</p>
          </div>
        </div>
      </div>
    </div>
  );
};

// Regular Home Component for non-admin users
const RegularHome = () => {
  return (
    <div className="max-w-6xl mx-auto">
      <div className="text-center py-20">
        <h1 className="text-5xl font-bold text-gray-900 mb-6">
          Learn English with <span className="text-blue-600">Clasing</span>
        </h1>
        <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
          Connect with native English speakers for personalized 1-on-1 lessons. 
          Improve your speaking, listening, and confidence at your own pace.
        </p>
        <div className="flex justify-center gap-4">
          <Link to="/register">
            <Button size="lg">Start Learning Today</Button>
          </Link>
          <Link to="/login">
            <Button variant="outline" size="lg">Sign In</Button>
          </Link>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-8 py-16">
        <div className="text-center">
          <div className="bg-blue-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-2xl">👨‍🏫</span>
          </div>
          <h3 className="text-xl font-semibold mb-2">Native Teachers</h3>
          <p className="text-gray-600">Learn from qualified native English speakers from around the world</p>
        </div>
        
        <div className="text-center">
          <div className="bg-blue-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-2xl">🎯</span>
          </div>
          <h3 className="text-xl font-semibold mb-2">Personalized Learning</h3>
          <p className="text-gray-600">Customized lessons based on your goals and current level</p>
        </div>
        
        <div className="text-center">
          <div className="bg-blue-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-2xl">⏰</span>
          </div>
          <h3 className="text-xl font-semibold mb-2">Flexible Schedule</h3>
          <p className="text-gray-600">Book lessons when it's convenient for you, 24/7 availability</p>
        </div>
      </div>

      <div className="bg-gray-50 rounded-lg p-8 text-center">
        <h2 className="text-3xl font-bold text-gray-900 mb-4">
          Ready to Start Your English Journey?
        </h2>
        <p className="text-lg text-gray-600 mb-6">
          Join thousands of students who have improved their English with Clasing
        </p>
        <Link to="/register">
          <Button size="lg">Get Started Free</Button>
        </Link>
      </div>
    </div>
  );
};

export default function Home() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex justify-center items-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  // Show admin analytics if user is admin
  if (user?.userType === 'admin') {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Welcome back, {user.name}!</h1>
          <p className="text-gray-600 mt-2">Here's your admin overview for today</p>
        </div>
        <AdminAnalytics />
      </div>
    );
  }

  // Show regular home for non-admin users or logged out users
  return <RegularHome />;
}
