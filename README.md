# PMEX 拍轴助手 · 公开脚本仓库

本仓库存放 **「PMEX 拍轴助手」(`v1.5.0+`)** 使用的自动打轴脚本（Schema v1 `.json`）及根目录索引文件 `manifest.json`。本仓库为公开仓库，公会成员无需配置 Token 即可直接同步。

- 仓库：`sonic700/clicker-scripts`（分支 `main`）
- 索引地址：
  - Raw：`https://raw.githubusercontent.com/sonic700/clicker-scripts/main/manifest.json`
  - jsDelivr CDN：`https://cdn.jsdelivr.net/gh/sonic700/clicker-scripts@main/manifest.json`

## 公会成员同步教程

1. 打开手机上的 **PMEX 拍轴助手（`v1.5.0+`）**。
2. 在「脚本库」卡片中点击 **「☁ 同步云端脚本」**。
3. App 会自动拉取根目录 `manifest.json`，对比每个脚本的 `sha256`，仅下载新增或有更新的脚本并覆盖本地旧版，无需重装 APK。

## 维护者更新脚本流程

新增或修改脚本后，在仓库根目录执行：

```powershell
# 1. 从本地脚本目录复制更新的 *.json（自动统一为 LF 换行）并重建 manifest.json
py build_manifest.py --from h:\git\pmex-public-axes\pmex-clicker\scripts

# 若已手动放入 *.json，只需重建索引：
# py build_manifest.py

# 2. 提交并推送至 main 分支
git add .
git commit -m "chore(scripts): update clicker scripts"
git push origin main
```

推送完成后，成员在 App 内点击 **「☁ 同步云端脚本」** 即可拉取到最新版本。
