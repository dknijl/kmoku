import { build } from 'vite'
import {
  chmodSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, renameSync, rmSync,
} from 'node:fs'
import { join } from 'node:path'

// systemd mounts dist read-only in the service. Keep its inode stable across
// builds. Prepare the complete site first and publish the entry point last.
const stage = mkdtempSync('.vite-build-')
try {
  await build({ build: { outDir: stage } })
  const entries = readdirSync(stage, { recursive: true })
  if (!lstatSync(join(stage, 'index.html')).size) throw Error('index.html が空です。')
  for (const name of entries) {
    const file = lstatSync(join(stage, name))
    if (!file.isDirectory() && !file.isFile()) throw Error('公開できないファイルです。' + name)
  }

  // The service runs as a separate user, even when the builder uses umask 077.
  function directory(path) {
    mkdirSync(path, { recursive: true })
    if (!lstatSync(path).isDirectory()) throw Error('公開先がディレクトリではありません。' + path)
    chmodSync(path, 0o755)
  }
  directory('dist')
  function publish(name) {
    const source = join(stage, name)
    const target = join('dist', name)
    if (lstatSync(source).isDirectory()) {
      directory(target)
    } else {
      chmodSync(source, 0o644)
      renameSync(source, target)
    }
  }
  for (const name of entries) if (name !== 'index.html') publish(name)
  publish('index.html')
  console.log('web/dist を更新しました。')
} finally {
  rmSync(stage, { recursive: true, force: true })
}
