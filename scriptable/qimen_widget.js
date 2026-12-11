// ============================================
// 奇门日历 · Scriptable 小组件
// ============================================
// 用法：
// 1. App Store 安装 Scriptable（免费）
// 2. 新建脚本，把本文件内容粘贴进去
// 3. 把下面 REPO 改成你自己的 GitHub 仓库（用户名/仓库名）
// 4. 运行一次脚本确认能出图，然后在桌面添加 Scriptable 小组件，
//    选择本脚本。推荐「大」尺寸；「中」尺寸会自动用横版图。
//
// 图片由 GitHub Actions 每个时辰自动生成并推送（奇数点过 5 分，高峰可能再延迟）。
// 小组件在时辰边界后 3 分钟先拉一次；若发现图还是上一时辰的
// （Actions 尚未提交），每 5 分钟重试，直到拿到当前时辰的盘。
// ============================================

const REPO = "19990730nb-tech/qimen-calendar";
const BRANCH = "main";
const BASE = `https://raw.githubusercontent.com/${REPO}/${BRANCH}/docs`;

const BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"];

// 当前时辰的地支：23/0 点=子，1/2 点=丑，依此类推
function currentShichenBranch() {
  const h = new Date().getHours();
  return BRANCHES[Math.floor(((h + 1) % 24) / 2)];
}

// 下一个时辰边界（23/1/3/.../21 点整）加 3 分钟
function nextShichen() {
  const d = new Date();
  const h = d.getHours();
  const next = (h % 2 === 0) ? h + 1 : h + 2;  // 时辰从奇数点开始
  return new Date(d.getFullYear(), d.getMonth(), d.getDate(), next, 3, 0);
}

async function buildWidget() {
  const family = config.widgetFamily || "large";
  const file = (family === "medium") ? "today_medium.png" : "today.png";
  const buster = Math.floor(Date.now() / 60000);  // 分钟级 cache-buster

  const w = new ListWidget();
  w.backgroundColor = new Color("#0e0c09");
  w.setPadding(0, 0, 0, 0);

  // 先核对元数据：图里的时辰是否等于当前时辰？
  let stale = false;
  try {
    const jreq = new Request(`${BASE}/today.json?t=${buster}`);
    jreq.timeoutInterval = 15;
    const meta = await jreq.loadJSON();
    const m = String(meta.ganzhi || "").match(/([子丑寅卯辰巳午未申酉戌亥])(?:時|时)/);
    stale = !!m && m[1] !== currentShichenBranch();
  } catch (e) {
    // 元数据拉不到就按正常节奏刷新，不额外重试
  }

  try {
    const req = new Request(`${BASE}/${file}?t=${buster}`);
    req.timeoutInterval = 15;
    const img = await req.loadImage();
    w.backgroundImage = img;
  } catch (e) {
    const t = w.addText("奇门盘加载失败\n" + String(e));
    t.textColor = new Color("#d4af37");
    t.font = Font.systemFont(12);
    w.addSpacer();
    const hint = w.addText("检查 REPO 配置 / 网络 / Actions 是否已运行");
    hint.textColor = new Color("#8a7434");
    hint.font = Font.systemFont(10);
  }

  // 图还是旧时辰 → 5 分钟后重试；已对齐 → 睡到下一个时辰边界
  w.refreshAfterDate = stale ? new Date(Date.now() + 5 * 60000) : nextShichen();
  return w;
}

const widget = await buildWidget();
if (config.runsInApp) {
  // 在 App 内预览大/中两种尺寸
  await widget.presentLarge();
} else {
  Script.setWidget(widget);
}
Script.complete();
