import { useEffect, useMemo, useRef, useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:7777'
const TEAM_ID = import.meta.env.VITE_TEAM_ID || 'movie-recommendation-team'

const starterPrompts = [
  'Recommend three Hindi romantic movies I might like.',
  'Find a recent thriller and explain why I should watch it.',
  'Suggest a comfort movie for a quiet night.',
]

function getRunText(run) {
  if (typeof run === 'string') return run
  if (!run || typeof run !== 'object') return 'No response returned.'

  return (
    run.content ||
    run.response ||
    run.message ||
    run.output ||
    run.text ||
    run.messages?.at?.(-1)?.content ||
    JSON.stringify(run, null, 2)
  )
}

async function sendTeamMessage(message, sessionId) {
  const form = new FormData()
  form.append('message', message)
  form.append('stream', 'false')
  form.append('monitor', 'true')

  if (sessionId) {
    form.append('session_id', sessionId)
  }

  const response = await fetch(`${API_BASE}/teams/${TEAM_ID}/runs`, {
    method: 'POST',
    body: form,
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(errorText || `Request failed with status ${response.status}`)
  }

  return response.json()
}

function MessageBubble({ message }) {
  return (
    <article className={`message message-${message.role}`}>
      <div className="message-label">
        {message.role === 'user' ? 'You' : 'Movie Team'}
      </div>
      <p>{message.content}</p>
    </article>
  )
}

function App() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Tell me what kind of movie you want, and I will ask the team to research and recommend a few picks.',
    },
  ])
  const [input, setInput] = useState('')
  const [sessionId] = useState(() => crypto.randomUUID())
  const [isSending, setIsSending] = useState(false)
  const [error, setError] = useState('')
  const messagesEndRef = useRef(null)

  const canSend = useMemo(() => input.trim().length > 0 && !isSending, [input, isSending])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: 'end' })
  }, [messages, isSending])

  async function submitMessage() {
    const userText = input.trim()
    if (!userText || isSending) return

    setInput('')
    setError('')
    setIsSending(true)
    setMessages((current) => [...current, { role: 'user', content: userText }])

    try {
      const run = await sendTeamMessage(userText, sessionId)
      setMessages((current) => [
        ...current,
        { role: 'assistant', content: getRunText(run) },
      ])
    } catch (requestError) {
      setError(requestError.message)
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content:
            'I could not reach the movie team. Check that the FastAPI backend is running on port 7777.',
        },
      ])
    } finally {
      setIsSending(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    submitMessage()
  }

  function handleComposerKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submitMessage()
    }
  }

  function usePrompt(prompt) {
    setInput(prompt)
  }

  return (
    <main className="app-shell">
      <section className="workspace">
        <aside className="sidebar" aria-label="Movie team status">
          <div>
            <p className="eyebrow">AgentOS Team</p>
            <h1>Movie Workbench</h1>
            <p className="summary">
              A chat surface for your Agno movie recommendation team.
            </p>
          </div>

          <div className="status-list">
            <div>
              <span className="status-dot"></span>
              <strong>Researcher</strong>
              <p>Searches with Exa when current movie info is useful.</p>
            </div>
            <div>
              <span className="status-dot status-dot-muted"></span>
              <strong>Recommender</strong>
              <p>Turns findings and preferences into watchable picks.</p>
            </div>
          </div>

          <div className="connection">
            <span>Backend</span>
            <code>{API_BASE}</code>
          </div>
        </aside>

        <section className="chat-panel" aria-label="Movie recommendation chat">
          <header className="chat-header">
            <div>
              <p className="eyebrow">Team endpoint</p>
              <h2>{TEAM_ID}</h2>
            </div>
            <span className="session-pill">Session active</span>
          </header>

          <div className="prompt-row" aria-label="Starter prompts">
            {starterPrompts.map((prompt) => (
              <button type="button" key={prompt} onClick={() => usePrompt(prompt)}>
                {prompt}
              </button>
            ))}
          </div>

          <div className="messages" aria-live="polite">
            {messages.map((message, index) => (
              <MessageBubble key={`${message.role}-${index}`} message={message} />
            ))}
            {isSending && (
              <article className="message message-assistant">
                <div className="message-label">Movie Team</div>
                <p>Thinking through the recommendation...</p>
              </article>
            )}
            <div ref={messagesEndRef} aria-hidden="true"></div>
          </div>

          {error && <p className="error-box">{error}</p>}

          <form className="composer" onSubmit={handleSubmit}>
            <label htmlFor="movie-request">Movie request</label>
            <div className="composer-row">
              <textarea
                id="movie-request"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={handleComposerKeyDown}
                placeholder="Ask for a genre, mood, language, actor, or recent release..."
                rows="3"
              />
              <button type="submit" disabled={!canSend}>
                {isSending ? 'Sending' : 'Send'}
              </button>
            </div>
          </form>
        </section>
      </section>
    </main>
  )
}

export default App
