import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Freelance() {
  const [items, setItems] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    api.freelance('?limit=100').then((r) => setItems(r.items)).catch((e) => setError(e.message))
  }, [])

  return (
    <section className="card">
      <h3>Фриланс-заказы</h3>
      {error ? <div style={{ color: 'var(--error)' }}>{error}</div> : null}
      {items.length === 0 ? (
        <div className="empty-state">
          <div className="emoji">💼</div>
          Заказов пока нет. Агент проверяет FL.ru, Freelance.ru, Pchel.net и Kwork каждые 2 часа.
        </div>
      ) : (
        items.map((o) => (
          <div key={o.id} className="vacancy-item">
            <div>
              <div className="vacancy-title">{o.title}</div>
              <div className="vacancy-meta">
                {o.customer ? `${o.customer} · ` : ''}
                {o.category ? `${o.category} · ` : ''}
                Платформа: {o.source}
                {o.customer_rating ? ` · рейтинг заказчика ${o.customer_rating}` : ''}
              </div>
              {o.url ? (
                <a href={o.url} target="_blank" rel="noreferrer" style={{ fontSize: 14 }}>
                  Открыть заказ →
                </a>
              ) : null}
            </div>
            <div style={{ fontWeight: 700, color: 'var(--accent-dark)' }}>
              {o.budget_from || o.budget_to
                ? `${o.budget_from ? `от ${o.budget_from.toLocaleString('ru')}` : ''}${o.budget_to ? ` до ${o.budget_to.toLocaleString('ru')}` : ''} ₽`
                : 'Бюджет не указан'}
            </div>
          </div>
        ))
      )}
    </section>
  )
}
