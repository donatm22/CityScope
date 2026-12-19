import { Link } from 'react-router'

/** A button, or a link when it has `to`. `keyHint` only shows the shortcut. */
export default function Button({
  variant = 'light', size, wide, keyHint, to, className = '', children, ...rest
}) {
  const classes = [
    'button', `button-${variant}`, size && `button-${size}`, wide && 'button-wide', className,
  ].filter(Boolean).join(' ')
  const content = (
    <>
      {children}
      {keyHint && <kbd className="key" aria-hidden="true">{keyHint}</kbd>}
    </>
  )
  const props = { className: classes, 'aria-keyshortcuts': keyHint, ...rest }

  if (to) return <Link to={to} {...props}>{content}</Link>
  return <button type="button" {...props}>{content}</button>
}
