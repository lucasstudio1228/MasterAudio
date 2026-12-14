import { useRef, useState } from 'react';
import { Guide } from '../shared/Disclosure';
import { errText, useAddSources, useUploadOriginal, type SourceSong } from '../../api/sources';
import { isAudioFile, matchScore, AUDIO_ACCEPT } from '../projects/OwnSourcePicker';

// «📂 Kéo thả bài gốc có sẵn» (2026-12-10): thả nhiều file bài hát gốc CHÍNH XÁC cùng lúc.
// Tên file «Tên bài - Ca sĩ» → tool tự điền tên + ca sĩ. Bài đã có trong project thì thay
// bằng file của bạn; bài chưa có thì thêm mới. Bài nào có file của bạn → tool BỎ QUA bước
// tự tìm & tải nhạc, các bước sau (lời, tempo, Suno, master…) vẫn chạy như cũ.

const card = 'rounded-xl border border-white/5 bg-surface p-4';
const h2 = 'mb-3 text-sm font-semibold uppercase tracking-wide text-gray-400';
const btnSm = 'rounded-md bg-surface-2 px-2 py-1 text-xs text-gray-200 hover:bg-white/10 disabled:opacity-40';
const btnPrimary = 'rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-white hover:opacity-90 disabled:opacity-40';
const input = 'w-full rounded-lg border border-white/10 bg-surface-2 px-2 py-1 text-sm text-gray-100 outline-none focus:border-accent';

const NEW = 0; // target = 0 → thêm bài mới

/** «Tên bài - Ca sĩ (Official Audio).mp3» → tên bài + ca sĩ. */
export function splitFileName(name: string): { title: string; artist: string } {
  const i = name.lastIndexOf('.');
  const clean = (i < 0 ? name : name.slice(0, i))
    .replace(/[_]+/g, ' ')
    .replace(/\s*[([][^)\]]*(official|audio|lyrics?|mv|video|hq|320kbps|lossless)[^)\]]*[)\]]/gi, '')
    .replace(/\s*[([]\s*\d+\s*[)\]]\s*$/, '')
    .replace(/\s+/g, ' ')
    .trim()
    .normalize('NFC');
  const m = clean.match(/^(.+?)\s[-–—]\s(.+)$/);
  return m ? { title: m[1].trim(), artist: m[2].trim() } : { title: clean, artist: '' };
}

export const songLine = (s: SourceSong) =>
  s.title && s.artist ? `${s.title} - ${s.artist}` : s.title || s.query;

/** Bài trong project giống file nhất (chưa bị file khác chiếm) → id, hoặc 0 = bài mới. */
export function bestTarget(fileName: string, songs: SourceSong[], taken: Set<number>): number {
  let best = NEW;
  let bestScore = 0.6;
  for (const s of songs) {
    if (taken.has(s.id)) continue;
    const score = Math.max(matchScore(fileName, songLine(s)), s.query ? matchScore(fileName, s.query) : 0);
    if (score >= bestScore) { best = s.id; bestScore = score; }
  }
  return best;
}

type Row = {
  key: string;
  file: File;
  title: string;
  artist: string;
  target: number;
  state: 'ready' | 'uploading' | 'done' | 'error';
  note: string;
};

