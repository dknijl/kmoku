<script lang="ts">
  import { ArrowLeft, ChevronLeft, ChevronRight, ZoomIn, ZoomOut } from '@lucide/svelte'
  import { get, params, returnLink, ranges, scope, errorMessage, type Page, type Volume } from './data'
  import Bookmark from './Bookmark.svelte'
  import { available, pageWorks, mentioned, checkedLink, type Work } from './nijl'
  import WorkLink from './WorkLink.svelte'
  import Scan from './Scan.svelte'
  import Highlight from './Highlight.svelte'
  let { volumes }: { volumes: Volume[] } = $props()
  const volume = Number(params.get('v'))
  const initial = Number(params.get('p'))
  let max = $derived(volumes.find((v) => v.volume === volume)?.pages || 0)
  let page = $state(initial)
  let jump = $state(initial)
  let zoom = $state(100)
  const tabs = ['PDF本文', 'OCR行', '著作']
  let tab = $state(params.has('entry') || params.has('wid') ? 2 : scope === 'ocr' ? 1 : 0)
  let retry = $state(0)
  let valid = $derived(Number.isInteger(page) && page >= 1 && page <= max)
  let copy = $state<HTMLDivElement>()
  let data = $state<Page>()
  let error = $state('')
  let works = $state<Work[]>([])
  let linkError = $state(false)
  let loadingLinks = $state(false)
  let linkRetry = $state(0)
  let linked = $derived(new Set(data?.entries.map((e) => checkedLink(e.entryId, e.title)?.wid)))
  let extra = $derived(works.filter((work) => !linked.has(work.wid)))
  const target = Number(params.get('wid'))
  $effect(() => {
    if (!valid || !available) return
    linkRetry
    let current = true
    works = []
    linkError = false
    loadingLinks = true
    pageWorks(volume, page)
      .then((items) => {
        if (current) works = items
      })
      .catch(() => {
        if (current) linkError = true
      })
      .finally(() => {
        if (current) loadingLinks = false
      })
    return () => {
      current = false
    }
  })
  function go(n: number) {
    if (n < 1 || n > max || !Number.isInteger(n)) return
    page = jump = n
    const url = new URL(location.href)
    url.searchParams.set('p', String(page))
    if (page !== initial) {
      url.searchParams.delete('line')
      url.searchParams.delete('entry')
      url.searchParams.delete('wid')
    }
    history.replaceState(null, '', url)
  }
  $effect(() => {
    if (!valid) return
    retry
    error = ''
    const abort = new AbortController()
    get<Page>('volumes/' + volume + '/pages/' + page, abort.signal)
      .then((result) => {
        if (!abort.signal.aborted) data = result
      })
      .catch((e) => {
        if (!abort.signal.aborted) error = errorMessage(e)
      })
    return () => abort.abort()
  })
  $effect(() => {
    if (copy) {
      works
      const match = copy.querySelector('.match') || copy.querySelector('mark')
      copy.scrollTop = match instanceof HTMLElement ? Math.max(0, match.offsetTop - 50) : 0
    }
  })
</script>

