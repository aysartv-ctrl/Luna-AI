import { describe, expect, it } from 'vitest'
import { getApiToken, setApiToken } from './api'

describe('api token storage', () => {
  it('stores and clears the session token', () => {
    setApiToken('session-token')
    expect(getApiToken()).toBe('session-token')
    setApiToken('')
    expect(getApiToken()).toBe('')
  })
})
