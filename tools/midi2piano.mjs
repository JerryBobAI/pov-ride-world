// 弹琴模式曲谱生成：SMF → { mel: [[t_ms, midi, dur_ms]...], acc: [...] }（docs/2026-11-27-弹琴模式-设计.md §3.1）
// 用法：node tools/midi2piano.mjs            → 按 SONGS 配置生成 tools/pm_songs.json 并回写 index.html 的 PM_SONGS 区块
//       node tools/midi2piano.mjs --dump F   → 打印 F 各轨音符数/起止时间（选轨用）
// SMF 解析借 colorfigures/midi/midi_extract.js parseTrack 同构；速度表合并全部轨（有的文件把 tempo 放在音符轨里）
import { readFileSync, writeFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const MIDI_DIR = join(ROOT, '../colorfigures/midi');

export function parseSMF(file) {
  const buf = readFileSync(file);
  const u32 = o => (buf[o] << 24 | buf[o + 1] << 16 | buf[o + 2] << 8 | buf[o + 3]) >>> 0, u16 = o => buf[o] << 8 | buf[o + 1];
  if (buf.toString('ascii', 0, 4) !== 'MThd') throw new Error('not SMF: ' + file);
  const hlen = u32(4), ntrk = u16(10), div = u16(12);
  if (div & 0x8000) throw new Error('SMPTE division unsupported');
  const tracks = [], tempos = [];
  for (let t = 0, cur = 8 + hlen; t < ntrk; t++) {
    const len = u32(cur + 4); let p = cur + 8; const end = p + len; cur = end;
    let tick = 0, run = 0; const ons = new Map(), notes = [];
    while (p < end) {
      let v = 0, b; do { b = buf[p++]; v = v << 7 | (b & 0x7f); } while (b & 0x80);
      tick += v; const st = buf[p];
      if (st === 0xFF) {
        run = 0; const type = buf[p + 1]; p += 2;
        let l = 0, lb; do { lb = buf[p++]; l = l << 7 | (lb & 0x7f); } while (lb & 0x80);
        if (type === 0x51 && l === 3) tempos.push([tick, buf[p] << 16 | buf[p + 1] << 8 | buf[p + 2]]);
        if (type === 0x2F) break;
        p += l;
      } else if (st === 0xF0 || st === 0xF7) {
        run = 0; p++; let l = 0, lb; do { lb = buf[p++]; l = l << 7 | (lb & 0x7f); } while (lb & 0x80); p += l;
      } else {
        if (st & 0x80) { p++; run = st; }
        const cmd = run & 0xF0;
        if (cmd === 0x90 || cmd === 0x80) {
          const n = buf[p], vel = buf[p + 1]; p += 2;
          if (cmd === 0x90 && vel > 0) { if (!ons.has(n)) ons.set(n, [tick, vel]); }
          else { const on = ons.get(n); if (on) { notes.push([on[0], tick, n, on[1]]); ons.delete(n); } }
        } else if (cmd === 0xC0 || cmd === 0xD0) p += 1;
        else p += 2;
      }
    }
    tracks.push(notes);
  }
  tempos.sort((a, b) => a[0] - b[0]);
  if (!tempos.length || tempos[0][0] > 0) tempos.unshift([0, 500000]);
  const sec = tick => {   // tick → 秒（分段累加速度表）
    let s = 0, lt = 0, tp = tempos[0][1];
    for (const [tk, t2] of tempos) { if (tk >= tick) break; s += (tk - lt) * tp / 1e6 / div; lt = tk; tp = t2; }
    return s + (tick - lt) * tp / 1e6 / div;
  };
  return { tracks, tempos, div, sec };
}

// 旋律/伴奏拆分（设计 §2.3/§2.5）：右手同起音组（±30ms）取最高音=旋律，其余进伴奏；旋律间隔 <150ms（三十二分音符快跑/装饰音/颤音，换道来不及）只留第一个，其余自动弹
export function split(smf, rh, lh, { from = 0, to = Infinity, minGap = 0.15, maxDur = 2.5, chordAccMax = -1 } = {}) {   // chordAccMax：右手 ≥3 音和弦且最高音 ≤ 该值=伴奏和弦（Gymnopédie 前奏/间奏右手和弦）
  const ev = (trs) => trs.flatMap(t => smf.tracks[t].map(([on, off, m, vel]) => ({ t: smf.sec(on), d: smf.sec(off) - smf.sec(on), m, vel })))
    .filter(n => n.t >= from && n.t < to).sort((a, b) => a.t - b.t || b.m - a.m);
  const R = ev(rh), L = ev(lh), mel = [], acc = [];
  for (let i = 0; i < R.length;) {
    let j = i; while (j + 1 < R.length && R[j + 1].t - R[i].t < 0.03) j++;
    const grp = R.slice(i, j + 1).sort((a, b) => b.m - a.m);
    const last = mel[mel.length - 1];
    if (grp.length >= 3 && grp[0].m <= chordAccMax) acc.push(...grp);
    else if (!last || grp[0].t - last.t >= minGap) { mel.push(grp[0]); acc.push(...grp.slice(1)); }
    else acc.push(...grp);
    i = j + 1;
  }
  acc.push(...L); acc.sort((a, b) => a.t - b.t || a.m - b.m);
  const t0 = Math.min(mel[0]?.t ?? 0, acc[0]?.t ?? 0);
  const pack = arr => arr.map(n => [Math.round((n.t - t0) * 1000), n.m, Math.round(Math.min(maxDur, Math.max(0.08, n.d)) * 1000)]);
  return { mel: pack(mel), acc: pack(acc) };
}

const SONGS = [   // id/曲名/档/文件/右手轨/左手轨（选轨依据 --dump；tier 生成后按打印的旋律密度校准：<1.2/s 慢，1.2~2.5 中，>2.5 快）
  { id: 'gymno', name: 'Gymnopédie No.1', tier: '慢', file: 'bm_gymnopedieno1mid.mid', rh: [5, 7], lh: [6, 8], opt: { chordAccMax: 66 } },
  { id: 'gnossienne', name: 'Gnossienne No.1', tier: '慢', file: 'gnossienne1.mid', rh: [0], lh: [1] },
  { id: 'airg', name: 'Air on the G String', tier: '慢', file: 'Air_G_String.mid', rh: [0], lh: [1] },
  { id: 'nocturne92', name: '夜曲 Op.9 No.2', tier: '慢', file: 'Chopin_-_Nocturne_Op9_No2.mid', rh: [1], lh: [2] },
  { id: 'elise', name: '献给爱丽丝', tier: '中', file: 'fur_Elise_WoO59.mid', rh: [1], lh: [2] },
  { id: 'summer', name: 'Summer（菊次郎的夏天）', tier: '中', file: 'summer_fpt.mid', rh: [0], lh: [1] },
  { id: 'rivers', name: 'River Flows in You', tier: '中', file: 'Yiruma_-_RiversFlowInYou.mid', rh: [1], lh: [2] },
  { id: 'stareyes', name: '星星的眼睛', tier: '中', file: '星星的眼睛.mid', rh: [1], lh: [2] },
  { id: 'liebestraum', name: '爱之梦 No.3', tier: '中', file: 'Liszt_-_Liebestraum_No3.mid', rh: [1], lh: [2] },
  { id: 'entertainer', name: 'The Entertainer', tier: '快', file: 'entertainer.mid', rh: [1], lh: [2] },
  { id: 'maple', name: 'Maple Leaf Rag', tier: '快', file: 'maple_leaf.mid', rh: [0], lh: [1] },
  { id: 'k545', name: '奏鸣曲 K.545 第一乐章', tier: '快', file: 'k545.mid', rh: [0], lh: [1], opt: { to: 130 } },
  { id: 'arabesque1', name: '阿拉伯风格曲 No.1', tier: '快', file: 'arabesque1.mid', rh: [0], lh: [1] },
  // v674 B 级批量编入（音域有重叠=拆手需试听校验；>230s 统一 opt.to:200 截段）；nocturne_op72 右手轨沉到 40=合写单轨拆手必歪，跳过
  { id: 'canon', name: '卡农 D 大调', tier: '中', file: 'Johann_Pachelbel_-_Canon_in_D.mid', rh: [0], lh: [1] },
  { id: 'beloved', name: 'Dearly Beloved', tier: '慢', file: 'Kingdom_Hearts_-_Dearly_Beloved.mid', rh: [0], lh: [1] },
  { id: 'dayu', name: '大鱼', tier: '慢', file: 'Zhou_Shen_-_Da_Yu_Big_Fish.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'therain', name: 'The Rain（久石让）', tier: '慢', file: 'Joe_Hisaishi_-_The_Rain.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'alwaysme', name: 'Always With Me（千与千寻）', tier: '中', file: 'Spirited_Away_-_Always_With_Me.mid', rh: [2], lh: [5], opt: { to: 200 } },
  { id: 'kissrain', name: 'Kiss the Rain', tier: '慢', file: 'Yiruma_-_Kiss_the_rain.mid', rh: [1], lh: [2], opt: { to: 200 } },
  { id: 'lovefalls', name: 'When the Love Falls', tier: '慢', file: 'Yiruma_-_When_The_Love_Falls.mid', rh: [0], lh: [1] },
  { id: 'tears', name: 'Tears', tier: '慢', file: 'The_Daydream_-_Tears.mid', rh: [1], lh: [2] },
  { id: 'mariage', name: "Mariage d'amour（爱的婚礼）", tier: '中', file: 'mariage_clayderman.mid', rh: [1], lh: [2] },
  { id: 'nocturne91', name: '夜曲 Op.9 No.1', tier: '慢', file: 'nocturne_op9_1.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'standchen', name: '小夜曲（舒伯特）', tier: '慢', file: 'standchen.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'cmin21', name: '夜曲 C 小调（遗作）', tier: '中', file: 'Chopin_Nocturne_Cmin_21.mid', rh: [0], lh: [1] },
  { id: 'lanoyee', name: 'La Noyée', tier: '中', file: 'Yann_Tiersen_-_La_Noyee.mid', rh: [0], lh: [1] },
  { id: 'ificould', name: 'If I Could See You Again', tier: '中', file: 'Yiruma_-_If_I_Could_See_You_Again.mid', rh: [0], lh: [1] },
  { id: 'waltz64', name: '圆舞曲', tier: '快', file: 'waltz64_2.mid', rh: [0], lh: [1] },
  { id: 'flowerdance', name: 'Flower Dance', tier: '快', file: 'DJ_Okawari_-_Flower_Dance_ffxiv.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'chenzui', name: '沉醉于风中', tier: '慢', file: '沉醉于风中.mid', rh: [1], lh: [2], opt: { to: 200 } },
  // v684 快档补强 6→8（用户「先补快档 2 首（幻想即兴曲+铁血丹心）」；Fantaisie 与 fantaisie_s3 同曲双版本只编前者）
  { id: 'fantaisie', name: '幻想即兴曲', tier: '快', file: 'Fantaisie_Impromptu.mid', rh: [0], lh: [1], opt: { to: 200 } },
  { id: 'tiexue', name: '铁血丹心', tier: '中', file: '铁血丹心.mid', rh: [1], lh: [2] },   // 密度 1.80/s 按门槛归中（快档门槛 >2.5；用户点名快档但数据落在中，一句话可改回）
];

const args = process.argv.slice(2);
if (args[0] === '--dump') {
  const smf = parseSMF(args[1].includes('/') ? args[1] : join(MIDI_DIR, args[1]));
  console.log('tempos', smf.tempos.slice(0, 8).map(([t, p]) => `${(6e7 / p).toFixed(1)}bpm@${smf.sec(t).toFixed(1)}s`).join(' '), smf.tempos.length > 8 ? `…(${smf.tempos.length})` : '');
  smf.tracks.forEach((ns, i) => { if (!ns.length) return;
    const ts = ns.map(n => smf.sec(n[0])); console.log(`trk ${i}: ${ns.length} notes ${Math.min(...ts).toFixed(1)}–${Math.max(...ts).toFixed(1)}s range ${Math.min(...ns.map(n => n[2]))}–${Math.max(...ns.map(n => n[2]))}`); });
} else if (import.meta.url === `file://${process.argv[1]}`) {
  const out = SONGS.map(s => {
    const smf = parseSMF(join(MIDI_DIR, s.file)), r = split(smf, s.rh, s.lh, s.opt);
    const len = Math.max(r.mel.at(-1)[0] + r.mel.at(-1)[2], r.acc.at(-1)?.[0] ?? 0) / 1000;
    console.log(`${s.id}: 旋律 ${r.mel.length} 伴奏 ${r.acc.length} 时长 ${len.toFixed(1)}s 旋律密度 ${(r.mel.length / len).toFixed(2)}/s 最短旋律间隔 ${Math.min(...r.mel.slice(1).map((n, i) => n[0] - r.mel[i][0]))}ms`);
    const qn = Math.round(smf.tempos[smf.tempos.length > 1 && smf.tempos[0][0] === 0 && smf.tempos[0][1] === 500000 ? 1 : 0][1] / 1000);   // 四分音符毫秒（首个真实速度事件；音符币时值形状用）
    return { id: s.id, name: s.name, tier: s.tier, len: Math.round(len * 1000), qn, mel: r.mel, acc: r.acc };
  });
  writeFileSync(join(ROOT, 'tools/pm_songs.json'), JSON.stringify(out));
  const html = join(ROOT, 'index.html'), src = readFileSync(html, 'utf8');
  const A = '/*PM_SONGS_BEGIN*/', B = '/*PM_SONGS_END*/';
  if (src.includes(A)) {
    const i = src.indexOf(A) + A.length, j = src.indexOf(B);
    writeFileSync(html, src.slice(0, i) + JSON.stringify(out) + src.slice(j));
    console.log('index.html PM_SONGS 已回写');
  }
}