export default function OriginalDropPanel({ projectId, songs }: { projectId: number; songs: SourceSong[] }) {
  const add = useAddSources(projectId);
  const upload = useUploadOriginal(projectId);
  const pickRef = useRef<HTMLInputElement>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');

  // Bài tự nhập bản cover (manual) đã có file riêng → không ghép.
  const targets = songs.filter((s) => s.status !== 'manual');

  function addFiles(list: FileList | File[] | null) {
    const files = Array.from(list ?? []);
    if (!files.length) return;
    const audios = files.filter(isAudioFile);
    const skipped = files.length - audios.length;
    setRows((prev) => {
      const next = [...prev];
      const taken = new Set(next.filter((r) => r.state !== 'done' && r.target).map((r) => r.target));
      for (const f of audios) {
        const key = `${f.name}-${f.size}-${f.lastModified}`;
        if (next.some((r) => r.key === key && r.state !== 'done')) continue;
        const target = bestTarget(f.name, targets, taken);
        if (target) taken.add(target);
        const { title, artist } = splitFileName(f.name);
        next.push({ key, file: f, title, artist, target, state: 'ready', note: '' });
      }
      return next;
    });
    setMsg(skipped ? `Bỏ qua ${skipped} file không phải nhạc (chỉ nhận ${AUDIO_ACCEPT.split(',').join(' ')}).` : '');
  }

  const patch = (key: string, p: Partial<Row>) =>
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, ...p } : r)));

  async function uploadAll() {
    setBusy(true);
    setMsg('');
    let ok = 0;
    for (const r of rows) {
      if (r.state === 'done' || (!r.target && !r.title.trim())) continue;
      patch(r.key, { state: 'uploading', note: '' });
      try {
        let id = r.target;
        if (!id) {
          const line = r.artist.trim() ? `${r.title.trim()} - ${r.artist.trim()}` : r.title.trim();
          const res = await add.mutateAsync({ text: line, start: false });
          id = res.ids[0];
          if (!id) throw new Error('Không thêm được bài này (có thể bị trùng).');
        }
        await upload.mutateAsync({ id, file: r.file, start: true });
        patch(r.key, { state: 'done', target: id, note: r.target ? '✅ Đã thay bằng file của bạn' : '✅ Đã thêm bài mới' });
        ok += 1;
      } catch (e) {
        patch(r.key, { state: 'error', note: errText(e) });
      }
    }
    setBusy(false);
    if (ok) setMsg(`Đã nhập ${ok} bài gốc. Tool không tự tìm & tải nhạc cho các bài này nữa — chỉ lấy lời (nếu thiếu) và xuất tempo, xem ở danh sách bên phải.`);
  }

  const pending = rows.filter((r) => r.state !== 'done');
  const ready = pending.filter((r) => r.target || r.title.trim());
  const takenBy = (id: number, key: string) => rows.some((r) => r.key !== key && r.state !== 'done' && r.target === id);

  return (
    <div className={card}>
      <h2 className={h2}>📂 Kéo thả bài gốc có sẵn</h2>
      <p className="text-xs text-gray-400">
        Đã có sẵn file bài gốc đúng? Kéo vào đây (nhiều bài cùng lúc được). Tên file nên là «<b>Tên bài - Ca sĩ</b>».
      </p>
      <Guide>
        Bài đã có trong project thì tool <b>thay bằng file của bạn</b>, bài chưa có thì <b>thêm mới</b>.
        Các bài này tool không tự tìm &amp; tải nhạc nữa; các bước sau vẫn chạy như thường.
      </Guide>

      <div
        role="button"
        tabIndex={0}
        onClick={() => pickRef.current?.click()}
        onKeyDown={(e) => { if (e.key === 'Enter') pickRef.current?.click(); }}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); addFiles(e.dataTransfer.files); }}
        className={`mt-3 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-3 py-6 text-center text-sm ${
          over ? 'border-accent bg-accent/10 text-white' : 'border-white/15 bg-background text-gray-400'
        }`}
      >
        <span className="text-3xl">🎵</span>
        <span className="mt-1">Kéo thả file bài hát gốc vào đây</span>
        <span className="text-xs text-gray-500">hoặc bấm để chọn · .wav .mp3 .flac .m4a .aac .ogg</span>
      </div>
      <input ref={pickRef} type="file" multiple className="hidden" accept={`${AUDIO_ACCEPT},audio/*`}
        onChange={(e) => { const f = e.target.files; addFiles(f ? Array.from(f) : null); e.target.value = ''; }} />

      {rows.length > 0 && (
        <div className="mt-3 space-y-2">
          {rows.map((r) => {
            const locked = r.state === 'uploading' || r.state === 'done';
            return (
              <div key={r.key}
                className={`rounded-lg border px-3 py-2 ${
                  r.state === 'done' ? 'border-emerald-500/30 bg-emerald-500/5'
                    : r.state === 'error' ? 'border-red-500/30 bg-red-500/5' : 'border-white/10 bg-background'
                }`}>
                <div className="truncate text-xs text-gray-400" title={r.file.name}>🎧 {r.file.name}</div>
                <select className={`${input} mt-1`} value={r.target} disabled={locked}
                  onChange={(e) => patch(r.key, { target: Number(e.target.value) })}>
                  <option value={NEW}>➕ Thêm bài mới vào project</option>
                  {targets.map((s) => (
                    <option key={s.id} value={s.id} disabled={takenBy(s.id, r.key)}>
                      ↻ Thay file cho bài {songs.indexOf(s) + 1}. {songLine(s)}{s.user_audio ? ' (đang dùng file của bạn)' : ''}
                    </option>
                  ))}
                </select>
                {!r.target && (
                  <div className="mt-1 grid grid-cols-2 gap-2">
                    <input className={input} value={r.title} disabled={locked}
                      onChange={(e) => patch(r.key, { title: e.target.value })} placeholder="Tên bài (bắt buộc)" />
                    <input className={input} value={r.artist} disabled={locked}
                      onChange={(e) => patch(r.key, { artist: e.target.value })} placeholder="Ca sĩ" />
                  </div>
                )}
                <div className="mt-1 flex items-center gap-2 text-xs">
                  {r.state === 'uploading' && <span className="text-amber-300">⏳ Đang tải file lên…</span>}
                  {r.note && <span className={r.state === 'error' ? 'text-red-300' : 'text-emerald-300'}>{r.note}</span>}
                  <span className="flex-1" />
                  {!locked && (
                    <button className={btnSm} disabled={busy}
                      onClick={() => setRows((prev) => prev.filter((x) => x.key !== r.key))}>✕ Bỏ</button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {pending.length > 0 && (
          <button className={btnPrimary} disabled={busy || ready.length === 0} onClick={() => void uploadAll()}>
            {busy ? '⏳ Đang nhập…' : `⬆ Nhập ${ready.length} bài gốc`}
          </button>
        )}
        {rows.some((r) => r.state === 'done') && !busy && (
          <button className={btnSm} onClick={() => setRows((prev) => prev.filter((r) => r.state !== 'done'))}>
            Dọn danh sách đã nhập
          </button>
        )}
      </div>
      {msg && <p className="mt-2 text-xs text-cyan-200">{msg}</p>}
    </div>
  );
}
