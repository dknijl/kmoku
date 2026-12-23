<script lang="ts">
  import { ChevronRight, ChevronLeft } from '@lucide/svelte'
  import {
    get,
    params,
    scope,
    keyword,
    errorMessage,
    readerLink,
    type Volume,
    type Results,
  } from './data'
  import Bookmark from './Bookmark.svelte'
  import PageLinks from './PageLinks.svelte'
  import { available, allWorks, searchWorks, exactWorks } from './nijl'
  import WorkLink from './WorkLink.svelte'
  import Highlight from './Highlight.svelte'
  import Search from './Search.svelte'
  let { volumes }: { volumes: Volume[] } = $props()
  const page = Number(params.get('page') || 1)
  const volume = params.get('volume') || ''
  const unit = scope === 'ocr' ? '行' : scope === 'full' ? 'ページ' : '件'
  const query = new URLSearchParams(params)
  query.set('limit', '20')
  const textSearch = scope === 'full' || scope === 'ocr'
  function loadResults() {
    return allWorks ? searchWorks() : get<Results>('search?' + query)
  }
  let results = $state(loadResults())
  let exact = $state(available && textSearch && keyword && page === 1 ? exactWorks() : null)
  function changeSource(all: boolean) {
    const next = new URLSearchParams(params)
    next.set('page', '1')
    if (textSearch) next.set('scope', 'catalog')
    next.set('all', all ? '1' : '0')
    return '/?' + next
  }
  function link(index: number, v = volume) {
    const next = new URLSearchParams(params)
    if (v) next.set('volume', v)
    else next.delete('volume')
    next.set('page', String(index))
    return '/?' + next
  }
</script>

