import React, { useState } from 'react'
import { useFacts, useTasks, useEvents, usePreferences, useMemoryStats } from '../hooks/useMemory'
import * as memoryApi from '../api/memory'
import { Brain, ListChecks, Calendar, Settings, Plus, X, Search, CheckCircle2 } from 'lucide-react'
import '../styles/memory.css'

type Tab = 'facts' | 'tasks' | 'events' | 'preferences'

export function MemoryPage() {
  const [activeTab, setActiveTab] = useState<Tab>('facts')
  const [showAddFact, setShowAddFact] = useState(false)
  const [showAddTask, setShowAddTask] = useState(false)
  const [showAddPref, setShowAddPref] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any[] | null>(null)

  const { facts, categories, loading: factsLoading, addFact, removeFact } = useFacts()
  const { tasks, loading: tasksLoading, addTask, updateTask, removeTask } = useTasks()
  const { events, loading: eventsLoading, removeEvent } = useEvents()
  const { preferences, loading: prefsLoading, addPreference, removePreference } = usePreferences()
  const stats = useMemoryStats()

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      setSearchResults(null)
      return
    }
    try {
      const res = await memoryApi.searchMemory(searchQuery)
      setSearchResults(res.results)
    } catch { setSearchResults([]) }
  }

  return (
    <div className="memory-page">
      <div className="memory-page__header">
        <h2><Brain size={22} /> Memory & Knowledge</h2>
        {stats && (
          <div className="memory-page__stats">
            <span>{stats.total_messages} messages</span>
            <span>{stats.total_facts} facts</span>
            <span>{Object.values(stats.total_tasks).reduce((a: number, b: number) => a + b, 0)} tasks</span>
            <span>{stats.total_events.upcoming} upcoming</span>
          </div>
        )}
      </div>

      <div className="memory-page__search">
        <Search size={16} />
        <input
          type="text"
          placeholder="Search memories..."
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSearch()}
        />
        {searchResults !== null && (
          <button onClick={() => { setSearchResults(null); setSearchQuery('') }}>Clear</button>
        )}
      </div>

      {searchResults !== null ? (
        <div className="memory-search-results">
          <h3>Search Results ({searchResults.length})</h3>
          {searchResults.length === 0 ? <p className="memory-empty">No results found</p> : (
            <div className="memory-list">
              {searchResults.map((r: any) => (
                <div key={r.id} className="memory-card">
                  <p>{r.content}</p>
                  <span className="memory-card__score">{(r.relevance_score * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <>
          <div className="memory-tabs">
            <button className={`memory-tab ${activeTab === 'facts' ? 'memory-tab--active' : ''}`} onClick={() => setActiveTab('facts')}>
              <Brain size={16} /> Facts
            </button>
            <button className={`memory-tab ${activeTab === 'tasks' ? 'memory-tab--active' : ''}`} onClick={() => setActiveTab('tasks')}>
              <ListChecks size={16} /> Tasks
            </button>
            <button className={`memory-tab ${activeTab === 'events' ? 'memory-tab--active' : ''}`} onClick={() => setActiveTab('events')}>
              <Calendar size={16} /> Events
            </button>
            <button className={`memory-tab ${activeTab === 'preferences' ? 'memory-tab--active' : ''}`} onClick={() => setActiveTab('preferences')}>
              <Settings size={16} /> Preferences
            </button>
          </div>

          {activeTab === 'facts' && (
            <div className="memory-tab-content">
              <div className="memory-tab-header">
                <span>{facts.length} facts</span>
                <button className="memory-add-btn" onClick={() => setShowAddFact(true)}><Plus size={16} /> Add Fact</button>
              </div>
              {showAddFact && (
                <AddFactForm onSubmit={async data => { await addFact(data); setShowAddFact(false) }} onCancel={() => setShowAddFact(false)} />
              )}
              {factsLoading ? <p className="memory-empty">Loading...</p> : facts.length === 0 ? <p className="memory-empty">No facts yet</p> : (
                <div className="memory-list">
                  {facts.map(f => (
                    <div key={f.id} className="memory-card">
                      <div className="memory-card__header">
                        <span className="memory-card__category">{f.category}</span>
                        <button className="memory-card__delete" onClick={() => removeFact(f.id)}><X size={14} /></button>
                      </div>
                      <p className="memory-card__key">{f.key}</p>
                      {f.value && <p className="memory-card__value">{f.value}</p>}
                      <span className="memory-card__confidence">{(f.confidence * 100).toFixed(0)}% confidence</span>
                      {f.source_summary && <span className="memory-card__source">{f.source_summary}</span>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'tasks' && (
            <div className="memory-tab-content">
              <div className="memory-tab-header">
                <span>{tasks.length} tasks</span>
                <button className="memory-add-btn" onClick={() => setShowAddTask(true)}><Plus size={16} /> Add Task</button>
              </div>
              {showAddTask && (
                <AddTaskForm onSubmit={async data => { await addTask(data); setShowAddTask(false) }} onCancel={() => setShowAddTask(false)} />
              )}
              {tasksLoading ? <p className="memory-empty">Loading...</p> : tasks.length === 0 ? <p className="memory-empty">No tasks yet</p> : (
                <div className="memory-list">
                  {tasks.map(t => (
                    <div key={t.id} className="memory-card memory-card--task">
                      <div className="memory-card__header">
                        <span className={`memory-card__priority memory-card__priority--${t.priority}`}>{t.priority}</span>
                        <div className="memory-card__actions">
                          {t.status !== 'done' && (
                            <button className="memory-card__action" onClick={() => updateTask(t.id, { status: 'done' })} title="Mark done">
                              <CheckCircle2 size={14} />
                            </button>
                          )}
                          {t.status === 'done' && (
                            <button className="memory-card__action" onClick={() => updateTask(t.id, { status: 'open' })} title="Reopen">
                              <X size={14} />
                            </button>
                          )}
                          <button className="memory-card__delete" onClick={() => removeTask(t.id)}><X size={14} /></button>
                        </div>
                      </div>
                      <p className="memory-card__title">{t.title}</p>
                      {t.description && <p className="memory-card__description">{t.description}</p>}
                      <div className="memory-card__footer">
                        <span className={`memory-card__status memory-card__status--${t.status}`}>{t.status}</span>
                        {t.source_summary && <span className="memory-card__source">{t.source_summary}</span>}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'events' && (
            <div className="memory-tab-content">
              <div className="memory-tab-header">
                <span>{events.length} events</span>
              </div>
              {eventsLoading ? <p className="memory-empty">Loading...</p> : events.length === 0 ? <p className="memory-empty">No events yet</p> : (
                <div className="memory-list">
                  {events.map(e => (
                    <div key={e.id} className="memory-card">
                      <div className="memory-card__header">
                        <span className="memory-card__title">{e.title}</span>
                        <button className="memory-card__delete" onClick={() => removeEvent(e.id)}><X size={14} /></button>
                      </div>
                      <p className="memory-card__time">{new Date(e.start_time).toLocaleString()}</p>
                      {e.location && <p className="memory-card__location">{e.location}</p>}
                      {e.source_summary && <span className="memory-card__source">{e.source_summary}</span>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === 'preferences' && (
            <div className="memory-tab-content">
              <div className="memory-tab-header">
                <span>{preferences.length} preferences</span>
                <button className="memory-add-btn" onClick={() => setShowAddPref(true)}><Plus size={16} /> Add Preference</button>
              </div>
              {showAddPref && (
                <AddPreferenceForm onSubmit={async data => { await addPreference(data); setShowAddPref(false) }} onCancel={() => setShowAddPref(false)} />
              )}
              {prefsLoading ? <p className="memory-empty">Loading...</p> : preferences.length === 0 ? <p className="memory-empty">No preferences yet</p> : (
                <div className="memory-list">
                  {preferences.map(p => (
                    <div key={p.id} className="memory-card">
                      <div className="memory-card__header">
                        <span className="memory-card__category">{p.domain}</span>
                        <button className="memory-card__delete" onClick={() => removePreference(p.id)}><X size={14} /></button>
                      </div>
                      <p className="memory-card__key">{p.key}</p>
                      {p.value && <p className="memory-card__value">{p.value}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  )
}

function AddFactForm({ onSubmit, onCancel }: { onSubmit: (data: any) => void; onCancel: () => void }) {
  const [category, setCategory] = useState('personal')
  const [key, setKey] = useState('')
  const [value, setValue] = useState('')

  return (
    <form className="memory-form" onSubmit={e => { e.preventDefault(); onSubmit({ category, key, value, confidence: 1.0 }) }}>
      <select value={category} onChange={e => setCategory(e.target.value)}>
        <option value="personal">Personal</option>
        <option value="work">Work</option>
        <option value="health">Health</option>
        <option value="education">Education</option>
        <option value="other">Other</option>
      </select>
      <input placeholder="Key (e.g., name)" value={key} onChange={e => setKey(e.target.value)} required />
      <input placeholder="Value (e.g., Ahmed)" value={value} onChange={e => setValue(e.target.value)} />
      <div className="memory-form__actions">
        <button type="submit">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  )
}

function AddTaskForm({ onSubmit, onCancel }: { onSubmit: (data: any) => void; onCancel: () => void }) {
  const [title, setTitle] = useState('')
  const [priority, setPriority] = useState('medium')

  return (
    <form className="memory-form" onSubmit={e => { e.preventDefault(); onSubmit({ title, priority, status: 'open' }) }}>
      <input placeholder="Task title" value={title} onChange={e => setTitle(e.target.value)} required />
      <select value={priority} onChange={e => setPriority(e.target.value)}>
        <option value="low">Low</option>
        <option value="medium">Medium</option>
        <option value="high">High</option>
        <option value="urgent">Urgent</option>
      </select>
      <div className="memory-form__actions">
        <button type="submit">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  )
}

function AddPreferenceForm({ onSubmit, onCancel }: { onSubmit: (data: any) => void; onCancel: () => void }) {
  const [domain, setDomain] = useState('chat')
  const [key, setKey] = useState('')
  const [value, setValue] = useState('')

  return (
    <form className="memory-form" onSubmit={e => { e.preventDefault(); onSubmit({ domain, key, value }) }}>
      <select value={domain} onChange={e => setDomain(e.target.value)}>
        <option value="chat">Chat</option>
        <option value="notification">Notification</option>
        <option value="display">Display</option>
        <option value="general">General</option>
      </select>
      <input placeholder="Key (e.g., language)" value={key} onChange={e => setKey(e.target.value)} required />
      <input placeholder="Value (e.g., Arabic)" value={value} onChange={e => setValue(e.target.value)} />
      <div className="memory-form__actions">
        <button type="submit">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  )
}
