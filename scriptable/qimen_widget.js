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
// 图片由 GitHub Actions 每个时辰自动生成并推送，
// 小组件只需定时拉取，手机本身不做任何排盘计算。
// ============================================

const REPO = "19990730nb-tech/qimen-calendar";
const BRANCH = "main";
const BASE = `https://raw.githubusercontent.com/${REPO}/${BRANCH}/docs`;

// 下一个时辰边界（23/1/3/.../21 点整），加 3 分钟缓冲等 Actions 出图
function nextShichen() {
  const d = new Date();
  let h = d.getHours();
  let next = (h % 2 === 0) ? h + 1 : h + 2;  // 时辰从奇数点开始
  const t = new Date(d.getFullYear(), d.getMonth(), d.getDate(), next, 3, 0);
  return t;
}

async function buildWidget() {
  const family = config.widgetFamily || "large";
  const file = (family === "medium") ? "today_medium.png" : "today.png";

  const w = new ListWidget();
  w.backgroundColor = new Color("#0e0c09");
  w.setPadding(0, 0, 0, 0);

  try {
    // 分钟级 cache-buster，避免 CDN 缓存旧图
    const req = new Request(`${BASE}/${file}?t=${Math.floor(Date.now() / 60000)}`);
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

  w.refreshAfterDate = nextShichen();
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