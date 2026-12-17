// Dataset registry, transcribed from docs/report/1-data.md §1 and README.vi.md §Dữ liệu.
// Unknown pair keys intentionally have no display names.
const DOCUMENTS = new Map([
  ['p1', { old: 'VBHN 17/VBHN-BGDĐT', new: 'TT 08/2021/TT-BGDĐT' }],
  ['p2', { old: 'QĐ 43/2007/QĐ-BGDĐT', new: 'VBHN 17/VBHN-BGDĐT' }],
  ['p3', { old: 'ĐHSP Hà Nội 2, QĐ 1542/2023', new: 'ĐHSP Hà Nội 2, QĐ 1548/2026' }],
  ['p4', { old: 'ĐH KHTN, QĐ 1227/2018', new: 'ĐH KHTN, QĐ 1175/2021' }],
  ['p5', { old: 'ĐH Công nghệ GTVT, QĐ 2284/2021', new: 'ĐH Công nghệ GTVT, QĐ 1710/2024' }],
])

export const DOCUMENT_METADATA_SOURCE = 'docs/report/1-data.md, mục 1 — Nguồn văn bản'

export function documentNames(docPair: string) {
  return DOCUMENTS.get(docPair)
}
