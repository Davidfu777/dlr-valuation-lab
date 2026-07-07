type MetricProps = {
  label: string
  value: string
  detail?: string
  tone?: 'default' | 'green' | 'amber'
}

export function Metric({ label, value, detail, tone = 'default' }: MetricProps) {
  return (
    <div className={`metric metric--${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      {detail ? <em>{detail}</em> : null}
    </div>
  )
}
