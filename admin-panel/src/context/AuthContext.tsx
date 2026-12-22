import React, { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import { authApi } from '../api/services';
import { markActivity } from '../api/config';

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
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('admin_token'));
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const checkAuth = async () => {
      if (token) {
        try {
          const response = await authApi.getMe();
          if (response.data.is_admin) {
            setUser(response.data);
          } else {
            logout();
          }
        } catch {
          logout();
        }
      }
      setIsLoading(false);
    };
    checkAuth();
  }, [token]);

  // Idle session timeout: independent of the refresh token's own 30-day
  // lifetime, so an admin panel left open/unattended still gets signed out.
  useEffect(() => {
    if (!token) return;

    const checkIdle = () => {
      const lastActivity = Number(localStorage.getItem('admin_last_activity')) || 0;
      if (Date.now() - lastActivity > SESSION_IDLE_LIMIT_MS) {
        logout();
      }
    };
    const interval = setInterval(checkIdle, IDLE_CHECK_INTERVAL_MS);
    checkIdle();
    return () => clearInterval(interval);
  }, [token]);

  const login = async (email: string, password: string) => {
    const response = await authApi.login(email, password);
    const { token, refresh_token, ...userData } = response.data;
    localStorage.setItem('admin_token', token);
    localStorage.setItem('admin_refresh_token', refresh_token);
    markActivity();
    setToken(token);
    setUser(userData);
  };

  const logout = () => {
    const refreshToken = localStorage.getItem('admin_refresh_token');
    if (refreshToken) {
      // Best-effort: revoke server-side so the refresh token can't be used
      // again, but don't block clearing the local session on it.
      authApi.logout(refreshToken).catch(() => {});
    }
    localStorage.removeItem('admin_token');
    localStorage.removeItem('admin_refresh_token');
    localStorage.removeItem('admin_last_activity');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
