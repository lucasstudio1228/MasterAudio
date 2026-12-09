import { useEffect, useRef, useState } from 'react';
import type { AiSongsCreate, MixSetCreate, Project, ProjectCreate, ProjectKind } from '../../types';
import MusicLineSelect from '../shared/MusicLineSelect';
import { previewSongList } from '../../api/projects';
import SongOptionsEditor, { songOptionsPayload, type SongOptionMap } from './SongOptionsEditor';
import OwnSourcePicker, { type OwnAudioMap } from './OwnSourcePicker';

interface Props {
  open: boolean;
  initial?: Project;
  saving?: boolean;
  /** Đang gửi yêu cầu tạo lô (AI sinh ý tưởng có thể mất vài giây). */
  batchSaving?: boolean;
  batchError?: string | null;
  /** Project tạo tay luôn dừng ở trạng thái sẵn sàng; Mix Set dùng endpoint tự động riêng. */
  /** ownCovers = project «từ bài cover có sẵn» → mở thẳng chỗ kéo thả file cover. */
  onSubmit: (data: ProjectCreate, opts: { autoRun: boolean; ownCovers?: boolean }) => void;
  /** Bỏ qua → không hiện chế độ Mix Set (vd khi đang sửa project).
   *  autoRun=false → «Chỉ tạo, tôi tự chạy»: tạo sẵn project + bài, không chạy gì. */
  onSubmitBatch?: (data: MixSetCreate, opts: { autoRun: boolean }) => void;
  /** «🤖 Sáng tác bài mới bằng ChatGPT» (chỉ audio). Bỏ qua → không hiện lựa chọn này. */
  onSubmitAi?: (data: AiSongsCreate, opts: { autoRun: boolean }) => void;
  onClose: () => void;
}

const norm = (s: string) => s.trim().toLowerCase();
const genreNorm = (s: string) => {
  const value = norm(s).replace(/[-_]+/g, ' ').replace(/\s+/g, ' ');
  if (['mix việt', 'mix viet', 'viet mix'].includes(value)) return 'vietmix';
  if (['rnb', 'rhythm and blues'].includes(value)) return 'r&b';
  if (value === 'lo fi') return 'lofi';
  return value;
};
const CUSTOM = '__custom__';

/** File danh sách bài nhận được (Word, Excel, chữ thường, CSV). */
const LIST_EXTS = ['.txt', '.docx', '.doc', '.xlsx', '.xlsm', '.xls', '.csv'];
const LIST_ACCEPT = LIST_EXTS.join(',');

/** Catalog thể loại chuẩn của tool Cover. Lưu vào music_style — đầu vào
 *  profile BPM/groove/harmony/arrangement cho Suno. */
const COVER_GENRES = [
  'Ballad', 'Pop', 'R&B', 'Rock', 'Acoustic', 'Jazz', 'Blues', 'Lofi',
  'House', 'Deep House', 'Future House', 'Tropical House',
  'Vietmix', 'Dance Remix',
];

/** Chọn thể loại: danh sách cố định + «Khác (tự nhập)». */
function GenrePicker({
  value,
  onChange,
  className,
}: {
  value: string;
  onChange: (v: string) => void;
  className: string;
}) {
  const known = new Set(COVER_GENRES.map(genreNorm));
  const [custom, setCustom] = useState(Boolean(value) && !known.has(genreNorm(value)));
  const match = COVER_GENRES.find((g) => genreNorm(g) === genreNorm(value));
  return (
    <>
      <select
        className={className}
        value={custom ? CUSTOM : (match ?? '')}
        onChange={(e) => {
          if (e.target.value === CUSTOM) {
            setCustom(true);
            onChange('');
          } else {
            setCustom(false);
            onChange(e.target.value);
          }
        }}
      >
        <option value="">— chọn thể loại —</option>
        {COVER_GENRES.map((g) => (
          <option key={g} value={g}>{g}</option>
        ))}
        <option value={CUSTOM}>Khác (tự nhập)…</option>
      </select>
      {custom && (
        <input
          className={`${className} mt-2`}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="vd: Bolero, EDM, Acoustic, Indie…"
          autoFocus
        />
      )}
    </>
  );
}

