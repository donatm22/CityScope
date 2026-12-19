import { Link, useNavigate } from 'react-router'
import Button from '../shared/Button.jsx'
import Icon from '../shared/Icon.jsx'
import Logo from '../shared/Logo.jsx'
import { useShortcuts } from '../shared/useShortcuts.js'
import Skyline from './Skyline.jsx'
import TrafficPreview from './TrafficPreview.jsx'
import './LandingPage.css'

const REPOSITORY = 'https://github.com/donatm22/CityScope'
const DEMO = '/app?demo=agim-ramadani'

export default function LandingPage() {
  const navigate = useNavigate()
  useShortcuts({
    m: () => navigate('/app'),
    h: () => navigate('/login'),
    d: () => navigate(DEMO),
  })

  return (
    <div className="landing">
      <Link className="announcement" to={DEMO}>
        <span>Provo mbylljen e Agim Ramadanit me nje klikim</span>
        <Icon name="arrow" />
      </Link>

      <header className="hero">
        <Skyline />
        <nav className="landing-nav" aria-label="Faqja kryesore">
          <Logo />
          <ul>
            <li><a href="#simulimi" aria-current="true">Simulimi</a></li>
            <li><a href="#si-punon">Si punon</a></li>
            <li><a href={`${REPOSITORY}/tree/main/docs`}>Dokumentet <Icon name="external" /></a></li>
          </ul>
          <div className="landing-actions">
            <a className="landing-github" href={REPOSITORY}>GitHub <Icon name="external" /></a>
            <Button variant="dark" keyHint="M" to="/app">Hap harten</Button>
            <Button variant="light" keyHint="H" to="/login">Hyr</Button>
          </div>
        </nav>
        <h1>
          Mbylle rrugen<br />
          ne harte,<br />
          jo ne qytet.
        </h1>
      </header>

      <main>
        <section className="intro" id="simulimi">
          <div className="intro-head">
            <p>
              Simulimi i trafikut per qendren e Prishtines.{' '}
              <span>Shiko ku krijohet kolona para se te vendoset shenja.</span>
            </p>
            <div className="intro-actions">
              <Button variant="light" size="large" keyHint="M" to="/app">Nis simulimin</Button>
              <Button variant="night" size="large" keyHint="D" to={DEMO}>Shiko demon</Button>
            </div>
          </div>
          <TrafficPreview />
          <p className="intro-note">
            Dy simulime te regjistruara me SUMO, me te njejtin trafik te pasdites.
            Veturat e verdha jane pothuajse te ndalura.
          </p>
        </section>

        <section className="steps" id="si-punon">
          <h2>Pa ID, pa tabela. Vetem kliko.</h2>
          <ol>
            <Step title="Kliko rrugen" picture={<RoadPicture />}>
              Zgjidhe nje pjese, nje bllok ose krejt rrugen. Mbylle, ose ule shpejtesine.
            </Step>
            <Step title="Cakto kohen" picture={<TimePicture />}>
              Terhiqi dy skajet e shiritit. Trafiku i qytetit eshte gati, ti vetem e
              shton ose e pakeson.
            </Step>
            <Step title="Krahaso" picture={<ComparePicture />}>
              Nje buton i nis te dy simulimet, me mbyllje dhe pa te. Ndryshimi shihet
              direkt mbi harte.
            </Step>
          </ol>
        </section>

        <section className="closing">
          <h2>Cila rruge mbyllet e para?</h2>
          <Button variant="dark" size="large" keyHint="M" to="/app">Hap harten</Button>
        </section>
      </main>

      <footer className="landing-footer">
        <Logo />
        <p>Projekt i lendes Dizajni i Sistemit te Softuerit, UBT.</p>
        <p>
          Harta ©{' '}
          <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>
        </p>
      </footer>
    </div>
  )
}

function Step({ title, picture, children }) {
  return (
    <li>
      {picture}
      <h3>{title}</h3>
      <p>{children}</p>
    </li>
  )
}

function RoadPicture() {
  return (
    <svg className="step-picture" viewBox="0 0 320 180" aria-hidden="true">
      <path className="road" d="M-10 130 330 60M70-10l34 200M220-10l34 200" />
      <path className="road-closed" d="m94 109 142-30" />
      <path className="pointer" d="m166 98 22 46 7-18 19-5z" />
    </svg>
  )
}

function TimePicture() {
  return (
    <svg className="step-picture" viewBox="0 0 320 180" aria-hidden="true">
      <path className="track" d="M40 90h240" />
      <path className="track-filled" d="M86 90h132" />
      <path className="thumb" d="M76 78h20v24H76zM208 78h20v24h-20z" />
      <text x="86" y="62">01:00</text>
      <text x="218" y="62">09:00</text>
    </svg>
  )
}

function ComparePicture() {
  return (
    <svg className="step-picture" viewBox="0 0 320 180" aria-hidden="true">
      <path className="road" d="M-10 130 330 60M70-10l34 200M220-10l34 200" />
      <path className="road-slow" d="m236 79 19 111" />
      <path className="divider" d="M160-10v200" />
      <text x="36" y="30">para</text>
      <text x="284" y="30">pas</text>
    </svg>
  )
}
