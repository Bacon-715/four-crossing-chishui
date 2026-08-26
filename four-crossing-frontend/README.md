# 四渡赤水时序知识图谱系统 - 前端

基于 Vue 3 的四渡赤水档案证据约束型知识图谱系统前端应用。

## 技术栈

- **框架**: Vue 3 + Composition API
- **状态管理**: Pinia
- **路由**: Vue Router 4
- **地图**: Leaflet
- **图谱布局**: SVG + Dagre
- **构建工具**: Vite

## 安装

```bash
npm install
```

## 开发

```bash
npm run dev
```

## 构建

```bash
npm run build
```

## 预览构建结果

```bash
npm run preview
```

## 后端接口对接

默认后端为 FastAPI。

- 知识图谱：`/api/knowledge/*`
- 档案证据：`/api/evidence/*`
- 推演问答：`/api/simulation/ask`

> 说明：当前项目知识图谱存储为 SQLite（后端落盘 `data/knowledge_graph.db`），不再依赖 Neo4j。

## 项目结构

```
src/
├── components/      # 组件
│   ├── layout/     # 布局组件
│   ├── map/        # 地图组件
│   ├── timeline/   # 时间轴组件
│   ├── chat/       # 问答组件
│   ├── graph/      # 图谱组件
│   ├── simulation/  # 推演组件
│   ├── archive/     # 档案组件
│   └── common/      # 通用组件
├── views/          # 页面视图
├── stores/         # Pinia 状态管理
├── api/            # API 接口
├── styles/         # 全局样式
├── router/         # 路由配置
└── assets/         # 静态资源
```

## 功能模块

1. **首页** - 地图、时间轴、问答
2. **知识图谱** - 五元组可视化
3. **决策推演** - MIMO 模型推演
4. **档案库** - 原始档案浏览

## 设计规范

- 革命历史主题配色
- 史料等级可视化 (A-E级)
- 三级追溯机制
- 档案证据约束理念
