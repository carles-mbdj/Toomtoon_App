// Regression test for the production reload loop: a visitor with no
// session hits /login, AuthContext calls GET /auth/me (401, expected - no
// session), the response interceptor used to treat that as "try a silent
// refresh", which also 401s with no cookie, and the interceptor then did
// `window.location.href = '/api/admin/login'` - a full page reload that
// re-ran the exact same sequence forever. See commit history for the
// user-reported bug report (Network tab: me 401, refresh 401, reload, repeat).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import axios from 'axios';
import MockAdapter from 'axios-mock-adapter';
import api, { setOnAuthFailure } from './config';

let apiMock: MockAdapter;
let axiosMock: MockAdapter;

beforeEach(() => {
  apiMock = new MockAdapter(api);
  // refreshSession() in config.ts posts via the bare `axios` import, not
  // the `api` instance, specifically so it can't trigger this interceptor
  // on itself - mock that global instance too.
  axiosMock = new MockAdapter(axios);
  // Replace window.location with a plain mutable object so a reload
  // attempt (`location.href = ...`) is observable instead of jsdom
  // either no-op'ing or throwing "not implemented: navigation".
  Object.defineProperty(window, 'location', {
    value: { href: 'http://localhost/api/admin/login', pathname: '/api/admin/login' },
    writable: true,
    configurable: true,
  });
  localStorage.clear();
  setOnAuthFailure(() => {});
});

afterEach(() => {
  apiMock.restore();
  axiosMock.restore();
  vi.restoreAllMocks();
});

describe('a visitor with no session on /login', () => {
  it('does not reload the page when GET /auth/me returns 401', async () => {
    const startingHref = window.location.href;
    apiMock.onGet('/auth/me').reply(401, { detail: 'Non authentifié' });

    await expect(api.get('/auth/me')).rejects.toBeTruthy();

    expect(window.location.href).toBe(startingHref);
  });

  it('never attempts a silent refresh for GET /auth/me', async () => {
    apiMock.onGet('/auth/me').reply(401, { detail: 'Non authentifié' });
    axiosMock.onPost('/api/admin/refresh').reply(401);

    await expect(api.get('/auth/me')).rejects.toBeTruthy();

    expect(axiosMock.history.post.length).toBe(0);
  });

  it('never redirects for a 401 on /admin/login itself', async () => {
    const startingHref = window.location.href;
    apiMock.onPost('/admin/login').reply(401, { detail: 'Email ou mot de passe incorrect' });

    await expect(api.post('/admin/login', { email: 'x', password: 'wrong' })).rejects.toBeTruthy();

    expect(window.location.href).toBe(startingHref);
    expect(axiosMock.history.post.length).toBe(0);
  });
});

describe('an admin whose session has genuinely expired mid-use', () => {
  it('calls the registered auth-failure handler (router navigate) instead of reloading the page', async () => {
    // Unlike the "visitor on /login" tests above, this admin is elsewhere
    // in the panel (e.g. /webtoons) when their session expires.
    window.location.pathname = '/api/admin/webtoons';
    const onAuthFailure = vi.fn();
    setOnAuthFailure(onAuthFailure);
    const startingHref = window.location.href;

    apiMock.onGet('/admin/stats').reply(401, { detail: 'Non authentifié' });
    axiosMock.onPost('/api/admin/refresh').reply(401);

    await expect(api.get('/admin/stats')).rejects.toBeTruthy();

    expect(onAuthFailure).toHaveBeenCalledTimes(1);
    // The fix replaces window.location.href assignment with a router
    // navigate call owned by the app, so the raw location must never change.
    expect(window.location.href).toBe(startingHref);
  });

  it('retries the original request once if the silent refresh succeeds', async () => {
    apiMock
      .onGet('/admin/stats')
      .replyOnce(401)
      .onGet('/admin/stats')
      .reply(200, { total_users: 1 });
    axiosMock.onPost('/api/admin/refresh').reply(200, { success: true });

    const response = await api.get('/admin/stats');
    expect(response.status).toBe(200);
    expect(axiosMock.history.post.length).toBe(1);
  });
});
