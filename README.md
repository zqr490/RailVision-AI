# ForeignGuard v3 - 智能异物检测监控系统

基于 **Claude Vision API** 的铁路/公路沿线监控异物检测系统。通过AI视觉推理引擎智能识别塑料袋、瓶子、碎片等异物。

## 核心架构

```
用户上传视频 → 帧采样 → Claude Vision API 分析 → 异物识别 + 标注 → 生成警报 → 管理处理
```

**为什么用AI而不是传统CV？**
- 传统背景减除/YOLO在户外低帧率监控场景误报率极高
- Claude Vision能真正"理解"场景，区分正常环境（围栏、植被）和异物（塑料袋、瓶子）
- 推理能力远超规则方法，宁可漏报不误报

## 技术栈

| 组件 | 技术 |
|------|------|
| AI推理 | Claude Vision API (Anthropic) |
| 后端 | FastAPI + Python |
| 前端 | Vue 3 + Vite + Element Plus (参考若依风格) |
| 数据库 | SQLite |
| 实时通信 | WebSocket |

## 快速开始

```bash
cd /mnt/cpfs/prediction/zhangqingrui/end2end/work_dirs/0402
bash start.sh
```

打开浏览器 `http://localhost:8890`

### 使用步骤
1. **设置** → 配置 Anthropic API Key
2. **视频检测** → 选择视频 → 点击「AI 智能分析」
3. **仪表盘/警报中心** → 查看和处理检测结果

## 项目结构

```
0402/
├── backend/
│   ├── main.py          # FastAPI 主入口
│   ├── config.py        # 配置
│   ├── database.py      # SQLite 数据层
│   └── ai_detector.py   # Claude Vision 推理引擎
├── frontend/
│   ├── src/
│   │   ├── App.vue      # 若依风格侧边栏布局
│   │   └── views/       # Dashboard, Monitor, Alerts, Settings
│   └── dist/            # 构建产物
├── uploads/             # 监控视频
├── snapshots/           # AI标注截图
├── reference_projects/  # 参考的开源项目
│   ├── sentinel_sight/  # SentinelSight 监控平台
│   ├── vue_pure_admin/  # Vue3 管理后台模板
│   └── cctv_yolo/       # CCTV目标检测
├── video/               # 原始视频
└── start.sh
```

## 参考项目

| 项目 | 用途 |
|------|------|
| [vue-pure-admin](https://github.com/pure-admin/vue-pure-admin) | Vue3管理后台模板参考 |
| [SentinelSight](https://github.com/yogesh43221/SentinelSight_AI_Video_Analytics) | AI监控平台参考 |
| [cctv-footage-object-detection](https://github.com/lakshan-bandara/cctv-footage-object-detection) | YOLO目标检测参考 |
| [RuoYi-Vue3](https://github.com/yangzongzhuan/RuoYi-Vue3) | 若依前端布局风格参考 |
