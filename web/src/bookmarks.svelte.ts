import type { Place } from './data'
const key = 'kokusho.bookmarks'
function load(): Place[] {
  try {
    const items = JSON.parse(localStorage.getItem(key) || '[]')
    return items.filter(
      (p: Place) =>
        Number.isInteger(p.volume) &&
        Number.isInteger(p.page) &&
        p.volume > 0 &&
        p.volume <= 9 &&
        p.page > 0,
    )
  } catch {
    return []
  }
}
export const saved = $state({ items: load(), error: '' })
export function has(place: Place) {
  return saved.items.some((item) => item.volume === place.volume && item.page === place.page)
}
export function toggle({ volume, page }: Place) {
  const items = has({ volume, page })
    ? saved.items.filter((item) => item.volume !== volume || item.page !== page)
    : [{ volume, page }, ...saved.items]
  try {
    localStorage.setItem(key, JSON.stringify(items))
    saved.items = items
    saved.error = ''
  } catch {
    saved.error = 'しおりを保存できません。ブラウザのストレージ設定を確認してください。'
  }
}
