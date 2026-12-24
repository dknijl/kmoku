import sceneUrl from './fuji-edo.world?url'

export type Pose = [number, number, number]
export const clamp = (x: number) => Math.max(0, Math.min(1, x))
export function ease(start: number, end: number, p: number) {
  const x = clamp((p - start) / (end - start))
  return x * x * (3 - 2 * x)
}
export function between(a: Pose, b: Pose, t: number): Pose {
  const turn = ((b[0] - a[0]) % 360 + 540) % 360 - 180
  return [a[0] + turn * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
}

// The local +Y axis looks west. Bearings in the controls are clockwise from north.
export const fujiYaw = -19.7096727
export const peakView: Pose = [fujiYaw, .84, 6.2]
export const precinct: Pose = [90, 5, .94]

export function journey(p: number, aspect: number, reduced: boolean): Pose {
  const portrait = aspect < 1
  const west: Pose = [fujiYaw, -1.38, portrait ? 2.85 : 2.15]
  const edo: Pose = [180, -3.8, portrait ? .87 : Math.max(.86, Math.min(1.17, 2.98 / aspect))]
  if (reduced) return p < .72 ? west : edo
  if (p <= .39) return between(west, peakView, ease(.255, .385, p))
  if (p <= .54) return between(peakView, west, ease(.404, .54, p))
  // The northern route passes the shrine court, instead of taking the
  // mathematically shorter turn through the south of the hill.
  const turn = ease(.54, .99, p)
  const yaw = fujiYaw + (180 - fujiYaw) * turn
  const court = Math.exp(-(((yaw - 90) / 29) ** 2))
  const wide = ease(.54, .65, p)
  const finish = ease(.85, .99, p)
  const zoom = west[2] + (.94 - west[2]) * wide + (edo[2] - .94) * finish
  return [yaw, west[1] + (edo[1] - west[1]) * turn + court * 8, zoom]
}

export async function loadWorld(canvas: HTMLCanvasElement, art: HTMLImageElement, signal: AbortSignal) {
  const [{ createWorld }, data] = await Promise.all([
    import('./engine.js'),
    fetch(sceneUrl, { signal }).then(r => {
      if (!r.ok) throw Error('風景を取得できませんでした。')
      return r.arrayBuffer()
    }),
  ])
  signal.throwIfAborted()
  return createWorld(canvas, art, data)
}
