const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })

  let payload = null
  try {
    payload = await response.json()
  } catch {
    payload = null
  }

  if (!response.ok) {
    const error = new Error(
      payload?.error || `Request failed with status ${response.status}`,
    )
    error.code = payload?.error_code || 'HTTP_ERROR'
    error.status = response.status
    throw error
  }
  return payload
}

export function fetchBackendHealth() {
  return requestJson('/api/health')
}

export function fetchPrompts() {
  return requestJson('/api/prompts')
}

export function classifyResearchTopic(input, promptVersion) {
  return requestJson('/api/classify', {
    method: 'POST',
    body: JSON.stringify({ ...input, prompt_version: promptVersion }),
  })
}

export function fetchTools() {
  return requestJson('/api/tools')
}

export function fetchSessions(search = '') {
  const query = search.trim() ? `?q=${encodeURIComponent(search.trim())}` : ''
  return requestJson(`/api/sessions${query}`)
}

export function fetchResearchSession(sessionId) {
  return requestJson(`/api/sessions/${encodeURIComponent(sessionId)}`)
}

export function createResearchSession() {
  return requestJson('/api/sessions', {
    method: 'POST',
    body: JSON.stringify({}),
  })
}

export function updateResearchSession(sessionId, updates) {
  return requestJson(`/api/sessions/${encodeURIComponent(sessionId)}`, {
    method: 'PATCH',
    body: JSON.stringify(updates),
  })
}

export function deleteResearchSession(sessionId) {
  return requestJson(`/api/sessions/${encodeURIComponent(sessionId)}`, {
    method: 'DELETE',
  })
}

export function sendResearchMessage(sessionId, message) {
  return requestJson(`/api/sessions/${encodeURIComponent(sessionId)}/messages`, {
    method: 'POST',
    body: JSON.stringify({ message }),
  })
}
