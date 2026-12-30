import { EvidenceDrawer } from './components/EvidenceDrawer'
import { Pickers } from './components/Pickers'
import { Brief } from './screens/Brief'
import { Operator } from './screens/Operator'
import { SelfScout } from './screens/SelfScout'
import { Utility } from './screens/Utility'
import { useApp } from './context'
import { TABS } from './selection'
import { useRemote } from './hooks'

export default function App() {
  const { api, selection, update } = useApp()
  const meta = useRemote(() => api.meta(), [api])
  return (
    <div className="app">
      <header className="top no-print">
        <div className="brand">Tripwire</div>
        <nav aria-label="Screens">
          {TABS.map((t) => (
            <button
              key={t.id}
              className={selection.tab === t.id ? 'tab active' : 'tab'}
              aria-current={selection.tab === t.id ? 'page' : undefined}
              onClick={() => update({ tab: t.id })}
            >
              {t.label}
            </button>
          ))}
        </nav>
        {api.mode === 'fixtures' && <span className="chip chip-neutral">Fixture mode</span>}
      </header>
      <div className="no-print">
        <Pickers />
      </div>
      <main>
        {selection.tab === 'brief' && <Brief />}
        {selection.tab === 'utility' && <Utility />}
        {selection.tab === 'operator' && <Operator />}
        {selection.tab === 'selfscout' && <SelfScout />}
      </main>
      <EvidenceDrawer />
      <footer className="foot">{meta.data?.attribution}</footer>
    </div>
  )
}
