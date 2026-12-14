import { useEffect, useRef, type ReactNode } from 'react';

/** Khung hướng dẫn thu gọn: mặc định chỉ hiện 1 dòng «ℹ️ Hướng dẫn», bấm mới mở chữ dài. */
export function Guide({ title = 'Hướng dẫn', children, className = 'mt-3' }:
  { title?: string; children: ReactNode; className?: string }) {
  return (
    <details className={`group rounded-lg border border-white/5 bg-surface-2/30 text-xs text-gray-400 ${className}`}>
      <summary className="cursor-pointer select-none list-none px-3 py-1.5 text-gray-400 hover:text-gray-200">
        <span className="inline-block transition-transform group-open:rotate-90">▸</span> ℹ️ {title}
      </summary>
      <div className="space-y-1 px-3 pb-2 pt-1 leading-relaxed">{children}</div>
    </details>
  );
}

/** Nhóm công cụ ít dùng: thu gọn thành 1 thanh, bấm để mở. */
export function ToolsGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="group rounded-xl border border-white/5 bg-surface">
      <summary className="cursor-pointer select-none list-none px-4 py-3 text-sm font-semibold uppercase tracking-wide text-gray-400 hover:text-gray-200">
        <span className="inline-block transition-transform group-open:rotate-90">▸</span> {title}
      </summary>
      <div className="space-y-4 px-2 pb-2">{children}</div>
    </details>
  );
}

/** Nút «⋯ Thêm» mở danh sách nút phụ. Bấm 1 nút trong danh sách thì tự đóng lại. */
export function MoreMenu({ children, label = '⋯ Thêm', summaryClass }:
  { children: ReactNode; label?: ReactNode; summaryClass?: string }) {
  const ref = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (ref.current?.open && !ref.current.contains(e.target as Node)) ref.current.open = false;
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);
  return (
    <details ref={ref} className="relative">
      <summary className={`cursor-pointer select-none list-none ${summaryClass
        ?? 'rounded-md bg-surface-2 px-2.5 py-1 text-xs text-gray-300 hover:bg-white/10'}`}>
        {label}
      </summary>
      <div
        className="absolute right-0 z-30 mt-1 flex w-max min-w-[220px] max-w-[340px] flex-col gap-1 rounded-lg border border-white/10 bg-[#1f2338] p-1.5 shadow-xl [&>button]:w-full [&>button]:text-left"
        onClick={(e) => {
          if ((e.target as HTMLElement).closest('button') && ref.current) ref.current.open = false;
        }}
      >
        {children}
      </div>
    </details>
  );
}
