import Button from './Button.jsx'
import Logo from './Logo.jsx'

export default function NotFoundPage() {
  return (
    <main className="card-page">
      <Logo />
      <div className="card">
        <h1>Faqja nuk u gjet</h1>
        <Button variant="dark" size="large" to="/app">Hap harten</Button>
      </div>
    </main>
  )
}
