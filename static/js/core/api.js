/* Cultivar core HTTP JSON client. */
const API = '';

async function api(path, opts = {}) {
  const url = API + path;
  const defaults = { headers: { 'Content-Type': 'application/json' } };
  const res = await fetch(url, { ...defaults, ...opts });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: `Request failed (HTTP ${res.status})` }));
    throw new Error(err.error || `Request failed (HTTP ${res.status})`);
  }
  return res.json();
}
