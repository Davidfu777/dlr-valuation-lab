export function number(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return 'n/a'
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value)
}

export function money(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return 'n/a'
  return `$${number(value, digits)}`
}

export function dollarsPerShare(value: number | null | undefined): string {
  return money(value, 2)
}

export function billions(valueInMillions: number | null | undefined): string {
  if (valueInMillions === null || valueInMillions === undefined) return 'n/a'
  return `$${number(valueInMillions / 1000, 1)}B`
}

export function percent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return 'n/a'
  return `${(value * 100).toFixed(digits)}%`
}

export function multiple(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return 'n/a'
  return `${number(value, digits)}x`
}
