import type { Label } from './types'

// Tailwind only generates class names written out in full, so every class is a literal here (see DESIGN.md).

export const FOCUS_RING = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

/** The primary button in the header bar. */
export const HEADER_BUTTON = `h-9 cursor-pointer rounded bg-primary px-4 text-sm font-semibold text-on-primary transition-opacity duration-150 hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none ${FOCUS_RING}`

export const CHIP = 'inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold'

export const LABEL_STYLE: Record<Label, { code: string; name: string; chip: string; edge: string }> = {
  ADDED: {
    code: 'ADD',
    name: 'Thêm mới',
    chip: 'bg-label-added-bg text-label-added-fg border-label-added-edge',
    edge: 'border-l-label-added-edge',
  },
  DELETED: {
    code: 'DEL',
    name: 'Bãi bỏ',
    chip: 'bg-label-deleted-bg text-label-deleted-fg border-label-deleted-edge',
    edge: 'border-l-label-deleted-edge',
  },
  MOVED: {
    code: 'MOV',
    name: 'Di chuyển',
    chip: 'bg-label-moved-bg text-label-moved-fg border-label-moved-edge',
    edge: 'border-l-label-moved-edge',
  },
  REWORDED: {
    code: 'RWD',
    name: 'Diễn đạt lại',
    chip: 'bg-label-reworded-bg text-label-reworded-fg border-label-reworded-edge',
    edge: 'border-l-label-reworded-edge',
  },
  MODIFIED_NUMBER: {
    code: 'NUM',
    name: 'Thay đổi số liệu',
    chip: 'bg-label-number-bg text-label-number-fg border-label-number-edge',
    edge: 'border-l-label-number-edge',
  },
  MODIFIED_CONDITION: {
    code: 'CND',
    name: 'Thay đổi điều kiện',
    chip: 'bg-label-condition-bg text-label-condition-fg border-label-condition-edge',
    edge: 'border-l-label-condition-edge',
  },
  MODIFIED_SCOPE: {
    code: 'SCP',
    name: 'Thay đổi phạm vi',
    chip: 'bg-label-scope-bg text-label-scope-fg border-label-scope-edge',
    edge: 'border-l-label-scope-edge',
  },
  MODIFIED_OBLIGATION: {
    code: 'OBL',
    name: 'Thay đổi nghĩa vụ',
    chip: 'bg-label-obligation-bg text-label-obligation-fg border-label-obligation-edge',
    edge: 'border-l-label-obligation-edge',
  },
  MODIFIED_DEADLINE: {
    code: 'DDL',
    name: 'Thay đổi thời hạn',
    chip: 'bg-label-deadline-bg text-label-deadline-fg border-label-deadline-edge',
    edge: 'border-l-label-deadline-edge',
  },
  UNCHANGED: {
    code: 'UNC',
    name: 'Không đổi',
    chip: 'bg-label-unchanged-bg text-label-unchanged-fg border-label-unchanged-edge',
    edge: 'border-l-label-unchanged-edge',
  },
}

export const SIDE_NAME = { old: 'Bản cũ', new: 'Bản mới' } as const
