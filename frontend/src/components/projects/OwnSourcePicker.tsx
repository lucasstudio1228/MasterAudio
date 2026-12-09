import { useMemo, useRef, useState } from 'react';

/** «📁 Tự tải nhạc gốc» khi tạo Mix Set / Track lẻ từ danh sách (2026-12-10).
 *  Tool tự tìm bài đôi khi chọn nhầm bản (sai ca sĩ / nhạc sĩ). Ở đây bạn đưa
 *  thẳng file bài hát chính xác cho từng bài: bài có file → tool BỎ QUA bước tự
 *  tìm & tải nhạc, giữ đúng tên + ca sĩ bạn gõ; các bước sau vẫn chạy như cũ. */

export const AUDIO_ACCEPT = '.wav,.flac,.mp3,.m4a,.aac,.ogg,.opus,.wma';
const AUDIO_EXTS = AUDIO_ACCEPT.split(',');

export type OwnAudioMap = Record<string, File>;

export function isAudioFile(f: File): boolean {
  const lower = f.name.toLowerCase();
  return AUDIO_EXTS.some((ext) => lower.endsWith(ext));
}

/** Bỏ dấu, ký tự lạ → chữ thường để so tên file với dòng bài. */
export function foldName(s: string): string {
  return s
    .normalize('NFD')
    .replace(/\p{M}/gu, '')   // bỏ dấu tiếng Việt (ký tự dấu sau NFD)
    .replace(/đ/gi, 'd')
    .toLowerCase()
    .replace(/\.[a-z0-9]{2,4}$/, '')
    .replace(/\b(official|audio|mv|lyrics?|hq|320kbps|lossless|flac)\b/g, ' ')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

function words(s: string): Set<string> {
  return new Set(foldName(s).split(' ').filter((w) => w.length > 0));
}

/** Điểm giống nhau 0..1 giữa tên file và dòng «Tên bài - Ca sĩ». Tên bài (phần
 *  dài nhất trước/sau dấu «-») phải khớp gần đủ thì mới tính. */
export function matchScore(fileName: string, line: string): number {
  const fw = words(fileName);
  if (!fw.size) return 0;
  const parts = line.split(/\s[-–—]\s/).map((p) => p.trim()).filter(Boolean);
  const lw = words(line);
  let hit = 0;
  lw.forEach((w) => { if (fw.has(w)) hit += 1; });
  const overall = lw.size ? hit / lw.size : 0;
  // Ít nhất một phần (tên bài hoặc ca sĩ) phải khớp trọn vẹn.
  const partOk = parts.some((p) => {
    const pw = words(p);
    if (!pw.size) return false;
    let n = 0;
    pw.forEach((w) => { if (fw.has(w)) n += 1; });
    return n === pw.size;
  });
  return partOk ? overall : overall * 0.5;
}

/** Tự ghép nhiều file với các dòng bài (mỗi file 1 bài, mỗi bài 1 file). */
export function autoMatch(files: File[], lines: string[], current: OwnAudioMap) {
  const next: OwnAudioMap = { ...current };
  const free = lines.filter((l) => !next[l]);
  const pairs: { file: File; line: string; score: number }[] = [];
  for (const file of files) {
    for (const line of free) {
      const score = matchScore(file.name, line);
      if (score >= 0.6) pairs.push({ file, line, score });
    }
  }
  pairs.sort((a, b) => b.score - a.score);
  const usedFiles = new Set<File>();
  for (const p of pairs) {
    if (usedFiles.has(p.file) || next[p.line]) continue;
    next[p.line] = p.file;
    usedFiles.add(p.file);
  }
  const unmatched = files.filter((f) => !usedFiles.has(f));
  return { next, unmatched };
}

function sizeLabel(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export default function OwnSourcePicker({
  lines,
  value,
  onChange,
}: {
  lines: string[];
  value: OwnAudioMap;
  onChange: (next: OwnAudioMap) => void;
}) {
  const [open, setOpen] = useState(false);
  const [drag, setDrag] = useState(false);
  const [note, setNote] = useState('');
  const [unmatched, setUnmatched] = useState<File[]>([]);
  const bulkInput = useRef<HTMLInputElement>(null);
  const count = useMemo(() => lines.filter((l) => value[l]).length, [lines, value]);

  function addMany(list: FileList | File[] | null) {
    const files = Array.from(list ?? []);
    const audio = files.filter(isAudioFile);
    const bad = files.length - audio.length;
    if (!audio.length) {
      setNote(bad ? 'Không có file nhạc nào (chỉ nhận .wav .flac .mp3 .m4a .aac .ogg .opus .wma).' : '');
      return;
    }
    const { next, unmatched: rest } = autoMatch(audio, lines, value);
    const got = audio.length - rest.length;
    onChange(next);
    setUnmatched(rest);
    setNote(
      `Đã tự ghép ${got}/${audio.length} file theo tên.` +
        (rest.length ? ` ${rest.length} file chưa ghép được — chọn bài cho chúng ở dưới.` : '') +
        (bad ? ` Bỏ qua ${bad} file không phải nhạc.` : '')
    );
    setOpen(true);
  }

  function setOne(line: string, file: File | null) {
    const next = { ...value };
    if (file) next[line] = file; else delete next[line];
    onChange(next);
    if (file) setUnmatched((u) => u.filter((f) => f !== file));
  }

  function assignUnmatched(file: File, line: string) {
    if (!line) return;
    const next = { ...value };
    const prev = next[line];
    next[line] = file;
    onChange(next);
    const rest = [...unmatched.filter((f) => f !== file), ...(prev ? [prev] : [])];
    setUnmatched(rest);
    if (!rest.length) setNote('Đã ghép xong tất cả file với bài.');
  }

  return (
    <div className="rounded-lg border border-white/10 bg-background/60">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left"
      >
        <span className="text-sm font-medium text-white">
          📁 Tự tải nhạc gốc <span className="text-xs font-normal text-gray-500">(không bắt buộc)</span>
        </span>
        <span className="flex items-center gap-2 text-xs">
          <span className={count ? 'rounded-full bg-emerald-500/20 px-2 py-0.5 text-emerald-300' : 'text-gray-500'}>
            {count}/{lines.length} bài dùng file của bạn
          </span>
          <span className="text-gray-400">{open ? '▲ Thu gọn' : '▼ Mở ra'}</span>
        </span>
      </button>

      {open && (
        <div className="space-y-2 border-t border-white/10 px-3 pb-3 pt-2">
          <p className="text-xs text-gray-500">
            Bài nào bạn đưa file vào thì tool <b>không tự tìm & tải nhạc</b> cho bài đó nữa — dùng
            đúng file của bạn, giữ đúng tên bài + ca sĩ bạn gõ. Các bước sau (lời, tempo, Suno,
            master, mix…) vẫn chạy như bình thường. Bài để trống thì tool tự tìm như cũ.
          </p>

          <div
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); addMany(e.dataTransfer.files); }}
            onClick={() => bulkInput.current?.click()}
            className={`cursor-pointer rounded-lg border border-dashed px-3 py-3 text-center text-xs ${
              drag ? 'border-emerald-400 bg-emerald-500/10 text-emerald-200' : 'border-white/20 text-gray-400 hover:border-white/40'
            }`}
          >
            Kéo thả <b>nhiều file nhạc</b> vào đây (hoặc bấm để chọn) — tool tự ghép file với bài
            theo tên file.
            <input
              ref={bulkInput}
              type="file"
              multiple
              accept={AUDIO_ACCEPT}
              className="hidden"
              onChange={(e) => { addMany(e.target.files); e.target.value = ''; }}
            />
          </div>
          {note && <p className="text-xs text-emerald-300">{note}</p>}

          {unmatched.length > 0 && (
            <div className="space-y-1 rounded-lg border border-amber-500/30 bg-amber-500/5 p-2">
              <p className="text-xs text-amber-200">File chưa ghép được — chọn bài cho từng file:</p>
              {unmatched.map((f) => (
                <div key={`${f.name}-${f.size}-${f.lastModified}`} className="flex items-center gap-2 text-xs">
                  <span className="min-w-0 flex-1 truncate text-gray-200" title={f.name}>🎵 {f.name}</span>
                  <select
                    className="max-w-[55%] rounded-md border border-white/10 bg-background px-2 py-1 text-xs text-white"
                    value=""
                    onChange={(e) => assignUnmatched(f, e.target.value)}
                  >
                    <option value="">— chọn bài —</option>
                    {lines.map((l, i) => (
                      <option key={l} value={l}>{i + 1}. {l}{value[l] ? ' (đã có file)' : ''}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="rounded px-1.5 text-gray-400 hover:bg-white/10 hover:text-white"
                    title="Bỏ file này"
                    onClick={() => setUnmatched((u) => u.filter((x) => x !== f))}
                  >
                    ✕
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="max-h-72 space-y-1 overflow-y-auto pr-1">
            {lines.map((line, idx) => {
              const file = value[line];
              return (
                <div
                  key={line}
                  className={`flex items-center gap-2 rounded-lg border px-2 py-1.5 ${
                    file ? 'border-emerald-500/50 bg-emerald-500/5' : 'border-white/10 bg-surface/40'
                  }`}
                >
                  <span className="w-6 shrink-0 text-right text-xs text-gray-500">{idx + 1}.</span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm text-white" title={line}>{line}</span>
                    {file ? (
                      <span className="block truncate text-[11px] text-emerald-300" title={file.name}>
                        📁 {file.name} · {sizeLabel(file.size)}
                      </span>
                    ) : (
                      <span className="block text-[11px] text-gray-500">tool tự tìm & tải</span>
                    )}
                  </span>
                  <label className="shrink-0 cursor-pointer rounded-md border border-white/15 px-2 py-1 text-xs text-gray-200 hover:bg-white/10">
                    {file ? 'Đổi file' : '📁 Chọn file'}
                    <input
                      type="file"
                      accept={AUDIO_ACCEPT}
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0] ?? null;
                        e.target.value = '';
                        if (f && !isAudioFile(f)) {
                          setNote(`«${f.name}» không phải file nhạc được hỗ trợ.`);
                          return;
                        }
                        setOne(line, f);
                      }}
                    />
                  </label>
                  {file && (
                    <button
                      type="button"
                      className="shrink-0 rounded px-1.5 text-xs text-gray-400 hover:bg-white/10 hover:text-white"
                      title="Bỏ file — để tool tự tìm bài này"
                      onClick={() => setOne(line, null)}
                    >
                      ✕
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
