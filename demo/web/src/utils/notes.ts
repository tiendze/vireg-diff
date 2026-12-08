// Turns the verifier's raw verify_notes (vireg/agent/verifier.py, resolver.py) into Vietnamese text.
import { shortId } from './changes'

export type NoteView = {
  text: string
  /** an internal trace (resolver steps) rather than a finding about the citations */
  technical: boolean
}

const SIDE = { old: 'bản cũ', new: 'bản mới' } as const

const ACTION = { relocated: 'Đã định vị lại', repaired: 'Đã sửa lại', dropped: 'Đã bỏ' } as const

const REASON: Record<string, string> = { 'outside pair': 'nằm ngoài cặp điều khoản' }

// short ids ("d3/k1") have no colon or whitespace; only a dropped citation carries a reason, which may contain anything
const CITATION = /^(relocated|repaired|dropped) citation (old|new):([^\s:]+)(?:: ([\s\S]*))?$/
const STEPS = /^steps=(\d+), actions=(.*)$/
const UNSUPPORTED = /^unsupported(?:: ([\s\S]*))?$/

export function describeNote(note: string): NoteView {
  const m = CITATION.exec(note)
  if (m) {
    const action = m[1] as keyof typeof ACTION
    const side = m[2] as keyof typeof SIDE
    const [id, reason] = [m[3], m[4]]
    if (reason === undefined || action === 'dropped') {
      const base = `${ACTION[action]} trích dẫn ở ${SIDE[side]} (${id})`
      return { text: reason === undefined ? base : `${base}: ${REASON[reason] ?? reason}`, technical: false }
    }
  }
  const u = UNSUPPORTED.exec(note)
  if (u) {
    const base = 'Không còn trích dẫn hợp lệ cho nhãn này'
    return { text: u[1] ? `${base}: ${u[1]}` : base, technical: false }
  }
  if (note.startsWith('resolver: ')) {
    const rest = note.slice('resolver: '.length)
    const steps = STEPS.exec(rest)
    let text = rest
    const dropped = /^dropped via_ref ([\s\S]*)$/.exec(rest)
    if (dropped) return { text: `Bộ giải tham chiếu: bỏ dẫn chiếu không hợp lệ (${shortId(dropped[1])})`, technical: true }
    if (rest === 'no valid via_refs') return { text: 'Bộ giải tham chiếu: không tìm được dẫn chiếu hợp lệ', technical: true }
    if (rest === 'forced finish') text = 'dừng ở bước cuối (buộc kết thúc)'
    else if (steps) text = `${steps[1]} bước (${steps[2].split(',').join(', ')})`
    return { text: `Bộ giải tham chiếu: ${text}`, technical: true }
  }
  return { text: note, technical: false }
}
