import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

export default function AuthPage({ mode, onSubmit }) {
  const navigate = useNavigate()
  const isRegister = mode === 'register'
  const [form, setForm] = useState({
    email: '',
    username: '',
    password: '',
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [user, setUser] = useState(null)

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setUser(null)

    try {
      const payload = isRegister
        ? form
        : { email: form.email, password: form.password }
      const result = await onSubmit(payload)
      setUser(result)
      navigate('/auction')
    } catch (submitError) {
      setError(submitError.message || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page">
      <section className="card">
        <p className="eyebrow">StalAuk</p>
        <h1>{isRegister ? 'Регистрация' : 'Авторизация'}</h1>
        <p className="muted">
          {isRegister
            ? 'Создайте аккаунт, чтобы войти в систему.'
            : 'Войдите с email и паролем.'}
        </p>

        <form className="form" onSubmit={handleSubmit}>
          <label>
            Email
            <input
              name="email"
              type="email"
              autoComplete="email"
              value={form.email}
              onChange={handleChange}
              required
            />
          </label>

          {isRegister && (
            <label>
              Имя пользователя
              <input
                name="username"
                type="text"
                autoComplete="username"
                minLength={3}
                maxLength={50}
                pattern="[a-zA-Z0-9_]+"
                value={form.username}
                onChange={handleChange}
                required
              />
            </label>
          )}

          <label>
            Пароль
            <input
              name="password"
              type="password"
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              minLength={8}
              value={form.password}
              onChange={handleChange}
              required
            />
          </label>

          {error && <p className="message error">{error}</p>}
          {user && (
            <p className="message success">
              {isRegister ? 'Аккаунт создан' : 'Вход выполнен'}: {user.username} ({user.email})
            </p>
          )}

          <button type="submit" disabled={loading}>
            {loading ? 'Отправка...' : isRegister ? 'Зарегистрироваться' : 'Войти'}
          </button>
        </form>

        <p className="switch">
          {isRegister ? (
            <>
              Уже есть аккаунт? <Link to="/login">Войти</Link>
            </>
          ) : (
            <>
              Нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
            </>
          )}
        </p>
      </section>
    </main>
  )
}
