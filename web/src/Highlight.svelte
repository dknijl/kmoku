<script lang="ts">
  import { keyword } from './data'
  let { text }: { text: string } = $props()
  const q = keyword.normalize('NFKC').replace(/\s/g, '')
</script>

{#if q}{#each text.split(q) as part, i}{#if i}<mark>{q}</mark>{/if}{part}{/each}{:else}{text}{/if}
