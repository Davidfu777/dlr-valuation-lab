import { useEffect, useMemo, useState } from 'react'
import {
  FootballFieldChart,
  HeatmapChart,
  LboBridge,
  MonteCarloChart,
  NavWaterfall,
  TornadoChart,
} from './components/Charts'
import { ChartCard } from './components/ChartCard'
import { Metric } from './components/Metric'
import { billions, dollarsPerShare, money, multiple, number, percent } from './lib/format'
import type { DlrDataset, ScenarioName, Source } from './lib/types'
import './App.css'

const scenarios: ScenarioName[] = ['Downside', 'Base', 'Upside']

function sourceById(sources: Source[], id: string) {
  return sources.find((source) => source.id === id)
}

function App() {
  const [dataset, setDataset] = useState<DlrDataset | null>(null)
  const [scenario, setScenario] = useState<ScenarioName>('Base')
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/latest.json`)
      .then((response) => {
        if (!response.ok) throw new Error(`Dataset failed with ${response.status}`)
        return response.json() as Promise<DlrDataset>
      })
      .then((payload) => {
        setDataset(payload)
        setStatus('ready')
      })
      .catch(() => setStatus('error'))
  }, [])

  const currentScenario = useMemo(() => (dataset ? dataset.valuation.scenarioOutputs[scenario] : null), [dataset, scenario])

  if (status === 'loading') {
    return <main className="state-page">Loading DLR valuation model...</main>
  }

  if (status === 'error' || !dataset || !currentScenario) {
    return (
      <main className="state-page state-page--error">
        <h1>Dataset unavailable</h1>
        <p>Run npm run data:build and refresh the page.</p>
      </main>
    )
  }

  const trading = dataset.financials.tradingMetrics
  const dcf = dataset.valuation.dcf[scenario]
  const lbo = dataset.valuation.lbo[scenario]
  const navSensitivity = dataset.valuation.sensitivities.nav
  const dcfSensitivity = dataset.valuation.sensitivities.dcf
  const lboSensitivity = dataset.valuation.sensitivities.lbo
  const marketSource = sourceById(dataset.sources, dataset.market.sourceId)

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#snapshot">
          <span className="brand__mark">DLR</span>
          <span>DLR Valuation Lab</span>
        </a>
        <nav aria-label="Dashboard sections">
          <a href="#football">Football Field</a>
          <a href="#nav">NAV</a>
          <a href="#dcf">DCF</a>
          <a href="#lbo">LBO</a>
          <a href="#monte-carlo">Monte Carlo</a>
          <a href="#sources">Sources</a>
        </nav>
      </header>

      <main>
        <section className="hero" id="snapshot">
          <div className="hero__copy">
            <h1>DLR Valuation Lab</h1>
            <p>
              Digital Realty Trust valuation range under NAV/SOTP, DCF, LBO support, and Monte Carlo downside cases.
            </p>
          </div>
          <aside className="freshness">
            <strong>{dataset.market.stale ? 'Manual quote fallback' : 'Automated market quote'}</strong>
            <span>Valuation date {dataset.metadata.valuationDate}</span>
            <span>Treasury curve {dataset.rates.curveDate}</span>
            <span>Financial period {dataset.metadata.sourceFreshness.financialPeriod}</span>
          </aside>
        </section>

        <section className="lab-brief" aria-labelledby="lab-brief-title">
          <div className="lab-brief__intro">
            <span>What this page is</span>
            <h2 id="lab-brief-title">A source-backed REIT valuation workbench for Digital Realty</h2>
            <p>
              The lab translates public filings, DLR investor materials, Treasury rates, and market quotes into a
              set of valuation views. It is designed to show how NAV/SOTP, DCF, trading multiples, and take-private
              LBO assumptions point to different equity value ranges.
            </p>
          </div>
          <div className="lab-brief__items">
            <article>
              <strong>Compare valuation methods</strong>
              <span>NAV/SOTP, DCF, P/AFFO-style multiples, and sponsor LBO support are shown side by side.</span>
            </article>
            <article>
              <strong>Stress-test downside</strong>
              <span>Scenario toggles and Monte Carlo outputs show how value changes under weaker growth, higher cap rates, and financing pressure.</span>
            </article>
            <article>
              <strong>Trace the sources</strong>
              <span>Each major number is sourced, calculated from sourced inputs, or labeled as a model assumption.</span>
            </article>
          </div>
        </section>

        {dataset.metadata.warnings.length > 0 ? (
          <section className="warning-strip" aria-label="Data warnings">
            <strong>Market data refresh note</strong>
            <p>
              This build is using a manually sourced DLR market quote because the automated Financial Modeling Prep
              API key is not configured locally. The dashboard still runs normally; only market-linked inputs such as
              share price, market cap, enterprise value, and current-price comparisons are not being refreshed by API.
            </p>
            <span>Manual quote date: {dataset.market.valuationDate}</span>
          </section>
        ) : null}

        <section className="command-rail" aria-label="Data and model status">
          <strong>Command center</strong>
          <div>
            <span>Market data</span>
            <em>{dataset.market.stale ? 'Manual fallback' : 'FMP updated'}</em>
          </div>
          <div>
            <span>Rates</span>
            <em>Treasury {dataset.rates.curveDate}</em>
          </div>
          <div>
            <span>Financials</span>
            <em>{dataset.metadata.sourceFreshness.financialPeriod}</em>
          </div>
          <div>
            <span>Scenario</span>
            <em>{scenario} case</em>
          </div>
          <a href="#sources">Source ledger</a>
        </section>

        <section className="metric-grid" aria-label="Investment snapshot">
          <Metric label="Share price" value={dollarsPerShare(dataset.market.sharePrice)} detail={dataset.market.valuationDate} tone="green" />
          <Metric label="Market cap" value={billions(dataset.market.marketCap)} detail="manual/FMP quote" />
          <Metric label="Enterprise value" value={billions(dataset.market.enterpriseValue)} detail="market cap + net debt" />
          <Metric label="P / AFFO" value={multiple(trading.pAffo, 1)} detail="FY2025 AFFO/share" tone="amber" />
          <Metric label="Dividend yield" value={percent(dataset.market.dividendYield, 1)} detail="$4.88/share assumption" />
          <Metric label="Net debt / EBITDA" value={multiple(trading.netDebtEbitda, 1)} detail="2026E adj. EBITDA midpoint" />
        </section>

        <section className="scenario-bar" aria-label="Scenario controls">
          <div>
            <strong>Scenario</strong>
            <span>Assumptions are visible, source-labeled model inputs.</span>
          </div>
          <div className="segmented">
            {scenarios.map((item) => (
              <button
                key={item}
                type="button"
                className={item === scenario ? 'active' : ''}
                onClick={() => setScenario(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </section>

        <section className="dashboard-grid">
          <ChartCard
            id="football"
            title="Football field"
            subtitle="Current share price compared with NAV/SOTP, DCF, P/AFFO comps, and LBO support ranges."
            action={<span className="badge">Current {dollarsPerShare(dataset.market.sharePrice)}</span>}
            tall
          >
            <FootballFieldChart dataset={dataset} />
          </ChartCard>

          <section className="panel readout">
            <div className="panel__header">
              <div>
                <h2>{scenario} case readout</h2>
                <p>Selected valuation outputs and sponsor return support.</p>
              </div>
            </div>
            <dl>
              <div>
                <dt>NAV / SOTP</dt>
                <dd>{dollarsPerShare(currentScenario.navPerShare)}</dd>
              </div>
              <div>
                <dt>DCF</dt>
                <dd>{dollarsPerShare(currentScenario.dcfPerShare)}</dd>
              </div>
              <div>
                <dt>LBO entry</dt>
                <dd>{dollarsPerShare(currentScenario.lboEntryPrice)}</dd>
              </div>
              <div>
                <dt>LBO IRR / MOIC</dt>
                <dd>
                  {percent(currentScenario.lboIrr, 1)} / {multiple(currentScenario.lboMoic, 2)}
                </dd>
              </div>
            </dl>
            <div className="readout__note">
              {scenario === 'Base'
                ? 'Base case is the center of the model, not a recommendation.'
                : `${scenario} case stress-tests explicit model assumptions.`}
            </div>
          </section>

          <ChartCard
            id="nav"
            title="NAV / SOTP waterfall"
            subtitle="Allocated FY2025 cash NOI by segment, capitalized at scenario cap-rate assumptions, less net debt."
          >
            <NavWaterfall dataset={dataset} scenario={scenario} />
          </ChartCard>

          <ChartCard title="NAV sensitivity" subtitle="Equity value per share across cap rate and cash NOI assumptions.">
            <HeatmapChart
              title="Cap rate x NOI"
              x={navSensitivity.xCapRates ?? []}
              y={navSensitivity.yNoiFactors ?? []}
              z={navSensitivity.zValuePerShare ?? []}
              valueFormatter={(value) => dollarsPerShare(value)}
            />
          </ChartCard>

          <ChartCard id="dcf" title="DCF sensitivity" subtitle="AFFO-per-share DCF across discount rate and terminal growth.">
            <HeatmapChart
              title="Discount rate x terminal growth"
              x={dcfSensitivity.xDiscountRates ?? []}
              y={dcfSensitivity.yTerminalGrowths ?? []}
              z={dcfSensitivity.zValuePerShare ?? []}
              valueFormatter={(value) => dollarsPerShare(value)}
            />
          </ChartCard>

          <section className="panel model-table">
            <div className="panel__header">
              <div>
                <h2>DCF bridge</h2>
                <p>Scenario value reconciles explicit AFFO period and terminal value.</p>
              </div>
            </div>
            <table>
              <tbody>
                <tr>
                  <th>DCF value / share</th>
                  <td>{dollarsPerShare(dcf.valuePerShare)}</td>
                </tr>
                <tr>
                  <th>Terminal value</th>
                  <td>{money(dcf.terminalValue, 1)}</td>
                </tr>
                <tr>
                  <th>PV of terminal value</th>
                  <td>{money(dcf.terminalPresentValue, 1)}</td>
                </tr>
                <tr>
                  <th>AFFO yield</th>
                  <td>{percent(trading.affoYield, 1)}</td>
                </tr>
              </tbody>
            </table>
          </section>

          <ChartCard id="lbo" title="LBO take-private bridge" subtitle="Sponsor equity, opening debt, debt paydown, and exit equity value.">
            <LboBridge dataset={dataset} scenario={scenario} />
          </ChartCard>

          <ChartCard title="LBO sensitivity" subtitle="Sponsor IRR across entry price and exit EBITDA multiple.">
            <HeatmapChart
              title="Entry price x exit multiple"
              x={lboSensitivity.xEntryPrices ?? []}
              y={lboSensitivity.yExitMultiples ?? []}
              z={lboSensitivity.zIrr ?? []}
              valueFormatter={(value) => percent(value, 1)}
            />
          </ChartCard>

          <section className="panel model-table">
            <div className="panel__header">
              <div>
                <h2>LBO outputs</h2>
                <p>Five-year sponsor return based on explicit take-private assumptions.</p>
              </div>
            </div>
            <table>
              <tbody>
                <tr>
                  <th>Entry EV</th>
                  <td>{billions(lbo.entryEnterpriseValue)}</td>
                </tr>
                <tr>
                  <th>Opening debt</th>
                  <td>{billions(lbo.openingDebt)}</td>
                </tr>
                <tr>
                  <th>Exit equity</th>
                  <td>{billions(lbo.exitEquityValue)}</td>
                </tr>
                <tr>
                  <th>IRR / MOIC</th>
                  <td>
                    {percent(lbo.irr, 1)} / {multiple(lbo.moic, 2)}
                  </td>
                </tr>
              </tbody>
            </table>
          </section>

          <ChartCard id="monte-carlo" title="Monte Carlo valuation distribution" subtitle="Deterministic simulation of DCF/NAV blend under uncertain growth, discount, and cap-rate assumptions.">
            <MonteCarloChart dataset={dataset} />
          </ChartCard>

          <section className="panel downside">
            <div className="panel__header">
              <div>
                <h2>Downside probabilities</h2>
                <p>Probability from {number(dataset.simulation.iterations, 0)} deterministic-seed simulations.</p>
              </div>
            </div>
            <div className="prob-grid">
              <Metric label="Below current" value={percent(dataset.simulation.downsideProbabilities.belowCurrent, 1)} tone="amber" />
              <Metric label="Down 10%" value={percent(dataset.simulation.downsideProbabilities.down10, 1)} />
              <Metric label="Down 20%" value={percent(dataset.simulation.downsideProbabilities.down20, 1)} />
              <Metric label="Down 30%" value={percent(dataset.simulation.downsideProbabilities.down30, 1)} />
            </div>
            <div className="percentile-row">
              <span>P5 {dollarsPerShare(dataset.simulation.percentiles.p5)}</span>
              <span>Median {dollarsPerShare(dataset.simulation.percentiles.median)}</span>
              <span>P95 {dollarsPerShare(dataset.simulation.percentiles.p95)}</span>
            </div>
          </section>

          <ChartCard title="Monte Carlo driver impact" subtitle="Illustrative one-at-a-time valuation sensitivity around the base case.">
            <TornadoChart dataset={dataset} />
          </ChartCard>
        </section>

        <section className="source-section" id="sources">
          <div className="source-section__intro">
            <h2>Sources and methodology</h2>
            <p>
              Each material number is sourced, calculated from sourced inputs, or labeled as a model assumption.
              Market quote refreshes weekly when `FMP_API_KEY` is configured; otherwise this build uses the
              manual quote fallback.
            </p>
            <p className="disclaimer">{dataset.metadata.disclaimer}</p>
          </div>
          <div className="source-table">
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Type</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {dataset.sources.map((source) => (
                  <tr key={source.id}>
                    <td>
                      <a href={source.url}>{source.name}</a>
                      <span>{source.id}</span>
                    </td>
                    <td>{source.type}</td>
                    <td>{source.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <footer>
          <span>Market source: {marketSource?.name ?? dataset.market.sourceId}</span>
          <span>Latest filing: {dataset.company.latestFilings[0]?.form} filed {dataset.company.latestFilings[0]?.filingDate}</span>
        </footer>
      </main>
    </div>
  )
}

export default App
