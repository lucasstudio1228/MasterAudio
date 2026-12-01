import { useState, type DragEvent, type ReactNode } from 'react';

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

export function useDragReorder(ids: number[], onCommit: (ids: number[]) => void,
  disabled = false) {
  const [dragId, setDragId] = useState<number | null>(null);
  const [overId, setOverId] = useState<number | null>(null);
  const reset = () => { setDragId(null); setOverId(null); };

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
