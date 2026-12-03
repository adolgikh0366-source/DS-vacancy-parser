const BASE = '/api'

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!response.ok) {
    throw new Error(`API ${path}: ${response.status}`)
  }
  return response.json()
}

export const api = {
  vacancies: (params = '') => request(`/vacancies${params}`),
  vacancy: (id) => request(`/vacancies/${id}`),
  applyVacancy: (id) => request(`/vacancies/${id}/apply`, { method: 'POST' }),
  freelance: (params = '') => request(`/freelance${params}`),
  freelanceOrder: (id) => request(`/freelance/${id}`),
  applyFreelance: (id) => request(`/freelance/${id}/apply`, { method: 'POST' }),
  applications: () => request('/applications'),
  report: () => request('/analytics/report'),
  buildReport: () => request('/analytics/report/build', { method: 'POST' }),
  settings: () => request('/settings'),
  saveSettings: (payload) => request('/settings', { method: 'POST', body: JSON.stringify(payload) }),
  chat: (message, history) =>
    request('/chat', { method: 'POST', body: JSON.stringify({ message, history }) }),
  agentStart: () => request('/agent/start', { method: 'POST' }),
  agentStop: () => request('/agent/stop', { method: 'POST' }),
  agentStatus: () => request('/agent/status'),
}

export function scoreColorClass(score) {
  if (score >= 80) return 'score-80'
  if (score >= 60) return 'score-60'
  if (score >= 40) return 'score-40'
  return 'score-0'
}

export function formatSalary(from, to, currency) {
  if (!from && !to) return 'Зарплата не указана'
  const cur = currency === 'RUR' ? '₽' : currency || ''
  if (from && to) return `${from.toLocaleString('ru')} – ${to.toLocaleString('ru')} ${cur}`
  const value = (from || to).toLocaleString('ru')
  return `${from ? 'от ' : 'до '}${value} ${cur}`
}
