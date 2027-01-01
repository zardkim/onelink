import { $, api, applyTheme, chip, isNewer, load, save, t, version } from './common.js';
import { combobox } from './combobox.js';

const COLORS = ['#2f6fde', '#6d4bd1', '#be185d', '#c62f2f', '#c2410c', '#a16207', '#15803d', '#0f766e'];
const NEW = 0;
const state = { settings: null, tab: null, categories: [], space: 'personal', category: NEW, picked: false, thinking: null, release: () => {} };
const SOURCES = { history: t('byHistory'), rule: t('byRule'), ai: t('byAi') };

function show(id, text) {
  $(id).textContent = text;
  $(id).hidden = !text;
}

function openOptions() {
  chrome.runtime.openOptionsPage();
  window.close();
}

const visible = () => state.categories.filter((c) => c.space === state.space);

function pickSpace(space) {
  state.space = space;
  const last = state.settings.lastCategory[space];
  state.category = visible().find((c) => c.id === last)?.id ?? visible()[0]?.id ?? NEW;
  state.picked = false;
  $('new-name').value = '';
  render();
  checkDuplicate();
  state.release();
  state.thinking = Promise.race([suggest(), new Promise((done) => (state.release = done))]);
}

/** 자동 분류. 사용자가 직접 고른 뒤에는 바꾸지 않는다. */
async function suggest() {
  const { space } = state;
  const stale = () => space !== state.space || state.picked;
  const ask = (more) =>
    api(state.settings, 'POST', '/bookmarks/suggest', { url: state.tab.url, title: (state.tab.title || '').slice(0, 300), space, ask: more });
  try {
    let answer = await ask(false);
    if (answer.can_ask && !stale()) {
      show('auto', t('thinking'));
      answer = await ask(true);
    }
    if (stale()) return;
    show('auto', SOURCES[answer.source] ?? '');
    if (!answer.source) return;
    state.category = answer.category_id ?? NEW;
    $('new-name').value = answer.new_name ?? '';
    render();
  } catch {
    if (!stale()) show('auto', '');
  }
}

const showCategories = combobox((category, name) => {
  state.category = category?.id ?? NEW;
  state.picked = true;
  state.release();
  show('auto', '');
  if (name) $('new-name').value = name;
  render();
  if (!category && !name) $('new-name').focus();
});

function render() {
  $('spaces').querySelector('.chips').replaceChildren(
    ...[['personal', t('personal')], ['work', t('work')]].map(([id, name]) => chip(name, state.space === id, () => pickSpace(id))),
  );
  showCategories(visible(), state.category);
  $('new').hidden = state.category !== NEW;
}

function notice(found) {
  const same = found.filter((f) => !f.similar);
  const names = (rows) => [...new Set(rows.map((f) => f.category))].join(', ');
  if (same.length) return t('duplicate', names(same));
  return found.length ? t('similar', names(found)) : '';
}

/** 확인하지 못하면 등록을 막지 않고 중복이 없는 것으로 본다. */
function lookup(space) {
  const query = new URLSearchParams({ url: state.tab.url, space });
  return api(state.settings, 'GET', `/bookmarks/lookup?${query}`).catch(() => []);
}

async function checkDuplicate() {
  const { space } = state;
  const found = await lookup(space);
  if (space !== state.space) return;
  show('duplicate', notice(found));
  $('save').textContent = found.some((f) => !f.similar) ? t('addAnyway') : t('save');
}

/** 이미 등록한 주소이면 추가 화면 대신 어디에 있는지 알린다. */
function showAlready(rows, withSpace) {
  $('already-list').replaceChildren(
    ...rows.map((row) => {
      const item = document.createElement('li');
      const name = document.createElement('strong');
      const place = document.createElement('span');
      name.textContent = row.title;
      place.textContent = withSpace ? `${t(row.space)} · ${row.category}` : row.category;
      item.append(name, place);
      return item;
    }),
  );
  $('close').addEventListener('click', () => window.close());
  $('add-anyway').addEventListener('click', () => {
    $('already').hidden = true;
    showForm();
  });
  show('message', '');
  $('already').hidden = false;
  $('close').focus();
}

function showForm() {
  show('message', '');
  $('form').hidden = false;
  pickSpace('personal');
  $('save').focus();
}

async function submit(event) {
  event.preventDefault();
  $('save').disabled = true;
  show('error', '');
  try {
    if (!state.picked) await state.thinking;
    if (state.category === NEW) {
      if (!$('new-name').value.trim()) throw new Error(t('needCategory'));
      const used = visible().map((c) => c.color);
      const color = COLORS.find((c) => !used.includes(c)) ?? COLORS[used.length % COLORS.length];
      const made = await api(state.settings, 'POST', '/categories', { name: $('new-name').value, color, space: state.space });
      state.categories.push(made);
      state.category = made.id;
      render();
    }
    await api(state.settings, 'POST', '/bookmarks', {
      url: state.tab.url,
      title: $('title').value,
      category_id: state.category,
      is_favorite: $('favorite').checked,
      icon_url: state.tab.favIconUrl || null,
    });
    await save({ lastCategory: { ...state.settings.lastCategory, [state.space]: state.category } });
    $('save').textContent = t('saved');
    setTimeout(() => window.close(), 900);
  } catch (error) {
    show('error', error.message);
    $('save').disabled = false;
  }
}

async function start() {
  state.settings = await load();
  if (!state.settings.token) return openOptions();
  $('home').href = state.settings.server;
  $('reconnect').addEventListener('click', openOptions);
  $('update-now').addEventListener('click', openOptions);
  [state.tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!/^https?:/.test(state.tab?.url ?? '')) return show('message', t('notAPage'));

  let session, categories, found;
  try {
    [session, categories, ...found] = await Promise.all([
      api(state.settings, 'GET', '/extension/session'),
      api(state.settings, 'GET', '/categories'),
      ...['personal', 'work'].map(async (space) => (await lookup(space)).map((row) => ({ ...row, space }))),
    ]);
    applyTheme(session.theme);
    state.categories = categories;
    $('spaces').hidden = !session.work_enabled;
    $('update').hidden = !isNewer(session.latest_version, version);
  } catch (error) {
    show('message', error.message);
    $('reconnect').hidden = false;
    return;
  }

  const { title, url, favIconUrl } = state.tab;
  $('title').value = (title || '').slice(0, 300);
  $('address').textContent = url.replace(/^https?:\/\//, '');
  if (favIconUrl) {
    $('icon').addEventListener('load', () => ($('icon').hidden = false));
    $('icon').src = favIconUrl;
  }
  $('new-name').addEventListener('input', () => {
    state.picked = true;
    state.release();
  });
  $('form').addEventListener('submit', submit);
  const same = found.flat().filter((row) => !row.similar);
  if (same.length) showAlready(same, session.work_enabled);
  else showForm();
}

start();
