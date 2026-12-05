import { useEffect, useRef, useState } from 'react';
import { useBrowserState, useSetBrowserHidden } from '../../api/browser';
import { useGlobalTasks } from '../../api/tasks';

// Ẩn/Hiện trình duyệt tự động (2026-12-05). Mặc định chạy ẨN (cửa sổ nằm ngoài
// màn hình, trang vẫn chạy). Cần người dùng xử lý / tác vụ lỗi → popup
// «Hiện trình duyệt» hoặc «Đóng».

/** Nút bật/tắt ở thanh tác vụ dưới đáy. */
export function BrowserToggleButton() {
  const { data, isError } = useBrowserState();
  const setHidden = useSetBrowserHidden();
  if (isError || !data) return null;
  const hidden = data.hidden;
  return (
    <button
      disabled={setHidden.isPending}
      onClick={() => setHidden.mutate(!hidden)}
      title={hidden
        ? `Trình duyệt tự động đang chạy ẨN (vẫn làm việc bình thường). Bấm để hiện cửa sổ lên màn hình.\nCửa sổ đang mở: ${data.windows}`
        : `Trình duyệt tự động đang HIỆN trên màn hình. Bấm để ẩn đi (vẫn chạy tiếp).\nCửa sổ đang mở: ${data.windows}`}
      className={`mr-auto rounded-md border px-3 py-1 text-[11px] font-semibold disabled:opacity-40 ${
        hidden
          ? 'border-white/15 bg-white/5 text-gray-300 hover:bg-white/10'
          : 'border-amber-400/40 bg-amber-950/40 text-amber-100 hover:bg-amber-900/60'}`}
    >
      {setHidden.isPending ? '⏳ …' : hidden ? '🖥 Hiện trình duyệt' : '🙈 Ẩn trình duyệt'}
      {data.windows > 0 && <span className="ml-1 font-normal opacity-60">({data.windows})</span>}
    </button>
  );
}

const SEEN_KEY = 'browser-attention-seen-ts';

interface Alert {
  key: string;
  title: string;
  message: string;
  ts: number;
}

/** Popup báo khi trình duyệt (đang ẩn) cần người dùng, hoặc một tác vụ bị lỗi. */
export function BrowserAlertPopup() {
  const { data } = useBrowserState();
  const { data: tasks } = useGlobalTasks();
  const setHidden = useSetBrowserHidden();
  const [seenTs, setSeenTs] = useState<number>(() => Number(localStorage.getItem(SEEN_KEY) || 0));
  const [dismissed, setDismissed] = useState<Set<string>>(() => new Set());
  const knownFailed = useRef<Set<string> | null>(null);
  const [failedAlerts, setFailedAlerts] = useState<Alert[]>([]);

  // Tác vụ lỗi MỚI (lỗi có sẵn lúc mở trang thì bỏ qua) khi trình duyệt đang ẩn.
  useEffect(() => {
    if (!tasks) return;
    const failed = (tasks.recent ?? []).filter((t) => t.status === 'failed');
    if (knownFailed.current === null) {
      knownFailed.current = new Set(failed.map((t) => t.id));
      return;
    }
    const fresh = failed.filter((t) => !knownFailed.current!.has(t.id));
    if (!fresh.length) return;
    fresh.forEach((t) => knownFailed.current!.add(t.id));
    if (!data?.hidden) return;
    setFailedAlerts((prev) => [...prev, ...fresh.map((t) => ({
      key: `task-${t.id}`,
      title: `Tác vụ bị lỗi: ${t.label}${t.project_id != null ? ` · #${t.project_id} ${t.project_name}` : ''}`,
      message: t.error || t.message || 'Không rõ lỗi.',
      ts: Date.now() / 1000,
    }))]);
  }, [tasks, data?.hidden]);

  const alerts: Alert[] = [
    ...(data?.attention ?? []).filter((a) => a.ts > seenTs).map((a) => ({
      key: `attn-${a.ts}-${a.id}`,
      title: 'Trình duyệt đang cần bạn xử lý',
      message: a.message,
      ts: a.ts,
    })),
    ...failedAlerts,
  ].filter((a) => !dismissed.has(a.key)).sort((a, b) => b.ts - a.ts);

  if (!alerts.length) return null;
  const top = alerts[0];

  const close = () => {
    const maxTs = Math.max(seenTs, ...alerts.filter((a) => a.key.startsWith('attn-')).map((a) => a.ts));
    localStorage.setItem(SEEN_KEY, String(maxTs));
    setSeenTs(maxTs);
    setDismissed(new Set([...dismissed, ...alerts.map((a) => a.key)]));
    setFailedAlerts([]);
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4">
      <div role="alertdialog" aria-label={top.title}
        className="w-full max-w-md rounded-xl border border-amber-400/40 bg-surface p-5 shadow-2xl">
        <div className="mb-2 text-base font-semibold text-amber-200">⚠️ {top.title}</div>
        <p className="max-h-48 overflow-auto whitespace-pre-wrap text-sm text-gray-200">{top.message}</p>
        {alerts.length > 1 && (
          <p className="mt-2 text-xs text-gray-400">(+{alerts.length - 1} thông báo khác)</p>
        )}
        {data?.hidden && (
          <p className="mt-3 text-xs text-gray-400">
            Trình duyệt đang chạy ẩn. Bấm «Hiện trình duyệt» để xem và tự xử lý
            (đăng nhập, xác minh…), xong có thể bấm «🙈 Ẩn trình duyệt» ở thanh dưới.
          </p>
        )}
        <div className="mt-4 flex justify-end gap-2">
          <button onClick={close}
            className="rounded-md border border-white/15 px-4 py-1.5 text-sm text-gray-300 hover:bg-white/10">
            Đóng
          </button>
          {data?.hidden && (
            <button
              disabled={setHidden.isPending}
              onClick={() => { setHidden.mutate(false); close(); }}
              className="rounded-md bg-amber-500 px-4 py-1.5 text-sm font-semibold text-black hover:bg-amber-400 disabled:opacity-50">
              🖥 Hiện trình duyệt
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
