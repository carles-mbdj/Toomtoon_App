import axios from 'axios';
import type { InternalAxiosRequestConfig } from 'axios';

// Use relative URL - works with same domain
const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

// Every authenticated call counts as activity, so the idle-session timeout
// (see AuthContext) only fires after a real period of inaction.
export function markActivity(): void {
  localStorage.setItem('admin_last_activity', String(Date.now()));
}

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
    markActivity();
  }
  return config;
});

function clearSessionAndRedirect() {
  localStorage.removeItem('admin_token');
  localStorage.removeItem('admin_refresh_token');
  localStorage.removeItem('admin_last_activity');
  window.location.href = '/api/admin/login';
}

// Shared across concurrent 401s so a burst of requests triggers exactly one
// refresh call instead of each racing to consume (and rotate out) the same
// refresh token.
let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem('admin_refresh_token');
  if (!refreshToken) return null;
  try {
    // Plain axios, not `api`, so this call never goes through the
    // interceptor below and can't trigger itself on failure.
    const response = await axios.post<{ token: string; refresh_token: string }>(
      `${API_BASE_URL}/auth/refresh`,
      { refresh_token: refreshToken }
    );
    localStorage.setItem('admin_token', response.data.token);
    localStorage.setItem('admin_refresh_token', response.data.refresh_token);
    return response.data.token;
  } catch {
    return null;
  }
}

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

// Handle 401/403 errors, transparently refreshing the access token once
// before giving up and sending the admin back to the login page.
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { response, config } = error;
    const requestConfig = config as RetryableRequestConfig | undefined;
    if (!response || !requestConfig) return Promise.reject(error);

    // The login call's own 401 (wrong email/password) is not a session
    // expiry - it must reach Login.tsx's catch block so the error toast
    // can show, instead of being swallowed by a redirect to the very page
    // the admin is already on.
    if (requestConfig.url === '/admin/login') {
      return Promise.reject(error);
    }

    if (response.status === 401 && !requestConfig._retried) {
      requestConfig._retried = true;
      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }
      const newToken = await refreshPromise;
      if (newToken) {
        requestConfig.headers.Authorization = `Bearer ${newToken}`;
        return api(requestConfig);
      }
    }

    if (response.status === 401 || response.status === 403) {
      clearSessionAndRedirect();
    }
    return Promise.reject(error);
  }
);

export default api;
