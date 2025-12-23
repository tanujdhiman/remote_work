import { useContext, useState, useEffect, createContext } from 'react';
import api from '../services/api';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const checkSession = async () => {
    try {
      console.log('🔍 Checking session...');
      setLoading(true);
      const response = await api.get('/auth/session');
      
      console.log('📋 Session response:', response.data);
      console.log('📋 Response success:', response.data.success);
      console.log('📋 Response user:', response.data.user);
      
      if (response.data.success && response.data.user) {
        const userData = {
          ...response.data.user,
          userType: response.data.userType
        };
        console.log('✅ Setting user:', userData);
        setUser(userData);
      } else {
        console.log('❌ No valid session, clearing user');
        setUser(null);
      }
    } catch (error) {
      console.error('🚨 Session check failed:', error);
      if (error.response?.status === 401) {
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    checkSession();
  }, []);

  const login = async (credentials) => {
    try {
      setLoading(true);
      const response = await api.post('/auth/login', credentials);
      
      if (response.data.success) {
        const userData = {
          ...response.data.user,
          userType: response.data.userType
        };
        setUser(userData);
        return { success: true, userType: response.data.userType };
      } else {
        return { success: false, error: response.data.error };
      }
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Login failed. Please try again.';
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  };

  const register = async (userData) => {
    try {
      setLoading(true);
      const response = await api.post('/auth/register', userData);
      
      if (response.data.success) {
        const newUser = {
          ...response.data.user,
          userType: 'user'
        };
        setUser(newUser);
        return { success: true };
      } else {
        return { success: false, errors: response.data.errors };
      }
    } catch (error) {
      const errors = error.response?.data?.errors || { form: 'Registration failed. Please try again.' };
      return { success: false, errors };
    } finally {
      setLoading(false);
    }
  };

  const logout = async () => {
    try {
      setLoading(true);
      await api.post('/auth/logout');
      setUser(null);
    } catch (error) {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  const refreshSession = async () => {
    await checkSession();
  };

  const value = {
    user,
    setUser,
    loading,
    login,
    register,
    logout,
    refreshSession,
    checkSession
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default useAuth;
