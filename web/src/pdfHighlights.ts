import type { PageViewport } from 'pdfjs-dist'
import type { TextContent } from 'pdfjs-dist/types/src/display/api'
import type { OcrLine } from './data'

type Box = { x: number; y: number; width: number; height: number }
export type PageRect = { left: number; top: number; width: number; height: number }

function normalize(text: string) {
  return text.normalize('NFKC').replace(/\s/g, '').toLowerCase()
}

// Keep offsets in the original print even when spaces disappear or a single
// character such as ㍻ expands to several searchable characters.
function findMatches<T>(glyphs: { char: string; value: T }[], query: string) {
  const offsets: T[] = []
  let text = ''
  for (const { char, value } of glyphs) {
    const normalized = normalize(char)
    text += normalized
    for (let j = 0; j < normalized.length; j++) offsets.push(value)
  }
  const matches: T[][] = []
  if (!query) return matches
  for (let start = text.indexOf(query); start !== -1; start = text.indexOf(query, start + 1)) {
    matches.push([...new Set(offsets.slice(start, start + query.length))])
  }
  return matches
}

const graphemes = new Intl.Segmenter('ja', { granularity: 'grapheme' })

// A proportional cut may fall inside a character or a wide gap. Look only
// within the adjacent half-character for a clear row (column for horizontal).
function fitToInk(
  canvas: HTMLCanvasElement,
  rect: PageRect,
  vertical: boolean,
  count: number,
) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return rect
  const size = vertical ? canvas.height : canvas.width
  const start = Math.round((vertical ? rect.top : rect.left) * size)
  const length = Math.round((vertical ? rect.height : rect.width) * size)
  const pitch = length / count
  if (pitch < 5) return rect
  const radius = Math.ceil(pitch / 2)
  const { data, width, height } = ctx.getImageData(
    vertical ? Math.round(rect.left * canvas.width) : start - radius,
    vertical ? start - radius : Math.round(rect.top * canvas.height),
    vertical ? Math.ceil(rect.width * canvas.width) : length + 2 * radius,
    vertical ? length + 2 * radius : Math.ceil(rect.height * canvas.height),
  )
  const ink = new Uint8Array(vertical ? height : width)
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (data[4 * (y * width + x)] < 160) ink[vertical ? y : x] = 1
    }
  }
  function edge(index: number, inward: number) {
    if (!ink[index]) {
      for (let i = 1; i < pitch; i++) {
        if (ink[index + i * inward]) return (i - 1) * inward
      }
    } else {
      for (let i = 1; i <= radius; i++) {
        if (!ink[index - i * inward]) return -i * inward
        if (!ink[index + i * inward]) return i * inward
      }
    }
    return 0
  }
  const a = edge(radius, 1)
  const b = edge(radius + length - 1, -1)
  if (length + b - a < pitch / 2) return rect
  return vertical
    ? { ...rect, top: (start + a) / size, height: (length + b - a) / size }
    : { ...rect, left: (start + a) / size, width: (length + b - a) / size }
}

export function matchOcrLines(
  lines: OcrLine[],
  keyword: string,
  lineId: number,
  canvas: HTMLCanvasElement,
  pdfMatches: PageRect[] = [],
) {
  const query = normalize(keyword)
  const matches: (PageRect & { selected: boolean; exact: boolean })[] = []
  if (!query) return matches
  for (const line of lines) {
    if (!line.box || !normalize(line.text).includes(query)) continue
    const [left, top, right, bottom] = line.box
    const width = right - left
    const height = bottom - top
    const vertical = height * canvas.height > width * canvas.width
    const chars = Array.from(graphemes.segment(line.text.trim()), ({ segment }, i) => ({
      char: segment, value: i,
    }))
    for (const indexes of findMatches(chars, query)) {
      const start = indexes[0] / chars.length
      const end = (indexes[indexes.length - 1] + 1) / chars.length
      const estimate = vertical
        ? { left, top: top + height * start, width, height: height * (end - start) }
        : { left: left + width * start, top, width: width * (end - start), height }

      // Prefer a PDF hit at this location. Do not paint a shifted second copy.
      const exact = pdfMatches.find((hit) => {
        const x = hit.left + hit.width / 2
        const y = hit.top + hit.height / 2
        return x >= estimate.left && x <= estimate.left + estimate.width &&
          y >= estimate.top && y <= estimate.top + estimate.height
      })
      const count = indexes[indexes.length - 1] - indexes[0] + 1
      const rect = exact ?? fitToInk(canvas, estimate, vertical, count)
      matches.push({ ...rect, selected: line.lineId === lineId, exact: !!exact })
    }
  }
  return matches
}

export function matchBoxes(content: TextContent, keyword: string) {
  // PDF.js can split a vertical column into individual horizontal text items.
  const glyphs = []
  for (const item of content.items) {
    if (!('str' in item) || !item.str.trim()) continue
    const chars = Array.from(item.str)
    const vertical = item.dir === 'ttb'
    const width = vertical ? item.width : item.width / chars.length
    const height = vertical ? item.height / chars.length : item.height
    const [, , , , x, y] = item.transform
    const ascent = content.styles[item.fontName]?.ascent ?? 0.88
    for (const [i, char] of chars.entries()) {
      // Vertical origins are top-center, horizontal origins are on the baseline.
      const box = {
        x: vertical ? x - width / 2 : x + i * width,
        y: vertical ? y - i * height : y + ascent * height,
        width,
        height,
      }
      glyphs.push({ char, value: box })
    }
  }
  return findMatches(glyphs, normalize(keyword))
}

export function highlightPdf(canvas: HTMLCanvasElement, viewport: PageViewport, matches: Box[][]) {
  const ctx = canvas.getContext('2d')
  if (!ctx || !matches.length) return []
  const path = new Path2D()
  const bounds = matches.map((boxes) => {
    let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity
    for (const { x, y, width, height } of boxes) {
      const pad = Math.min(width, height) * 0.15
      const [x0, y0] = viewport.convertToViewportPoint(x - pad, y + pad)
      const [x1, y1] = viewport.convertToViewportPoint(x + width + pad, y - height - pad)
      path.rect(x0, y0, x1 - x0, y1 - y0)
      left = Math.min(left, x0)
      top = Math.min(top, y0)
      right = Math.max(right, x1)
      bottom = Math.max(bottom, y1)
    }
    return {
      left: left / viewport.width,
      top: top / viewport.height,
      width: (right - left) / viewport.width,
      height: (bottom - top) / viewport.height,
    }
  })
  ctx.save()
  ctx.globalCompositeOperation = 'multiply'
  ctx.fillStyle = '#ffcf46'
  ctx.fill(path)
  ctx.restore()
  return bounds
}
