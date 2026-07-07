import { describe, expect, it } from 'vitest'
import { billions, multiple, percent } from './format'

describe('format helpers', () => {
  it('formats finance values consistently', () => {
    expect(billions(61656.953)).toBe('$61.7B')
    expect(percent(0.02795, 1)).toBe('2.8%')
    expect(multiple(26.647, 1)).toBe('26.6x')
  })
})
