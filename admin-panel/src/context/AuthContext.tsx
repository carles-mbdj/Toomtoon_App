import React, { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi } from '../api/services';
import { markActivity, setOnAuthFailure } from '../api/config';

// After this long with no authenticated request, the admin is signed out
// client-side even if the refresh token itself is still valid - an admin
// panel left open and unattended shouldn't stay signed in indefinitely.
const SESSION_IDLE_LIMIT_MS = 3 * 60 * 60 * 1000; // 3 hours
const IDLE_CHECK_INTERVAL_MS = 60 * 1000;

interface User {
  id: string;
  username: string;
  email: string;
  is_admin: boolean;
}

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();

  const logout = async () => {
    // Best-effort: clears the HttpOnly cookies and revokes the refresh
    // token server-side, but don't let a network error block signing out
    // locally too.
    await authApi.logout().catch(() => {});
    localStorage.removeItem('admin_last_activity');
    setUser(null);
  };

  // Registers this as the handler the axios interceptor (api/config.ts)
  // calls when an authenticated request 401s and a silent refresh fails -
  // a real session expiry, as opposed to the ordinary "not logged in yet"
  // 401 the initial checkAuth() below handles itself. Using the router's
  // navigate instead of window.location avoids a full page reload.
  useEffect(() => {
    setOnAuthFailure(() => {
      setUser(null);
      navigate('/login', { replace: true });
    });
  }, [navigate]);

  // The session lives in an HttpOnly cookie the page can't read, so the
  // only way to know "am I logged in" on load is to ask the backend.
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const response = await authApi.getMe();
        if (response.data.is_admin) {
          setUser(response.data);
          markActivity();
        } else {
          setUser(null);
        }
      } catch {
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };
    checkAuth();
  }, []);

  // Idle session timeout: independent of the refresh token's own 30-day
  // lifetime, so an admin panel left open/unattended still gets signed out.
  useEffect(() => {
    if (!user) return;

    const checkIdle = () => {
      const lastActivity = Number(localStorage.getItem('admin_last_activity')) || 0;
      if (Date.now() - lastActivity > SESSION_IDLE_LIMIT_MS) {
        logout();
      }
    };
    const interval = setInterval(checkIdle, IDLE_CHECK_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [user]);

  const login = async (email: string, password: string) => {
    const response = await authApi.login(email, password);
    markActivity();
    setUser(response.data);
  };

  return (
    <AuthContext.Provider value={{ user, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
