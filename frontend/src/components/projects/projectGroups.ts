// Gom & lọc project trên trang Projects (2026-11-30): theo ngày tạo, theo lô
// sản xuất, theo tình trạng, và ô tìm kiếm.
import type { Project, ProjectProgress } from '../../types';

export type ViewMode = 'date' | 'batch';
export type StatusFilter = 'all' | 'doing' | 'half' | 'problem' | 'done' | 'new';

export const STATUS_FILTERS: [StatusFilter, string][] = [
  ['all', 'Mọi tình trạng'],
  ['doing', '⏳ Đang làm'],
  ['half', '⏸ Làm dở'],
  ['problem', '⚠️ Lỗi / cần xử lý'],
  ['done', '✅ Xong'],
  ['new', '🆕 Chưa chạy'],
];

/** Tình trạng project (theo trang tiến độ) → 1 trong 4 nhóm lọc. */
export function statusOf(progress?: ProjectProgress): Exclude<StatusFilter, 'all'> {
  const state = progress?.state ?? 'unknown';
  if (['running', 'paused', 'queued'].includes(state)) return 'doing';
  if (state === 'stopped') return 'half';          // xong vài bước, chờ bấm chạy tiếp
  if (['error', 'blocked'].includes(state)) return 'problem';
  if (state === 'done') return 'done';
  return 'new';
}

/** Giờ trong DB là UTC nhưng API trả không kèm múi giờ → thêm 'Z' trước khi đọc. */
export function createdAt(p: Project): Date {
  const raw = p.created_at || '';
  const hasZone = /[zZ]|[+-]\d\d:?\d\d$/.test(raw.slice(10));
  const date = new Date(hasZone ? raw : `${raw}Z`);
  return Number.isNaN(date.getTime()) ? new Date(0) : date;
}

const pad = (n: number) => String(n).padStart(2, '0');
export const fmtDay = (d: Date) => `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}`;
export const fmtTime = (d: Date) => `${pad(d.getHours())}:${pad(d.getMinutes())}`;
const monthLabel = (d: Date) => `Tháng ${d.getMonth() + 1}/${d.getFullYear()}`;
const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** Bỏ dấu + chữ thường để tìm «son tung» ra «Sơn Tùng». */
export function fold(text: string): string {
  return (text || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
}

export function matchesSearch(p: Project, query: string): boolean {
  const q = fold(query.trim());
  if (!q) return true;
  const hay = fold(`${p.name} ${p.music_style ?? ''} #${p.id}`);
  return q.split(/\s+/).every((word) => hay.includes(word));
}

export interface Section {
  key: string;
  title: string;
  subtitle?: string;
  projects: Project[];
}

function dateBucket(d: Date, now: Date): { key: string; title: string } {
  const days = Math.round((startOfDay(now).getTime() - startOfDay(d).getTime()) / 86_400_000);
  if (days <= 0) return { key: 'today', title: 'Hôm nay' };
  if (days === 1) return { key: 'yesterday', title: 'Hôm qua' };
  if (days < 7) return { key: 'week', title: '7 ngày qua' };
  return { key: `m${d.getFullYear()}-${d.getMonth()}`, title: monthLabel(d) };
}

/** Mới nhất lên đầu; nhóm theo Hôm nay / Hôm qua / 7 ngày qua / từng tháng. */
export function groupByDate(projects: Project[], now = new Date()): Section[] {
  const sections: Section[] = [];
  const index = new Map<string, Section>();
  for (const p of sortNewest(projects)) {
    const { key, title } = dateBucket(createdAt(p), now);
    let section = index.get(key);
    if (!section) {
      section = { key, title, projects: [] };
      index.set(key, section);
      sections.push(section);
    }
    section.projects.push(p);
  }
  return sections;
}

/** Mỗi lô (cùng batch_id) 1 nhóm; project tạo tay gom theo tháng. Lô mới nhất lên đầu. */
export function groupByBatch(projects: Project[]): Section[] {
  const sections: Section[] = [];
  const index = new Map<string, Section>();
  for (const p of sortNewest(projects)) {
    const d = createdAt(p);
    const key = p.batch_id ? `b:${p.batch_id}` : `manual:${d.getFullYear()}-${d.getMonth()}`;
    let section = index.get(key);
    if (!section) {
      section = p.batch_id
        ? { key, title: `📦 Lô ngày ${fmtDay(d)} lúc ${fmtTime(d)}`, projects: [] }
        : { key, title: `✋ Tạo riêng — ${monthLabel(d)}`, projects: [] };
      index.set(key, section);
      sections.push(section);
    }
    section.projects.push(p);
  }
  return sections;
}

export function sortNewest(projects: Project[]): Project[] {
  return [...projects].sort((a, b) => createdAt(b).getTime() - createdAt(a).getTime() || b.id - a.id);
}

/** «6 project · 4 xong · 1 cần xử lý · 1 đang làm» cho đầu mỗi nhóm. */
export function sectionSummary(projects: Project[],
                               progressOf: (id: number) => ProjectProgress | undefined): string {
  const count = { doing: 0, half: 0, problem: 0, done: 0, new: 0 };
  projects.forEach((p) => { count[statusOf(progressOf(p.id))] += 1; });
  const parts = [`${projects.length} project`];
  if (count.done) parts.push(`${count.done} xong`);
  if (count.doing) parts.push(`${count.doing} đang làm`);
  if (count.half) parts.push(`${count.half} làm dở`);
  if (count.problem) parts.push(`${count.problem} lỗi`);
  if (count.new) parts.push(`${count.new} chưa chạy`);
  return parts.join(' · ');
}
