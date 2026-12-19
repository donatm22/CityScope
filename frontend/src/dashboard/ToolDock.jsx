import Icon from '../shared/Icon.jsx'
import Segmented from '../shared/Segmented.jsx'

const TOOLS = [
  { id: 'select', label: 'Zgjidh', icon: 'cursor', key: 'V' },
  { id: 'block', label: 'Mbyll', icon: 'block', key: 'B' },
  { id: 'slow', label: 'Ngadaleso', icon: 'slow', key: 'S' },
  { id: 'route', label: 'Trafik', icon: 'route', key: 'T' },
]
const SCOPES = [
  { value: 'segment', label: 'Pjesa' },
  { value: 'block', label: 'Blloku' },
  { value: 'street', label: 'Rruga' },
]

/** What a click on the map does. */
export default function ToolDock({
  tool, scope, bothDirections, onTool, onScope, onBothDirections, onPitch,
}) {
  return (
    <div className="dock">
      {(tool === 'block' || tool === 'slow') && (
        <div className="dock-options">
          <Segmented label="Sa prej rruges" options={SCOPES} value={scope} onChange={onScope} />
          <label className="check">
            <input
              type="checkbox"
              checked={bothDirections || scope === 'street'}
              disabled={scope === 'street'}
              onChange={(event) => onBothDirections(event.target.checked)}
            />
            Te dy drejtimet
          </label>
        </div>
      )}
      <div className="dock-tools" role="toolbar" aria-label="Veglat e hartes">
        {TOOLS.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={tool === item.id}
            aria-keyshortcuts={item.key}
            onClick={() => onTool(item.id)}
          >
            <Icon name={item.icon} size={18} />
            <span>{item.label}</span>
            <kbd className="key" aria-hidden="true">{item.key}</kbd>
          </button>
        ))}
        <button type="button" className="dock-pitch" aria-label="Ndrysho pamjen 2D dhe 3D" onClick={onPitch}>
          <Icon name="cube" size={18} />
        </button>
      </div>
    </div>
  )
}
