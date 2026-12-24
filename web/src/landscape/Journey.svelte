<script lang="ts">
  import { onMount } from 'svelte'
  import poster from './fuji-air.webp'
  import notes from './atago.html?raw'
  import './atago.css'
  import { ArrowUp, ChevronLeft, ChevronRight, RotateCw, Pause, Minus, Plus } from '@lucide/svelte'
  import { clamp, ease, between, journey, opening, handoff, peakView, precinct, loadWorld, type Pose } from './journey'

  let { page, space }: {page: HTMLElement, space: HTMLElement} = $props()
  let scene: HTMLDivElement
  let art: HTMLImageElement
  let canvas: HTMLCanvasElement
  let dock: HTMLDivElement
  let history: HTMLDialogElement
  let heading = $state(0)
  let ready = $state(false)
  let failed = $state(false)
  let playing = $state(false)
  let camera: Pose = [0, 0, 1]
  let zoom = $state(1)
  let moveTo: (pose: Pose) => void
  let back: () => void
  let toggleSpin: () => void

  let enterTour: () => void
  let showShelf: () => void
  export function startTour() { enterTour() }
  export function browseVolumes() { showShelf() }

  onMount(() => {
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    const banner = page.querySelector<HTMLElement>('.hero')!
    const enter = page.querySelector<HTMLButtonElement>('.enter-world')!
    const surface = page.querySelector<HTMLElement>('.catalog')!
    const controller = new AbortController()
    const options = {signal: controller.signal}
    let width = 0, height = 0, start = 0, span = 1, heroY = 0, heroH = 0
    let browsing = false
    let position = 0, target = 0, frame = 0, prev = 0, focal = 0
    let world: Awaited<ReturnType<typeof loadWorld>> | undefined
    let loading = false, interactive = false, manual = false
    let animation: {time: number, from: Pose, to: Pose, duration: number} | null = null
    const pointers = new Map<number, PointerEvent>()
    let resume: {at: number, pose: Pose} | null = null
    function current(first: ReturnType<typeof opening>) {
      const pose = position < .245 && !motion.matches
        ? first.pose : journey(position, width / height, motion.matches)
      if (!resume || motion.matches) return pose
      const progress = ease(0, Math.min(.22, resume.at - .025), Math.abs(position - resume.at))
      if (progress === 1) { resume = null; return pose }
      return between(resume.pose, pose, progress)
    }
    const schedule = () => { if (!frame) frame = requestAnimationFrame(update) }
    async function prepare() {
      if (loading || failed || world) return
      loading = true
      try {
        const result = await loadWorld(canvas, controller.signal)
        if (controller.signal.aborted) { result.dispose(); return }
        const first = opening(position, width, height, heroY - start, heroH)
        result.render(...current(first), first.lift, first.shiftX, first.shiftY)
        world = result
        ready = true
        schedule()
      } catch (error) {
        if (!controller.signal.aborted) {
          failed = true
          console.warn('3D 風景を表示できません。', error)
          schedule()
        }
      }
    }

    function measure() {
      width = scene.clientWidth
      height = scene.clientHeight
      heroH = banner.clientHeight
      heroY = banner.getBoundingClientRect().top - page.getBoundingClientRect().top
      page.classList.toggle('has-overflow', page.offsetHeight > height)
      setRange()
      scroll()
    }

    function setRange() {
      // Only an explicit request to browse the volumes scrolls the catalogue.
      const overflow = Math.max(0, page.offsetHeight - height)
      start = browsing ? overflow : 0
      span = Math.max(1, space.offsetHeight + overflow - start)
      page.style.top = -start + 'px'
    }

    function scroll() {
      if (browsing && window.scrollY <= 0) {
        browsing = false
        setRange()
      }
      const next = clamp((window.scrollY - start) / span)
      if (next > 0) void prepare()
      if (next !== target) {
        if (manual) resume = {at:position, pose:[...camera]}
        manual = false
        animation = null
        playing = false
      }
      target = next
      schedule()
    }

    function expand(p: number) {
      const progress = motion.matches ? Number(p > .12) : p
      const first = opening(progress, width, height, heroY - start, heroH)
      const {top, bottom, x, y, w} = first
      const fold = ease(0, .07, progress)
      const cross = ready ? ease(handoff, .025, progress) : 0
      scene.style.clipPath = 'inset(' + top + 'px 0 ' + bottom + 'px)'
      art.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0) scale(' + w / 2560 + ')'
      art.style.opacity = String(1 - cross)
      canvas.style.opacity = ready ? '1' : '0'
      scene.style.setProperty('--show', String(ease(.19, .245, progress)))
      scene.style.setProperty('--edge', bottom + 'px')
      scene.style.setProperty('--veil', String(1 - fold))
      page.style.setProperty('--fade', String(1 - fold))
      page.style.setProperty('--header-shift', (top - heroY + start) + 'px')
      const drop = height - bottom - (heroY - start + heroH)
      page.style.setProperty('--drop', (motion.matches ? 0 : drop) + 'px')
      page.style.setProperty('--lift', (motion.matches ? 0 : -fold * 67) + 'px')
      scene.hidden = progress === 0
      page.classList.toggle('unfold', p > 0)
      surface.inert = progress >= .07
      interactive = progress >= .245 && ready
      dock.inert = progress <= .19
      canvas.style.pointerEvents = interactive ? 'auto' : 'none'
      return first
    }
    function update(now: number) {
      frame = 0
      const delta = Math.min(50, now - prev)
      prev = now
      // Keep the first frame on screen until the WebGL scene is ready.
      const goal = ready || failed ? target : Math.min(target, handoff)
      const remaining = goal - position
      if (motion.matches || Math.abs(remaining) < .00025) position = goal
      else position += Math.sign(remaining) * Math.min(delta / 1260, Math.abs(remaining) * (1 - Math.exp(-delta / 83)))
      const first = expand(position)
      if (!manual) camera = current(first)
      if (animation) {
        const t = clamp((now - animation.time) / animation.duration)
        camera = between(animation.from, animation.to, ease(0, 1, t))
        if (t === 1) animation = null
      }
      if (playing) camera[0] += delta * .009
      if (world && position > handoff) {
        focal = world.render(...camera, first.lift, first.shiftX, first.shiftY)
        heading = (Math.round(camera[0] + 270) % 360 + 360) % 360
        zoom = camera[2]
      }
      if (position !== goal || playing || animation) schedule()
    }
    moveTo = pose => {
      resume = null
      manual = true
      playing = false
      const angle = Math.abs(between(camera, pose, 1)[0] - camera[0])
      animation = {time: performance.now(), from: [...camera], to: pose, duration: motion.matches ? 1 : 340 + angle * 6}
      schedule()
    }
    toggleSpin = () => {
      manual = true
      animation = null
      playing = !playing
      schedule()
    }
    function allowBrowsing() {
      browsing = true
      setRange()
    }
    showShelf = () => {
      allowBrowsing()
      window.scrollTo({top: Math.min(start, heroY + heroH), behavior: motion.matches ? 'instant' : 'smooth'})
    }
    surface.addEventListener('focusin', e => {
      if (e.target instanceof Element && e.target.closest('.shelf, footer')) allowBrowsing()
    }, options)
    enterTour = () => {
      void prepare()
      window.scrollTo({top: start + span * .25, behavior: motion.matches ? 'instant' : 'smooth'})
    }
    back = () => {
      window.scrollTo({top: 0, behavior: motion.matches ? 'instant' : 'smooth'})
    }
    function drag(e: PointerEvent) {
      const old = pointers.get(e.pointerId)
      if (!old || !interactive) return
      manual = true
      playing = false
      animation = null
      const other = Array.from(pointers.values()).find(p => p.pointerId !== e.pointerId)
      if (other) {
        const dist = (p: PointerEvent) => Math.hypot(p.x - other.x, p.y - other.y)
        camera[2] = Math.max(.66, Math.min(8, camera[2] * dist(e) / Math.max(1, dist(old))))
      } else {
        const deg = 180 / Math.PI / focal
        camera[0] += (old.x - e.x) * deg
        camera[1] = Math.max(-32, Math.min(25, camera[1] + (e.y - old.y) * deg))
      }
      pointers.set(e.pointerId,e)
      schedule()
    }
    canvas.addEventListener('pointerdown', e => {
      canvas.setPointerCapture(e.pointerId)
      pointers.set(e.pointerId,e)
    },options)
    canvas.addEventListener('pointermove', drag, options)
    canvas.addEventListener('lostpointercapture', e => pointers.delete(e.pointerId), options)
    window.addEventListener('keydown', e => {
      if (e.metaKey || e.altKey || e.ctrlKey || !interactive || document.querySelector('dialog[open]')) return
      if (e.key === 'Escape') back()
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        moveTo([camera[0] + (e.key === 'ArrowRight' ? 18 : -18),camera[1],camera[2]])
      }
    }, options)
    window.addEventListener('scroll', scroll, {...options,passive:true})
    motion.addEventListener('change', measure, options)
    enter.addEventListener('pointerenter', prepare, options)
    enter.addEventListener('focus', prepare, options)
    const observer = new ResizeObserver(measure)
    for (const el of [page,scene,space]) observer.observe(el)
    measure()
    position = Math.min(target, handoff)
    return () => {
      cancelAnimationFrame(frame)
      controller.abort()
      observer.disconnect()
      world?.dispose()
    }
  })
