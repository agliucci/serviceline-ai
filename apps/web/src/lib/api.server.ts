import { env } from '$env/dynamic/private';

export function apiBaseUrl(): string {
  return (env.PUBLIC_API_URL || process.env.PUBLIC_API_URL || 'http://localhost:8000').replace(
    /\/$/,
    ''
  );
}

export async function apiFetch(
  path: string,
  accessToken: string,
  init: RequestInit = {}
): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set('Authorization', `Bearer ${accessToken}`);
  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  return fetch(`${apiBaseUrl()}${path}`, { ...init, headers });
}
