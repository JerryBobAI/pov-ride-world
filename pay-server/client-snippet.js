// ============================================================================
// pay-client —— 待粘合进 index.html 的支付前端片段（草稿）
// 粘合时放主脚本初始化区（URL 参数解析 anchor 附近，index.html:1217 之后可取 qs）。
// 粘合前必须：PAY_ENABLED 保持 false，跑 ?s= 截图回归证明零行为。
// ============================================================================

// ---- 主开关：接入验证通过后才改 true 并重新发布 ------------------------------
const PAY_ENABLED = false;

// 免费集：可玩的 BIOMES id 列表；null = 未定义（锁逻辑整体关闭，等效全免费）
// 产品决策待定：建议 48 景中固定放开前 6 个（按 BIOMES id 固定，不随 sceneOrder 洗牌）
const PAY_FREE_SCENES = null;

// ---- 运行时状态 -------------------------------------------------------------
const PAY = {
  active: false,        // 本次会话支付检查是否已激活（enabled && ?pay=1）
  unlocked: true,       // fail-open 缺省：任何异常都当已解锁
  buyer: null,          // external_buyer_id，localStorage 持久
};

function payInit() {
  if (!PAY_ENABLED) return;                    // 主开关 false：零行为（无请求无 UI）
  const qsPay = new URLSearchParams(location.search);
  if (!qsPay.get('pay')) return;               // 运行时开关：仅 ?pay=1 激活

  try { PAY.buyer = localStorage.getItem('prw_buyer') || ''; } catch (_) {}
  if (!PAY.buyer) {
    PAY.buyer = 'b_' + Math.random().toString(36).slice(2) + Date.now().toString(36);
    try { localStorage.setItem('prw_buyer', PAY.buyer); } catch (_) {}
  }
  PAY.active = true;
  payCheck();                                  // 异步，不阻塞游戏启动
}

// 查询权益；任何失败 → fail-open（unlocked=true，不弹 UI）
async function payCheck() {
  if (!PAY.active) return;
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 3000);
    const r = await fetch(`/access?buyer=${encodeURIComponent(PAY.buyer)}`, { signal: ctl.signal });
    clearTimeout(t);
    if (!r.ok) throw new Error('http ' + r.status);
    const data = await r.json();
    if (data && data.state === 'locked') {
      PAY.unlocked = false;
      PAY.purchaseUrl = data.purchase_url || null;
      payApplyLock();                          // 场景列表加锁标、锁定集不可选、弹购买门
    } else {
      PAY.unlocked = true;
      payApplyLock();
    }
  } catch (_) {
    PAY.unlocked = true;                       // fail-open
    payApplyLock();
  }
}

// 把 unlocked 状态应用到 UI 与场景可选性（粘合时按 sceneList/renderScene 实际结构实现）
function payApplyLock() {
  // if (PAY.unlocked || !PAY.active) { 清除锁标; return; }
  // 给 PAY_FREE_SCENES 之外的场景行加锁 SVG + 点击弹 payOpenGate(sceneId)
}

// 购买门：跳支付宝托管购买页 / 收银台；返回后（callback_url 带回 ?pay_return=1）重查
function payOpenGate() {
  if (PAY.purchaseUrl) location.href = PAY.purchaseUrl;
}

// 启动挂载点：主初始化序列末尾调用 payInit()（粘合时定位）
