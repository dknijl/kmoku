<script lang="ts">
  import { onDestroy } from 'svelte'
  import type { PDFDocumentLoadingTask, RenderTask } from 'pdfjs-dist'
  import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
  let { volume, page, zoom }: { volume: number; page: number; zoom: number } = $props()
  let canvas: HTMLCanvasElement
  let loading = $state(true)
  let failed = $state(false)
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
    async function draw() {
      const pdf = await open()
      if (!pdf || cancelled) return
      const source = await pdf.getPage(current)
      if (cancelled) return
      const viewport = source.getViewport({ scale: 2000 / source.getViewport({ scale: 1 }).width })
      canvas.width = viewport.width
      canvas.height = viewport.height
      render = source.render({ canvas, viewport })
      await render.promise
      source.cleanup()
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
  function reload() {
    void doc?.destroy()
    doc = undefined
    retry++
  }
</script>

<div class="scan">
  {#if loading}<p class="notice" role="status">原本を読み込んでいます…</p>
  {:else if failed}<p class="notice" role="alert">
      原本を開けません。PDFの保存先と接続を確認してください。<br /><button onclick={reload}>
        再試行
      </button>
    </p>{/if}
  <canvas
    bind:this={canvas}
    hidden={loading || failed}
    style:width={zoom + '%'}
    aria-label={'第' + volume + '巻 PDF ' + page + 'ページ'}
  ></canvas>
</div>
