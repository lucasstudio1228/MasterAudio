import { useEffect, useRef, useState, type DragEvent, type ReactNode } from 'react';

// Kéo-thả sắp xếp thứ tự bài (2026-12-01). Chỉ nút cầm ⠿ kéo được — ô nhập lời
// bên trong hàng vẫn bôi đen/sửa chữ bình thường. Thả lên hàng nào thì bài kéo
// chiếm chỗ hàng đó.

/** Chuyển ``from`` tới chỗ của ``to`` (kéo xuống → đứng sau, kéo lên → đứng trước). */
export function moveId(ids: number[], from: number, to: number): number[] {
  const i = ids.indexOf(from);
  const j = ids.indexOf(to);
  if (i < 0 || j < 0 || i === j) return ids;
  const out = ids.filter((x) => x !== from);
  out.splice(out.indexOf(to) + (i < j ? 1 : 0), 0, from);
  return out;
}

/** Danh sách đang hiện chỉ là một phần (đã lọc) → đặt thứ tự mới vào đúng các ô
 *  của phần đó trong danh sách đầy đủ, mục bị ẩn giữ nguyên chỗ. */
export function mergeSubsetOrder(full: number[], subsetNew: number[]): number[] {
  const keep = new Set(subsetNew);
  let k = 0;
  return full.map((x) => (keep.has(x) ? subsetNew[k++] : x));
}

export interface RowDnd {
  rowProps: {
    onDragOver: (e: DragEvent) => void;
    onDrop: (e: DragEvent) => void;
  };
  rowClass: string;
  grip: ReactNode;
}

// Tự cuộn khi đang kéo (2026-12-01): đưa chuột gần mép trên/dưới khung đang
// cuộn → trang tự chạy theo, càng sát mép càng nhanh.
const EDGE = 90;        // px tính từ mép bắt đầu tự cuộn
const MAX_SPEED = 28;   // px mỗi khung hình khi chạm sát mép

function scrollables(el: Element | null): HTMLElement[] {
  const out: HTMLElement[] = [];
  for (let n = el as HTMLElement | null; n && n !== document.body; n = n.parentElement) {
    const oy = getComputedStyle(n).overflowY;
    if ((oy === 'auto' || oy === 'scroll') && n.scrollHeight > n.clientHeight) out.push(n);
  }
  const root = document.scrollingElement as HTMLElement | null;
  if (root && root.scrollHeight > root.clientHeight) out.push(root);
  return out;
}

function useAutoScrollWhileDragging(active: boolean, source: { current: Element | null }) {
  useEffect(() => {
    if (!active) return;
    let y = -1;
    let target: Element | null = null;
    let raf = 0;
    const onOver = (e: globalThis.DragEvent) => { y = e.clientY; target = e.target as Element; };
    const tick = () => {
      if (y >= 0) {
        // Cuộn khung chứa danh sách đang kéo (chuột có thể đang ở thanh cố định
        // phía dưới, nằm ngoài khung cuộn).
        for (const box of scrollables(source.current ?? target)) {
          const isRoot = box === document.scrollingElement;
          const r = isRoot ? { top: 0, bottom: window.innerHeight } : box.getBoundingClientRect();
          const top = Math.max(r.top, 0);
          const bottom = Math.min(r.bottom, window.innerHeight);
          let dy = 0;
          if (y < top + EDGE) dy = -MAX_SPEED * Math.min(1, (top + EDGE - y) / EDGE);
          else if (y > bottom - EDGE) dy = MAX_SPEED * Math.min(1, (y - (bottom - EDGE)) / EDGE);
          if (dy === 0) break;
          const before = box.scrollTop;
          box.scrollTop = before + dy;
          if (box.scrollTop !== before) break;   // khung này cuộn được → xong
        }
      }
      raf = requestAnimationFrame(tick);
    };
    document.addEventListener('dragover', onOver);
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener('dragover', onOver);
    };
  }, [active, source]);
}

export function useDragReorder(ids: number[], onCommit: (ids: number[]) => void,
  disabled = false) {
  const [dragId, setDragId] = useState<number | null>(null);
  const [overId, setOverId] = useState<number | null>(null);
  const reset = () => { setDragId(null); setOverId(null); };
  const sourceEl = useRef<Element | null>(null);
  useAutoScrollWhileDragging(dragId !== null, sourceEl);

  const forRow = (id: number): RowDnd => ({
    rowProps: {
      onDragOver: (e) => {
        if (dragId === null) return;
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
        if (overId !== id) setOverId(id);
      },
      onDrop: (e) => {
        if (dragId === null) return;
        e.preventDefault();
        const next = moveId(ids, dragId, id);
        reset();
        if (next !== ids) onCommit(next);
      },
    },
    rowClass: dragId === id ? 'opacity-40'
      : overId === id && dragId !== null
        ? (ids.indexOf(dragId) < ids.indexOf(id)
          ? 'shadow-[inset_0_-3px_0_0_rgb(96,165,250)]'
          : 'shadow-[inset_0_3px_0_0_rgb(96,165,250)]')
        : '',
    grip: (
      <span
        draggable={!disabled}
        onDragStart={(e) => {
          setDragId(id);
          sourceEl.current = e.currentTarget;
          e.dataTransfer.effectAllowed = 'move';
          e.dataTransfer.setData('text/plain', String(id));
        }}
        onDragEnd={reset}
        title={disabled ? 'Đang lưu thứ tự…' : 'Kéo thả để đổi thứ tự bài'}
        aria-label="Kéo để đổi thứ tự"
        className={`shrink-0 select-none px-0.5 text-base leading-none text-gray-500 ${
          disabled ? 'opacity-30' : 'cursor-grab hover:text-white active:cursor-grabbing'}`}>
        ⠿
      </span>
    ),
  });

  return { forRow, dragging: dragId !== null };
}
