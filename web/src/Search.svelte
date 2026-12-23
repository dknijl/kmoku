<script lang="ts">
  import { Search, ChevronDown } from '@lucide/svelte'
  import { available, allWorks } from './nijl'
  import { scope, scopes, keyword, params } from './data'
  let { home = false } = $props()
  let selected = $state(scope)
  let input = $state(keyword)
  const examples = ['源氏物語', '平家物語', '枕草子', '徒然草']
</script>

<form class="search" action="/" role="search">
  <input type="hidden" name="view" value="search" />
  {#if params.get('volume')}<input type="hidden" name="volume" value={params.get('volume')} />{/if}
  {#if available && (home || allWorks || scope === 'full' || scope === 'ocr') && selected !== 'full' && selected !== 'ocr'}
    <input type="hidden" name="all" value="1" />
  {/if}
  <label class="scope">
    <select name="scope" aria-label="検索対象" bind:value={selected}>
      {#each Object.entries(scopes) as [value, name]}<option {value}>{name}</option>{/each}
    </select><ChevronDown size={16} />
  </label>
  <input
    type="search"
    name="q"
    aria-label="キーワード"
    bind:value={input}
    maxlength="100"
    required={selected !== 'catalog'}
    pattern={selected === 'catalog' ? undefined : '.*\\S.*'}
    placeholder={selected === 'full'
      ? 'キーワードを入力'
      : selected === 'ocr'
        ? 'OCRの文字列を入力'
        : selected === 'reading'
          ? '読み（ひらがな）'
          : selected === 'catalog'
            ? '書名・著者名・読み'
            : selected === 'title'
              ? '書名を入力'
              : '著者名を入力'}
  />
  <button class="submit" aria-label="検索"><Search size={21} /><span>検索</span></button>
</form>
{#if home}
  <div class="examples">
    <span>検索例</span>
    {#each examples as q}<a href={'/?view=search&scope=full&q=' + q}>{q}</a>{/each}
  </div>
{/if}
