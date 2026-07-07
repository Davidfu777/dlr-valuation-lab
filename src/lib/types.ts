export type ScenarioName = 'Downside' | 'Base' | 'Upside'

export type Source = {
  id: string
  name: string
  url: string
  type: string
  publishedDate: string | null
  accessedDate: string | null
  notes: string
}

export type FootballFieldRow = {
  method: string
  low: number
  mid: number
  high: number
  sourceId: string
}

export type SegmentRow = {
  segment: string
  cashNoi: number
  capRate: number
  assetValue: number
  sourceId: string
  rationale: string
}

export type Sensitivity = {
  xCapRates?: number[]
  yNoiFactors?: number[]
  xDiscountRates?: number[]
  yTerminalGrowths?: number[]
  xEntryPrices?: number[]
  yExitMultiples?: number[]
  zValuePerShare?: number[][]
  zIrr?: number[][]
}

export type DlrDataset = {
  metadata: {
    project: string
    valuationDate: string
    buildTimestamp: string
    sourceFreshness: {
      marketSource: string
      marketStale: boolean
      treasuryCurveDate: string
      financialPeriod: string
    }
    warnings: string[]
    disclaimer: string
  }
  company: {
    name: string
    ticker: string
    cik: string
    fiscalYearEnd: string
    latestFilings: Array<{ form: string; accessionNumber: string; filingDate: string; reportDate: string }>
  }
  market: {
    ticker: string
    valuationDate: string
    sharePrice: number
    marketCap: number
    sharesOutstanding: number
    beta: number | null
    sourceId: string
    stale: boolean
    enterpriseValue: number
    netDebt: number
    cash: number
    dividendPerShare: number
    dividendYield: number
    notes?: string
  }
  rates: {
    curveDate: string
    riskFree10Y: number
  }
  financials: {
    tradingMetrics: {
      marketCap: number
      enterpriseValue: number
      pAffo: number
      pCoreFfo: number
      evEbitda: number
      netDebtEbitda: number
      affoYield: number
      affoPayoutRatio: number
      affo: number
    }
    reitMetrics: Record<string, { period: string; value: number; unit: string; sourceId: string; metricType: string }>
  }
  assumptions: Record<ScenarioName, Record<string, number | string>>
  valuation: {
    scenarioOutputs: Record<ScenarioName, { navPerShare: number; dcfPerShare: number; lboEntryPrice: number; lboIrr: number; lboMoic: number }>
    footballField: FootballFieldRow[]
    nav: Record<ScenarioName, { grossAssetValue: number; netDebt: number; equityValue: number; valuePerShare: number; segments: SegmentRow[] }>
    dcf: Record<ScenarioName, { valuePerShare: number; terminalValue: number; terminalPresentValue: number }>
    lbo: Record<ScenarioName, { entryPrice: number; entryEnterpriseValue: number; openingDebt: number; sponsorEquity: number; exitEnterpriseValue: number; exitEquityValue: number; endingDebt: number; moic: number; irr: number }>
    sensitivities: {
      nav: Sensitivity
      dcf: Sensitivity
      lbo: Sensitivity
    }
  }
  simulation: {
    seed: number
    iterations: number
    mean: number
    percentiles: Record<'p5' | 'p25' | 'median' | 'p75' | 'p95', number>
    bins: Array<{ from: number; to: number; count: number }>
    downsideProbabilities: {
      belowCurrent: number
      down10: number
      down20: number
      down30: number
    }
    tornado: Array<{ driver: string; low: number; high: number }>
  }
  sources: Source[]
}
