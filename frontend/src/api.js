// All calls to the FastAPI backend go through this file.
// If the backend address changes, only VITE_API_URL in .env changes.
const BASE_URL = import.meta.env.VITE_API_URL;

export async function apiGet(path) {
  const response = await fetch(`${BASE_URL}${path}`);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}