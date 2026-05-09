const STORAGE_KEY = "si_zhu_guest_id_v1";

/** 每个浏览器持久化一个游客 ID（刷新不丢） */
export function getOrCreateGuestId(): string {
  try {
    let id = localStorage.getItem(STORAGE_KEY);
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem(STORAGE_KEY, id);
    }
    return id;
  } catch {
    return `guest_${Date.now()}_${Math.random().toString(36).slice(2, 12)}`;
  }
}
