import { describe, expect, it } from 'vitest'
import { ApiError } from '../api'
import { SERVER_UNREACHABLE, errorMessage } from './errors'

describe('errorMessage', () => {
  it('shows the server detail verbatim for an ApiError', () => {
    const detail = 'Thiếu 3 kết quả LLM trong cache nên demo không thể phân tích file này.'
    expect(errorMessage(new ApiError(409, detail))).toBe(detail)
  })

  it('shows a generic Vietnamese message for anything else', () => {
    expect(errorMessage(new TypeError('Failed to fetch'))).toBe(SERVER_UNREACHABLE)
    expect(errorMessage('boom')).toBe(SERVER_UNREACHABLE)
  })
})