export default function ProjectFormModal({
  open,
  initial,
  saving,
  batchSaving,
  batchError,
  onSubmit,
  onSubmitBatch,
  onSubmitAi,
  onClose,
}: Props) {
  const [name, setName] = useState(initial?.name ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  // Nhạc cụ + thể loại của project đơn lẻ (chung state với chế độ hàng loạt).

  // ── Tạo từ danh sách: '' = tạo tay 1 project; 'mixset' = cả danh sách → 1
  //    project Mix Set; 'single' = mỗi bài → 1 project Track lẻ ──
  //    'ai' = ChatGPT sáng tác bài MỚI từ chủ đề (mỗi bài 1 Track lẻ, Suno tạo từ đầu).
  const [listMode, setListMode] = useState<'' | ProjectKind | 'ai'>('');
  const [aiCount, setAiCount] = useState(1);
  // «📂 Project từ bài cover có sẵn»: tạo 1 project rồi mở chỗ kéo thả file cover.
  const [ownMode, setOwnMode] = useState(false);
  // Tạo từ danh sách: true = tạo & chạy tự động; false = chỉ tạo, tôi tự chạy.
  const [runAuto, setRunAuto] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const batchMode = listMode !== '';
  const aiMode = listMode === 'ai';
  const singles = listMode === 'single' || aiMode;
  const listLabel = aiMode ? 'bài mới ChatGPT' : singles ? 'Track lẻ' : 'Mix Set';
  // Nhóm (thư mục media/Mix Set | media/Track lẻ) của project tạo tay / đang sửa.
  const [kind, setKind] = useState<ProjectKind>(initial?.kind ?? 'mixset');
  const [songFile, setSongFile] = useState<File | null>(null);
  const [songLineCount, setSongLineCount] = useState<number | null>(null);
  const [songFileError, setSongFileError] = useState('');
  // Nhập danh sách: 'file' = chọn file Word/Excel/txt · 'paste' = dán chữ trực tiếp.
  const [listInput, setListInput] = useState<'file' | 'paste'>('paste');
  const [pasteText, setPasteText] = useState('');
  const previewSeq = useRef(0);   // chỉ nhận kết quả đọc thử của lần chọn/dán MỚI NHẤT
  // «🎛️ Tuỳ chỉnh từng bài»: các dòng bài đọc từ file + cài đặt riêng từng bài.
  const [songLines, setSongLines] = useState<string[]>([]);
  const [songOptions, setSongOptions] = useState<SongOptionMap>({});
  // «📁 Tự tải nhạc gốc»: file bài hát chính xác của từng dòng (bỏ bước tool tự tìm).
  const [ownAudio, setOwnAudio] = useState<OwnAudioMap>({});
  const [instrument] = useState(initial?.instrument ?? '');
  const [musicStyle, setMusicStyle] = useState(initial?.music_style ?? '');
  // Dòng nhạc (VN / US-UK / Chinese…).
  const [musicLine, setMusicLine] = useState(initial?.music_line ?? '');
  const [theme, setTheme] = useState('');
  // Mix Set: AI tự chọn thêm 1 nhạc cụ nổi bật cho từng bài Suno (mặc định bật).
  const [creativeInstrument, setCreativeInstrument] = useState(
    initial?.creative_instrument ?? true
  );
  const [confirmed, setConfirmed] = useState(false);
  // Dán chữ: đợi người dùng ngừng gõ 0,6 giây rồi mới gửi đọc thử (hook phải đứng trước return).
  useEffect(() => {
    if (!open || listInput !== 'paste') return;
    const timer = window.setTimeout(() => {
      void chooseSongFile(pasteText.trim()
        ? new File([pasteText], 'danh_sach_dan.txt', { type: 'text/plain' })
        : null);
    }, 600);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pasteText, listInput, open]);

  if (!open) return null;

  const isEdit = Boolean(initial);
  const canBatch = !isEdit && Boolean(onSubmitBatch);
  const songCount = aiMode ? aiCount : songLineCount;
  const totalCredits = (songCount ?? 0) * 2;
  const instrumentChanged = isEdit && instrument.trim() !== (initial?.instrument ?? '');
  const creativeChanged = isEdit && creativeInstrument !== (initial?.creative_instrument ?? true);
  const kindChanged = isEdit && kind !== (initial?.kind ?? 'mixset');
  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (aiMode) {
      if (!batchReady || !onSubmitAi) return;
      onSubmitAi({
        theme: theme.trim(),
        count: aiCount,
        music_style: musicStyle.trim(),
        music_line: musicLine.trim(),
        creative_instrument: creativeInstrument,
        audio_only: true,
        auto_run: runAuto,
      }, { autoRun: runAuto });
      return;
    }
    if (batchMode) {
      if (!batchReady || !onSubmitBatch) return;
      onSubmitBatch({
        kind: listMode as ProjectKind,
        name: singles ? '' : name.trim(),
        song_file: songFile!,
        music_style: musicStyle.trim(),
        music_line: musicLine.trim(),
        theme: theme.trim(),
        creative_instrument: creativeInstrument,
        audio_only: true,
        song_options: songOptionsPayload(songLines, songOptions),
        // Chỉ gửi file của các dòng còn trong danh sách hiện tại.
        source_audio: Object.fromEntries(
          songLines.filter((l) => ownAudio[l]).map((l) => [l, ownAudio[l]])
        ),
      }, { autoRun: runAuto });
      return;
    }
    if (!name.trim() || (!isEdit && !ownMode && !musicStyle.trim())) return;
    const data: ProjectCreate = { name: name.trim(), description };
    // Sửa project: chỉ gửi nhạc cụ/thể loại khi đổi (giữ chữ ký hồ sơ prompt cũ).
    if (!isEdit || instrumentChanged) data.instrument = instrument.trim();
    if (!isEdit || musicStyle.trim() !== (initial?.music_style ?? ''))
      data.music_style = musicStyle.trim();
    if (!isEdit || musicLine.trim() !== (initial?.music_line ?? ''))
      data.music_line = musicLine.trim();
    if (!isEdit || creativeChanged) data.creative_instrument = creativeInstrument;
    if (!isEdit || kindChanged) data.kind = kind;
    onSubmit(data, { autoRun: false, ownCovers: ownMode });
  }

  const inputCls =
    'w-full rounded-lg border border-white/10 bg-background px-3 py-2 text-sm text-white outline-none focus:border-accent';
  const labelCls = 'mb-1 block text-xs font-medium text-gray-400';

  const batchReady = aiMode
    ? Boolean(theme.trim() && musicStyle.trim() && aiCount >= 1 && aiCount <= 20 && (confirmed || !runAuto))
    : Boolean(
      (singles || name.trim()) && musicStyle.trim() && songFile && !songFileError && (confirmed || !runAuto)
    );

  function switchListInput(mode: 'file' | 'paste') {
    if (mode === listInput) return;
    setListInput(mode);
    void chooseSongFile(null);
  }

  async function chooseSongFile(file: File | null) {
    const seq = ++previewSeq.current;
    setSongFile(file);
    setSongLineCount(null);
    setSongFileError('');
    setSongLines([]);
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!LIST_EXTS.some((ext) => lower.endsWith(ext))) {
      setSongFileError('Chỉ nhận file Word (.docx, .doc), Excel (.xlsx, .xls), .txt hoặc .csv.');
      return;
    }
    // Máy chủ đọc thử mọi loại file (Word/Excel/txt) → hiện bảng tuỳ chỉnh từng bài.
    try {
      const { lines, invalid } = await previewSongList(file);
      if (seq !== previewSeq.current) return;
      if (!lines.length) setSongFileError('File chưa có bài hát.');
      else if (invalid.length) setSongFileError(`Dòng sai định dạng: “${invalid[0]}”`);
      else if (lines.length > 50) setSongFileError(`Tối đa 50 bài (file có ${lines.length} dòng).`);
      else {
        setSongLineCount(lines.length);
        setSongLines(lines);
        // Giữ cài đặt riêng của những bài vẫn còn trong file mới.
        setSongOptions((prev) => Object.fromEntries(
          Object.entries(prev).filter(([line]) => lines.includes(line))));
      }
    } catch (err) {
      if (seq !== previewSeq.current) return;
      const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
      setSongFileError(typeof detail === 'string' ? detail : 'Không đọc được file danh sách.');
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <form
        onSubmit={submit}
        className={`max-h-[90vh] w-full ${
          batchMode && !aiMode && songLines.length ? 'max-w-3xl' : 'max-w-lg'
        } overflow-y-auto rounded-xl bg-surface p-6 shadow-xl`}
      >
        <h3 className="mb-4 text-lg font-semibold text-white">
          {isEdit ? 'Edit Project' : 'New Project'}
        </h3>

        {canBatch && (
          <div className="mb-4 space-y-1.5 rounded-lg border border-white/10 bg-background px-3 py-2 text-sm text-gray-200">
            {([
              ['', '✍️ Tạo 1 project thủ công (trống)'],
              ['own', '📂 Project từ bài cover có sẵn — kéo thả file cover, tự master + ghép lời'],
              ['mixset', '🎼 Mix Set — cả danh sách bài ghép thành 1 bản mix dài'],
              ['single', '🎵 Track lẻ — mỗi bài trong danh sách thành 1 project riêng'],
              ...(onSubmitAi
                ? [['ai', '🤖 Sáng tác bài mới bằng ChatGPT — viết lời theo luật vần, tự chọn Styles / tên bài / giọng / thông số Suno'] as const]
                : []),
            ] as const).map(([value, label]) => (
              <label key={value} className="flex items-start gap-2">
                <input
                  type="radio"
                  name="create-mode"
                  className="mt-1"
                  checked={value === 'own' ? ownMode : !ownMode && listMode === value}
                  onChange={() => {
                    setOwnMode(value === 'own');
                    setListMode(value === 'own' ? '' : value);
                    setConfirmed(false);
                  }}
                />
                <span>{label}</span>
              </label>
            ))}
          </div>
        )}

        {!batchMode ? (
          <>
            <label className={labelCls}>Name *</label>
            <input
              className={`${inputCls} mb-4`}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="vd: Tuyển tập Ballad Việt hay nhất"
              autoFocus
            />

            <label className={labelCls}>Description</label>
            <textarea
              className={`${inputCls} mb-4`}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={2}
              placeholder="Không khí, bối cảnh, câu chuyện — AI bám vào đây khi viết prompt"
            />

            <div className="mb-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={labelCls}>Dòng nhạc</label>
                  <MusicLineSelect
                    value={musicLine}
                    onChange={setMusicLine}
                    className={inputCls}
                    emptyLabel="— chưa chọn —"
                    title="Dòng nhạc của bài"
                  />
                </div>
                <div>
                  <label className={labelCls}>Thể loại nhạc {isEdit || ownMode ? '' : '*'}</label>
                  <GenrePicker
                    value={musicStyle}
                    onChange={setMusicStyle}
                    className={inputCls}
                  />
                </div>
              </div>
              <p className="mt-1 text-xs text-gray-500">
                Thể loại quyết định nhịp, phối khí và không khí của bản cover trên Suno.
              </p>
            </div>
            <div className="mb-4">
              <label className={labelCls}>Nhóm (thư mục lưu)</label>
              <select
                className={inputCls}
                value={kind}
                onChange={(e) => setKind(e.target.value as ProjectKind)}
              >
                <option value="mixset">🎼 Mix Set (nhiều bài ghép 1 bản mix)</option>
                <option value="single">🎵 Track lẻ (mỗi bài 1 project)</option>
              </select>
              <p className="mt-1 text-xs text-gray-500">
                {isEdit
                  ? <>Project tạo trước bản cập nhật này vẫn nằm thẳng trong <b>media/</b>; đổi
                      nhóm thì thư mục được chuyển vào <b>media/{kind === 'single' ? 'Track lẻ' : 'Mix Set'}/</b>.</>
                  : <>File của project sẽ nằm trong <b>media/{kind === 'single' ? 'Track lẻ' : 'Mix Set'}/</b>.</>}
                {kindChanged && (
                  <span className="text-amber-300/80">
                    {' '}Khi lưu, thư mục của project được chuyển sang nhóm mới (cần project
                    đang rảnh, đóng các file của project đang mở).
                  </span>
                )}
              </p>
            </div>
            <label className="mb-4 flex items-start gap-2 rounded-lg border border-purple-500/30 bg-purple-500/10 px-3 py-2 text-xs text-gray-200">
              <input
                type="checkbox"
                className="mt-0.5"
                checked={creativeInstrument}
                onChange={(e) => setCreativeInstrument(e.target.checked)}
              />
              <span>
                <b>Thêm nhạc cụ sáng tạo</b> — mặc định bật để AI tự chọn nhạc cụ phù hợp
                cho từng bài. Bỏ tick để không thêm; vẫn chỉnh riêng từng bài ở tab Suno Cover.
              </span>
            </label>
            {!isEdit && ownMode && (
              <p className="mb-4 rounded-lg border border-emerald-500/25 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-100">
                Tạo xong, tool mở tab <b>② Suno Cover</b> ở ô <b>📂 Kéo thả bài cover có sẵn</b>:
                kéo các file nhạc cover (và file lời .txt/.lrc nếu có) vào. Tool tự <b>master +
                đồng bộ âm lượng</b> từng bài và <b>AI căn lời</b> để xuất file lời <b>.srt</b>.
                Không tải bài gốc, không dùng Suno. Thể loại để trống cũng được.
              </p>
            )}
            {!isEdit && !ownMode && (
              <p className="mb-4 rounded-lg border border-cyan-500/25 bg-cyan-500/10 px-3 py-2 text-xs text-cyan-100">
                Project thủ công chỉ được tạo và chuẩn bị đầy đủ công cụ. Bạn chủ động chạy từng
                bước; khi cần vẫn có thể dùng nút <b>🎧 Chạy tự động</b> ở thanh dưới cùng.
              </p>
            )}
          </>
        ) : (
          <div className="mb-4 space-y-3">
            <div className="space-y-1.5 rounded-lg border border-white/10 bg-background px-3 py-2 text-sm text-gray-200">
              <label className="flex items-start gap-2">
                <input
                  type="radio"
                  name="run-mode"
                  className="mt-1"
                  checked={!runAuto}
                  onChange={() => { setRunAuto(false); setConfirmed(false); }}
                />
                <span>
                  ✍️ <b>Chỉ tạo, tôi tự chạy</b>
                  <span className="block text-xs text-gray-500">
                    {aiMode
                      ? <>ChatGPT lên ý tưởng và <b>viết sẵn lời</b> cho từng bài rồi dừng — <b>chưa
                          chạy Suno, chưa tốn credit Suno</b>. Bạn xem/sửa lời rồi </>
                      : <>Tạo sẵn project và danh sách bài, <b>chưa chạy gì, chưa tốn credit</b>. Bạn </>}
                    tự bấm từng bước, hoặc bấm 🎧 Chạy tự động khi muốn.
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-2">
                <input
                  type="radio"
                  name="run-mode"
                  className="mt-1"
                  checked={runAuto}
                  onChange={() => { setRunAuto(true); setConfirmed(false); }}
                />
                <span>
                  🎧 <b>Tạo & chạy tự động</b>
                  <span className="block text-xs text-gray-500">
                    {aiMode
                      ? 'ChatGPT viết lời → Suno tạo bài mới → master → AI căn lời (.srt) từng bài (dùng credit Suno).'
                      : 'Tool tự làm hết từng bài ngay sau khi tạo (dùng credit Suno).'}
                  </span>
                </span>
              </label>
            </div>
            {aiMode ? (
              <p className="rounded-lg border border-white/10 bg-background px-3 py-2 text-xs text-gray-400">
                Không cần bài gốc. ChatGPT lên <b>ý tưởng + tên bài</b> cho từng bài theo chủ đề của
                bạn, rồi viết lời theo <b>luật vần, thanh bằng–trắc, số chữ mỗi câu và cấu trúc
                Verse / Pre-Chorus / Chorus / Bridge</b>, tự soát lỗi và sửa lại một lượt. Sau đó AI
                chọn <b>Styles, giọng Nam/Nữ và thanh trượt Suno</b>; Suno <b>tạo bài mới từ đầu</b>
                (không Cover) → master → AI căn lời (.srt). Mỗi bài là <b>một project Track lẻ</b>
                trong <b>media/Track lẻ/</b>.
              </p>
            ) : singles ? (
              <p className="rounded-lg border border-white/10 bg-background px-3 py-2 text-xs text-gray-400">
                Mỗi dòng trong file thành <b>một project Track lẻ riêng</b> (tên project = dòng
                đó), lưu trong thư mục <b>media/Track lẻ/</b>. Khi chạy, tool làm lần lượt từng
                bài: tải bài gốc → tempo 4.5× → Suno Cover → master → AI căn lời (.srt). Bài nào lỗi thì bỏ qua,
                làm tiếp bài sau.
              </p>
            ) : (
              <p className="rounded-lg border border-white/10 bg-background px-3 py-2 text-xs text-gray-400">
                Tạo đúng <b>một project Mix Set</b> (thư mục <b>media/Mix Set/</b>). Mỗi dòng
                trong file là một bài theo dạng <b>Tên bài - Ca sĩ</b> hoặc <b>Ca sĩ - Tên
                bài</b>. Khi chạy, tool lần lượt tải bài gốc → tempo 4.5× → Suno Cover → master →
                AI căn lời → ghép mix (.wav + .srt).
              </p>
            )}

            {!singles && (
              <div>
                <label className={labelCls}>Tên Mix Set *</label>
                <input
                  className={inputCls}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="vd: Ballad nhạc Việt mùa Thu"
                />
              </div>
            )}

            {aiMode ? (
              <div className="space-y-3">
                <div>
                  <label className={labelCls}>Chủ đề / ý tưởng bài hát *</label>
                  <textarea
                    className={inputCls}
                    rows={3}
                    value={theme}
                    onChange={(e) => setTheme(e.target.value)}
                    placeholder="vd: chàng trai đứng đợi người yêu cũ dưới mưa ở ga tàu, tiếc nuối nhưng chúc cô ấy hạnh phúc"
                  />
                  <p className="mt-1 text-xs text-gray-500">
                    Càng cụ thể (nhân vật, bối cảnh, cảm xúc) thì lời càng hay. Nhiều bài → ChatGPT
                    chia mỗi bài một góc nhìn / câu chuyện khác nhau, không trùng tên.
                  </p>
                </div>
                <div>
                  <label className={labelCls}>Số bài cần sáng tác (1–20) *</label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    className={inputCls}
                    value={aiCount}
                    onChange={(e) => setAiCount(Math.max(1, Math.min(20, Number(e.target.value) || 1)))}
                  />
                </div>
              </div>
            ) : (
            <div>
              <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-medium text-gray-400">Danh sách bài hát *</label>
                <div className="flex rounded-lg border border-white/10 bg-background p-0.5">
                  {([['paste', '✍️ Dán chữ'], ['file', '📄 Chọn file']] as const).map(([m, label]) => (
                    <button key={m} type="button" onClick={() => switchListInput(m)}
                      className={`rounded-md px-3 py-1 text-xs font-medium ${listInput === m ? 'bg-accent text-white' : 'text-gray-400 hover:bg-white/10 hover:text-white'}`}>
                      {label}
                    </button>
                  ))}
                </div>
              </div>
              {listInput === 'paste' ? (
                <textarea
                  className={`${inputCls} h-36 font-mono text-xs`}
                  value={pasteText}
                  onChange={(e) => setPasteText(e.target.value)}
                  placeholder={'Dán danh sách vào đây, mỗi dòng 1 bài:\nNơi này có anh - Sơn Tùng M-TP\n1. Hẹn yêu - Minh Vương M4U\n- Có chàng trai viết lên cây - Phan Mạnh Quỳnh'}
                />
              ) : (
                <label
                  onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragOver(false);
                    void chooseSongFile(e.dataTransfer.files?.[0] ?? null);
                  }}
                  className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-3 py-4 text-center text-xs ${
                    dragOver ? 'border-accent bg-accent/10 text-white' : 'border-white/15 bg-background text-gray-400'
                  }`}
                >
                  <span className="text-2xl">📄</span>
                  {songFile
                    ? <span className="mt-1 text-sm text-white">{songFile.name}</span>
                    : <span className="mt-1">Kéo thả file danh sách vào đây, hoặc bấm để chọn file</span>}
                  <span className="mt-0.5 text-gray-500">.docx · .doc · .xlsx · .xls · .txt · .csv</span>
                  <input
                    type="file"
                    accept={LIST_ACCEPT}
                    className="hidden"
                    onChange={(e) => void chooseSongFile(e.target.files?.[0] ?? null)}
                  />
                </label>
              )}
              <p className="mt-1 text-xs text-gray-500">
                {listInput === 'paste'
                  ? <>Mỗi dòng 1 bài <b>Tên bài - Ca sĩ</b>. Viết kiểu «1. …», «- …» hay không có gì
                      đều được — tool tự bỏ số thứ tự / gạch đầu dòng. Dòng trống và bài trùng tự bỏ qua.</>
                  : <>Word / .txt: mỗi dòng 1 bài <b>Tên bài - Ca sĩ</b>. Excel: mỗi hàng 1 bài — cột
                      Tên bài và cột Ca sĩ (hoặc 1 cột ghi sẵn «Tên bài - Ca sĩ»); hàng tiêu đề và
                      cột STT tự bỏ qua.</>}
                {' '}Tối đa 50 bài.
                {songLineCount != null ? <b className="text-green-300"> ✓ Đã đọc {songLineCount} bài.</b> : ''}
              </p>
              {songFileError && <p className="mt-1 text-xs text-red-300">{songFileError}</p>}
            </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className={labelCls}>Dòng nhạc</label>
                <MusicLineSelect
                  value={musicLine}
                  onChange={setMusicLine}
                  className={inputCls}
                  emptyLabel="— chưa chọn —"
                  title={`Dòng nhạc của ${listLabel}`}
                />
              </div>
              <div>
                <label className={labelCls}>Thể loại nhạc *</label>
                <GenrePicker
                  value={musicStyle}
                  onChange={setMusicStyle}
                  className={inputCls}
                />
              </div>
            </div>

            {!aiMode && <div>
              <label className={labelCls}>
                {singles
                  ? 'Chủ đề chung (tuỳ chọn — để trống thì AI tự hiểu theo tên từng bài)'
                  : 'Chủ đề (tuỳ chọn — để trống thì AI tự chọn 1 mạch chung)'}
              </label>
              <input
                className={inputCls}
                value={theme}
                onChange={(e) => setTheme(e.target.value)}
                placeholder="vd: tình đầu tuổi học trò, mưa đêm, chia tay…"
              />
            </div>}

            <div>
              <label className="flex items-start gap-2 text-sm text-gray-200">
                <input
                  type="checkbox"
                  className="mt-0.5"
                  checked={creativeInstrument}
                  onChange={(e) => setCreativeInstrument(e.target.checked)}
                />
                <span>
                  Tự động chọn thêm nhạc cụ để bài hát sáng tạo hơn
                  <span className="mt-0.5 block text-xs text-gray-500">
                    AI chọn 1 nhạc cụ hợp thể loại (vd sáo, saxophone, guitar điện…) cho từng bài
                    khi làm cover trên Suno. Vẫn đổi riêng từng bài được ở tab ② Suno Cover.
                  </span>
                </span>
              </label>
            </div>

            {!aiMode && !songFileError && songLines.length > 0 && (
              <SongOptionsEditor
                lines={songLines}
                value={songOptions}
                onChange={setSongOptions}
                genres={COVER_GENRES}
                defaultGenre={musicStyle}
                defaultTheme={theme}
                defaultInstrumentAuto={creativeInstrument}
                singles={singles}
              />
            )}

            {!aiMode && !songFileError && songLines.length > 0 && (
              <OwnSourcePicker lines={songLines} value={ownAudio} onChange={setOwnAudio} />
            )}

            {runAuto && <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2.5">
              <p className="text-sm font-medium text-amber-200">
                ⚠️ Đây là quy trình LIVE, sẽ dùng credit Suno cho từng bài
                {songCount != null ? ` (khoảng ${totalCredits} bản ${aiMode ? 'nhạc' : 'cover'} đầu ra)` : ''}.
              </p>
              <p className="mt-1 text-xs text-amber-200/80">
                Tool xử lý tuần tự và <b>không</b> tự mua thêm credit. Khi thiếu đăng nhập,
                credit hoặc thao tác xác nhận, {listLabel} dừng an toàn để bạn tiếp tục.
              </p>
              <label className="mt-2 flex items-center gap-2 text-xs text-amber-100">
                <input
                  type="checkbox"
                  checked={confirmed}
                  onChange={(e) => setConfirmed(e.target.checked)}
                />
                Tôi hiểu và xác nhận chạy {aiMode
                  ? `${aiCount} bài mới ChatGPT sáng tác`
                  : singles
                  ? `${songLineCount ?? 'các'} Track lẻ này`
                  : 'Mix Set này'}.
              </label>
            </div>}

            {batchError && (
              <p role="alert" className="text-sm text-red-300">
                {batchError}
              </p>
            )}
          </div>
        )}

        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-4 py-2 text-sm text-gray-300 hover:bg-surface-2"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={
              batchMode
                ? batchSaving || !batchReady
                : saving || !name.trim() || (!isEdit && !ownMode && !musicStyle.trim())
            }
            className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover disabled:opacity-50"
          >
            {batchMode
              ? batchSaving
                ? aiMode ? 'ChatGPT đang lên ý tưởng…' : `Đang tạo ${listLabel}…`
                : aiMode
                  ? !runAuto
                    ? `🤖 Sáng tác lời ${aiCount} bài (chưa chạy Suno)`
                    : `🤖 Sáng tác & chạy ${aiCount} bài`
                : !runAuto
                  ? singles ? '🎵 Tạo Track lẻ (chưa chạy)' : '🎼 Tạo Mix Set (chưa chạy)'
                  : singles
                    ? `🎵 Tạo & chạy ${songLineCount ?? ''} Track lẻ`
                    : `🎼 Tạo & chạy Mix Set`
              : isEdit
                ? 'Save Changes'
                : ownMode ? '📂 Tạo & mở chỗ kéo thả' : 'Create Project'}
          </button>
        </div>
      </form>
    </div>
  );
}
