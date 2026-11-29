import { useMemo, useState } from 'react';
import type { SongOption } from '../../types';

/** «🎛️ Tuỳ chỉnh từng bài» khi tạo Mix Set / Track lẻ từ danh sách (2026-11-29).
 *  Mỗi bài 1 dòng: Thể loại · Phong cách · Nhạc cụ · Chủ đề. Ô để trống = theo
 *  cài đặt chung của lô (hiện chữ xám). Bài có cài đặt riêng được viền màu. */

export const NO_INSTRUMENT = '__no_creative_instrument__';
const INHERIT = '__inherit__';
const AI = '__ai__';
const CUSTOM = '__custom__';

export const INSTRUMENT_OPTIONS = [
  'Saxophone', 'Flute (Sáo)', 'Bass', 'Piano', 'Acoustic Guitar',
  'Electric Guitar', 'Violin', 'Cello', 'Trumpet',
];

export const COVER_STYLE_OPTIONS: { value: NonNullable<SongOption['cover_style']>; label: string }[] = [
  { value: 'ballad', label: 'Ballad (nhẹ nhàng, chậm)' },
  { value: 'remix', label: 'Remix (sôi động)' },
  { value: 'acoustic', label: 'Acoustic (mộc)' },
  { value: 'original', label: 'Giữ nguyên phong cách' },
];

export type SongOptionMap = Record<string, SongOption>;

/** Bài có ít nhất 1 lựa chọn riêng? */
export function hasCustom(o: SongOption | undefined): boolean {
  return Boolean(o && (o.music_style?.trim() || o.cover_style || o.theme?.trim()
    || o.featured_instrument !== undefined));
}

/** Map → danh sách gửi lên máy chủ (chỉ bài có cài đặt riêng). */
export function songOptionsPayload(lines: string[], map: SongOptionMap): SongOption[] {
  return lines.filter((l) => hasCustom(map[l])).map((l) => {
    const o = map[l];
    return {
      line: l,
      music_style: o.music_style?.trim() || undefined,
      cover_style: o.cover_style || undefined,
      theme: o.theme?.trim() || undefined,
      featured_instrument: o.featured_instrument === undefined ? undefined : o.featured_instrument.trim(),
    };
  });
}

function instrumentSelectValue(v: string | undefined, custom: boolean): string {
  if (custom) return CUSTOM;
  if (v === undefined) return INHERIT;
  if (v === '') return AI;
  if (v === NO_INSTRUMENT) return NO_INSTRUMENT;
  return INSTRUMENT_OPTIONS.includes(v) ? v : CUSTOM;
}

function instrumentFromSelect(sel: string): string | undefined {
  if (sel === INHERIT) return undefined;
  if (sel === AI) return '';
  return sel; // NO_INSTRUMENT hoặc tên nhạc cụ
}

/** Ô chọn nhạc cụ: theo chung / AI tự chọn / không thêm / danh sách / Khác (tự nhập). */
function InstrumentPicker({
  value, onChange, inheritLabel, className,
}: {
  value: string | undefined;
  onChange: (v: string | undefined) => void;
  inheritLabel: string;
  className: string;
}) {
  const [customPicked, setCustom] = useState(false);
  // «Khác…» chỉ còn hiệu lực khi bài vẫn có giá trị (bấm ↺ → về «theo chung»).
  const custom = value !== undefined && (customPicked
    || (value !== '' && value !== NO_INSTRUMENT && !INSTRUMENT_OPTIONS.includes(value)));
  return (
    <div className="flex gap-1">
      <select
        className={className}
        value={instrumentSelectValue(value, custom)}
        onChange={(e) => {
          if (e.target.value === CUSTOM) { setCustom(true); onChange(''); return; }
          setCustom(false);
          onChange(instrumentFromSelect(e.target.value));
        }}
      >
        <option value={INHERIT}>{inheritLabel}</option>
        <option value={AI}>🤖 AI tự chọn</option>
        <option value={NO_INSTRUMENT}>🚫 Không thêm nhạc cụ</option>
        <optgroup label="Chỉ định nhạc cụ">
          {INSTRUMENT_OPTIONS.map((i) => <option key={i} value={i}>{i}</option>)}
        </optgroup>
        <option value={CUSTOM}>Khác (tự nhập)…</option>
      </select>
      {custom && (
        <input
          className={className}
          value={value ?? ''}
          maxLength={80}
          onChange={(e) => onChange(e.target.value)}
          placeholder="vd: Đàn bầu, Harmonica…"
          autoFocus
        />
      )}
    </div>
  );
}

