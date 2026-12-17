type ResultRow = { pair_id: string }

export function itemIndex(params: URLSearchParams, rows: ResultRow[]): number | null {
  const id = params.get('change')
  const value = params.get('occurrence') ?? '1'
  if (id === null || !/^[1-9]\d*$/.test(value) || !Number.isSafeInteger(Number(value))) return null
  let remaining = Number(value)
  const index = rows.findIndex((row) => row.pair_id === id && --remaining === 0)
  return index < 0 ? null : index
}

export function itemLink(url: URL, rows: ResultRow[], index: number | null, node?: string): URL {
  const next = new URL(url)
  const params = next.searchParams
  params.delete('change')
  params.delete('occurrence')
  params.delete('node')
  const row = index === null ? undefined : rows[index]
  if (row && index !== null) {
    const occurrence = rows.slice(0, index + 1).filter((candidate) => candidate.pair_id === row.pair_id).length
    params.set('change', row.pair_id)
    params.set('occurrence', String(occurrence))
  } else if (node) {
    params.set('node', node)
  }
  return next
}

export function runLink(url: URL, config: string, docPair: string): URL {
  const next = itemLink(url, [], null)
  next.searchParams.set('runs', '')
  next.searchParams.set('config', config)
  next.searchParams.set('docPair', docPair)
  return next
}
