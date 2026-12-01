import type { Track } from '../../types';
import { useDragReorder } from '../../hooks/useDragReorder';

interface Props {
  tracks: Track[];
  onDelete: (trackId: number) => void;
  onReorder?: (trackIds: number[]) => void;
  reordering?: boolean;
}

function fmtDuration(sec: number): string {
  const total = Math.round(sec);   // làm tròn TRƯỚC để 179.6s → 3:00, không ra 2:60
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function TrackList({ tracks, onDelete, onReorder, reordering = false }: Props) {
  const drag = useDragReorder(tracks.map((t) => t.id), (ids) => onReorder?.(ids),
    reordering || !onReorder);
  return (
    <div>
      {onReorder && tracks.length > 1 && (
        <p className="mb-1 text-xs text-gray-500">Giữ ⠿ kéo lên/xuống để đổi thứ tự phát trong video.</p>
      )}
      {tracks.length === 0 ? (
        <p className="text-sm text-gray-500">
          Chưa có bài nào — nhập file cover ở tab ① hoặc ② trước.
        </p>
      ) : (
        <ul className="space-y-1">
          {tracks.map((t, i) => {
            const dnd = drag.forRow(t.id);
            return (
            <li
              key={t.id}
              {...dnd.rowProps}
              className={`group flex items-center gap-3 rounded-lg px-2 py-1.5 text-sm hover:bg-surface-2 ${dnd.rowClass}`}
            >
              {onReorder && dnd.grip}
              <span className="w-5 text-right text-xs text-gray-500">{i + 1}.</span>
              <span title={t.is_lossy ? 'Lossy (MP3)' : t.format}>
                {t.is_lossy ? '⚠️' : '✅'}
              </span>
              <span className="flex-1 truncate text-gray-200" title={t.filename}>
                {t.filename}
              </span>
              <span className="text-xs text-gray-500">
                {(t.sample_rate / 1000).toFixed(1)}k
              </span>
              <span className="w-12 text-right text-gray-400">
                {fmtDuration(t.duration_seconds)}
              </span>
              <button
                onClick={() => onDelete(t.id)}
                className="opacity-0 transition group-hover:opacity-100"
                title="Remove track"
              >
                ✕
              </button>
            </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
