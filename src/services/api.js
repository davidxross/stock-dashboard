const BASE = import.meta.env.VITE_BROKER_API_URL || 'http://localhost:8000';

async function req(method, path, body) {
  const opts = {
    method,
    headers: body instanceof FormData ? {} : { 'Content-Type': 'application/json' },
    body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
  };
  const r = await fetch(`${BASE}${path}`, opts);
  if (!r.ok) {
    const err = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(err.detail || r.statusText);
  }
  return r.json();
}

export const api = {
  // Watchlist
  getWatchlist: () => req('GET', '/watchlist'),
  addToWatchlist: (item) => req('POST', '/watchlist', item),
  removeFromWatchlist: (ticker) => req('DELETE', `/watchlist/${ticker}`),
  importWatchlist: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return req('POST', '/watchlist/import', fd);
  },

  // Recommendations
  getRecommendations: (limit = 50) => req('GET', `/recommendations?limit=${limit}`),
  getRecommendation: (ticker) => req('POST', `/recommend/${ticker}`),
  recommendAll: () => req('POST', '/recommend/all'),
  decide: (recId, decision) => req('POST', `/recommendations/${recId}/decide`, decision),

  // Portfolio
  getPortfolio: () => req('GET', '/portfolio'),
  connectBroker: () => req('POST', '/broker/connect'),

  // Outcomes
  recordOutcome: (outcome) => req('POST', '/outcomes', outcome),

  // Settings
  getSettings: () => req('GET', '/settings'),
  updateSetting: (key, value) => req('PUT', `/settings/${key}`, { value: String(value) }),
};
