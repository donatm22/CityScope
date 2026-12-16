import { useState } from 'react'
import './LoginPage.css'

export default function LoginPage() {
  const [showPassword, setShowPassword] = useState(false)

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
          <input id="login-identifier" autoComplete="username" required />
        </div>
        <div className="login-field">
          <label htmlFor="login-password">Fjalëkalimi</label>
          <div className="login-password">
            <input id="login-password" autoComplete="current-password" required
              type={showPassword ? 'text' : 'password'} />
            <button type="button" aria-controls="login-password"
              onClick={() => setShowPassword((visible) => !visible)}>
              {showPassword ? 'Fshih' : 'Shfaq'}
            </button>
          </div>
        </div>
        <button className="login-submit" type="submit" disabled>Hyr</button>
      </form>
    </section>
  )
}
