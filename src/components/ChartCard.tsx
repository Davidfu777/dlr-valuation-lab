import type { ReactNode } from 'react'

type ChartCardProps = {
  id?: string
  title: string
  subtitle: string
  action?: ReactNode
  children: ReactNode
  tall?: boolean
}

export function ChartCard({ id, title, subtitle, action, children, tall = false }: ChartCardProps) {
  return (
    <section className={`panel ${tall ? 'panel--tall' : ''}`} id={id}>
      <div className="panel__header">
        <div>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
        {action}
      </div>
      <div className="chart-slot">{children}</div>
    </section>
  )
}
