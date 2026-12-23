<script lang="ts">
  import { Library } from '@lucide/svelte'
  import { ranges, numerals, readerLink, type Volume } from './data'
  let { volumes }: { volumes: Volume[] } = $props()
  const colors = [
    '#244669',
    '#406767',
    '#825143',
    '#575274',
    '#9d763d',
    '#355473',
    '#4b6450',
    '#784455',
    '#2d384e',
  ]
</script>

<section class="wrap shelf">
  <div class="section-title">
    <h2><Library />巻から探す</h2>
    <span>
      全{volumes.length}巻<i></i>{volumes
        .reduce((sum, v) => sum + v.pages, 0)
        .toLocaleString('ja-JP')}ページ
    </span>
  </div>
  <div class="volumes">
    {#each volumes as { volume: v }}
      <a class="volume" href={readerLink({ volume: v, page: 1 })}>
        <div aria-hidden="true" class="cover" style:--color={colors[v - 1]}>
          <div class="thread"><b></b><b></b><b></b><b></b></div>
          <div class="slip">國書總目錄<span>{numerals[v]}</span></div>
        </div>
        <strong>第{v}巻</strong>
        <small>{ranges[v]}</small>
      </a>
    {/each}
  </div>
</section>
