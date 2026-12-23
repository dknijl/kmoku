<script lang="ts">
  import { Bookmark } from '@lucide/svelte'
  import { has, toggle } from './bookmarks.svelte'
  import type { Place } from './data'
  let { item, showText = false }: { item: Place; showText?: boolean } = $props()
  let active = $derived(has(item))
  let label = $derived(active ? 'しおりを外す' : 'しおりを挟む')
</script>

<button
  class={['icon-button', { chosen: active }]}
  aria-label={label}
  title={label}
  onclick={() => toggle(item)}
>
  <Bookmark size={20} fill={active ? 'currentColor' : 'none'} />{#if showText}<span>{label}</span>{/if}
</button>
