import ReactECharts from 'echarts-for-react'
import type { DlrDataset, ScenarioName } from '../lib/types'
import { dollarsPerShare, money, percent } from '../lib/format'

const chartFont = 'Inter, ui-sans-serif, system-ui'
const green = '#138b7a'
const navy = '#245f91'
const amber = '#b97712'
const ink = '#0b1f28'
const muted = '#60737c'
const grid = 'rgba(18, 54, 61, 0.13)'
const darkTooltip = {
  backgroundColor: '#ffffff',
  borderColor: 'rgba(18, 54, 61, 0.18)',
  textStyle: { color: ink, fontFamily: chartFont },
}

export function FootballFieldChart({ dataset }: { dataset: DlrDataset }) {
  const rows = dataset.valuation.footballField
  const low = rows.map((row) => row.low)
  const range = rows.map((row) => row.high - row.low)
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        grid: { left: 118, right: 32, top: 18, bottom: 34 },
        tooltip: {
          ...darkTooltip,
          formatter: (params: Array<{ seriesName: string; dataIndex: number }>) => {
            const index = params[0]?.dataIndex ?? 0
            const row = rows[index]
            return `${row.method}<br/>Low ${dollarsPerShare(row.low)}<br/>Mid ${dollarsPerShare(row.mid)}<br/>High ${dollarsPerShare(row.high)}`
          },
        },
        xAxis: {
          type: 'value',
          axisLabel: { formatter: '${value}', color: muted, fontFamily: chartFont },
          axisLine: { lineStyle: { color: grid } },
          axisTick: { lineStyle: { color: grid } },
          splitLine: { lineStyle: { color: grid } },
        },
        yAxis: {
          type: 'category',
          data: rows.map((row) => row.method),
          axisTick: { show: false },
          axisLine: { show: false },
          axisLabel: { color: ink, fontFamily: chartFont, fontWeight: 700 },
        },
        series: [
          { type: 'bar', stack: 'value', data: low, itemStyle: { color: 'transparent' }, silent: true },
          {
            type: 'bar',
            stack: 'value',
            data: range,
            itemStyle: { color: green, borderRadius: 4 },
            label: {
              show: true,
              position: 'right',
              formatter: (param: { dataIndex: number }) => dollarsPerShare(rows[param.dataIndex].high),
              color: ink,
              fontFamily: chartFont,
              fontSize: 11,
            },
            markLine: {
              symbol: 'none',
              lineStyle: { color: amber, width: 2, type: 'dashed' },
              label: { formatter: `Current ${dollarsPerShare(dataset.market.sharePrice)}`, color: amber },
              data: [{ xAxis: dataset.market.sharePrice }],
            },
          },
          {
            type: 'scatter',
            data: rows.map((row) => row.mid),
            symbolSize: 9,
            itemStyle: { color: navy },
          },
        ],
      }}
      notMerge
    />
  )
}

export function NavWaterfall({ dataset, scenario }: { dataset: DlrDataset; scenario: ScenarioName }) {
  const nav = dataset.valuation.nav[scenario]
  const segments = nav.segments
  const labels = [...segments.map((item) => item.segment), 'Net debt', 'Equity value']
  const values = [...segments.map((item) => item.assetValue), -nav.netDebt, nav.equityValue]
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        grid: { left: 72, right: 22, top: 18, bottom: 64 },
        tooltip: { ...darkTooltip, valueFormatter: (value: number) => money(value / 1000, 1) + 'B' },
        xAxis: {
          type: 'category',
          data: labels,
          axisLabel: { rotate: 28, color: muted, fontSize: 10 },
          axisLine: { lineStyle: { color: grid } },
          axisTick: { lineStyle: { color: grid } },
        },
        yAxis: {
          type: 'value',
          axisLabel: { formatter: '${value}M', color: muted },
          axisLine: { lineStyle: { color: grid } },
          splitLine: { lineStyle: { color: grid } },
        },
        series: [
          {
            type: 'bar',
            data: values,
            itemStyle: {
              color: (params: { dataIndex: number }) =>
                params.dataIndex === labels.length - 1 ? navy : values[params.dataIndex] < 0 ? amber : green,
              borderRadius: 3,
            },
          },
        ],
      }}
      notMerge
    />
  )
}

