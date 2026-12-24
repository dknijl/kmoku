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

// fuji-air.webp is a 2560 × 1280 render of this exact camera. Follow the
// CSS cover crop with an off-axis projection until the live scene takes over.
const aerial: Pose = [-24.07610005, -1.2, 7]
const altitude = 165
export const handoff = .012
export function opening(p: number, width: number, height: number, heroY: number, heroH: number) {
  const reveal = 1 - (1 - clamp(p / .19)) ** 2
  const top = heroY * (1 - reveal)
  const bottom = Math.max(0, height - heroY - heroH) * (1 - reveal)
  const aperture = height - top - bottom
  const mobile = width <= 720
  const minWidth = mobile ? heroH * 2.9 : width
  const w = Math.max(minWidth, 2 * aperture)
  const x = (width - w) * .87
  const y = top + (aperture - w / 2) * (mobile ? .79 : .56)
  const t = ease(.025, .245, p)
  const lift = altitude * (1 - t)
  const shiftY = (y + w / 4 - height / 2) * (1 - t)
  const pose = between(aerial, journey(0, width / height, false), t)
  // Follow the changing elevation of the summit on the outer ridge (r=3770).
  pose[1] += (t - t ** 3) * Math.atan(altitude / 3770) * 180 / Math.PI
  const framing = Math.min(w, Math.max(minWidth, 2 * (heroH + .25 * (height - heroH))))
  const cameraWidth = Math.max(width, height * 1.28)
  pose[2] += (framing / cameraWidth - 1) * aerial[2] * (1 - t)
  // Keep the summit at 87% of the opening as the field of view widens.
  const shiftX = (.87 - .5) * (width - cameraWidth * pose[2] / aerial[2]) * (1 - t)
  return {top, bottom, w, x, y, pose, lift, shiftX, shiftY}
}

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

export async function loadWorld(canvas: HTMLCanvasElement, signal: AbortSignal) {
  const art = new Image()
  art.src = '/landscape.webp'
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
