import assert from 'node:assert/strict'
import test from 'node:test'
import { matchBoxes, matchOcrLines } from '../src/pdfHighlights.ts'

const canvas = { width: 1000, height: 1500, getContext: () => null }

test('縦書きの一部だけを強調し、選択した行と座標のない行を区別する', () => {
  const lines = [
    { lineId: 1, text: '続源氏 物語鈔外', box: [0.75, 0, 0.875, 1] },
    { lineId: 2, text: '源氏物語' },
    { lineId: 3, text: '平家物語', box: [0.25, 0, 0.375, 0.5] },
    { lineId: 4, text: '首書源氏物語聞書', box: [0, 0.5, 0.125, 1] },
  ]
  assert.deepEqual(matchOcrLines(lines, '源氏　物語', 4, canvas), [
    { left: 0.75, top: 0.125, width: 0.125, height: 0.625, selected: false, exact: false },
    { left: 0, top: 0.625, width: 0.125, height: 0.25, selected: true, exact: false },
  ])
  assert.deepEqual(matchOcrLines(lines, '', 4, canvas), [])
  assert.deepEqual(matchOcrLines(lines, '該当なし', 4, canvas), [])
})

test('横書きで同じ語が複数あっても、元の字数で位置を計算する', () => {
  const lines = [{ lineId: 1, text: '𠮷㍻　平成㍻がＡ', box: [0, 0.5, 1, 0.625] }]
  const hits = matchOcrLines(lines, '平成', 1, canvas)
  assert.deepEqual(hits.map(h => [h.left, h.width]), [[0.125, 0.125], [0.375, 0.25], [0.625, 0.125]])
  assert.equal(matchOcrLines(lines, 'がa', 1, canvas)[0].left, 0.75)
})

test('同じ位置のPDFの一致箇所を優先し、別の箇所では推定する', () => {
  const lines = [{ lineId: 1, text: '甲乙甲乙', box: [0, 0, 0.125, 1] }]
  const exact = { left: 0, top: 0.53, width: 0.12, height: 0.46 }
  const hits = matchOcrLines(lines, '甲乙', 1, canvas, [exact])
  assert.deepEqual(hits[0], { left: 0, top: 0, width: 0.125, height: 0.5, selected: true, exact: false })
  assert.deepEqual(hits[1], { ...exact, selected: true, exact: true })
})

test('行内の空白を詰め、文字の途中にある末尾を字間まで延ばす', () => {
  const ctx = {
    getImageData(x, y, width, height) {
      const data = new Uint8ClampedArray(width * height * 4).fill(255)
      for (let i = 0; i < height; i++) {
        if (y + i >= 26 && y + i <= 62) data[4 * i * width] = 0
      }
      return { data, width, height }
    },
  }
  const lines = [{ lineId: 1, text: '甲乙丙丁戊', box: [0, 0, 0.1, 1] }]
  const page = { width: 100, height: 100, getContext: () => ctx }
  const [hit] = matchOcrLines(lines, '乙丙', 1, page)
  assert.equal(hit.top, 0.25)
  assert.equal(hit.height, 0.39)
})

const styles = { body: { ascent: 0.8 } }
function item(str, x, y, dir = 'ltr') {
  return {
    str, dir, fontName: 'body', transform: [10, 0, 0, 10, x, y],
    width: dir === 'ttb' ? 10 : 10 * Array.from(str).length,
    height: dir === 'ttb' ? 10 * Array.from(str).length : 10,
  }
}

test('縦書きの一部と、複数の文字列に分かれた同じ語を強調する', () => {
  const items = [
    item('←源氏物語釈', 100, 200, 'ttb'),
    item('源', 80, 180), item(' ', 80, 175), item('氏', 80, 170),
    item('物語', 85, 168, 'ttb'),
  ]
  assert.deepEqual(matchBoxes({ items, styles }, '源氏　物語'), [
    [190, 180, 170, 160].map(y => ({ x: 95, y, width: 10, height: 10 })),
    [188, 178, 168, 158].map(y => ({ x: 80, y, width: 10, height: 10 })),
  ])
})

test('正規化で文字数が変わっても横書きの位置と幅を保つ', () => {
  const items = [item('𠮷㍻Ａ', 10, 20)]
  assert.deepEqual(matchBoxes({ items, styles }, '平成a'), [[
    { x: 20, y: 28, width: 10, height: 10 },
    { x: 30, y: 28, width: 10, height: 10 },
  ]])
  assert.deepEqual(matchBoxes({ items, styles }, '　'), [])
  assert.deepEqual(matchBoxes({ items, styles }, '平家'), [])
})
