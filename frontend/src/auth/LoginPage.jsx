import { useState } from 'react'
import './LoginPage.css'

export default function LoginPage() {
  const [showPassword, setShowPassword] = useState(false)
  const [identifierError, setIdentifierError] = useState('')
  const [passwordError, setPasswordError] = useState('')

  function validateIdentifier(event) {
    const identifier = event.currentTarget.value.trim()
    if (!identifier) {
      setIdentifierError('Shkruani emailin ose emrin e përdoruesit.')
    } else if (identifier.includes('@') && !/^[^\s@]+@[^\s@]+$/.test(identifier)) {
      setIdentifierError('Shkruani një adresë emaili të vlefshme.')
    } else {
      setIdentifierError('')
    }
  }

  return (
    <section className="login-panel" aria-labelledby="login-title">
      <h1 id="login-title">Hyr në CityScope</h1>
      <p id="login-availability">
        Hyrja nuk është e disponueshme. Serveri ende nuk ofron autentikim.
      </p>
      <form className="login-form" aria-describedby="login-availability"
        onSubmit={(event) => event.preventDefault()}>
        <div className="login-field">
          <label htmlFor="login-identifier">Email ose emër përdoruesi</label>
          <input
            id="login-identifier"
            type="text"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            onBlur={validateIdentifier}
            onChange={() => setIdentifierError('')}
            aria-invalid={Boolean(identifierError)}
            aria-describedby={identifierError ? 'login-identifier-error' : undefined}
          />
          {identifierError && <p id="login-identifier-error" role="alert">{identifierError}</p>}
        </div>
        <div className="login-field">
          <label htmlFor="login-password">Fjalëkalimi</label>
          <div className="login-password">
            <input
              id="login-password"
              autoComplete="current-password"
              required
              type={showPassword ? 'text' : 'password'}
              onBlur={(event) => setPasswordError(
                event.currentTarget.validity.valueMissing ? 'Shkruani fjalëkalimin.' : '',
              )}
              onChange={() => setPasswordError('')}
              aria-invalid={Boolean(passwordError)}
              aria-describedby={passwordError ? 'login-password-error' : undefined}
            />
            <button type="button" aria-controls="login-password"
              onClick={() => setShowPassword((visible) => !visible)}>
              {showPassword ? 'Fshih' : 'Shfaq'}
            </button>
          </div>
          {passwordError && <p id="login-password-error" role="alert">{passwordError}</p>}
        </div>
        <button className="login-submit" type="submit" disabled>Hyr</button>
      </form>
    </section>
  )
}
