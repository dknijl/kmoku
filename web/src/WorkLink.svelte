<script lang="ts">
  import { ExternalLink, BookOpen } from '@lucide/svelte'
  import { available, checkedLink, checkedWork, related, type Work, type Book } from './nijl'

  let {
    entryId,
    title,
    work,
    showTitle = false,
  }: { entryId?: number; title?: string; work?: Work; showTitle?: boolean } = $props()
  let verified = $derived(entryId && title ? checkedLink(entryId, title) : null)
  let wid = $derived(work?.wid ?? verified?.wid)
  let name = $derived(work?.title ?? verified?.workTitle)
  let more = $state<Promise<Book[]> | null>(null)
  let limit = $state(20)
  let details = $derived.by(() => {
    if (work) return Promise.resolve(work)
    if (!available || !wid || !entryId) return null
    return checkedWork(entryId, wid)
  })
</script>

{#snippet material(book: Book)}
  <a
    class="material"
    href={'https://kokusho.nijl.ac.jp/biblio/' + book.bid}
    target="_blank"
    rel="noopener noreferrer"
  >
    <span>
      <strong>
        {book.place || book.source || '資料'}
      </strong>{#if book.description}　{book.description}{/if}
      <span class="id">BID {book.bid} <ExternalLink size={13} /></span>
    </span>
  </a>
{/snippet}

{#if wid && name}
  {#key wid}
    <div class="nijl-links">
      <a
        class="work-link"
        href={'https://kokusho.nijl.ac.jp/work/' + wid}
        target="_blank"
        rel="noopener noreferrer"
        aria-label={'国書DBで「' + name + '」を開く（WID ' + wid + '、新しいタブ）'}
      >
        <BookOpen size={16} /><span>
          {showTitle || title !== name ? name : '国書DBで著作を見る'}
          <span class="id">WID {wid} <ExternalLink size={13} /></span>
        </span>
      </a>
      {#if details}
        {#await details}
          <small>資料を確認中…</small>
        {:then record}
          {#if record && record.matches.length}
            <div class="copies">
              <small>所蔵資料の候補</small>
              {#each record.matches.slice(0, 3) as book}
                {@render material(book)}
              {/each}
              {#if record.matches.length > 3}
                <details>
                  <summary>残り{record.matches.length - 3}件の候補</summary>
                  {#each record.matches.slice(3) as book}{@render material(book)}{/each}
                </details>
              {/if}
            </div>
          {/if}
          {#if record && record.other}
            <details
              class="others"
              ontoggle={(event) => {
                if (event.currentTarget.open && !more) more = related(record.wid)
              }}
            >
              <summary>
                同じ著作の{record.matches.length
                  ? 'ほかの'
                  : ''}資料（{record.other.toLocaleString()}件）
              </summary>
              <small>目録の所蔵記載との対応は未確認です。</small>
              {#if more}
                {#await more}<small role="status">読み込み中…</small>
                {:then books}
                  {#each books.slice(0, limit) as book}{@render material(book)}{/each}
                  {#if limit < books.length}<button onclick={() => (limit += 20)}>
                      さらに表示
                    </button>{/if}
                {:catch}<button onclick={() => (more = related(record.wid))}>
                    資料を再読み込み
                  </button>{/await}
              {/if}
            </details>
          {/if}
        {:catch}
          <button
            onclick={() => {
              if (entryId && wid) details = checkedWork(entryId, wid)
            }}
          >
            資料を再読み込み
          </button>
        {/await}
      {/if}
    </div>
  {/key}
{/if}

<style>
  .nijl-links {
    font-size: 14px;
    overflow-wrap: anywhere;
    line-height: 1.6;
    margin: 4px 0;
  }
  .work-link,
  .material {
    display: flex;
    align-items: center;
    gap: 6px;
    min-height: 34px;
    width: fit-content;
    color: #245477;
    text-underline-offset: 3px;
    text-decoration: underline;
    padding: 3px 0;
  }
  .id {
    font-size: 12px;
    white-space: nowrap;
    margin-left: 5px;
  }
  .work-link:hover,
  .material:hover {
    color: var(--red);
  }
  .copies,
  .others[open] {
    border-left: 2px solid #c9baa2;
    padding-left: 12px;
    margin: 5px 0 8px;
  }
  small {
    display: block;
    color: var(--muted);
    font-size: 12px;
  }
  summary,
  button {
    cursor: pointer;
    font-size: 13px;
    padding: 6px 0;
    color: #37516a;
  }
  summary:hover,
  button:hover {
    color: var(--red);
  }
</style>
