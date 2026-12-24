<script lang="ts">
  import {
    Search as SearchIcon,
    BookOpen,
    Bookmark as Mark,
    CircleHelp,
    X,
    ChevronRight,
    ChevronDown,
  } from '@lucide/svelte'
  import { get, view, scope, readerLink, errorMessage, type Volume } from './data'
  import { saved } from './bookmarks.svelte'
  import { available } from './nijl'
  import Bookmark from './Bookmark.svelte'
  import Search from './Search.svelte'
  import Shelf from './Shelf.svelte'
  import Results from './Results.svelte'
  import Reader from './Reader.svelte'
  import Journey from './landscape/Journey.svelte'
  let page = $state<HTMLDivElement>()
  let space = $state<HTMLDivElement>()
  let tour = $state<Journey>()
  let help: HTMLDialogElement
  let volumes = $state(get<Volume[]>('volumes'))
  const catalog = view === 'search' && !['full', 'ocr'].includes(scope)
</script>

<div class={{landing: view === 'home'}} bind:this={page}>
<div class="catalog">
<header>
  <div class="wrap bar">
    <a class="brand" href="/">
      <img src="/book.svg" alt="" width="40" height="36" />国書総目録データベース
    </a>
    <nav aria-label="メイン">
      <a href="/" aria-current={view === 'home' || (view === 'search' && !catalog) ? 'page' : undefined}>
        <SearchIcon />検索
      </a>
      <a
        href={available ? '/?view=search&scope=catalog&all=1' : '/?view=search&scope=catalog'}
        aria-current={catalog ? 'page' : undefined}
      >
        <BookOpen />著作一覧
      </a>
      <a href="/?view=saved" aria-current={view === 'saved' ? 'page' : undefined}><Mark />しおり</a>
      <button onclick={() => help.showModal()}><CircleHelp />使い方</button>
    </nav>
  </div>
</header>
{#if saved.error}<p role="alert" class="error">{saved.error}</p>{/if}
<main>
  {#if view === 'home'}
    <div class="hero">
      <h1>国書総目録<small>データベース</small><span aria-hidden="true">補訂版</span></h1>
      <Search home />
      <div class="hero-links">
        <button class="enter-world" onclick={() => tour?.startTour()}>富士と江戸をめぐる <ChevronDown size={15} /></button>
      </div>
    </div>
  {/if}
  {#await volumes}<p class="notice" role="status">巻情報を読み込んでいます…</p>
  {:then list}
    {#if view === 'home'}
      <Shelf volumes={list} />
    {:else if view === 'search'}
      <Results volumes={list} />
    {:else if view === 'read'}
      <Reader volumes={list} />
    {:else if view === 'saved'}
      <section class="wrap narrow">
        <div class="section-title">
          <h1><Mark />しおり</h1>
          <span>{saved.items.length}件</span>
        </div>
        {#each saved.items as item}
          <div class="result">
            <a href={readerLink(item)}>
              第{item.volume}巻　PDF {item.page}ページ <ChevronRight />
            </a><Bookmark {item} />
          </div>
        {:else}
          <div class="notice">
            しおりはまだありません。<br />検索結果や原本の <Mark size={17} /> を押すと、このブラウザにページを保存できます。<br
            /><a href="/">国書を探す</a>
          </div>
        {/each}
      </section>
    {:else}<p class="notice"><a href="/">検索に戻る</a></p>
    {/if}
  {:catch error}
    <p role="alert" class="notice">
      {errorMessage(error)} <button onclick={() => (volumes = get<Volume[]>('volumes'))}>再試行</button>
    </p>
  {/await}
</main>
<footer>
  <div class="wrap">
    <p>
      <a href="https://kokusho.nijl.ac.jp/page/kokusho.html">『国書総目録』補訂版</a>
      <span>岩波書店発行・国文学研究資料館提供</span>
    </p>
    <p>原本PDFをOCR処理・編集し、検索用データを作成しました。</p>
    <a rel="license" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja">
      CC BY-SA 4.0（表示・継承）
    </a>
  </div>
</footer>
</div>
{#if view === 'home' && page && space}
  <Journey {page} {space} bind:this={tour} />
{/if}
</div>
{#if view === 'home'}
  <div class="journey-space" bind:this={space} hidden aria-hidden="true"></div>
{/if}
<dialog bind:this={help} aria-labelledby="help-title">
  <div class="section-title">
    <h2 id="help-title">使い方</h2>
    <button aria-label="閉じる" class="icon-button" onclick={() => help.close()}><X /></button>
  </div>
  <h3>全文検索</h3>
  <p>
    全9巻のPDFに埋め込まれた文字をページ単位で検索します。空白は取り除いて検索します。誤読や文字の欠落があるため、原本もご確認ください。
  </p>
  <h3>著作一覧と著作検索</h3>
  <p>
    「原本確認済み」では目録の見出しと参照項目を、「全著作」では国書DBの著作を検索できます。WIDは著作、BIDは個別の資料を別タブで開きます。所蔵資料の候補は所蔵先や巻冊などを照合した推定です。同じ著作のほかの資料は目録との対応が未確認です。
  </p>
  <h3>OCR行検索</h3>
  <p>
    OCR処理済みのページを行単位で検索します。原本では検索語を黄色で示し、選んだ行の一致箇所をオレンジ色の枠で囲みます。PDFの埋め込み文字で見つからない場合は、行内の文字数から位置を推定するため、枠がずれることがあります。
  </p>
  <h3>原本としおり</h3>
  <p>
    巻または検索結果を選ぶと原本が開きます。検索語がPDFの埋め込み文字と一致する箇所は黄色で表示されます。ページ番号はPDFの先頭から数えます。しおりはこのブラウザに保存されます。
  </p>
</dialog>
