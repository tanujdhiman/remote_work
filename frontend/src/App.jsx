import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./hooks/useAuth"; // CHANGED: Use hooks instead of contexts
import useAuth from "./hooks/useAuth";

import Layout from "./components/Layout";
import Home from "./pages/Home";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import ForgotPassword from "./pages/auth/ForgotPassword"; // ADDED
import ResetPassword from "./pages/auth/ResetPassword"; // ADDED
import Profile from "./pages/auth/Profile";
import Dashboard from "./pages/Dashboard";
import ChatPage from "./pages/chat/chatPage";

// Admin Components
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminConversations from "./pages/admin/Conversations";
import AdminAnalytics from "./pages/admin/AdminAnalytics";
import AdminKnowledgeBase from "./pages/admin/AdminKnowledgeBase";
import AdminCampaigns from "./pages/admin/AdminCampaigns";
import AdminNotifications from "./pages/admin/AdminNotifications";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminTickets from "./pages/admin/AdminTickets";
import AdminSettings from "./pages/admin/AdminSettings";
import AdminPredefinedQuestions from "./pages/admin/AdminPredefinedQuestions"; // ADDED

// Wrapper for routes that require authentication
const ProtectedRoute = ({ children, adminOnly = false, userOnly = false }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" />;
  }

  if (adminOnly && user.userType !== "admin") {
    return <Navigate to="/dashboard" />;
  }

  if (userOnly && user.userType !== "user") {
    return <Navigate to="/admin/dashboard" />;
  }

  return children;
};

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="login" element={<Login />} />
            <Route path="register" element={<Register />} />
            <Route path="forgot-password" element={<ForgotPassword />} />{" "}
            {/* ADDED */}
            <Route path="reset-password" element={<ResetPassword />} />{" "}
            {/* ADDED */}
            {/* Protected User Routes */}
            <Route
              path="dashboard"
              element={
                <ProtectedRoute userOnly={true}>
                  <Dashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="profile"
              element={
                <ProtectedRoute>
                  <Profile />
                </ProtectedRoute>
              }
            />
            {/* Chat Route - Available for both users and admins */}
            <Route
              path="chat"
              element={
                <ProtectedRoute>
                  <ChatPage />
                </ProtectedRoute>
              }
            />
            {/* Protected Admin Routes */}
            <Route
              path="admin/dashboard"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/conversations"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminConversations />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/analytics"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminAnalytics />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/tickets"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminTickets />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/knowledge-base"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminKnowledgeBase />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/campaigns"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminCampaigns />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/notifications"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminNotifications />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/users"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminUsers />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/settings"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminSettings />
                </ProtectedRoute>
              }
            />
            {/* ADDED: Predefined Questions Management */}
            <Route
              path="admin/predefined-questions"
              element={
                <ProtectedRoute adminOnly={true}>
                  <AdminPredefinedQuestions />
                </ProtectedRoute>
              }
            />
            {/* Fallback Route */}
            <Route
              path="*"
              element={
                <div className="p-8 text-center">
                  <div className="max-w-md mx-auto">
                    <div className="text-6xl mb-4">🔍</div>
                    <h2 className="text-2xl font-bold text-gray-800 mb-2">
                      404: Page Not Found
                    </h2>
                    <p className="text-gray-600 mb-4">
                      The page you're looking for doesn't exist.
                    </p>
                    <a
                      href="/"
                      className="text-blue-600 hover:text-blue-700 font-medium"
                    >
                      Go back home
                    </a>
                  </div>
                </div>
              }
            />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