<svelte:head><title>{keyword || '著作一覧'} | 国書総目録データベース</title></svelte:head>
<div class="search-band"><Search /></div>
<section class="wrap narrow">
  <div class="section-title">
    <h1>{keyword ? '検索結果' : '著作一覧'}</h1>
    <select
      aria-label="巻で絞り込む"
      value={volume}
      onchange={(event) => location.assign(link(1, event.currentTarget.value))}
    >
      <option value="">すべての巻</option>
      {#each volumes as v}<option value={String(v.volume)}>第{v.volume}巻</option>{/each}
    </select>
  </div>
  {#if available && !textSearch}
    <nav class="sources" aria-label="著作の検索範囲">
      <a aria-current={!allWorks ? 'page' : undefined} href={changeSource(false)}>原本確認済み</a>
      <a aria-current={allWorks ? 'page' : undefined} href={changeSource(true)}>全著作</a>
    </nav>
  {/if}
  {#if exact}
    {#await exact then works}
      {#if works.length}
        <div class="exact">
          <div class="exact-head">
            <strong>同名の著作</strong><a href={changeSource(true)}>
              全著作で探す <ChevronRight size={15} />
            </a>
          </div>
          {#each works as work (work.wid)}
            <WorkLink {work} showTitle />
          {/each}
        </div>
      {/if}
    {:catch}
      <button onclick={() => (exact = exactWorks())}>同名の著作を再読み込み</button>
    {/await}
  {/if}
  {#await results}
    <p class="notice" role="status">検索しています…</p>
  {:then data}
    <div class="meta" role="status">
      <span>
        {#if keyword}「{keyword}」
        {/if}<strong>{data.total.toLocaleString()}{unit}</strong>
      </span>
      <span>
        {scope === 'full'
          ? 'PDFの埋め込み文字を検索'
          : scope === 'ocr'
            ? 'OCR処理済みの行のみ・未確認の文字を含みます'
            : allWorks
              ? '国書DBの全著作・原本位置は一部推定'
              : '原本と照合済みの項目（参照を含む）'}
      </span>
    </div>
    {#each data.items as item}
      <div class="result">
        <div class="result-body">
          {#snippet summary()}
            <div>
              <div class="location">
                {#if item.volume}
                  第{item.volume}巻　PDF {item.page}ページ{item.label
                    ? '（本誌 ' + item.label + '頁）'
                    : ''}{item.band ? '　第' + item.band + '段' : ''}{item.work?.auto
                    ? '（OCR推定）'
                    : ''}
                {:else}原本ページ未特定{/if}
              </div>
              {#if item.title}<h2><Highlight text={item.title} /></h2>{/if}
              {#if item.reading || item.author}
                <div class="byline">
                  <Highlight text={[item.reading, item.author].filter(Boolean).join('　／　')} />
                </div>
              {/if}
              {#if item.work}<small>
                  {[item.work.extent, item.work.year].filter(Boolean).join('　')}
                </small>{/if}
              {#if item.excerpt}<p>
                  <Highlight
                    text={item.work && item.excerpt.length > 240
                      ? item.excerpt.slice(0, 240) + '…'
                      : item.excerpt}
                  />
                </p>{/if}
            </div>
          {/snippet}
          {#if item.volume}
            <a class="page-link" href={readerLink(item)}>
              {@render summary()}
              <ChevronRight size={18} />
            </a>
          {:else}<div class="page-link">{@render summary()}</div>{/if}
          {#if item.work}
            {#if item.excerpt.length > 240}
              <details class="location-more">
                <summary>国書所在の全文</summary>
                <p>{item.excerpt}</p>
              </details>
            {/if}
            <WorkLink work={item.work} title={item.title} />
          {:else if item.entryId && item.title}
            <WorkLink entryId={item.entryId} title={item.title} />
          {:else if available}
            <PageLinks {item} />
          {/if}
        </div>
        {#if item.volume}<Bookmark {item} />{/if}
      </div>
    {:else}
      <div class="notice">
        {#if data.total}指定されたページはありません。<a href={link(1)}>
            最初に戻る
          </a>{:else}該当する項目がありません。<br />検索対象やキーワードを変えてください。
          {#if available && !allWorks}<br /><a href={changeSource(true)}>全著作で探す</a>{/if}
          {#if volume}<br /><a href={link(1, '')}>すべての巻で検索する</a>{/if}
          {#if scope !== 'full' && keyword}<br /><a
              href={'/?view=search&scope=full&q=' + encodeURIComponent(keyword)}
            >
              全文検索で探す
            </a>{/if}
        {/if}
      </div>
    {/each}
    {#if Math.ceil(data.total / 20) > 1 && page <= Math.ceil(data.total / 20)}
      <nav class="pagination" aria-label="検索結果のページ">
        {#if page > 1}<a href={link(page - 1)}><ChevronLeft size={17} />前へ</a>{/if}
        <span>{page} / {Math.ceil(data.total / 20)}</span>
        {#if page < Math.ceil(data.total / 20)}<a href={link(page + 1)}>
            次へ<ChevronRight size={17} />
          </a>{/if}
      </nav>
    {/if}
  {:catch error}
    <p class="notice" role="alert">
      {errorMessage(error)}
      <button onclick={() => (results = loadResults())}>再試行</button>
    </p>
  {/await}
</section>

<style>
  .location-more {
    font-size: 14px;
    overflow-wrap: anywhere;
  }
  .location-more summary {
    cursor: pointer;
    color: #245477;
    padding: 5px 0;
  }
  .sources,
  .exact-head {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 14px;
  }
  .sources {
    padding: 18px 0 0;
  }
  .sources a {
    padding: 7px 14px;
    border: 1px solid var(--line);
    border-radius: 4px;
  }
  .sources a[aria-current] {
    background: var(--ink);
    color: white;
  }
  .exact {
    margin-top: 20px;
    border: 1px solid var(--line);
    background: #fffef9;
    padding: 12px 18px;
  }
  .exact-head {
    justify-content: space-between;
    margin-bottom: 6px;
  }
  .exact-head a {
    color: var(--red);
  }
</style>
