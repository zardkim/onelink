import { computed, ref } from 'vue';
import { bookmarks, categories } from './board';
import { entry } from './searchIndex';
import { loadBoard } from './store';

const round = ref(0);
/** 지금 공간의 검색 색인. 처음 찾을 때 만들고, 북마크나 태그가 바뀌면 다시 만든다. 히든 카테고리의 것은 들어가지 않는다. */
export const base = computed(() => {
  void round.value;
  const names = new Map(categories.value.map((c) => [c.id, c.name]));
  return { entries: bookmarks.value.map((b) => entry(b, names.get(b.category_id))), at: new Date().toISOString() };
});
/** 서버에서 목록을 다시 받아 처음부터 만든다. */
export async function reindex() {
  await loadBoard();
  round.value++;
}
