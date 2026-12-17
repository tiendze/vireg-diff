import type { ReactNode } from 'react'
import type { Bundle } from '../types'
import { FOCUS_RING } from '../styles'
import { inDashboardGroup, type DashboardFilter } from '../utils/changes'

const SOURCE_LABEL = {
  changes: 'Đầu ra bước phân loại',
  upload: 'Phát lại từ bộ nhớ đệm',
} as const

const format = new Intl.NumberFormat('vi-VN')

const METRICS = [
  ['total', 'Tổng thay đổi', 'Đếm mỗi dòng có nhãn thay đổi hoặc cờ gián tiếp một lần'],
  ['added', 'Thêm mới', 'Nhãn chính: ADDED'],
  ['deleted', 'Bãi bỏ', 'Nhãn chính: DELETED'],
  ['edited', 'Chỉnh sửa', 'Các nhãn chính thay đổi còn lại, gồm di chuyển và diễn đạt lại'],
  ['indirect', 'Ảnh hưởng gián tiếp', 'Cờ indirect có thể trùng với nhóm nhãn chính'],
] as const

type Props = {
  bundle: Bundle
  filter: DashboardFilter | null
  onFilter: (filter: DashboardFilter | null) => void
  children?: ReactNode
}

export function BundleOverview({ bundle, filter, onFilter, children }: Props) {
  const sourceLabel = bundle.source === 'verified' ? null : SOURCE_LABEL[bundle.source]

  return (
    <section aria-label="Tổng quan kết quả" className="shrink-0 px-4 pt-2 pb-2 2xl:px-7">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 className="text-base font-bold tracking-tight">So sánh cặp {bundle.doc_pair}</h2>
        {sourceLabel && <p title={bundle.config} className="text-xs text-muted-foreground">{sourceLabel}</p>}
        {children}
      </div>
      <dl className="mt-1.5 grid grid-cols-2 divide-x divide-border rounded-lg border border-border bg-card min-[390px]:grid-cols-3 sm:grid-cols-5">
        {METRICS.map(([group, label, help]) => {
          const count = bundle.changes.filter((change) => inDashboardGroup(change, group)).length
          const active = filter === group
          return (
            <div key={group} className={`relative min-w-0 px-2.5 py-1 hover:bg-muted ${active ? 'bg-primary-soft' : ''}`}>
              <dt className="text-xs font-medium text-muted-foreground sm:truncate">{label}</dt>
              <dd className="text-lg leading-snug font-bold tracking-tight text-primary tabular-nums">{format.format(count)}</dd>
              <dd>
                <button type="button" title={help} aria-label={`Lọc ${label.toLowerCase()} (${count})`}
                  aria-pressed={active} onClick={() => onFilter(active ? null : group)}
                  className={`absolute inset-0 cursor-pointer rounded ${FOCUS_RING}`} />
              </dd>
            </div>
          )
        })}
      </dl>
    </section>
  )
}