export default function SongOptionsEditor({
  lines,
  value,
  onChange,
  genres,
  defaultGenre,
  defaultTheme,
  defaultInstrumentAuto,
  singles,
}: {
  lines: string[];
  value: SongOptionMap;
  onChange: (next: SongOptionMap) => void;
  genres: string[];
  defaultGenre: string;
  defaultTheme: string;
  defaultInstrumentAuto: boolean;
  singles: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [bulk, setBulk] = useState<SongOption>({ line: '' });
  const [bulkKey, setBulkKey] = useState(0); // đổi key → làm mới ô nhạc cụ hàng loạt

  const customCount = useMemo(() => lines.filter((l) => hasCustom(value[l])).length, [lines, value]);
  const fieldCls =
    'w-full min-w-0 rounded-md border border-white/10 bg-background px-2 py-1.5 text-xs text-white outline-none focus:border-accent';
  const genreInherit = `Theo chung: ${defaultGenre.trim() || 'chưa chọn'}`;
  const themeInherit = `Theo chung: ${defaultTheme.trim()
    || (singles ? 'AI vẽ theo tên bài' : 'AI tự chọn mạch')}`;
  const instrumentInherit = `Theo chung (${defaultInstrumentAuto ? 'AI tự chọn' : 'không thêm'})`;

  function update(line: string, patch: Partial<SongOption>) {
    onChange({ ...value, [line]: { ...(value[line] ?? { line }), ...patch, line } });
  }
  function reset(line: string) {
    const next = { ...value };
    delete next[line];
    onChange(next);
  }
  function toggle(line: string) {
    const next = new Set(selected);
    if (next.has(line)) next.delete(line); else next.add(line);
    setSelected(next);
  }
  function applyBulk() {
    const next = { ...value };
    for (const l of selected) {
      const cur = next[l] ?? { line: l };
      next[l] = {
        ...cur,
        ...(bulk.music_style?.trim() ? { music_style: bulk.music_style.trim() } : {}),
        ...(bulk.cover_style ? { cover_style: bulk.cover_style } : {}),
        ...(bulk.theme?.trim() ? { theme: bulk.theme.trim() } : {}),
        ...(bulk.featured_instrument !== undefined ? { featured_instrument: bulk.featured_instrument } : {}),
        line: l,
      };
    }
    onChange(next);
    setSelected(new Set());
    setBulk({ line: '' });
    setBulkKey((k) => k + 1);
  }
  const bulkHasValue = Boolean(bulk.music_style?.trim() || bulk.cover_style || bulk.theme?.trim()
    || bulk.featured_instrument !== undefined);
  const allSelected = lines.length > 0 && selected.size === lines.length;

  if (!lines.length) return null;

  return (
    <div className="rounded-lg border border-white/10 bg-background/60">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left"
      >
        <span className="text-sm font-medium text-white">
          🎛️ Tuỳ chỉnh từng bài <span className="text-xs font-normal text-gray-500">(không bắt buộc)</span>
        </span>
        <span className="flex items-center gap-2 text-xs">
          <span className={customCount ? 'rounded-full bg-accent/20 px-2 py-0.5 text-accent' : 'text-gray-500'}>
            {customCount}/{lines.length} bài có cài đặt riêng
          </span>
          <span className="text-gray-400">{open ? '▲ Thu gọn' : '▼ Mở ra'}</span>
        </span>
      </button>

      {open && (
        <div className="space-y-2 border-t border-white/10 px-3 pb-3 pt-2">
          <p className="text-xs text-gray-500">
            Mỗi bài chọn riêng <b>Thể loại · Phong cách · Nhạc cụ · Chủ đề</b>. Ô nào để trống
            (chữ xám) thì bài đó <b>theo cài đặt chung</b> ở trên. Bài đã chỉnh riêng có viền màu.
          </p>

          <div className="flex flex-wrap items-center gap-3 text-xs text-gray-300">
            <label className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={() => setSelected(allSelected ? new Set() : new Set(lines))}
              />
              Chọn tất cả
            </label>
            {customCount > 0 && (
              <button
                type="button"
                className="rounded px-2 py-0.5 text-gray-400 hover:bg-white/10 hover:text-white"
                onClick={() => onChange({})}
              >
                ↺ Bỏ hết cài đặt riêng
              </button>
            )}
          </div>

          {selected.size > 0 && (
            <div className="space-y-2 rounded-lg border border-accent/40 bg-accent/10 p-2">
              <p className="text-xs font-medium text-white">
                Áp dụng nhanh cho {selected.size} bài đã chọn (ô nào để trống thì giữ nguyên):
              </p>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <input
                  className={fieldCls}
                  list="song-opt-genres"
                  value={bulk.music_style ?? ''}
                  maxLength={60}
                  onChange={(e) => setBulk({ ...bulk, music_style: e.target.value })}
                  placeholder="Thể loại…"
                />
                <select
                  className={fieldCls}
                  value={bulk.cover_style ?? ''}
                  onChange={(e) => setBulk({ ...bulk, cover_style: e.target.value as SongOption['cover_style'] })}
                >
                  <option value="">Phong cách…</option>
                  {COVER_STYLE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
                <InstrumentPicker
                  key={bulkKey}
                  value={bulk.featured_instrument}
                  onChange={(v) => setBulk({ ...bulk, featured_instrument: v })}
                  inheritLabel="Nhạc cụ…"
                  className={fieldCls}
                />
                <input
                  className={fieldCls}
                  value={bulk.theme ?? ''}
                  maxLength={300}
                  onChange={(e) => setBulk({ ...bulk, theme: e.target.value })}
                  placeholder="Chủ đề…"
                />
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  className="rounded-md px-3 py-1 text-xs text-gray-300 hover:bg-white/10"
                  onClick={() => setSelected(new Set())}
                >
                  Bỏ chọn
                </button>
                <button
                  type="button"
                  disabled={!bulkHasValue}
                  className="rounded-md bg-accent px-3 py-1 text-xs font-medium text-white disabled:opacity-40"
                  onClick={applyBulk}
                >
                  ✓ Áp dụng cho {selected.size} bài
                </button>
              </div>
            </div>
          )}

          <datalist id="song-opt-genres">
            {genres.map((g) => <option key={g} value={g} />)}
          </datalist>

          <div className="max-h-[45vh] space-y-2 overflow-y-auto pr-1">
            {lines.map((line, idx) => {
              const o = value[line];
              const custom = hasCustom(o);
              return (
                <div
                  key={line}
                  className={`rounded-lg border p-2 ${
                    custom ? 'border-accent/60 bg-accent/5' : 'border-white/10 bg-surface/40'
                  }`}
                >
                  <div className="mb-1.5 flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={selected.has(line)}
                      onChange={() => toggle(line)}
                      aria-label={`Chọn bài ${line}`}
                    />
                    <span className="w-6 shrink-0 text-right text-xs text-gray-500">{idx + 1}.</span>
                    <span className="min-w-0 flex-1 truncate text-sm text-white" title={line}>{line}</span>
                    {custom ? (
                      <>
                        <span className="rounded-full bg-accent/20 px-2 py-0.5 text-[10px] text-accent">riêng</span>
                        <button
                          type="button"
                          className="rounded px-1.5 text-xs text-gray-400 hover:bg-white/10 hover:text-white"
                          title="Bỏ cài đặt riêng của bài này"
                          onClick={() => reset(line)}
                        >
                          ↺
                        </button>
                      </>
                    ) : (
                      <span className="text-[10px] text-gray-500">theo chung</span>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-2 pl-8 sm:grid-cols-4">
                    <label className="block">
                      <span className="mb-0.5 block text-[10px] text-gray-500">🎼 Thể loại</span>
                      <input
                        className={fieldCls}
                        list="song-opt-genres"
                        value={o?.music_style ?? ''}
                        maxLength={60}
                        onChange={(e) => update(line, { music_style: e.target.value })}
                        placeholder={genreInherit}
                      />
                    </label>
                    <label className="block">
                      <span className="mb-0.5 block text-[10px] text-gray-500">🎨 Phong cách</span>
                      <select
                        className={`${fieldCls} ${o?.cover_style ? '' : 'text-gray-500'}`}
                        value={o?.cover_style ?? ''}
                        onChange={(e) => update(line, { cover_style: e.target.value as SongOption['cover_style'] })}
                      >
                        <option value="">Theo chung</option>
                        {COVER_STYLE_OPTIONS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
                      </select>
                    </label>
                    <label className="block">
                      <span className="mb-0.5 block text-[10px] text-gray-500">🎷 Nhạc cụ thêm</span>
                      <InstrumentPicker
                        value={o?.featured_instrument}
                        onChange={(v) => update(line, { featured_instrument: v })}
                        inheritLabel={instrumentInherit}
                        className={`${fieldCls} ${o?.featured_instrument === undefined ? 'text-gray-500' : ''}`}
                      />
                    </label>
                    <label className="block">
                      <span className="mb-0.5 block text-[10px] text-gray-500">💭 Chủ đề</span>
                      <input
                        className={fieldCls}
                        value={o?.theme ?? ''}
                        maxLength={300}
                        onChange={(e) => update(line, { theme: e.target.value })}
                        placeholder={themeInherit}
                        title={o?.theme || themeInherit}
                      />
                    </label>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
