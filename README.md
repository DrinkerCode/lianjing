# 帘镜 · 帘后之镜（Lianjing）

> 常驻屏幕边缘、不抢焦点的 PC 悬浮式个人工作台

## 简介
一台笔记本上常驻的、不抢焦点的 PC 悬浮式个人工作台：收起来是屏幕边缘的一枚 64px 气泡，展开是 360×520 的面板，十章内容一屏翻完。

## 功能与内容
- 64px 悬浮气泡与 360×520 展开面板
- 十章内容滑动面板
- 低资源占用（目标常驻内存 ≤80MB、空闲 CPU ≤1%）
- 设计文档与界面预览

## 技术栈
Tauri 2、Rust、系统 WebView2、TypeScript / 前端

## 目录结构
```text
lianjing/
├── 备份/
├── 壁纸/
├── 发布/
├── 素材/
├── app/
├── docs/
├── tools/
├── YIERBUBU/
├── _click_panel.py
├── _fix_css.py
├── _frame_a.png
├── _frame_b.png
├── _icon_probe.html
├── _icon14.html
├── _icon16.html
├── _key_icon.py
├── _key_pet.py
├── _key_pet2.py
└── ...
```

## 运行说明
见 app/（Tauri 工程）与 docs/ 设计文档

## 备注
已剔除 node_modules、安装包与构建产物。
本仓库由本地项目整理后上传：已剔除 node_modules、虚拟环境、构建产物、模型权重、数据库等大文件，敏感配置（.env、API Key、口令）已移除或脱敏。
