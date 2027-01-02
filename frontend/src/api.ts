import { locale, t } from './i18n';

export type Space = 'personal' | 'work';
export interface User { id: number; username: string; role: 'admin' | 'user'; is_active: boolean }
export interface Me extends User { theme: string; language: string; work_enabled: boolean; auto_category: boolean; track_visits: boolean; /** 새 북마크에 태그를 자동으로 붙일지 */ auto_tags: boolean; /** 바탕화면과 창의 모양 */ desktop: 'mac' | 'windows'; wallpaper: string; photo: string | null }
export interface AuthConfig { needs_setup: boolean; signup_enabled: boolean; site_name: string }
export interface ServerSettings { signup_enabled: boolean; allow_lan: boolean; check_hours: 0 | 1 | 6 | 24; site_name: string; /** 자동 백업: 0 끄기, 1 매일, 7 매주, 30 매달 */ backup_every: 0 | 1 | 7 | 30; /** 요일(월요일 0) 또는 날짜 */ backup_day: number; /** 자정부터의 분, 서버 시간 */ backup_minute: number; /** 새 앱 목록을 저절로 받을지 */ apps_update: boolean }
export interface AppListStatus { count: number; revision: number; updated: string; checked_at: string | null; error: string }
export interface BackupFile { name: string; at: string; kind: string; size: number }
export interface Backups { items: BackupFile[]; error: string; next: string | null; zone: string }
export interface AppReport { id: number; address: string; name: string; device: string; count: number; last_at: string }
export type State = 'ok' | 'limited' | 'gone' | 'down' | 'unknown';
export type Sort = 'manual' | 'name' | 'newest' | 'visits';
export interface Category { id: number; space: Space; name: string; color: string; /** 비어 있으면 보통 폴더, 이름이면 folderIcons.ts의 그림, img:해시면 올린 그림 */ icon: string; sort: Sort; descending: boolean; /** 계정마다 하나씩 있는, 숫자 6자리를 넣어야 보이는 카테고리 */ hidden: boolean; has_pin: boolean; /** 이 화면에서 열어 두었는지 */ open: boolean }
export interface Bookmark {
  id: number; category_id: number; title: string; url: string; icon: string | null; is_favorite: boolean; pending: boolean;
  check_enabled: boolean; state: State; reason: string; retrying: boolean; confirmed: boolean; checked_at: string | null;
  last_visited_at: string | null; visits: number;
  tags: string[];
  /** 휴대폰 앱을 여는 주소. 없으면 빈 글 */ app_url: string; /** 휴대폰에서 누르면 고르기, 앱, 웹 */ open_in: 'ask' | 'app' | 'web';
}
export interface Board { /** 목록이 바뀔 때마다 달라지는 번호 */ rev?: string; /** 휴대폰 앱 목록의 번호 */ apps?: number; /** 웹 검색 결과를 받아 올 수 있는지 */ web?: boolean; /** 바탕화면 아이콘의 자리와, 즐겨찾기도 놓을지. 어느 PC에서나 같다 */ spots?: Record<string, { x: number; y: number }>; desk_favorites?: boolean; categories: Category[]; bookmarks: Bookmark[] }

export interface Found { id: number; category_id: number; category: string; title: string; url: string; similar: boolean }
interface DuplicateGroup { key: string; kind: 'same' | 'similar' | 'title'; space: Space; items: { id: number; created_at: string }[] }
export interface Duplicates { groups: DuplicateGroup[]; kept: Record<Space, number> }
export interface TrashItem { id: number; kind: 'bookmark' | 'category'; username: string; hidden: boolean; name: string; url: string; category: string; count: number; deleted_at: string }
export interface TrashList { days: number; total: number; items: TrashItem[] }
export interface Device { id: number; name: string; created_at: string; last_used_at: string | null }
export interface Suggestion { category_id: number | null; new_name: string | null; source: 'history' | 'rule' | 'ai' | null; can_ask: boolean }
interface AiProvider { id: string; name: string; model: string; url: string; has_key: boolean; key_lost: boolean; models: { id: string; name: string }[] }
export interface AiSettings { enabled: boolean; provider: string; providers: AiProvider[]; last_error: string }
export type Engine = 'google' | 'naver';
export interface WebResult { title: string; url: string; text: string }
export interface WebSearchSettings { url: string; /** 저장할 때 시험한 결과 */ engines: { engine: Engine; count: number; error: string }[] }
export interface Organizer { ai: string | null; parallel: number; batch: number }
/** 둘 다 비어 있으면 정하지 못한 것 */
export interface Placed { category_id: number | null; new_name: string | null }
export interface SiteGroup extends Placed { site: string; ids: number[]; ask: boolean; by_site: boolean }
export interface Plan { groups: SiteGroup[]; kept: number[]; names: string[] }
export interface ImportResult { added: number; duplicates: number; skipped: number; categories: number; moved: number; removed: number }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** 열어 둔 히든 카테고리의 열쇠. locks.ts가 채운다. */
export const keys = new Map<number, string>();

