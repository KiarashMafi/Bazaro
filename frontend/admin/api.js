const API = import.meta.env.VITE_API_URL || '/api/v1';

const API_ORIGIN = (() => {
  try {
    return new URL(API).origin;
  } catch {
    return '';
  }
})();

const ACCESS_KEY = 'bazaro_admin_access';
const REFRESH_KEY = 'bazaro_admin_refresh';

let accessToken = localStorage.getItem(ACCESS_KEY) || '';
let refreshToken = localStorage.getItem(REFRESH_KEY) || '';
let unauthorizedHandler = null;

export class ApiError extends Error {
  constructor(status, data) {
    super(typeof data === 'string' ? data : `Request failed (${status})`);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export function hasSession() {
  return Boolean(accessToken || refreshToken);
}

export function getAccessToken() {
  return accessToken;
}

export function saveSession(tokens) {
  accessToken = tokens?.access || '';
  refreshToken = tokens?.refresh || refreshToken;
  if (accessToken) localStorage.setItem(ACCESS_KEY, accessToken);
  if (refreshToken) localStorage.setItem(REFRESH_KEY, refreshToken);
}

export function clearSession() {
  accessToken = '';
  refreshToken = '';
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

/** Revoke the server-side session, then discard local tokens. */
export async function logout() {
  const refresh = refreshToken;
  const access = accessToken;
  clearSession();
  if (!refresh) return;
  try {
    await fetch(`${API}/user/auth/logout`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
      },
      body: JSON.stringify({ refresh }),
    });
  } catch {
    // Local session is already cleared; network failure must not block logout.
  }
}

async function refreshAccess() {
  if (!refreshToken) return false;
  try {
    const response = await fetch(`${API}/user/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: refreshToken }),
    });
    if (!response.ok) return false;
    const data = await response.json();
    if (!data?.access) return false;
    accessToken = data.access;
    localStorage.setItem(ACCESS_KEY, accessToken);
    if (data.refresh) {
      refreshToken = data.refresh;
      localStorage.setItem(REFRESH_KEY, refreshToken);
    }
    return true;
  } catch {
    return false;
  }
}

/**
 * Small fetch wrapper for the Bazaro API.
 * Refreshes an expired access token once before giving up on the session.
 */
export async function api(path, options = {}, retry = true) {
  const {
    method = 'GET',
    body,
    headers = {},
    auth = true,
  } = options;

  const finalHeaders = { ...headers };
  if (auth && accessToken) finalHeaders.Authorization = `Bearer ${accessToken}`;

  const response = await fetch(`${API}${path}`, {
    method,
    body,
    headers: finalHeaders,
  });

  if (response.status === 401 && auth && retry) {
    const refreshed = await refreshAccess();
    if (refreshed) return api(path, options, false);
    clearSession();
    unauthorizedHandler?.();
  }

  if (!response.ok) {
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    throw new ApiError(response.status, data);
  }

  if (response.status === 204) return null;
  return response.json();
}

/** Normalize paginated and legacy plain-array list responses. */
export function normalizePage(data) {
  const items = Array.isArray(data) ? data : data?.results || [];
  return {
    items,
    count: Array.isArray(data) ? items.length : data?.count ?? items.length,
    next: Array.isArray(data) ? null : data?.next || null,
    previous: Array.isArray(data) ? null : data?.previous || null,
  };
}

/** Convert an absolute `next` URL from DRF into a path usable by api(). */
export function apiNextPath(url) {
  if (!url) return null;
  try {
    const target = new URL(url, window.location.origin);
    const base = new URL(API, window.location.origin).pathname.replace(/\/$/, '');
    const path = base && target.pathname.startsWith(base)
      ? target.pathname.slice(base.length)
      : target.pathname;
    return `${path}${target.search}`;
  } catch {
    return null;
  }
}

export async function fetchPage(path, pageSize = 20) {
  const separator = path.includes('?') ? '&' : '?';
  const data = await api(
    pageSize ? `${path}${separator}page_size=${pageSize}` : path,
  );
  return normalizePage(data);
}

export function mediaUrl(path) {
  if (!path) return '';
  if (/^(https?:|data:|blob:)/i.test(path)) return path;
  return `${API_ORIGIN}${path.startsWith('/') ? '' : '/'}${path}`;
}

export function getErrorMessage(error) {
  if (!(error instanceof ApiError)) {
    return error?.message || 'Something went wrong. Please try again.';
  }

  if (error.status === 401) return 'Your session expired. Please sign in again.';
  if (error.status === 403) return 'You do not have permission to do that.';

  const data = error.data;
  if (typeof data === 'string' && data) return data;
  if (data?.detail) return data.detail;

  if (data && typeof data === 'object') {
    const [field, messages] = Object.entries(data)[0] || [];
    if (field) {
      const text = Array.isArray(messages) ? messages.join(' ') : String(messages);
      return `${field}: ${text}`;
    }
  }

  return `Request failed (${error.status}).`;
}

export { API };
