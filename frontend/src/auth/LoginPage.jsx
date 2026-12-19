import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { apiPost } from '../shared/api.js'
import Button from '../shared/Button.jsx'
import Logo from '../shared/Logo.jsx'
import { saveAccessToken } from '../shared/session.js'
import { loginError } from './loginError.js'

export default function LoginPage() {
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function login(event) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      const { access_token } = await apiPost('/auth/login', {
        username: data.get('username').trim(),
        password: data.get('password'),
      })
      saveAccessToken(access_token)
      navigate('/app')
    } catch (failure) {
      setError(loginError(failure))
      setBusy(false)
    }
  }

  return (
    <main className="card-page">
      <Logo />
      <form className="card" onSubmit={login}>
        <h1>Hyr ne CityScope</h1>
        <div className="field">
          <label htmlFor="login-username">Perdoruesi</label>
          <input
            id="login-username"
            name="username"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="login-password">Fjalekalimi</label>
          <input
            id="login-password"
            name="password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="current-password"
            required
          />
        </div>
        <label className="check">
          <input
            type="checkbox"
            checked={showPassword}
            onChange={(event) => setShowPassword(event.target.checked)}
          />
          Shfaqe fjalekalimin
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <Button type="submit" variant="dark" size="large" wide disabled={busy}>
          {busy ? 'Duke hyre…' : 'Hyr'}
        </Button>
      </form>
      <Link to="/app">Vazhdo pa hyrje</Link>
    </main>
  )
}