let onExpired = () => {};
export const whenExpired = (handler: () => void) => (onExpired = handler);

/** 서버에 닿지 못했거나, 앞단의 프록시가 서버 대신 답한 경우 */
export const unreachable = (error: unknown) => error instanceof ApiError && (error.status === 0 || error.status >= 502);
const offline = () => new ApiError(0, t('서버에 연결할 수 없습니다. 잠시 후 다시 해 주세요.'));

async function send(method: string, path: string, body?: unknown, wait?: number): Promise<Response> {
  const file = body instanceof Blob;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: {
        'Accept-Language': locale.value, // 서버의 안내 문구도 화면과 같은 언어로 받는다
        ...(keys.size && { 'X-OneLink-Keys': [...keys.values()].join(',') }),
        ...(body !== undefined && { 'Content-Type': file ? body.type.startsWith('image/') ? body.type : 'text/html' : 'application/json' }),
      },
      body: body === undefined || file ? body : JSON.stringify(body),
      keepalive: method === 'POST' && body === undefined, // 새 탭으로 넘어가도 끝까지 보낸다
      signal: wait ? AbortSignal.timeout(wait) : undefined,
    });
  } catch {
    throw offline();
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (response.status === 401 && !path.startsWith('/auth/')) onExpired();
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : t('요청을 처리하지 못했습니다.'));
  }
  return response;
}

/**
 * wait(밀리초)를 주면 그 안에 답이 없을 때 연결되지 않은 것으로 본다.
 * PATCH는 여러 번 해도 결과가 같다. 휴대폰이 끊긴 연결로 보내 답이 오지 않는 일이 있어, 기다리다 한 번 더 보낸다.
 */
export async function api<T = void>(method: string, path: string, body?: unknown, wait?: number): Promise<T> {
  if (method === 'PATCH' && !wait) {
    try {
      return await api<T>(method, path, body, 7000);
    } catch (error) {
      if (!(error instanceof ApiError) || error.status) throw error;
      return api<T>(method, path, body, 12_000);
    }
  }
  const response = await send(method, path, body, wait);
  if (response.status === 204) return undefined as T;
  try {
    return await response.json();
  } catch {
    throw offline(); // 받다가 끊겼거나 서버가 아닌 곳이 답했다
  }
}

/** 서버가 만든 파일을 받아 저장한다. 오류가 나면 화면에 남아 안내할 수 있다. */
export async function download(method: string, path: string, body?: unknown) {
  const response = await send(method, path, body);
  const link = document.createElement('a');
  link.href = URL.createObjectURL(await response.blob());
  link.download = /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') ?? '')?.[1] ?? 'onelink';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

export const message = (error: unknown) => (error instanceof Error ? error.message : t('알 수 없는 오류가 났습니다.'));

export interface About { version: string; extension: string; license: string }
export interface PackageLicense { name: string; version: string; license: string; text: string }
export interface Stats {
  bookmarks: number; favorites: number; broken: number; opened: number | null;
  categories: { id: number; name: string; color: string; space: Space; count: number; broken: number }[];
  states: Record<string, number>;
  months: { month: string; count: number }[];
  sites: { site: string; count: number }[];
  frequent: Bookmark[];
  server: { users: number; bookmarks: number; size: number } | null;
}
