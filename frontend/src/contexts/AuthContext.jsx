import { createContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';

export const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true); // Start as true

  const checkSession = useCallback(async () => {
    try {
      const { data } = await api.get('/auth/session');
      if (data.success) {
        setUser({ ...data.user, userType: data.userType });
      } else {
        setUser(null);
      }
    } catch (error) {
      console.log("Session check failed, assuming logged out.");
      setUser(null);
    } finally {
      setLoading(false); // Set loading to false AFTER the check is complete
    }
  }, []);

  useEffect(() => {
    checkSession();
  }, [checkSession]);

  const login = async (credentials) => {
    const { data } = await api.post('/auth/login', credentials);
    if (data.success) {
      setUser({ ...data.user, userType: data.userType });
    }
    return data;
  };

  const register = async (userData) => {
    const { data } = await api.post('/auth/register', userData);
    if (data.success) {
      setUser({ ...data.user, userType: data.userType });
    }
    return data;
  };

  const logout = async () => {
    try {
      await api.post('/auth/logout');
    } catch (error) {
      console.error("Logout failed", error);
    } finally {
      setUser(null);
    }
  };

  const value = { user, setUser, login, register, logout, loading };

  // Render children only after the initial loading is complete
  return (
    <AuthContext.Provider value={value}>
      {!loading && children}
    </AuthContext.Provider>
  );
};