</script>

<div class="world" bind:this={scene} hidden>
  <canvas bind:this={canvas} aria-label="丘の上から見渡す富士と江戸"></canvas>
  <img bind:this={art} src={poster} alt="" width="2560" height="1280" />
  {#if !ready && !failed}
    <p class="loading pending" role="status">風景を読み込んでいます…</p>
  {/if}
  <div class="dock" bind:this={dock} inert>
    <button class="return" onclick={() => back()}><ArrowUp size={16}/>検索に戻る</button>
    {#if ready}
      <div class="caption"><span>{heading >= 231 && heading <= 280 ? '富士遠望' : heading >= 320 || heading < 40 ? '愛宕権現' : heading >= 47 && heading <= 132 ? '愛宕下' : '愛宕山'}</span><small>幕末</small></div>
      <button class="sources" onclick={() => {playing = false; history.showModal()}}>
        史料と復元範囲
      </button>
      <div class="controls" role="group" aria-label="風景を見回す">
        <button aria-label="左を見る" onclick={() => moveTo([camera[0]-30,camera[1],zoom])}><ChevronLeft/></button>
        <button onclick={() => moveTo([...peakView])}>富士</button>
        <button onclick={() => moveTo([...precinct])}>境内</button>
        <button class="turn" aria-pressed={playing} aria-label={playing?'回転を止める':'自動回転'} onclick={() => toggleSpin()}>
          {#if playing}<Pause size={17}/>{:else}<RotateCw size={17}/>{/if}
          <span>{String(heading).padStart(3,'0')}°</span>
        </button>
        <button onclick={() => moveTo(journey(1,scene.clientWidth/scene.clientHeight,false))}>江戸</button>
        <button aria-label="右を見る" onclick={() => moveTo([camera[0]+30,camera[1],zoom])}><ChevronRight/></button>
        <button aria-label="縮小" disabled={zoom<=.66} onclick={() => moveTo([camera[0],camera[1],Math.max(.66,zoom/1.25)])}><Minus size={16}/></button>
        <button aria-label="拡大" disabled={zoom>=8} onclick={() => moveTo([camera[0],camera[1],Math.min(8,zoom*1.25)])}><Plus size={16}/></button>
      </div>
    {:else if failed}
      <p class="loading" role="status">3D 表示を利用できないため、上空からの静止画を表示しています。</p>
    {/if}
  </div>
</div>

<dialog bind:this={history} class="atago" aria-labelledby="atago-title">
  <form method="dialog"><button aria-label="閉じる">×</button></form>
  {@html notes}
</dialog>

<style>
  .world { position:fixed; inset:0; z-index:2; background: #fceacb url(/grain.svg); pointer-events:none; overflow:hidden }
  .world[hidden] {display:block;visibility:hidden}
  .world:after {content:"";position:absolute;inset:0;background:var(--wash);opacity:var(--veil);pointer-events:none}
  .world img,canvas {position:absolute; inset:0; display:block}
  .world img {transform-origin:0 0; max-width:none}
  .world:before {content:"";position:absolute;inset:0;background:#fceacbf7}
  canvas {width:100%; height:100%; cursor:grab; touch-action:pan-y}
  canvas:active {cursor:grabbing}
  .dock {position:absolute; inset:0; opacity:var(--show,0); color:var(--ink); pointer-events:none}
  .return,.controls,.loading {position:absolute; display:flex; align-items:center; background:#fff9e9e8; border:1px solid #84643d44; box-shadow:0 4px 18px #3a28151a; border-radius:30px; pointer-events:auto; backdrop-filter:blur(14px)}
  .return {top:max(22px,env(safe-area-inset-top)); left:3%; gap:7px; padding:9px 17px; font-size:13px}
  .caption {position:absolute; right:3%; top:26px; writing-mode: vertical-rl; font:600 24px/1.45 var(--serif); letter-spacing:.18em; text-shadow:0 0 8px #fff8e4,0 0 4px #fff8e4}
  .caption small {font-size:11px; color:var(--red); border:1px solid; padding:5px 1px; letter-spacing:.12em; border-radius:2px; align-self:start; margin:3px 4px; background:#fff3dc}
  .sources {position:absolute;right:3%;bottom:35px;background:#fff9e9ea;color:var(--ink);font:13px var(--serif);padding:10px 15px;border-radius:24px;letter-spacing:.06em;pointer-events:auto;border:1px solid #84643d44}
  .sources:hover {color:var(--red)}
  @media(max-width:820px){.sources{bottom:100px; font-size:11px}}
  .controls,.loading {bottom:max(28px,env(safe-area-inset-bottom)); left:50%; transform:translateX(-50%); padding:5px 9px; white-space:nowrap}
  .controls button {height:40px; min-width:40px; display:flex; justify-content:center; align-items:center; gap:5px; font:600 15px var(--serif)}
  .controls .turn {font:13px system-ui; font-variant-numeric:tabular-nums; padding:0 13px; margin:0 6px; border-inline:1px solid var(--line); height:24px; color:var(--red)}
  .loading {font-size:13px; padding:10px 20px; white-space:normal; width:max-content;max-width:90%}
  .loading.pending {bottom:calc(var(--edge) + 12px);pointer-events:none;opacity:0}
  .world:not([hidden]) .pending {transition:opacity .2s .45s;opacity:1}
  @media(max-width:460px){ .controls button{min-width:clamp(30px,9vw,36px);font-size:14px}.controls .turn{margin:0;padding:0 8px}.caption{font-size:19px}.return{font-size:12px} }

</style>
