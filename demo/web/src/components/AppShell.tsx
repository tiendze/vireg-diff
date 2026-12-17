import type { ReactNode } from 'react'

/** Page frame: title bar with mode-specific controls, then the main area. */
export function AppShell({ header, children, mode }: { header?: ReactNode; children: ReactNode; mode: 'runs' | 'upload' }) {
  const destinations = [
    { mode: 'runs', href: './?runs', label: 'Kết quả đã lưu' },
    { mode: 'upload', href: './', label: 'Phát lại từ bộ nhớ đệm' },
  ] as const
  return (
    <div className="flex min-h-dvh flex-col bg-background lg:h-dvh lg:overflow-hidden">
      <header className="shrink-0 border-b border-border bg-card">
        <div className="flex min-h-12 flex-wrap items-center gap-x-5 gap-y-1 px-4 py-1.5 2xl:px-7">
          <div className="flex items-center gap-3">
            <span aria-hidden="true" className="grid size-8 place-items-center rounded-md bg-primary text-on-primary">
              <span className="grid h-4 w-5 grid-cols-2 divide-x rounded border">
                <span className="m-0.5 border-y" /><span className="m-0.5 border-y" />
              </span>
            </span>
            <div>
              <h1 className="text-base leading-tight font-bold tracking-tight">ViReg-Diff</h1>
            </div>
          </div>
          <nav aria-label="Chế độ demo" className="flex min-w-0 flex-wrap gap-1 rounded-lg bg-muted p-1">
            {destinations.map((item) => (
              <a key={item.mode} href={item.href} aria-current={mode === item.mode ? 'page' : undefined}
                className="rounded-md px-3 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground aria-[current=page]:bg-card aria-[current=page]:text-primary aria-[current=page]:shadow-sm">
                {item.label}
              </a>
            ))}
          </nav>
          {header && <div className="flex min-w-0 basis-full flex-wrap items-center gap-2 lg:flex-1">{header}</div>}
        </div>
      </header>
      <main className="flex min-h-0 flex-1 flex-col">{children}</main>
    </div>
  )
}
