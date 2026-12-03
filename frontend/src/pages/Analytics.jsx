import { useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { api } from '../api.js'

const PALETTE = ['#2563eb', '#f97316', '#22c55e', '#1e3a8a', '#64748b', '#ef4444']

export default function Analytics() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.report().then((r) => setData(r.data)).catch((e) => setError(e.message))
  }, [])

  if (error) {
    return (
      <section className="card">
        <h3>Аналитика</h3>
        <div style={{ color: 'var(--error)' }}>{error}</div>
      </section>
    )
  }
  if (!data) {
    return (
      <section className="card">
        <div className="empty-state">Загрузка отчёта…</div>
      </section>
    )
  }

  const summary = data.summary || {}
  const bySource = Object.entries(data.vacancy_analysis?.by_source || {}).map(([name, value]) => ({ name, value }))
  const byFormat = Object.entries(data.vacancy_analysis?.by_work_format || {}).map(([name, value]) => ({
    name: formatName(name),
    value,
  }))
  const byCategory = Object.entries(data.vacancy_analysis?.by_score_category || {}).map(([name, value]) => ({
    name,
    value,
  }))
  const topCompanies = Object.entries(data.vacancy_analysis?.top_companies || []).map(([name, value]) => ({
    name,
    value,
  }))

  return (
    <div>
      <div className="stats">
        <div className="stat-card">
          <div className="value">{summary.vacancies_found}</div>
          <div className="label">Вакансий найдено</div>
        </div>
        <div className="stat-card">
          <div className="value">{summary.freelance_orders_found}</div>
          <div className="label">Заказов найдено</div>
        </div>
        <div className="stat-card">
          <div className="value">{summary.applications_sent}</div>
          <div className="label">Откликов отправлено</div>
        </div>
        <div className="stat-card">
          <div className="value">{summary.average_score}</div>
          <div className="label">Средний балл</div>
        </div>
        <div className="stat-card">
          <div className="value" style={{ color: 'var(--success)' }}>{summary.vacancies_above_80}</div>
          <div className="label">Вакансий с баллом &gt; 80</div>
        </div>
      </div>

      <section className="card">
        <h3>Динамика и распределения</h3>
        <div className="charts">
          <ChartCard title="Источники вакансий">
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={bySource} dataKey="value" nameKey="name" outerRadius={90} label>
                  {bySource.map((_, i) => (
                    <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>
          <ChartCard title="Формат работы">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={byFormat}>
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#2563eb" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
          <ChartCard title="Балльные категории">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={byCategory}>
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#f97316" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
          <ChartCard title="Топ-5 компаний">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={topCompanies} layout="vertical">
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="name" width={140} />
                <Tooltip />
                <Bar dataKey="value" fill="#22c55e" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      </section>

      <section className="card">
        <h3>Рекомендации агента</h3>
        <ul>
          {(data.recommendations || []).map((r, i) => (
            <li key={i} style={{ marginBottom: 8 }}>
              {r}
            </li>
          ))}
        </ul>
        {data.geography ? (
          <p style={{ color: 'var(--text-muted)' }}>
            Доля удалённых вакансий: {(data.geography.remote_share * 100).toFixed(0)}% · доля вакансий в Самаре:{' '}
            {(data.geography.samara_share * 100).toFixed(0)}%
          </p>
        ) : null}
      </section>
    </div>
  )
}

function ChartCard({ title, children }) {
  return (
    <div>
      <h4 style={{ margin: '0 0 8px' }}>{title}</h4>
      {children}
    </div>
  )
}

function formatName(key) {
  const map = {
    remote: 'Удалёнка',
    office: 'Офис',
    hybrid: 'Гибрид',
    hybrid_samara: 'Гибрид (Самара)',
    hybrid_other: 'Гибрид (др. город)',
    office_samara: 'Офис (Самара)',
    office_other: 'Офис (др. город)',
    unknown: 'Не указано',
  }
  return map[key] || key
}
