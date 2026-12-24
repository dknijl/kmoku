export const ranges = [
  '',
  'あ〜お',
  'か〜く',
  'け〜さ',
  'し',
  'す〜て',
  'と〜ひ',
  'ふ〜よ',
  'ら〜ん',
  '著者別索引',
]
export const numerals = '〇一二三四五六七八九'
export const scopes = {
  full: '全文検索',
  catalog: '著作検索',
  title: '書名',
  author: '著者名',
  reading: '読み',
  ocr: 'OCR行検索',
}
export const params = new URLSearchParams(location.search)
export const scope = params.get('scope') || 'full'
export const keyword = params.get('q') || ''
export const view = params.get('view') || 'home'
export type Volume = { volume: number; kind: string; pages: number }
export type Place = { volume: number; page: number }
export type Entry = {
  entryId: number
  title: string
  reading: string | null
  author: string | null
  excerpt: string
}
export type Hit = Place &
  Partial<Entry> & {
    work?: import('./nijl').Work
    label: string | null
    excerpt: string
    lineId?: number
    band?: number
  }
export type Results = { items: Hit[]; total: number }
export type OcrLine = {
  lineId: number
  band: number
  text: string
  // Fractions of the original page, measured from its top left.
  box?: [left: number, top: number, right: number, bottom: number]
}
export type Page = Place & {
  label: string | null
  text: string
  ocr: OcrLine[]
  entries: Entry[]
}

export async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch('/api/' + path, {
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(15000)]) : AbortSignal.timeout(15000),
  })
  if (!res.ok)
    throw new Error((await res.json().catch(() => null))?.error || 'データを取得できませんでした。')
  return res.json()
}
export function errorMessage(error: unknown) {
  if (error instanceof TypeError) return 'サーバーに接続できません。接続を確認してください。'
  if (error instanceof DOMException) return '応答に時間がかかっています。もう一度お試しください。'
  return error instanceof Error ? error.message : '読み込みに失敗しました。'
}
export function readerLink(item: Hit | Place) {
  const query = new URLSearchParams(params)
  query.delete('wid')
  if ('work' in item && item.work) query.set('wid', String(item.work.wid))
  query.set('from', view)
  query.set('view', 'read')
  query.set('v', String(item.volume))
  query.set('p', String(item.page))
  if ('lineId' in item && item.lineId) query.set('line', String(item.lineId))
  if ('entryId' in item && item.entryId) query.set('entry', String(item.entryId))
  return '/?' + query
}
export function returnLink() {
  const query = new URLSearchParams(params)
  const from = query.get('from')
  if (from !== 'search' && from !== 'saved') return '/'
  query.set('view', from)
  for (const key of ['from', 'v', 'p', 'line', 'entry', 'wid']) query.delete(key)
  return '/?' + query
}
