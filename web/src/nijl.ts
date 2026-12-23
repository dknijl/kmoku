import { keyword, params, scope, type Hit, type Results } from './data'
import verified from './work-links.json'

export type Book = {
  bid: number
  place: string
  description: string
  source?: string
  rank?: '有力候補' | '候補'
}
export type Work = {
  wid: number
  title: string
  volume: number | null
  page: number | null
  reading: string
  author: string
  location: string | null
  extent: string | null
  year: string | null
  auto: boolean
  band?: number
  line?: number
  heading?: string
  matches: Book[]
  other: number
}
type Works = Record<number, Work>
type Ref = [number, string]
type SearchRow = [number, string, string, string, string, number | null, string]
const checked: Record<number, { title: string; wid: number; workTitle: string }> = verified
const root = '/assets/nijl/'
const cache = new Map<string, Promise<unknown>>()
export const available = import.meta.env.VITE_HAS_NIJL === '1'
export const allWorks = available && !['full', 'ocr'].includes(scope) && params.get('all') === '1'

async function load<T>(name: string): Promise<T> {
  const response = await fetch(root + name + '.json.gz', { signal: AbortSignal.timeout(20000) })
  if (!response.ok || !response.body) throw new Error('国書DBのリンクを取得できませんでした。')
  const stream = response.body.pipeThrough(new DecompressionStream('gzip'))
  return new Response(stream).json()
}

function part<T>(name: string): Promise<T> {
  let pending = cache.get(name)
  if (!pending) {
    pending = load<T>(name).catch((e) => {
      cache.delete(name)
      throw e
    })
    cache.set(name, pending)
    if (cache.size > 64) cache.delete(cache.keys().next().value!)
  }
  return pending as Promise<T>
}

export function checkedLink(id: number, title: string) {
  const row = checked[id]
  return row?.title === title ? row : null
}

export async function checkedWork(id: number, wid: number) {
  const work = (await part<Works>('verified'))[id]
  return work?.wid === wid ? work : null
}

export async function related(wid: number) {
  return (await part<Record<number, Book[]>>('b' + Math.floor(wid / 10000)))[wid] || []
}

export async function pageWorks(volume: number, page: number) {
  if (!available) return []
  const rows = await part<Works>('p' + volume + '-' + Math.floor(page / 8))
  return Object.values(rows)
    .filter((w) => w.volume === volume && w.page === page)
    .sort((a, b) => (a.band ?? 0) - (b.band ?? 0) || (a.line ?? 0) - (b.line ?? 0))
}

function fold(text: string) {
  return text.normalize('NFKC').replace(/[\s/]/g, '')
}

const q = normalizedTitle(keyword)
async function lookup([wid, key]: Ref) {
  const row = (await part<Works>(key))[wid]
  if (!row) throw new Error('著作のリンクを取得できませんでした。')
  return row
}

// Exact title hits also appear above text results where the text can be a passing mention.
export async function exactWorks() {
  if (!available || !q) return []
  const code =
    Array.from(q)
      .slice(0, 2)
      .reduce((n, s) => n + s.codePointAt(0)!, 0) % 256
  const rows = await part<[string, number, string][]>('t' + code)
  const hits = rows.filter((row) => row[0] === q)
  return Promise.all(hits.slice(0, 5).map(([, id, key]) => lookup([id, key])))
}

function normalizedTitle(text: string) {
  return fold(text)
    .replaceAll('脣', '唇')
    .replaceAll('國', '国')
    .replaceAll('總', '総')
    .replaceAll('錄', '録')
}
export function mentioned(works: Work[], text: string, band?: number, reader = false) {
  if (!band && !q) return []
  const normalized = normalizedTitle(text)
  return works.filter((w) => {
    if (band && w.band && band !== w.band) return false
    return [w.title, w.heading].some((s) => {
      if (!s) return false
      const title = normalizedTitle(s)
      return (
        title &&
        (title.length > 1 || title === q) &&
        normalized.includes(title) &&
        (reader || !q || title.includes(q) || q.includes(title))
      )
    })
  })
}

// Fetch one search segment at a time per lane. Results stay in catalog order.
export async function searchWorks(): Promise<Results> {
  const res = await fetch(root + 'index.json', { signal: AbortSignal.timeout(15000) })
  if (!res.ok) throw new Error('著作索引を読み込めませんでした。')
  const { chunks, total } = await res.json()
  const volume = Number(params.get('volume'))
  const start = (Number(params.get('page') || 1) - 1) * 20
  if (!Number.isSafeInteger(start) || start < 0 || !Number.isInteger(volume) || volume < 0 || volume > 9)
    throw new Error('巻・ページの指定を確認してください。')
  const plain = !volume && !q
  const matches: Ref[] = []
  let count = 0
  const first = plain ? Math.floor(start / 20000) : 0
  const end = plain ? Math.min(first + 1, chunks) : chunks
  for (let i = first; i < end; i += 3) {
    const blocks = await Promise.all(
      Array.from({ length: Math.min(3, end - i) }, (_, j) => load<SearchRow[]>('search' + (i + j))),
    )
    for (const block of blocks) {
      if (plain) {
        for (const row of block.slice(start % 20000, (start % 20000) + 20))
          matches.push([row[0], row[6]])
        break
      }
      for (const [wid, title, reading, author, aliases, v, key] of block) {
        if (volume && volume !== v) continue
        const fields =
          scope === 'author'
            ? [author]
            : scope === 'reading'
              ? [reading]
              : scope === 'title'
                ? [title, aliases]
                : [title, aliases, author, reading]
        if (
          !q ||
          (scope === 'catalog' && String(wid) === q) ||
          fields.some((f) => f && (f.includes(q) || normalizedTitle(f).includes(q)))
        ) {
          if (count >= start && count < start + 20) matches.push([wid, key])
          count++
        }
      }
    }
  }
  const rows = await Promise.all(matches.map(lookup))
  const items: Hit[] = rows.map((work) => ({
    volume: work.volume || 0,
    page: work.page || 0,
    label: null,
    title: work.title,
    author: work.author,
    reading: work.reading,
    excerpt: work.location || '',
    work,
  }))
  return { items, total: plain ? total : count }
}
