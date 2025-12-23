import { Outlet, Link, useNavigate, useLocation } from 'react-router-dom';
import { Button } from './ui';
import useAuth from '../hooks/useAuth';
import FloatingChat from './FloatingChat';

export default function Layout() {
  const { user, logout, loading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const handleLogoClick = () => {
    if (user?.userType === 'admin') {
      navigate('/admin/dashboard');
    } else {
      navigate('/');
    }
  };

  const isActivePath = (path) => {
    return location.pathname === path || location.pathname.startsWith(path + '/');
  };

  // MODIFIED: Check if we should show the floating chat
  const shouldShowFloatingChat = () => {
    // Don't show on the main chat page to avoid duplication
    if (location.pathname === '/chat') return false;
    
    // Show floating chat on all pages:
    // - For logged-in users: show the authenticated version
    // - For anonymous users: show the anonymous version (login prompt)
    return true;
  };

  const getChatType = () => {
    // Return the appropriate chat type based on user status
    if (user) {
      return { isAnonymous: false };
    } else {
      return { isAnonymous: true };
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm sticky top-0 z-50">
        <nav className="container mx-auto px-4 py-3 flex justify-between items-center">
          <div 
            onClick={handleLogoClick}
            className="text-2xl font-bold text-blue-600 cursor-pointer hover:text-blue-700 transition-colors"
          >
            Interactly
          </div>
          
          <div className="flex items-center gap-6 text-sm font-medium">
            {!loading && (
              <>
                {user ? (
                  <>
                    {user.userType === 'admin' ? (
                      // Admin navigation
                      <>
                        <Link 
                          to="/admin/dashboard" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/admin/dashboard') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Dashboard
                        </Link>
                        <Link 
                          to="/admin/conversations" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/admin/conversations') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Conversations
                        </Link>
                        <Link 
                          to="/admin/tickets" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/admin/tickets') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          🎫 Tickets
                        </Link>
                        <Link 
                          to="/admin/analytics" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/admin/analytics') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Analytics
                        </Link>
                        <Link 
                          to="/admin/users" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/admin/users') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Users
                        </Link>
                        <Link 
                          to="/chat" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/chat') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Chat
                        </Link>
                        
                        {/* Admin Dropdown Menu */}
                        <div className="relative group">
                          <button className="flex items-center px-3 py-1 rounded-md text-gray-600 hover:text-blue-600 transition-colors">
                            More
                            <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                            </svg>
                          </button>
                          <div className="absolute right-0 mt-2 w-48 bg-white rounded-md shadow-lg py-1 z-20 invisible group-hover:visible transition-all duration-200">
                            <Link 
                              to="/admin/knowledge-base" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              📚 Knowledge Base
                            </Link>
                            <Link 
                              to="/admin/campaigns" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              📧 Campaigns
                            </Link>
                            <Link 
                              to="/admin/notifications" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              🔔 Notifications
                            </Link>
                            <div className="border-t border-gray-100 my-1"></div>
                            <Link 
                              to="/admin/settings" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              ⚙️ Settings
                            </Link>
                            {/* ADDED: Predefined Questions Management */}
                            <Link 
                              to="/admin/predefined-questions" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              ❓ Quick Questions
                            </Link>
                          </div>
                        </div>
                      </>
                    ) : (
                      // User navigation
                      <>
                        <Link 
                          to="/dashboard" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/dashboard') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Dashboard
                        </Link>
                        <Link 
                          to="/chat" 
                          className={`px-3 py-1 rounded-md transition-colors ${
                            isActivePath('/chat') 
                              ? 'bg-blue-100 text-blue-700' 
                              : 'text-gray-600 hover:text-blue-600'
                          }`}
                        >
                          Chat
                        </Link>
                      </>
                    )}
                    
                    {/* User Profile Dropdown */}
                    <div className="group relative">
                      <div className="flex items-center gap-3 cursor-pointer">
                        <img 
                          src={user.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.name)}`} 
                          alt={user.name} 
                          className="w-9 h-9 rounded-full border-2 border-blue-200" 
                        />
                        <div className="flex items-center space-x-2">
                          <span className="text-gray-800">{user.name}</span>
                          {user.userType === 'admin' && (
                            <span className="bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded-full font-medium">
                              Admin
                            </span>
                          )}
                        </div>
                      </div>
                      <div className="absolute right-0 mt-2 w-48 bg-white rounded-md shadow-lg py-1 z-20 invisible group-hover:visible transition-all duration-200">
                        <Link 
                          to="/profile" 
                          className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                        >
                          👤 Profile
                        </Link>
                        {user.userType === 'admin' && (
                          <>
                            <div className="border-t border-gray-100 my-1"></div>
                            <Link 
                              to="/admin/dashboard" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              🏠 Admin Dashboard
                            </Link>
                            <Link 
                              to="/admin/tickets" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              🎫 Support Tickets
                            </Link>
                            <Link 
                              to="/admin/notifications" 
                              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              🔔 Notifications
                            </Link>
                          </>
                        )}
                        <div className="border-t border-gray-100 my-1"></div>
                        <a 
                          href="#" 
                          onClick={handleLogout} 
                          className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                        >
                          🚪 Logout
                        </a>
                      </div>
                    </div>
                  </>
                ) : (
                  <>
                    <Link 
                      to="/login" 
                      className="text-gray-600 hover:text-blue-600 transition-colors"
                    >
                      Login
                    </Link>
                    <Link 
                      to="/forgot-password" 
                      className="text-gray-600 hover:text-blue-600 transition-colors text-xs"
                    >
                      Forgot Password?
                    </Link>
                    <Link to="/register">
                      <Button>Sign Up Free</Button>
                    </Link>
                  </>
                )}
              </>
            )}
          </div>
        </nav>
      </header>

      <main className="flex-grow container mx-auto p-4">
        <Outlet />
      </main>

      {/* MODIFIED: Show floating chat based on context */}
      {shouldShowFloatingChat() && <FloatingChat {...getChatType()} />}

      <footer className="bg-gray-100 py-6">
        <div className="container mx-auto text-center text-gray-500 text-sm">
          <div className="flex justify-center items-center space-x-6 mb-2">
            <Link to="/help" className="hover:text-gray-700">Help Center</Link>
            <Link to="/privacy" className="hover:text-gray-700">Privacy Policy</Link>
            <Link to="/terms" className="hover:text-gray-700">Terms of Service</Link>
            <Link to="/contact" className="hover:text-gray-700">Contact Us</Link>
          </div>
          <p>© {new Date().getFullYear()} Interactly. A better way to learn.</p>
        </div>
      </footer>
    </div>
  );
}
