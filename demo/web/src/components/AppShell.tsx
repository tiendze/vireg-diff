import type { ReactNode } from 'react'

/** Page frame: title bar with mode-specific controls, then the main area. */
export function AppShell({ header, children }: { header?: ReactNode; children: ReactNode }) {
  return (
    <div className="flex h-dvh flex-col overflow-hidden">
      <header className="flex min-h-14 shrink-0 flex-wrap items-center gap-x-6 gap-y-2 border-b border-border bg-card px-6 py-2">
        <h1 className="text-lg font-bold tracking-tight">ViReg-Diff</h1>
        {header}
      </header>
      <main className="flex min-h-0 flex-1 flex-col">{children}</main>
    </div>
  )
}
