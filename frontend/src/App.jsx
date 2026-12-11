import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  ArrowUp,
  CheckCircle2,
  Loader2,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'
import ChatMessage from './components/ChatMessage.jsx'
import ResearchMateCore from './components/ResearchMateCore.jsx'
import Sidebar from './components/Sidebar.jsx'
import ThemeSwitcher from './components/ThemeSwitcher.jsx'
import {
  createResearchSession,
  deleteResearchSession,
  fetchBackendHealth,
  fetchResearchSession,
  fetchSessions,
  sendResearchMessage,
  updateResearchSession,
} from './services/api.js'

const ACTIVE_SESSION_KEY = 'researchmate.activeSession'
const SIDEBAR_COLLAPSED_KEY = 'researchmate.sidebarCollapsed'
const THEME_STORAGE_KEY = 'researchmate.theme'
const THEME_PREFERENCES = ['dark', 'light', 'system']
const SUGGESTED_QUESTIONS = [
  'Prepare a literature review on artificial intelligence for early disease detection.',
  'What are the common findings and research gaps in climate adaptation studies?',
]

function getSavedThemePreference() {
  const preference = localStorage.getItem(THEME_STORAGE_KEY)
  return THEME_PREFERENCES.includes(preference) ? preference : 'dark'
}

export default function App() {
  const [sessions, setSessions] = useState([])
  const [activeSession, setActiveSession] = useState(null)
  const [activeSessionId, setActiveSessionId] = useState(null)
  const [search, setSearch] = useState('')
  const [draft, setDraft] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isLoadingSession, setIsLoadingSession] = useState(false)
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState(null)
  const [health, setHealth] = useState({ loading: true, connected: false })
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === 'true',
  )
  const [themePreference, setThemePreference] = useState(getSavedThemePreference)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const activeIdRef = useRef(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const visualViewport = window.visualViewport
    if (!visualViewport) return

    const updateAppHeight = () => {
      document.documentElement.style.setProperty(
        '--app-height',
        `${Math.round(visualViewport.height)}px`,
      )
    }

    updateAppHeight()
    visualViewport.addEventListener('resize', updateAppHeight)
    return () => {
      visualViewport.removeEventListener('resize', updateAppHeight)
      document.documentElement.style.removeProperty('--app-height')
    }
  }, [])

  useEffect(() => {
    const root = document.documentElement
    const systemTheme = window.matchMedia('(prefers-color-scheme: dark)')
    const applyTheme = () => {
      root.dataset.theme =
        themePreference === 'system'
          ? systemTheme.matches
            ? 'dark'
            : 'light'
          : themePreference
      root.dataset.themePreference = themePreference
    }

    applyTheme()
    if (themePreference !== 'system') return undefined

    systemTheme.addEventListener('change', applyTheme)
    return () => systemTheme.removeEventListener('change', applyTheme)
  }, [themePreference])

  useEffect(() => {
    const textarea = inputRef.current
    if (!textarea) return

    function resizeTextarea() {
      textarea.style.height = 'auto'
      const contentHeight = textarea.scrollHeight
      textarea.style.height = `${Math.min(contentHeight, 160)}px`
      textarea.style.overflowY = contentHeight > 160 ? 'auto' : 'hidden'
    }

    resizeTextarea()
    const form = textarea.parentElement
    if (!form || typeof ResizeObserver === 'undefined') return undefined

    let previousWidth = form.clientWidth
    const observer = new ResizeObserver(([entry]) => {
      const width = entry?.contentRect.width
      if (width === undefined || Math.abs(width - previousWidth) < 1) return
      previousWidth = width
      resizeTextarea()
    })
    observer.observe(form)

    return () => observer.disconnect()
  }, [draft])

  async function refreshSessions(query = search) {
    const result = await fetchSessions(query)
    setSessions(result.sessions || [])
  }

  async function selectSession(sessionId) {
    activeIdRef.current = sessionId
    setActiveSessionId(sessionId)
    setIsLoadingSession(true)
    setError(null)
    try {
      const session = await fetchResearchSession(sessionId)
      if (activeIdRef.current !== sessionId) return
      setActiveSession(session)
      localStorage.setItem(ACTIVE_SESSION_KEY, sessionId)
    } catch (requestError) {
      if (activeIdRef.current === sessionId) {
        setError(requestError.message || 'Could not open this research conversation.')
      }
    } finally {
      if (activeIdRef.current === sessionId) setIsLoadingSession(false)
    }
  }

  useEffect(() => {
    let cancelled = false
    fetchBackendHealth()
      .then(() => !cancelled && setHealth({ loading: false, connected: true }))
      .catch(() => !cancelled && setHealth({ loading: false, connected: false }))

    fetchSessions()
      .then(async (result) => {
        if (cancelled) return
        const loadedSessions = result.sessions || []
        setSessions(loadedSessions)
        const savedId = localStorage.getItem(ACTIVE_SESSION_KEY)
        const selected = loadedSessions.find((session) => session.session_id === savedId)
        if (selected) {
          activeIdRef.current = selected.session_id
          setActiveSessionId(selected.session_id)
          setIsLoadingSession(true)
          try {
            const fullSession = await fetchResearchSession(selected.session_id)
            if (!cancelled && activeIdRef.current === selected.session_id) {
              setActiveSession(fullSession)
            }
          } catch (requestError) {
            if (!cancelled) setError(requestError.message)
          } finally {
            if (!cancelled) setIsLoadingSession(false)
          }
        }
      })
      .catch((requestError) => {
        if (!cancelled) setError(requestError.message || 'Could not load saved conversations.')
      })
      .finally(() => !cancelled && setIsLoading(false))

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!activeSession?.messages?.length) return
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [activeSession?.messages?.length, isGenerating])

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      refreshSessions(search).catch((requestError) => {
        setError(requestError.message || 'Could not search conversations.')
      })
    }, 200)
    return () => window.clearTimeout(timeout)
  }, [search])

  async function handleNewResearch() {
    setError(null)
    try {
      const session = await createResearchSession()
      await refreshSessions()
      await selectSession(session.session_id)
      setDraft('')
      setSidebarOpen(false)
      inputRef.current?.focus()
    } catch (requestError) {
      setError(requestError.message || 'Could not create a new research conversation.')
    }
  }

  async function handleSend(event) {
    event?.preventDefault()
    const message = draft.trim()
    if (!message || isGenerating) return
    setError(null)
    setIsGenerating(true)

    let session = activeSession
    try {
      if (!session) {
        session = await createResearchSession()
        activeIdRef.current = session.session_id
        setActiveSessionId(session.session_id)
        localStorage.setItem(ACTIVE_SESSION_KEY, session.session_id)
      }
      setDraft('')
      setActiveSession((current) => ({
        ...(current || session),
        messages: [
          ...(current?.messages || session.messages || []),
          {
            message_id: `pending-${Date.now()}`,
            role: 'user',
            content: message,
          },
        ],
      }))
      const result = await sendResearchMessage(session.session_id, message)
      if (activeIdRef.current === session.session_id) setActiveSession(result)
      await refreshSessions()
    } catch (requestError) {
      setError(requestError.message || 'Research generation failed. Your message is saved; you can try again.')
      if (session?.session_id && activeIdRef.current === session.session_id) {
        try {
          setActiveSession(await fetchResearchSession(session.session_id))
        } catch {
          // Keep the visible error when a subsequent session refresh also fails.
        }
      }
    } finally {
      setIsGenerating(false)
    }
  }

  async function handleRename(session) {
    const title = window.prompt('Rename conversation', session.title)
    if (!title?.trim() || title.trim() === session.title) return
    try {
      await updateResearchSession(session.session_id, { title: title.trim() })
      await refreshSessions()
      if (activeSessionId === session.session_id) {
        setActiveSession((current) => ({ ...current, title: title.trim() }))
      }
    } catch (requestError) {
      setError(requestError.message || 'Could not rename this conversation.')
    }
  }

  async function handlePin(session) {
    try {
      await updateResearchSession(session.session_id, { is_pinned: !session.is_pinned })
      await refreshSessions()
    } catch (requestError) {
      setError(requestError.message || 'Could not update the pinned state.')
    }
  }

  async function handleDelete(session) {
    if (!window.confirm(`Delete “${session.title}”? This cannot be undone.`)) return
    try {
      await deleteResearchSession(session.session_id)
      if (activeSessionId === session.session_id) {
        activeIdRef.current = null
        setActiveSessionId(null)
        setActiveSession(null)
        localStorage.removeItem(ACTIVE_SESSION_KEY)
      }
      await refreshSessions()
    } catch (requestError) {
      setError(requestError.message || 'Could not delete this conversation.')
    }
  }

  function toggleSidebar() {
    setSidebarCollapsed((current) => {
      const next = !current
      localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(next))
      return next
    })
  }

  function handleThemeChange(preference) {
    localStorage.setItem(THEME_STORAGE_KEY, preference)
    setThemePreference(preference)
  }

  const messages = activeSession?.messages || []

  return (
    <div className="rm-app flex h-full min-h-0 overflow-hidden">
      <Sidebar
        sessions={sessions}
        activeId={activeSessionId}
        collapsed={sidebarCollapsed}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNewResearch={handleNewResearch}
        onSearch={setSearch}
        onSelect={(sessionId) => {
          setSidebarOpen(false)
          void selectSession(sessionId)
        }}
        onRename={handleRename}
        onPin={handlePin}
        onDelete={handleDelete}
      />

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="rm-header flex h-14 shrink-0 items-center justify-between border-b px-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rm-control flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-transparent lg:hidden"
              aria-label="Open conversation sidebar"
            >
              <Menu className="h-[18px] w-[18px]" />
            </button>
            <button
              type="button"
              onClick={toggleSidebar}
              className="rm-control hidden h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-transparent lg:flex"
              aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {sidebarCollapsed ? (
                <PanelLeftOpen className="h-[18px] w-[18px]" />
              ) : (
                <PanelLeftClose className="h-[18px] w-[18px]" />
              )}
            </button>
            <h1 className="truncate text-sm font-semibold tracking-wide text-rm-ink">
              {activeSession?.title || 'ResearchMate AI'}
            </h1>
          </div>
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-3">
            <ThemeSwitcher preference={themePreference} onChange={handleThemeChange} />
            <div
              className={`flex items-center gap-1.5 text-[11px] ${
                health.connected
                  ? 'text-rm-success'
                  : health.loading
                    ? 'text-rm-muted'
                    : 'text-rm-danger'
              }`}
            >
              {health.loading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : health.connected ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : (
                <AlertCircle className="h-3.5 w-3.5" />
              )}
              <span className="hidden sm:inline">
                {health.connected ? 'Intelligence online' : health.loading ? 'Connecting' : 'Backend offline'}
              </span>
            </div>
          </div>
        </header>

        <div className="flex min-h-0 flex-1 flex-col">
          <div className="min-h-0 flex-1 overflow-y-auto px-3 py-4 sm:px-6 sm:py-6 lg:px-8">
            <div className="mx-auto w-full max-w-4xl space-y-6">
              {error && (
                <div
                  role="alert"
                  className="rm-alert flex items-start gap-2 rounded-xl border p-3 text-sm"
                >
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <p>{error}</p>
                </div>
              )}

              {isLoading || isLoadingSession ? (
                <div className="flex items-center justify-center gap-3 py-24 text-sm text-rm-muted">
                  <div className="rm-core-frame h-10 w-10">
                    <ResearchMateCore size={30} active />
                  </div>
                  Loading research conversation...
                </div>
              ) : messages.length ? (
                messages.map((message) => (
                  <ChatMessage
                    key={message.message_id}
                    message={message}
                    researchInput={activeSession.input}
                  />
                ))
              ) : (
                <div className="mx-auto flex min-h-full max-w-2xl flex-col items-center justify-center py-16 text-center">
                  <div className="rm-core-frame h-[76px] w-[76px]">
                    <ResearchMateCore size={58} />
                  </div>
                  <p className="mt-6 text-[10px] font-semibold uppercase tracking-[0.24em] text-rm-cyan">
                    Academic intelligence system
                  </p>
                  <h2 className="mt-2 text-2xl font-semibold tracking-tight text-rm-ink">
                    What should we investigate?
                  </h2>
                  <p className="mt-2 max-w-lg text-sm leading-relaxed text-rm-muted">
                    Ask a question or describe a literature review. ResearchMate searches real academic
                    publications and grounds its response in retrieved abstracts.
                  </p>
                  <div className="mt-7 grid w-full gap-3 sm:grid-cols-2">
                    {SUGGESTED_QUESTIONS.map((question) => (
                      <button
                        key={question}
                        type="button"
                        onClick={() => {
                          setDraft(question)
                          inputRef.current?.focus()
                        }}
                        className="rm-surface group rounded-xl border p-4 text-left text-sm leading-relaxed text-rm-ink-soft transition-colors hover:border-rm-line-strong hover:bg-rm-surface-raised hover:text-rm-ink"
                      >
                        <span className="mb-2 block text-[10px] font-semibold uppercase tracking-[0.16em] text-rm-cyan">
                          Research prompt
                        </span>
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {isGenerating && (
                <div className="rm-surface flex items-center gap-3 rounded-xl border p-4 text-sm text-rm-ink-soft">
                  <div className="rm-core-frame h-10 w-10">
                    <ResearchMateCore size={30} active />
                  </div>
                  <span>
                    {messages.length <= 1
                      ? 'Classifying your question, finding and verifying publications, and preparing a cited response...'
                      : 'Reviewing the retrieved evidence and conversation context...'}
                  </span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          </div>

          <div className="composer-dock shrink-0 border-t border-rm-line bg-rm-panel/90 px-3 pt-3 backdrop-blur-xl sm:px-6 sm:pt-4 lg:px-8">
            <form
              onSubmit={handleSend}
              className="rm-surface mx-auto max-w-4xl rounded-2xl border p-2 transition-colors"
            >
              <textarea
                ref={inputRef}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (
                    event.key === 'Enter' &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault()
                    void handleSend()
                  }
                }}
                rows={1}
                placeholder="Ask a research question or request a literature review..."
                maxLength={4000}
                aria-label="Message ResearchMate"
                className="max-h-40 min-h-11 w-full resize-none overflow-y-hidden bg-transparent px-3 py-2 text-base leading-relaxed text-rm-ink placeholder:text-rm-subtle focus:outline-none focus-visible:outline-none"
              />
              <div className="flex items-center justify-between px-2 pb-1">
                <div className="flex min-w-0 items-center gap-3">
                  <p className="text-[11px] text-rm-subtle">
                    Evidence is based on retrieved publication metadata and abstracts, not full text.
                  </p>
                  <p className="hidden shrink-0 text-[10px] text-rm-subtle md:block">
                    Enter to send · Shift + Enter for a new line
                  </p>
                </div>
                <button
                  type="submit"
                  disabled={!draft.trim() || isGenerating}
                  className="rm-button-primary flex h-11 w-11 shrink-0 items-center justify-center rounded-xl disabled:cursor-not-allowed disabled:bg-rm-disabled disabled:text-rm-subtle"
                  aria-label="Send research question"
                >
                  {isGenerating ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowUp className="h-4 w-4" />}
                </button>
              </div>
            </form>
            <p className="mx-auto mt-2 max-w-4xl text-center text-[10px] text-rm-subtle">
              ResearchMate can make mistakes. Verify important claims against the linked publications.
            </p>
          </div>
        </div>
      </main>
    </div>
  )
}
