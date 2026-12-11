import { useState } from 'react'
import {
  MessageSquarePlus,
  MoreHorizontal,
  Pencil,
  Pin,
  PinOff,
  Search,
  Trash2,
  X,
} from 'lucide-react'
import ResearchMateCore from './ResearchMateCore.jsx'

function ConversationList({
  title,
  sessions,
  activeId,
  onSelect,
  onRename,
  onPin,
  onDelete,
}) {
  const [openActionsId, setOpenActionsId] = useState(null)

  if (!sessions.length) return null
  return (
    <section className="mt-5">
      <h2 className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-rm-subtle">
        {title}
      </h2>
      <ul className="space-y-1">
        {sessions.map((session) => (
          <li key={session.session_id} className="conversation-item group relative min-w-0">
            <button
              type="button"
              onClick={() => onSelect(session.session_id)}
              title={session.title}
              className={`conversation-link min-h-11 w-full rounded-lg px-3 py-2.5 pr-28 text-left transition-colors ${
                activeId === session.session_id
                  ? 'bg-rm-selection text-rm-cyan'
                  : 'text-rm-ink-soft hover:bg-rm-hover hover:text-rm-ink'
              }`}
            >
              <span className="block truncate text-sm font-medium">{session.title}</span>
            </button>
            <div className="conversation-actions absolute right-1 top-0.5 z-10 rounded-lg bg-rm-surface/95 shadow-sm">
              <div className="conversation-desktop-actions items-center">
                <button
                  type="button"
                  onClick={() => onPin(session)}
                  className="rm-control flex h-8 w-8 items-center justify-center rounded-md"
                  aria-label={session.is_pinned ? 'Unpin conversation' : 'Pin conversation'}
                  title={session.is_pinned ? 'Unpin conversation' : 'Pin conversation'}
                >
                  {session.is_pinned ? (
                    <PinOff className="h-3.5 w-3.5" />
                  ) : (
                    <Pin className="h-3.5 w-3.5" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => onRename(session)}
                  className="rm-control flex h-8 w-8 items-center justify-center rounded-md"
                  aria-label={`Rename ${session.title}`}
                  title="Rename conversation"
                >
                  <Pencil className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(session)}
                  className="rm-control flex h-8 w-8 items-center justify-center rounded-md hover:text-rm-danger"
                  aria-label={`Delete ${session.title}`}
                  title="Delete conversation"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <div className="conversation-touch-actions relative">
                <button
                  type="button"
                  onClick={() =>
                    setOpenActionsId((current) =>
                      current === session.session_id ? null : session.session_id,
                    )
                  }
                  className="rm-control flex h-11 w-11 items-center justify-center rounded-lg"
                  aria-label={`Actions for ${session.title}`}
                  aria-expanded={openActionsId === session.session_id}
                >
                  <MoreHorizontal className="h-5 w-5" />
                </button>
                {openActionsId === session.session_id && (
                  <div
                    className="rm-theme-popover absolute right-0 top-full z-50 mt-1 w-48 rounded-lg p-1"
                    role="group"
                    aria-label={`Conversation actions for ${session.title}`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setOpenActionsId(null)
                        onPin(session)
                      }}
                      className="rm-control flex min-h-11 w-full items-center gap-2 rounded-md px-3 text-left text-sm"
                    >
                      {session.is_pinned ? (
                        <PinOff className="h-4 w-4" />
                      ) : (
                        <Pin className="h-4 w-4" />
                      )}
                      {session.is_pinned ? 'Unpin conversation' : 'Pin conversation'}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOpenActionsId(null)
                        onRename(session)
                      }}
                      className="rm-control flex min-h-11 w-full items-center gap-2 rounded-md px-3 text-left text-sm"
                    >
                      <Pencil className="h-4 w-4" />
                      Rename conversation
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOpenActionsId(null)
                        onDelete(session)
                      }}
                      className="rm-control flex min-h-11 w-full items-center gap-2 rounded-md px-3 text-left text-sm hover:text-rm-danger"
                    >
                      <Trash2 className="h-4 w-4" />
                      Delete conversation
                    </button>
                  </div>
                )}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default function Sidebar({
  sessions,
  activeId,
  collapsed,
  isOpen,
  onClose,
  onNewResearch,
  onSearch,
  onSelect,
  onRename,
  onPin,
  onDelete,
}) {
  const [search, setSearch] = useState('')
  const pinned = sessions.filter((session) => session.is_pinned)
  const recent = sessions.filter((session) => !session.is_pinned)
  const collapsedClasses = collapsed ? 'lg:w-16' : 'lg:w-64'

  return (
    <>
      {isOpen && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-rm-overlay lg:hidden"
          onClick={onClose}
          aria-label="Close conversation sidebar"
        />
      )}
      <aside
        className={`rm-sidebar fixed inset-y-0 left-0 z-40 flex w-[min(88vw,18rem)] flex-col border-r transition-transform duration-200 lg:static lg:translate-x-0 ${collapsedClasses} ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className={`flex h-16 shrink-0 items-center border-b border-rm-line px-4 ${collapsed ? 'lg:justify-center' : 'justify-between'}`}>
          <div className={`flex items-center gap-2.5 ${collapsed ? 'lg:hidden' : ''}`}>
            <div className="rm-core-frame h-10 w-10">
              <ResearchMateCore size={32} decorative />
            </div>
            <div>
              <p className="text-[13px] font-semibold tracking-[0.12em] text-rm-ink">RESEARCHMATE</p>
              <p className="mt-0.5 text-[9px] font-medium uppercase tracking-[0.16em] text-rm-muted">
                Academic intelligence
              </p>
            </div>
          </div>
          {collapsed && (
            <div className="rm-core-frame hidden h-10 w-10 lg:grid">
              <ResearchMateCore size={32} decorative />
            </div>
          )}
          <button
            type="button"
            onClick={onClose}
            className="rm-control flex h-11 w-11 items-center justify-center rounded-xl border border-transparent lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className={`space-y-2 border-b border-rm-line p-3 ${collapsed ? 'lg:px-2' : ''}`}>
          <button
            type="button"
            onClick={() => {
              setSearch('')
              onSearch('')
              onNewResearch()
            }}
            title="New Research"
            aria-label="New Research"
            className={`rm-button-primary flex min-h-11 w-full items-center justify-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold ${
              collapsed ? 'lg:px-0' : ''
            }`}
          >
            <MessageSquarePlus className="h-4 w-4 shrink-0" />
            <span className={collapsed ? 'lg:hidden' : ''}>New Research</span>
          </button>
          {!collapsed && (
            <label className="rm-input flex min-h-11 items-center gap-2 rounded-xl border px-3 py-2 text-rm-muted focus-within:border-rm-line-strong">
              <Search className="h-4 w-4 shrink-0" />
              <input
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value)
                  onSearch(event.target.value)
                }}
                placeholder="Search conversations"
                className="min-w-0 flex-1 bg-transparent text-base text-rm-ink outline-none placeholder:text-rm-subtle"
                aria-label="Search conversations"
              />
            </label>
          )}
        </div>

        <nav className={`min-h-0 flex-1 overflow-y-auto p-3 ${collapsed ? 'lg:hidden' : ''}`} aria-label="Research conversations">
          <ConversationList
            title="Pinned"
            sessions={pinned}
            activeId={activeId}
            onSelect={onSelect}
            onRename={onRename}
            onPin={onPin}
            onDelete={onDelete}
          />
          <ConversationList
            title="Recent"
            sessions={recent}
            activeId={activeId}
            onSelect={onSelect}
            onRename={onRename}
            onPin={onPin}
            onDelete={onDelete}
          />
          {!sessions.length && (
            <p className="px-2 py-4 text-xs leading-relaxed text-rm-muted">
              {search ? 'No conversations match your search.' : 'Your research conversations will appear here.'}
            </p>
          )}
        </nav>
      </aside>
    </>
  )
}
