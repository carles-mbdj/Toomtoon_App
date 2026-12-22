import axios from 'axios';
import type { InternalAxiosRequestConfig } from 'axios';

// Use relative URL - works with same domain
const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  // The session lives in the HttpOnly admin_access_token/admin_refresh_token
  // cookies set by /admin/login (see backend/routers/admin.py) - this makes
  // the browser attach them automatically, there is nothing to read or set
  // in JS for auth itself.
  withCredentials: true,
});

// The only piece of session state left in localStorage - a timestamp, not
// a credential - so the idle-session timeout (see AuthContext) can tell
// whether the panel has been sitting unattended.
export function markActivity(): void {
  localStorage.setItem('admin_last_activity', String(Date.now()));
}

api.interceptors.request.use((config) => {
  markActivity();
  return config;
});

function redirectToLogin() {
  localStorage.removeItem('admin_last_activity');
  window.location.href = '/api/admin/login';
}

// Shared across concurrent 401s so a burst of requests triggers exactly one
// refresh call instead of each racing to rotate out the same refresh token.
let refreshPromise: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  try {
    // Plain axios, not `api`, so this call never goes through the
    // interceptor below and can't trigger itself on failure. The refresh
    // token travels as an HttpOnly cookie - withCredentials sends it
    // automatically; the new cookies come back the same way, nothing to
    // read or store here.
    await axios.post(`${API_BASE_URL}/admin/refresh`, null, { withCredentials: true });
    return true;
  } catch {
    return false;
  }
}

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

// Handle 401/403 errors, transparently refreshing the session once before
// giving up and sending the admin back to the login page.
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
        refreshPromise = refreshSession().finally(() => {
          refreshPromise = null;
        });
      }
      const refreshed = await refreshPromise;
      if (refreshed) {
        return api(requestConfig);
      }
    }

    if (response.status === 401 || response.status === 403) {
      redirectToLogin();
    }
    return Promise.reject(error);
  }
);

export default api;
