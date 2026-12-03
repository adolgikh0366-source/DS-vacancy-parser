import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    api.settings().then(setSettings).catch(() => setSettings(null))
  }, [])

  if (!settings) {
    return (
      <section className="card">
        <div className="empty-state">Не удалось загрузить настройки</div>
      </section>
    )
  }

  const save = async () => {
    await api.saveSettings({
      city_priority: settings.city_priority,
      max_applications_per_day: settings.max_applications_per_day,
      min_match_score: settings.min_match_score,
    })
    setSaved(true)
    setTimeout(() => setSaved(false), 2500)
  }

  return (
    <div>
      <section className="card">
        <h3>Профиль соискателя</h3>
        <p style={{ color: 'var(--text-muted)' }}>
          Junior-аналитик и создатель ИИ-агентов. Приоритет: удалёнка и г. Самара.
        </p>
        <div style={{ display: 'grid', gap: 14, maxWidth: 420 }}>
          <label>
            Приоритетный город
            <input
              type="text"
              value={settings.city_priority || ''}
              onChange={(e) => setSettings({ ...settings, city_priority: e.target.value })}
            />
          </label>
          <label>
            Лимит откликов в день (раздел 5.8 ТЗ)
            <input
              type="number"
              value={settings.max_applications_per_day}
              onChange={(e) => setSettings({ ...settings, max_applications_per_day: Number(e.target.value) })}
            />
          </label>
          <label>
            Мин. порог соответствия резюме (0–1)
            <input
              type="number"
              step="0.05"
              value={settings.min_match_score}
              onChange={(e) => setSettings({ ...settings, min_match_score: Number(e.target.value) })}
            />
          </label>
          <button className="btn btn-primary" onClick={save}>
            Сохранить настройки
          </button>
          {saved ? <div style={{ color: 'var(--success)', fontWeight: 600 }}>✓ Сохранено</div> : null}
        </div>
      </section>

      <section className="card">
        <h3>Каналы уведомлений (раздел 5.9 ТЗ)</h3>
        <table>
          <thead>
            <tr>
              <th>Канал</th>
              <th>Статус</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Email (основной)</td>
              <td>{settings.notifications?.email ? '✓ настроен' : '— не настроен'}</td>
            </tr>
            <tr>
              <td>Telegram</td>
              <td>{settings.notifications?.telegram ? '✓ настроен' : '— не настроен'}</td>
            </tr>
            <tr>
              <td>Max</td>
              <td>{settings.notifications?.max ? '✓ настроен' : '— не настроен'}</td>
            </tr>
          </tbody>
        </table>
        <p style={{ color: 'var(--text-muted)', fontSize: 14 }}>
          Настройки каналов задаются переменными окружения в .env (SMTP_*, TELEGRAM_*, MAX_API_*).
        </p>
      </section>

      <section className="card">
        <h3>Ключевые слова поиска</h3>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {(settings.search_keywords || []).map((k) => (
            <span key={k} className="score-badge score-60" style={{ fontWeight: 500 }}>
              {k}
            </span>
          ))}
        </div>
      </section>
    </div>
  )
}
