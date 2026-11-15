#!/usr/bin/env node
// v459 宠物池 3→7 种类掷盐值筛选（0xca87 是 3 种时代筛选的好序列，七等分下锚→种映射全变需重筛）
// 筛选标准（对齐 0xca87 当年纪律：前 6 锚分布均匀+无长连串+60 锚统计均匀）：
//   ① 前 6 个有效锚至少 5 种不同类（小孩很快见到新宠）
//   ② 前 6 锚至少 1 个新种（rabbit/frog/duck/pig——老玩家很快看到新内容）
//   ③ 前 12 锚无连续 3 同种（「怎么一直是猫」疲劳感防）
//   ④ 60 锚每种 5~13（binomial 期望 60/7≈8.6 sd≈2.7）
//   ⑤ 90 锚每种 ≥9（长程不缺席）
function ihash(i, seed) {
  let h = (Math.imul(i | 0, 374761393) + Math.imul(seed | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
const PET_STEP = 331, PET_RATE = 0.55, PET_SALT = 0x3a7;
const KINDS = ['dog', 'loopy', 'cat', 'rabbit', 'frog', 'duck', 'pig'];
const kindOf = (i, salt) => KINDS[Math.min(6, Math.floor(ihash(i, salt) * 7))];
const anchors = () => { const a = []; for (let i = 0; a.length < 90 && i < 400; i++) if (ihash(i, PET_SALT) < PET_RATE) a.push(i); return a; };
const ANCH = anchors();
const score = salt => {
  const k6 = ANCH.slice(0, 6).map(i => kindOf(i, salt));
  const uniq6 = new Set(k6).size;
  const hasNew6 = k6.some(k => k !== 'dog' && k !== 'loopy' && k !== 'cat');
  let run3 = false, run = 1;
  const k12 = ANCH.slice(0, 12).map(i => kindOf(i, salt));
  for (let j = 1; j < k12.length; j++) { run = k12[j] === k12[j - 1] ? run + 1 : 1; if (run >= 3) run3 = true; }
  const cnt = {}; ANCH.forEach(i => { const k = kindOf(i, salt); cnt[k] = (cnt[k] || 0) + 1; });
  const min60 = Math.min(...ANCH.slice(0, 60).map(i => 0)); // 占位——按 60 锚重算
  const c60 = {}; ANCH.slice(0, 60).forEach(i => { const k = kindOf(i, salt); c60[k] = (c60[k] || 0) + 1; });
  const spread60 = Math.min(...Object.values(c60)), max60 = Math.max(...Object.values(c60));
  const spread90 = Math.min(...Object.values(cnt));
  return { uniq6, hasNew6, run3, spread60, max60, spread90, cnt, k6 };
};
const good = [];
for (let s = 0xca00; s <= 0xd000; s++) {
  const r = score(s);
  if (r.uniq6 >= 5 && r.hasNew6 && !r.run3 && r.spread60 >= 5 && r.max60 <= 13 && r.spread90 >= 9) good.push(s);
}
console.log('候选盐:', good.slice(0, 12).map(s => '0x' + s.toString(16)).join(' '), `（共 ${good.length}）`);
for (const s of good.slice(0, 3)) {
  const r = score(s);
  console.log(`\n0x${s.toString(16)} 前6锚 [${r.k6.join(',')}] 60锚分布`, JSON.stringify(score(s).cnt));
}
// 对照：旧盐 0xca87 在七等分下的表现
const old = score(0xca87);
console.log(`\n对照旧盐 0xca87 七等分: 前6锚 [${old.k6.join(',')}] uniq=${old.uniq6} run3=${old.run3} 60锚`, JSON.stringify(old.cnt));
