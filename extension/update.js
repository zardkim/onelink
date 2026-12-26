import { $, api, isNewer, load, permissionFor, t, version } from './common.js';

/**
 * 스토어에 없는 확장은 브라우저가 업데이트하지 않는다. 확장이 들어 있는 폴더를 한 번 골라 두면
 * 서버의 새 파일을 그 폴더에 쓰고 스스로 다시 시작한다.
 */
const PROBE = 'onelink-check.txt';

/** 고른 폴더는 파일 핸들째로 IndexedDB에 기억한다. storage에는 넣을 수 없다. */
const stored = (mode, run) =>
  new Promise((done, fail) => {
    const open = indexedDB.open('onelink', 1);
    open.onupgradeneeded = () => open.result.createObjectStore('folder');
    open.onerror = () => fail(open.error);
    open.onsuccess = () => {
      try {
        const request = run(open.result.transaction('folder', mode).objectStore('folder'));
        request.onsuccess = () => done(request.result);
        request.onerror = () => fail(request.error);
      } catch (error) {
        fail(error);
      }
    };
  });

async function write(folder, path, content) {
  const parts = path.split('/');
  const name = parts.pop();
  for (const part of parts) folder = await folder.getDirectoryHandle(part, { create: true });
  const out = await (await folder.getFileHandle(name, { create: true })).createWritable();
  await out.write(content);
  await out.close();
}

/** 지금 실행 중인 확장의 폴더인지 본다. 시험 파일을 쓰고 확장 주소로 읽히면 맞다. */
async function isMine(folder) {
  try {
    await folder.getFileHandle('manifest.json'); // 엉뚱한 폴더에는 아무것도 쓰지 않는다
  } catch {
    return false;
  }
  const mark = crypto.randomUUID();
  await write(folder, PROBE, mark);
  const seen = await fetch(chrome.runtime.getURL(PROBE), { cache: 'no-store' }).then((r) => r.text()).catch(() => '');
  await folder.removeEntry(PROBE).catch(() => {});
  return seen === mark;
}

let folder = null;
async function update(settings) {
  // 폴더 고르기와 권한 요청은 누른 직후에만 된다. 앞에 다른 비동기 작업을 넣지 않는다.
  if (folder) {
    if ((await folder.requestPermission({ mode: 'readwrite' })) !== 'granted') throw new Error(t('needFolder'));
  } else {
    folder = await showDirectoryPicker({ id: 'onelink', mode: 'readwrite' });
  }
  if (!(await isMine(folder).catch(() => false))) {
    folder = null;
    await stored('readwrite', (s) => s.delete('it')).catch(() => {});
    throw new Error(t('wrongFolder'));
  }
  await stored('readwrite', (s) => s.put(folder, 'it')).catch(() => {}); // 기억하지 못하면 다음에 다시 고른다
  const { files } = await api(settings, 'GET', '/extension/files');
  // 도중에 멈춰도 예전 버전으로 남아 다시 할 수 있도록 버전이 적힌 파일을 마지막에 쓴다.
  const names = Object.keys(files).sort((a, b) => (a === 'manifest.json') - (b === 'manifest.json'));
  for (const name of names) await write(folder, name, Uint8Array.from(atob(files[name]), (c) => c.charCodeAt(0)));
}

const settings = await load();
const allowed = settings.token && (await chrome.permissions.contains(permissionFor(settings.server)));
const latest = allowed ? await api(settings, 'GET', '/extension/session').then((s) => s.latest_version, () => '') : '';
if (latest && isNewer(latest, version)) {
  const able = 'showDirectoryPicker' in window;
  folder = able ? ((await stored('readonly', (s) => s.get('it')).catch(() => null)) ?? null) : null;
  $('versions').textContent = t('versions', version, latest);
  $('update-help').textContent = able ? (folder ? t('updateAgain') : t('updateFirst')) : t('updateByHand');
  $('update-now').hidden = !able;
  $('update').hidden = false;
  if (able) $('update-now').focus();
}

$('update-now').addEventListener('click', async () => {
  $('update-error').hidden = true;
  $('update-now').disabled = true;
  try {
    await update(settings);
    $('update-now').hidden = true;
    $('update-help').hidden = true;
    $('updated').hidden = false;
    setTimeout(() => chrome.runtime.reload(), 2500); // 다시 시작하면 이 화면이 닫히므로 읽을 시간을 둔다
  } catch (error) {
    if (error.name !== 'AbortError') { // 폴더 고르기를 취소한 것은 오류가 아니다
      $('update-error').textContent = error instanceof DOMException ? t('cannotWrite') : error.message;
      $('update-error').hidden = false;
    }
    if (!folder) $('update-help').textContent = t('updateFirst');
  }
  $('update-now').disabled = false;
});
