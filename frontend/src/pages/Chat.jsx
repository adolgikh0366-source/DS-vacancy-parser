import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

const QUICK_COMMANDS = ['Найди вакансии', 'Покажи статистику', 'Сформируй отчёт']

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      role: 'agent',
      content:
        'Привет! Я Макс — твой AI-ассистент по поиску работы и заказов. Могу найти вакансии, показать статистику или помочь с откликом. Чем займёмся?',
    },
  ])
  const [input, setInput] = useState('')
  const [typing, setTyping] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, typing])

  const send = async (text) => {
    const message = (text ?? input).trim()
    if (!message || typing) return
    setMessages((m) => [...m, { role: 'user', content: message }])
    setInput('')
    setTyping(true)
    try {
      const history = messages.slice(1).map((m) => ({ role: m.role === 'user' ? 'user' : 'agent', content: m.content }))
      const result = await api.chat(message, history)
      setMessages((m) => [...m, { role: 'agent', content: result.reply }])
    } catch (e) {
      setMessages((m) => [...m, { role: 'agent', content: `Ошибка: ${e.message}` }])
    } finally {
      setTyping(false)
    }
  }

  return (
    <section className="card chat-panel">
      <h3 style={{ margin: '0 0 12px' }}>Чат с ИИ-агентом Максом</h3>
      <div className="quick-commands">
        {QUICK_COMMANDS.map((cmd) => (
          <button key={cmd} onClick={() => send(cmd)}>
            {cmd}
          </button>
        ))}
      </div>
      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            {m.content}
          </div>
        ))}
        {typing ? <div className="message agent">Макс печатает…</div> : null}
        <div ref={bottomRef} />
      </div>
      <div className="chat-input">
        <input
          value={input}
          placeholder="Напишите сообщение…"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()}
        />
        <button className="btn btn-primary" onClick={() => send()} disabled={typing}>
          Отправить
        </button>
      </div>
    </section>
  )
}
