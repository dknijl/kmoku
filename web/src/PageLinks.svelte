<script lang="ts">
  import WorkLink from './WorkLink.svelte'
  import { available, pageWorks, mentioned } from './nijl'
  import type { Hit } from './data'
  let { item }: { item: Hit } = $props()
  let page = $derived(pageWorks(item.volume, item.page))
</script>

{#if available}
  {#await page then works}
    {#each mentioned(works, item.excerpt, item.band) as work (work.wid)}
      <WorkLink {work} showTitle />
    {/each}
  {:catch}
    <button onclick={() => (page = pageWorks(item.volume, item.page))}>
      国書DBのリンクを再読み込み
    </button>
  {/await}
{/if}
