import { $, api, load, permissionFor, save, t } from './common.js';

function parseServer(raw) {
  const text = raw.trim();
  const url = new URL(/^https?:\/\//i.test(text) ? text : `http://${text}`);
  return url.origin;
}

function deviceName() {
  const brand = navigator.userAgentData?.brands.map((b) => b.brand).find((b) => !/not|chromium/i.test(b)) ?? 'Chrome';
  const system = navigator.userAgentData?.platform;
  return system ? `${brand} (${system})` : brand;
}

const settings = await load();
// 서버가 zip을 만들 때 넣어 준 주소. 소스 폴더를 그대로 설치하면 없다.
const bundled = await fetch('config.json').then((r) => r.json()).catch(() => ({}));
$('server').value = settings.server || bundled.server || '';
if (settings.token) {
  $('current').textContent = t('current', settings.server, settings.username);
  $('current').hidden = false;
}
$($('server').value ? 'code' : 'server').focus();

$('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  $('error').hidden = true;
  try {
    let server;
    try {
      server = parseServer($('server').value);
    } catch {
      throw new Error(t('badServer'));
    }
    // 권한 요청은 누른 직후에 해야 브라우저가 받아 준다. 앞에 다른 비동기 작업을 넣지 않는다.
    if (!(await chrome.permissions.request(permissionFor(server)))) throw new Error(t('needPermission'));
    $('connect').disabled = true;
    const { token, username } = await api({ server }, 'POST', '/extension/pair', { code: $('code').value, name: deviceName() });
    await save({ server, token, username, lastCategory: {} });
    $('form').hidden = true;
    $('done').hidden = false;
  } catch (error) {
    $('error').textContent = error.message;
    $('error').hidden = false;
  } finally {
    $('connect').disabled = false;
  }
});