<svelte:head><title>第{volume}巻 PDF {page}ページ | 国書総目録データベース</title></svelte:head>
<section class="wrap reader">
  <div class="section-title">
    <a href={returnLink()}>
      <ArrowLeft size={18} />{params.get('from') === 'search'
        ? '検索結果'
        : params.get('from') === 'saved'
          ? 'しおり'
          : 'トップ'}へ
    </a>
    {#if valid}<h1>第{volume}巻　{ranges[volume]}</h1>
      <Bookmark item={{ volume, page }} showText />{/if}
  </div>
  {#if valid}
    <div class="tools">
      <button
        class="icon-button"
        aria-label="次のページ"
        disabled={page >= max}
        onclick={() => go(page + 1)}
      >
        <ChevronLeft />
      </button>
      <form
        onsubmit={(event) => {
          event.preventDefault()
          go(jump)
        }}
      >
        PDF <input aria-label="PDFページ" required type="number" min="1" {max} bind:value={jump} /> / {max}<button>
          移動
        </button>
      </form>
      <button
        class="icon-button"
        aria-label="前のページ"
        disabled={page <= 1}
        onclick={() => go(page - 1)}
      >
        <ChevronRight />
      </button>
      <div class="zoom">
        <button
          class="icon-button"
          aria-label="縮小"
          disabled={zoom <= 100}
          onclick={() => (zoom -= 50)}
        >
          <ZoomOut />
        </button>
        {zoom}%
        <button
          class="icon-button"
          aria-label="拡大"
          disabled={zoom >= 350}
          onclick={() => (zoom += 50)}
        >
          <ZoomIn />
        </button>
      </div>
    </div>
    <div class="panes">
      <Scan {page} {volume} {zoom} ocr={data?.page === page ? data.ocr : []} />
      <aside>
        <div class="tabs">
          {#each tabs as name, i}<button aria-pressed={tab === i} onclick={() => (tab = i)}>
              {name}
            </button>{/each}
        </div>
        {#if error}<p role="alert" class="notice">
            {error} <button onclick={() => retry++}>再試行</button>
          </p>
        {:else if data?.page === page}
          {#key tab}
            <div class="copy" bind:this={copy}>
              {#if data.label}<small>本誌 {data.label}頁</small>{/if}
              {#if linkError}
                <button onclick={() => linkRetry++}>国書DBのリンクを再読み込み</button>
              {/if}
              {#if tab === 0}
                {#if works.length || data.entries.length}
                  <button class="see-works" onclick={() => (tab = 2)}>
                    このページの著作・資料を見る
                  </button>
                {/if}
                {#each mentioned(works, data.text) as work (work.wid)}
                  <WorkLink {work} showTitle />
                {/each}
                <p><Highlight text={data.text || 'このページには埋め込み文字がありません。'} /></p>
              {:else if tab === 1}
                {#each data.ocr as line, i}
                  {#if i === 0 || data.ocr[i - 1].band !== line.band}<h3>第{line.band}段</h3>{/if}
                  <div class={{ match: line.lineId === Number(params.get('line')) }}>
                    <Highlight text={line.text} />
                    {#each mentioned(works, line.text, line.band, true) as work (work.wid)}
                      <WorkLink {work} showTitle />
                    {/each}
                  </div>
                {:else}このページのOCR行は未登録です。{/each}
              {:else}
                {#each data.entries as e}
                  <article
                    class={{
                      match:
                        e.entryId === Number(params.get('entry')) ||
                        target === checkedLink(e.entryId, e.title)?.wid,
                    }}
                  >
                    <h3>{e.title}</h3>
                    <small>{[e.reading, e.author].filter(Boolean).join('　')}</small>
                    <p><Highlight text={e.excerpt} /></p>
                    <WorkLink entryId={e.entryId} title={e.title} />
                  </article>
                {/each}
                {#if extra.length}
                  <h3>OCRから推定した著作</h3>
                  {#each extra as work (work.wid)}
                    <article class={{ match: target === work.wid }}>
                      <WorkLink {work} showTitle />
                      <small>{[work.reading, work.author].filter(Boolean).join('　')}</small>
                      {#if work.location}
                        <details>
                          <summary>国書所在</summary>
                          <p><Highlight text={work.location} /></p>
                        </details>
                      {/if}
                    </article>
                  {/each}
                {:else if loadingLinks}
                  <small role="status">著作を確認中…</small>
                {:else if !data.entries.length && !linkError}
                  このページには対応する著作が見つかりません。
                {/if}
              {/if}
            </div>
          {/key}
        {:else}<p class="notice" role="status">本文を読み込んでいます…</p>{/if}
      </aside>
    </div>
  {:else}<p class="notice">この巻またはページは存在しません。</p>{/if}
</section>

<style>
  .see-works {
    padding: 6px 10px;
    margin: 0 0 10px;
    background: #eee9de;
    border-radius: 4px;
    font-size: 14px;
  }
  summary {
    cursor: pointer;
    color: #245477;
    font-size: 14px;
  }
</style>
