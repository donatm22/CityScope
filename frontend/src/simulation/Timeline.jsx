import Icon from '../shared/Icon.jsx'
import Segmented from '../shared/Segmented.jsx'
import { clock } from '../shared/time.js'
import { CLOSURE } from '../scenarios/design.js'

const SPEEDS = [2, 8, 20].map((value) => ({ value, label: `${value}x` }))

/** Play the simulation. The colored bars show when each measure is active. */
export default function Timeline({ playback, duration, measures, comparable }) {
  const { time, playing, ended, loading, speed, side, error } = playback
  return (
    <section className="timeline" aria-label="Luajtja e simulimit">
      <button
        type="button"
        className="timeline-play"
        aria-label={playing ? 'Ndale' : ended ? 'Luaje prape' : 'Luaje'}
        onClick={playback.toggle}
      >
        <Icon name={playing ? 'pause' : ended ? 'replay' : 'play'} size={20} />
      </button>
      <output className="timeline-clock">{clock(time)}</output>
      <div className="timeline-track">
        <div className="timeline-measures" aria-hidden="true">
          {measures.map((item) => (
            <i
              key={item.id}
              style={{
                left: `${(item.start_s / duration) * 100}%`,
                width: `${((item.end_s - item.start_s) / duration) * 100}%`,
                background: item.type === CLOSURE ? 'var(--closed)' : 'var(--slow)',
              }}
            />
          ))}
        </div>
        <input
          type="range"
          aria-label="Koha e simulimit"
          aria-valuetext={clock(time)}
          min={0}
          max={duration - 1}
          step={1}
          value={Math.floor(time)}
          style={{ '--to': `${(time / (duration - 1)) * 100}%` }}
          onChange={(event) => playback.seek(Number(event.target.value))}
        />
        <p className="timeline-status" role="status">
          {error ?? (loading ? 'Duke ngarkuar veturat…' : '')}
        </p>
      </div>
      <Segmented
        label="Shpejtesia e luajtjes"
        options={SPEEDS}
        value={speed}
        onChange={playback.setSpeed}
      />
      {comparable && (
        <Segmented
          label="Cili simulim shihet"
          options={[{ value: 'before', label: 'Para' }, { value: 'after', label: 'Pas' }]}
          value={side}
          onChange={playback.setSide}
        />
      )}
    </section>
  )
}
