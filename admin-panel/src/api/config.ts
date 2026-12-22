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

// These three calls manage the session itself - a 401 from any of them is
// an ordinary, expected outcome (not signed in, or the refresh token has
// genuinely expired/been revoked) that their own callers already handle
// (Login.tsx's catch block, AuthContext's getMe() falling back to
// user=null). They must never trigger a silent-refresh attempt or a
// redirect: that chain - me 401 -> refresh 401 -> redirect -> page reload
// -> me 401 again - was a real production bug where a logged-out visitor
// on /login reloaded in an infinite loop.
const AUTH_ENDPOINTS = ['/admin/login', '/admin/refresh', '/auth/me'];

// The admin panel has no router instance reachable from outside React, so
// AuthProvider registers itself here with the `navigate` it gets from
// react-router - mirrors the mobile app's api.ts/authStore split. Falls
// back to a hard redirect only if nothing has registered yet (shouldn't
// happen in practice, since AuthProvider mounts at the app root).
let onAuthFailure: (() => void) | null = null;
export function setOnAuthFailure(callback: () => void): void {
  onAuthFailure = callback;
}

function handleAuthFailure() {
  localStorage.removeItem('admin_last_activity');
  // Never act while already on the login page - there is nothing to
  // redirect away from, and the login form's own error handling owns
  // whatever just failed.
  if (window.location.pathname.endsWith('/login')) return;
  if (onAuthFailure) {
    onAuthFailure();
  } else {
    window.location.href = '/api/admin/login';
  }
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

    if (AUTH_ENDPOINTS.includes(requestConfig.url ?? '')) {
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
      handleAuthFailure();
    }
    return Promise.reject(error);
  }
);

export default api;
