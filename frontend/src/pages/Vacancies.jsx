import { useEffect, useState } from 'react'
import { api, scoreColorClass } from '../api.js'
import { VacancyRow } from './Dashboard.jsx'

export default function Vacancies() {
  const [items, setItems] = useState([])
  const [minScore, setMinScore] = useState('')
  const [source, setSource] = useState('')
  const [applied, setApplied] = useState({})
  const [error, setError] = useState(null)

  const load = () => {
    const params = new URLSearchParams({ limit: '100' })
    if (minScore) params.set('min_score', minScore)
    if (source) params.set('source', source)
    api
      .vacancies(`?${params}`)
      .then((r) => setItems(r.items))
      .catch((e) => setError(e.message))
  }

  useEffect(load, [])

  const apply = async (id) => {
    try {
      const result = await api.applyVacancy(id)
      setApplied({ ...applied, [id]: result })
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div>
      <section className="card">
        <h3>Вакансии (сортировка по убыванию балла)</h3>
        <div style={{ display: 'flex', gap: 12, marginBottom: 16, flexWrap: 'wrap' }}>
          <input
            type="number"
            placeholder="Мин. балл"
            value={minScore}
            style={{ maxWidth: 140 }}
            onChange={(e) => setMinScore(e.target.value)}
          />
          <select value={source} onChange={(e) => setSource(e.target.value)} style={{ maxWidth: 180 }}>
            <option value="">Все источники</option>
            <option value="hh">HH.ru</option>
            <option value="superjob">SuperJob</option>
            <option value="zarplata">Зарплата.ру</option>
            <option value="habr">Хабр Карьера</option>
          </select>
          <button className="btn btn-primary" style={{ padding: '10px 20px' }} onClick={load}>
            Обновить
          </button>
        </div>

        {error ? <div style={{ color: 'var(--error)' }}>{error}</div> : null}

        {items.length === 0 ? (
          <div className="empty-state">
            <div className="emoji">📄</div>
            Вакансий пока нет. Запустите агента на главной странице.
          </div>
        ) : (
          items.map((v) => (
            <div key={v.id}>
              <VacancyRow vacancy={v} onApply={() => apply(v.id)} />
              {applied[v.id] ? (
                <div style={{ fontSize: 14, color: applied[v.id].applied ? 'var(--success)' : 'var(--text-muted)' }}>
                  {applied[v.id].applied
                    ? `✓ Отклик записан · резюме «${applied[v.id].resume_variant}»`
                    : `Отклик не отправлен: ${applied[v.id].reason === 'low_match' ? 'низкое соответствие' : 'достигнут дневной лимит'}`}
                </div>
              ) : null}
              <details style={{ color: 'var(--text-muted)', fontSize: 13, padding: '4px 0 8px' }}>
                <summary style={{ cursor: 'pointer' }}>Разбивка балла</summary>
                Работодатель: {v.score_breakdown.employer.toFixed(0)} · Навыки: {v.score_breakdown.skills.toFixed(0)} ·
                Формат: {v.score_breakdown.location.toFixed(0)}
                {v.recommended_resume ? ` · Рекомендуемое резюме: «${v.recommended_resume.variant}»` : ''}
              </details>
            </div>
          ))
        )}
      </section>
    </div>
  )
}
