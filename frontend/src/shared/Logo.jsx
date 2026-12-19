import { Link } from 'react-router'

export default function Logo() {
  return (
    <Link to="/" className="logo" aria-label="CityScope, faqja kryesore">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M2 21 9 3h4L6 21zM11 21l7-18h4l-7 18z" fill="currentColor" />
        <path d="M2 10.5h20v3H2z" fill="var(--blue)" />
      </svg>
      <span>CityScope</span>
    </Link>
  )
}
