// Shared authenticated API client. Session tokens expire after one hour.
export async function apiFetch(endpoint, options = {}) {
  const { baseUrl = 'http://localhost:8000', headers = {}, timeoutMs = 15000, ...request } = options;
  const { backendSession } = await chrome.storage.session.get('backendSession');
  const response = await fetch(`${baseUrl}${endpoint}`, {
    ...request,
    signal: request.signal || AbortSignal.timeout(timeoutMs),
    headers: {
      ...(request.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(backendSession?.access_token ? { Authorization: `Bearer ${backendSession.access_token}` } : {}),
      ...headers
    }
  });
  if (!response.ok) throw new Error(`API ${response.status}: ${await response.text()}`);
  return response.json();
}
