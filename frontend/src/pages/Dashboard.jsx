import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Dashboard({ onStart, onSettings }) {
  const [vacancies, setVacancies] = useState([])
  const [orders, setOrders] = useState([])
  const [applications, setApplications] = useState([])

  useEffect(() => {
    api.vacancies('?limit=100').then((r) => setVacancies(r.items)).catch(() => {})
    api.freelance('?limit=100').then((r) => setOrders(r.items)).catch(() => {})
    api.applications().then((r) => setApplications(r.items)).catch(() => {})
  }, [])

  const highScore = vacancies.filter((v) => v.score_total >= 80).length

  return (
    <div>
      <section className="card hero">
        <h1>JobHunter AI — ваш персональный помощник в поиске работы и заказов</h1>
        <p>
          Автоматический поиск вакансий для junior-аналитика и фриланс-заказов для
          создателей ИИ-агентов. Агент «Макс» собирает вакансии каждые 4 часа,
          заказы — каждые 2 часа, оценивает их по балльной системе и помогает с откликами.
        </p>
        <button className="btn btn-cta" onClick={onStart}>
          Начать поиск
        </button>
        <button className="btn btn-ghost" onClick={onSettings}>
          Настроить профиль
        </button>
      </section>

      <div className="stats">
        <div className="stat-card">
          <div className="value">{vacancies.length}</div>
          <div className="label">Найдено вакансий</div>
        </div>
        <div className="stat-card">
          <div className="value">{orders.length}</div>
          <div className="label">Фриланс-заказов</div>
        </div>
        <div className="stat-card">
          <div className="value">{applications.length}</div>
          <div className="label">Отправлено откликов</div>
        </div>
        <div className="stat-card">
          <div className="value" style={{ color: 'var(--success)' }}>{highScore}</div>
          <div className="label">Вакансий с баллом 80+</div>
        </div>
      </div>

      <section className="card">
        <h3>Топ вакансий по баллам</h3>
        {vacancies.length === 0 ? (
          <div className="empty-state">
            <div className="emoji">🔍</div>
            Пока вакансий нет. Запустите агента — он начнёт сбор с HH.ru и SuperJob.
          </div>
        ) : (
          vacancies.slice(0, 5).map((v) => <VacancyRow key={v.id} vacancy={v} />)
        )}
      </section>
    </div>
  )
}

export function VacancyRow({ vacancy, onApply, applyLabel = 'Откликнуться' }) {
  const v = vacancy
  return (
    <div className="vacancy-item">
      <div>
        <div className="vacancy-title">{v.title}</div>
        <div className="vacancy-meta">
          {v.company ? `${v.company} · ` : ''}
          {v.work_format === 'remote' ? 'Удалёнка' : v.work_format === 'hybrid_samara' || v.work_format === 'hybrid_other' ? 'Гибрид' : v.work_format === 'unknown' ? 'Формат не указан' : 'Офис'}
          {v.location ? ` · ${v.location}` : ''}
          {v.source ? ` · ${v.source}` : ''}
        </div>
        {v.url ? (
          <a href={v.url} target="_blank" rel="noreferrer" style={{ fontSize: 14 }}>
            Открыть вакансию →
          </a>
        ) : null}
      </div>
      <div style={{ textAlign: 'right' }}>
        <span className={`score-badge ${v.category || ''}`}>{Math.round(v.score_total)}</span>
        <div className="vacancy-meta">{v.action}</div>
        {onApply ? (
          <button className="btn btn-primary" style={{ padding: '8px 16px', marginTop: 8 }} onClick={onApply}>
            {applyLabel}
          </button>
        ) : null}
      </div>
    </div>
  )
}
