<script lang="ts">
  import { onDestroy } from 'svelte'
  import type { PDFDocumentLoadingTask, RenderTask } from 'pdfjs-dist'
  import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
  import { keyword, params, scope, type OcrLine } from './data'
  import { highlightPdf, matchBoxes, matchOcrLines, type PageRect } from './pdfHighlights'
  let { volume, page, zoom, ocr }: {
    volume: number
    page: number
    zoom: number
    ocr: OcrLine[]
  } = $props()
  let scan: HTMLDivElement
  let sheet: HTMLDivElement
  let canvas!: HTMLCanvasElement
  let pdfMatches = $state.raw<PageRect[]>([])
  const lineId = Number(params.get('line'))
  let loading = $state(true)
  let failed = $state(false)
  let ocrMatches = $derived(
    !loading && !failed && (scope === 'ocr' || !pdfMatches.length)
      ? matchOcrLines(ocr, keyword, lineId, canvas, pdfMatches)
      : [],
  )
  let retry = $state(0)
  let doc: PDFDocumentLoadingTask | undefined
  let destroyed = false
  onDestroy(() => {
    destroyed = true
    void doc?.destroy()
  })

  async function open() {
    const pdf = await import('pdfjs-dist')
    if (destroyed) return
    pdf.GlobalWorkerOptions.workerSrc = worker
    doc ??= pdf.getDocument({
      url: '/api/volumes/' + volume + '/pdf',
      disableAutoFetch: true,
      disableStream: true,
      rangeChunkSize: 262144,
      wasmUrl: import.meta.env.DEV ? '/node_modules/pdfjs-dist/wasm/' : '/wasm/',
      cMapUrl: import.meta.env.DEV ? '/node_modules/pdfjs-dist/cmaps/' : '/cmaps/',
      cMapPacked: true,
      useSystemFonts: false,
      stopAtErrors: true,
    })
    return doc.promise
  }
  $effect(() => {
    const current = page
    retry
    let cancelled = false
    let render: RenderTask | undefined
    loading = true
    failed = false
    pdfMatches = []
    async function draw() {
      const pdf = await open()
      if (!pdf || cancelled) return
      const source = await pdf.getPage(current)
      if (cancelled) return
      const viewport = source.getViewport({ scale: 2000 / source.getViewport({ scale: 1 }).width })
      canvas.width = viewport.width
      canvas.height = viewport.height
      render = source.render({ canvas, viewport })
      try {
        await render.promise
        if (!cancelled && keyword.trim()) {
          try {
            const content = await source.getTextContent()
            if (!cancelled) pdfMatches = highlightPdf(canvas, viewport, matchBoxes(content, keyword))
          } catch (error) {
            if (!cancelled) console.warn('原本の検索語を強調表示できませんでした。', error)
          }
        }
      } finally {
        source.cleanup()
      }
    }
    draw()
      .catch((error) => {
        if (!cancelled) {
          console.error(error)
          failed = true
        }
      })
      .finally(() => {
        if (!cancelled) loading = false
      })
    return () => {
      cancelled = true
      render?.cancel()
    }
  })
  $effect(() => {
    if (loading || failed) return
    const target = ocrMatches.find((item) => item.selected) ?? ocrMatches[0] ?? pdfMatches[0]
    if (!target) return
    zoom
    scan.scrollLeft = sheet.offsetLeft + (target.left + target.width / 2) * sheet.clientWidth - scan.clientWidth / 2
    scan.scrollTop = sheet.offsetTop + (target.top + target.height / 2) * sheet.clientHeight - scan.clientHeight / 2
  })
  function reload() {
    void doc?.destroy()
    doc = undefined
    retry++
  }
</script>

<div class="scan" bind:this={scan}>
  {#if loading}<p class="notice" role="status">原本を読み込んでいます…</p>
  {:else if failed}<p class="notice" role="alert">
      原本を開けません。PDFの保存先と接続を確認してください。<br /><button onclick={reload}>
        再試行
      </button>
    </p>{/if}
  <div class="sheet" bind:this={sheet} hidden={loading || failed} style:width={zoom + '%'}>
    <canvas bind:this={canvas} aria-label={'第' + volume + '巻 PDF ' + page + 'ページ'}></canvas>
    {#each ocrMatches as hit}
      <div
        class={['ocr-match', { selected: hit.selected, estimated: !hit.exact }]}
        aria-hidden="true"
        style:left={hit.left * 100 + '%'}
        style:top={hit.top * 100 + '%'}
        style:width={hit.width * 100 + '%'}
        style:height={hit.height * 100 + '%'}
      ></div>
    {/each}
  </div>
</div>

<style>
  .sheet {
    position: relative;
  }
  canvas {
    width: 100%;
  }
  .ocr-match {
    position: absolute;
    pointer-events: none;
  }
  .estimated {
    background: #ffdf69;
    mix-blend-mode: multiply;
  }
  .selected {
    outline: 1.5px solid #d06a15;
    outline-offset: 1px;
  }
</style>