export function HeatmapChart({
  title,
  x,
  y,
  z,
  valueFormatter,
}: {
  title: string
  x: number[]
  y: number[]
  z: number[][]
  valueFormatter: (value: number) => string
}) {
  const data = z.flatMap((row, yIndex) => row.map((value, xIndex) => [xIndex, yIndex, value]))
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        title: { text: title, top: 0, left: 0, textStyle: { fontSize: 12, fontFamily: chartFont, color: ink } },
        grid: { left: 56, right: 28, top: 42, bottom: 42 },
        tooltip: { ...darkTooltip, formatter: (params: { value: [number, number, number] }) => valueFormatter(params.value[2]) },
        xAxis: {
          type: 'category',
          data: x.map((value) => percent(value, 1)),
          axisLabel: { fontSize: 10, color: muted },
          axisLine: { lineStyle: { color: grid } },
          axisTick: { lineStyle: { color: grid } },
        },
        yAxis: {
          type: 'category',
          data: y.map((value) => percent(value, 0)),
          axisLabel: { fontSize: 10, color: muted },
          axisLine: { lineStyle: { color: grid } },
          axisTick: { lineStyle: { color: grid } },
        },
        visualMap: { show: false, min: Math.min(...z.flat()), max: Math.max(...z.flat()), inRange: { color: ['#f6e8d0', '#b9ddd6', '#138b7a'] } },
        series: [{ type: 'heatmap', data, label: { show: false }, emphasis: { itemStyle: { borderColor: amber, borderWidth: 1 } } }],
      }}
      notMerge
    />
  )
}

export function LboBridge({ dataset, scenario }: { dataset: DlrDataset; scenario: ScenarioName }) {
  const lbo = dataset.valuation.lbo[scenario]
  const rows = [
    ['Sponsor equity', lbo.sponsorEquity],
    ['Opening debt', lbo.openingDebt],
    ['Debt paydown', lbo.openingDebt - lbo.endingDebt],
    ['Exit equity', lbo.exitEquityValue],
  ]
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        grid: { left: 88, right: 20, top: 16, bottom: 30 },
        tooltip: { ...darkTooltip, valueFormatter: (value: number) => money(value / 1000, 1) + 'B' },
        xAxis: { type: 'value', axisLabel: { color: muted }, axisLine: { lineStyle: { color: grid } }, splitLine: { lineStyle: { color: grid } } },
        yAxis: {
          type: 'category',
          data: rows.map((row) => row[0]),
          axisTick: { show: false },
          axisLabel: { color: ink, fontWeight: 700 },
          axisLine: { show: false },
        },
        series: [
          {
            type: 'bar',
            data: rows.map((row) => row[1]),
            itemStyle: { color: (params: { dataIndex: number }) => (params.dataIndex === 2 ? amber : green), borderRadius: 4 },
            label: { show: true, position: 'right', formatter: (param: { value: number }) => money(param.value / 1000, 1) + 'B', color: ink, fontSize: 10 },
          },
        ],
      }}
      notMerge
    />
  )
}

export function MonteCarloChart({ dataset }: { dataset: DlrDataset }) {
  const bins = dataset.simulation.bins
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        grid: { left: 54, right: 24, top: 16, bottom: 42 },
        tooltip: { ...darkTooltip, formatter: (params: { dataIndex: number; value: number }) => `${dollarsPerShare(bins[params.dataIndex].from)}-${dollarsPerShare(bins[params.dataIndex].to)}<br/>${params.value} simulations` },
        xAxis: {
          type: 'category',
          data: bins.map((bin) => `${Math.round(bin.from)}`),
          axisLabel: { fontSize: 10, color: muted },
          axisLine: { lineStyle: { color: grid } },
          axisTick: { lineStyle: { color: grid } },
        },
        yAxis: { type: 'value', axisLabel: { color: muted }, axisLine: { lineStyle: { color: grid } }, splitLine: { lineStyle: { color: grid } } },
        series: [
          {
            type: 'bar',
            data: bins.map((bin) => bin.count),
            itemStyle: { color: green, borderRadius: [3, 3, 0, 0] },
            markLine: {
              symbol: 'none',
              lineStyle: { color: amber, type: 'dashed', width: 2 },
              label: { color: amber, formatter: 'Current' },
              data: [{ xAxis: `${Math.round(dataset.market.sharePrice)}` }],
            },
          },
        ],
      }}
      notMerge
    />
  )
}

export function TornadoChart({ dataset }: { dataset: DlrDataset }) {
  const rows = dataset.simulation.tornado
  return (
    <ReactECharts
      className="echart"
      option={{
        backgroundColor: 'transparent',
        grid: { left: 108, right: 24, top: 16, bottom: 30 },
        tooltip: { ...darkTooltip, formatter: (params: { name: string; value: number }) => `${params.name}: ${params.value > 0 ? '+' : ''}${params.value.toFixed(1)} pts` },
        xAxis: { type: 'value', axisLabel: { formatter: '{value} pts', color: muted }, axisLine: { lineStyle: { color: grid } }, splitLine: { lineStyle: { color: grid } } },
        yAxis: { type: 'category', data: rows.map((row) => row.driver), axisLabel: { color: ink, fontWeight: 700 }, axisLine: { show: false } },
        series: [
          { type: 'bar', name: 'Low case impact', data: rows.map((row) => row.low), itemStyle: { color: amber, borderRadius: 3 } },
          { type: 'bar', name: 'High case impact', data: rows.map((row) => row.high), itemStyle: { color: green, borderRadius: 3 } },
        ],
      }}
      notMerge
    />
  )
}
