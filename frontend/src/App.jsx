import { useEffect, useState } from 'react'
import { api } from './api.js'
import Dashboard from './pages/Dashboard.jsx'
import Vacancies from './pages/Vacancies.jsx'
import Freelance from './pages/Freelance.jsx'
import Applications from './pages/Applications.jsx'
import Analytics from './pages/Analytics.jsx'
import Settings from './pages/Settings.jsx'
import Chat from './pages/Chat.jsx'

const TABS = [
  { id: 'dashboard', label: 'Главная' },
  { id: 'vacancies', label: 'Вакансии' },
  { id: 'freelance', label: 'Фриланс' },
  { id: 'applications', label: 'Отклики' },
  { id: 'analytics', label: 'Аналитика' },
  { id: 'chat', label: 'Чат с агентом' },
  { id: 'settings', label: 'Настройки' },
]

export default function App() {
  const [tab, setTab] = useState('dashboard')
  const [agentStatus, setAgentStatus] = useState(null)

  const refreshStatus = () => {
    api.agentStatus().then(setAgentStatus).catch(() => setAgentStatus(null))
  }

  useEffect(() => {
    refreshStatus()
    const timer = setInterval(refreshStatus, 15000)
    return () => clearInterval(timer)
  }, [])

  const startAgent = async () => {
    await api.agentStart().catch(() => {})
    refreshStatus()
  }

  const stopAgent = async () => {
    await api.agentStop().catch(() => {})
    refreshStatus()
  }

  const statusLabel =
    agentStatus?.status === 'running'
      ? 'Агент активен'
      : agentStatus?.status === 'stopped'
        ? 'Агент остановлен'
        : 'Агент неактивен'

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          JobHunter<span>AI</span>
        </div>
        <div className="status-pill">
          <span className={`status-dot ${agentStatus?.status === 'running' ? 'active' : agentStatus?.status === 'stopped' ? 'stopped' : ''}`} />
          {statusLabel}
          {agentStatus?.detail ? <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}> · {agentStatus.detail}</span> : null}
          {agentStatus?.status === 'running' ? (
            <button className="btn btn-ghost" style={{ padding: '4px 12px', marginLeft: 8 }} onClick={stopAgent}>
              Остановить
            </button>
          ) : (
            <button className="btn btn-primary" style={{ padding: '4px 12px', marginLeft: 8 }} onClick={startAgent}>
              Запустить
            </button>
          )}
        </div>
      </header>

      <nav className="nav">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? 'active' : ''} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </nav>

      {tab === 'dashboard' && <Dashboard onStart={() => { startAgent(); setTab('vacancies') }} onSettings={() => setTab('settings')} />}
      {tab === 'vacancies' && <Vacancies />}
      {tab === 'freelance' && <Freelance />}
      {tab === 'applications' && <Applications />}
      {tab === 'analytics' && <Analytics />}
      {tab === 'chat' && <Chat />}
      {tab === 'settings' && <Settings />}
    </div>
  )
}
