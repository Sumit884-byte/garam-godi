const BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

async function request(path, body) {
  const res = await fetch(BASE + path, {
    method: body ? 'POST' : 'GET',
    headers: body ? { 'content-type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw new Error(`${path} returned ${res.status}`)
  return res.json()
}

export const api = {
  household: (id, lang) => request(`/households/${id}?lang=${lang}`),
  message: (body) => request('/checkin/message', body),
  asha: (id, lang) => request(`/asha/${id}/tonight?lang=${lang}`),
  dashboard: (lang) => request(`/dashboard?lang=${lang}`),
  coldNight: (forceCold) => request('/admin/cold-night', { forceCold }),
}
