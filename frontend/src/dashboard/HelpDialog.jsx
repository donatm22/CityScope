import { useEffect, useRef } from 'react'
import Button from '../shared/Button.jsx'
import Icon from '../shared/Icon.jsx'

const STEPS = [
  {
    icon: 'cursor',
    title: 'Kliko nje rruge ne harte',
    text: 'Zgjidhe "Mbylle" ose "Ule shpejtesine". E njejta gje behet edhe me veglat poshte.',
  },
  {
    icon: 'slow',
    title: 'Caktoje kohen',
    text: 'Te Masat, ne panelin djathtas, terhiqe shiritin per kur fillon dhe kur mbaron.',
  },
  {
    icon: 'route',
    title: 'Rregulloje trafikun',
    text: 'Ne panelin majtas zgjidhe kohen e dites dhe sa trafik ka. Mund te shtosh edhe trafik mes dy pikave.',
  },
  {
    icon: 'play',
    title: 'Kliko "Simulo"',
    text: 'Veturat luhen ne harte. Djathtas sheh sa zgjat udhetimi dhe ku krijohen vonesat.',
  },
]
const MAP = [
  ['Levize', 'terhiqe harten'],
  ['Zmadhoje', 'rrotulla e miut'],
  ['Rrotulloje', 'terhiqe me butonin e djathte'],
]
const KEYS = [
  ['V', 'Zgjidh'],
  ['B', 'Mbyll rruge'],
  ['S', 'Ul shpejtesine'],
  ['T', 'Shto trafik'],
  ['Z', 'Ktheje mbrapa'],
  ['R', 'Simulo'],
  ['Space', 'Luaj ose ndal'],
  ['?', 'Ndihma'],
]

/** Explains the dashboard. The browser closes it with Escape. */
export default function HelpDialog({ onClose, onDemo }) {
  const dialog = useRef(null)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])

  return (
    <dialog
      ref={dialog}
      className="help"
      aria-labelledby="help-title"
      onCancel={onClose}
      onClick={(event) => {
        // A click beside the content lands on the dialog itself.
        if (event.target === dialog.current) onClose()
      }}
    >
      <div className="help-content">
        <header>
          <h2 id="help-title">Si perdoret harta?</h2>
          <button type="button" className="icon-button" aria-label="Mbylle ndihmen" onClick={onClose}>
            <Icon name="close" />
          </button>
        </header>

        <ol className="help-steps">
          {STEPS.map(({ icon, title, text }) => (
            <li key={title}>
              <Icon name={icon} size={20} />
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>

        <div className="help-details">
          <section>
            <h3>Harta</h3>
            <dl>
              {MAP.map(([action, how]) => (
                <div key={action}><dt>{action}</dt><dd>{how}</dd></div>
              ))}
            </dl>
          </section>
          <section>
            <h3>Tastet</h3>
            <dl className="help-keys">
              {KEYS.map(([key, action]) => (
                <div key={key}><dt><kbd className="key">{key}</kbd></dt><dd>{action}</dd></div>
              ))}
            </dl>
          </section>
        </div>

        <footer>
          <p>Demoja e mbyll nje pjese te Agim Ramadanit dhe e nis simulimin vet.</p>
          <Button onClick={onDemo}>Shiko demon</Button>
          <Button variant="dark" onClick={onClose}>E kuptova</Button>
        </footer>
      </div>
    </dialog>
  )
}
