# 奇门日历 · 苹果实时小组件

每个时辰自动排一张**时家奇门盘**（拆补法），渲染成暗黑描金风格的图片，
通过 GitHub Actions 托管，iPhone 上的 Scriptable 小组件定时拉取显示。

![样例](docs/today.png)

## 原理

```
GitHub Actions（每时辰运行，免费）
  └─ generate.py：kinqimen 排盘 + Pillow 渲染
       └─ docs/today.png / today_medium.png 提交回仓库
            └─ raw.githubusercontent.com 固定 URL
                 └─ iPhone Scriptable 小组件拉图显示，时辰边界自动刷新
```

手机不做任何计算，也不需要开电脑。

## 部署步骤

### 1. 建 GitHub 仓库
1. 新建仓库（如 `qimen-calendar`），把本目录内容上传：
   `generate.py`、`requirements.txt`、`fonts/`、`.github/`、`scriptable/`
   （`docs/` 可不传，Actions 会自己生成）。
2. 进仓库 **Actions** 页 → 找到「更新奇门盘」→ **Run workflow** 手动跑一次。
3. 跑完后确认 `docs/today.png` 存在，你的图片地址就是：
   `https://raw.githubusercontent.com/<用户名>/qimen-calendar/main/docs/today.png`

### 2. iPhone 装小组件
1. App Store 安装 **Scriptable**（免费）。
2. 新建脚本，粘贴 `scriptable/qimen_widget.js` 的内容。
3. 把脚本顶部 `REPO` 改成你的 `用户名/仓库名`。
4. 点运行，应能看到今日奇门盘预览。
5. 回到桌面长按 → 添加小组件 → Scriptable → 选「大」尺寸 →
   长按小组件「编辑小组件」→ Script 选本脚本。
   「中」尺寸也可以，会自动换横版图。

## 刷新机制与限制（先知道再折腾）

- 时辰边界为 23/1/3/…/21 点整；Actions 在边界后 5 分钟跑，
  小组件在边界后 3 分钟请求刷新，实际出图可能晚几分钟。
- GitHub 定时任务高峰期可延迟 5~30 分钟；仓库 60 天无活动会自动停定时任务
  （进 Actions 页一键恢复，或手动 Run workflow）。
- iOS 小组件刷新由系统调度，`refreshAfterDate` 只是"最早刷新时间"，
  系统可能推迟；一天 12 个时辰的刷新量远在预算内，不用担心。
- 锁屏小组件位置太小，放不下九宫盘，建议放主屏。

## 本地运行 / 换日期

```bash
pip install -r requirements.txt   # 需要 Python 3.10（sxtwl 的 wheel 限制）
python generate.py                          # 当前北京时间
python generate.py --date 2027-01-01 --hour 8
```

> 注意：kinqimen 0.0.6.6 有个打包 bug（包内绝对导入 `import config`），
> generate.py 里已用 sys.path 补丁绕过，勿删。

## 备选：路线 A（预生成全年 + 快捷指令换壁纸）

如果小组件效果不满意，可以改走"365 张壁纸 + 快捷指令每日自动换"路线：
用 `generate.py --date` 批量生成全年图存相册，再建每日 00:05 的
快捷指令自动化按日期取图设定壁纸。需要批量脚本时随时可加。

## 文件说明

| 文件 | 作用 |
|---|---|
| `generate.py` | 排盘 + 渲染（方形 1200×1200 / 横向 1200×600） |
| `scriptable/qimen_widget.js` | iPhone 小组件脚本 |
| `.github/workflows/update.yml` | 每时辰自动生成推送 |
| `fonts/` | Noto Serif/Sans SC（开源可商用） |
| `docs/` | 生成的图片与元数据（today.json） |