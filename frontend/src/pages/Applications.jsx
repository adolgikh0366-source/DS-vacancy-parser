import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Applications() {
  const [items, setItems] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    api.applications().then((r) => setItems(r.items)).catch((e) => setError(e.message))
  }, [])

  return (
    <section className="card">
      <h3>История откликов</h3>
      {error ? <div style={{ color: 'var(--error)' }}>{error}</div> : null}
      {items.length === 0 ? (
        <div className="empty-state">
          <div className="emoji">📮</div>
          Откликов пока нет. Отправьте первый из раздела «Вакансии».
        </div>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Дата</th>
              <th>Объект</th>
              <th>Резюме</th>
              <th>Статус</th>
              <th>Ответ</th>
            </tr>
          </thead>
          <tbody>
            {items.map((a) => (
              <tr key={a.id}>
                <td>{new Date(a.sent_at).toLocaleString('ru')}</td>
                <td>{a.vacancy_id ? `Вакансия #${a.vacancy_id}` : `Заказ #${a.order_id}`}</td>
                <td>{a.resume_variant}</td>
                <td>
                  <span
                    className={`score-badge ${a.status === 'sent' ? 'score-60' : a.status === 'responded' ? 'score-80' : 'score-0'}`}
                  >
                    {a.status === 'sent' ? 'Отправлен' : a.status === 'responded' ? 'Есть ответ' : a.status === 'skipped' ? 'Пропущен' : a.status}
                  </span>
                </td>
                <td>{a.response_text || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
