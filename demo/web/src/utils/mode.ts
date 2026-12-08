export type AppMode = 'upload' | 'runs'

/** "?runs" opens the saved-run browser; anything else opens on the upload screen. */
export function appMode(search: string): AppMode {
  return new URLSearchParams(search).has('runs') ? 'runs' : 'upload'
}
