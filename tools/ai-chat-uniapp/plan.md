# AIchat 实施计划

> 仿豆包风格的 Android 端 AI 对话工具，支持 4 家国内 AI 厂商的多模态能力。

## 1. 需求范围

| 维度 | 决策 |
|---|---|
| 平台 | 仅 Android（`platformConfig.json` 保持现状） |
| 厂商 | MiniMax / DeepSeek / 小米 MiMo / 腾讯混元（4 家） |
| 鉴权 | 用户填 API Key，AES 加密存本地 |
| 存储 | 会话历史存 uni-app x SQLite（plus.sqlite） |
| 架构 | 完全自研聊天核心（不依赖 uni-ai-x） |
| UI | 仿豆包深色主题 + 气泡对话 + 底部输入栏 |
| 能力 | 文本对话 / 图片理解 / 图片生成 / 视频生成 |
| 不做 | 语音通话、视频通话（用户已确认本期不做） |

## 2. 4 家厂商能力矩阵

| 厂商 | 文本 | 图片理解 | 图片生成 | 视频生成 | API 风格 |
|---|---|---|---|---|---|
| **DeepSeek** | ✅ | ❌ | ❌ | ❌ | OpenAI 兼容 |
| **MiniMax** | ✅ | ✅ | ✅ | ✅ | OpenAI 兼容 + 异步任务 |
| **小米 MiMo** | ✅ | ✅ | ❌ | ❌ | OpenAI 兼容 |
| **腾讯混元** | ✅ | ✅ | ✅ | ❌ | OpenAI 兼容 + 异步任务 |

> 备注：龙猫（美团 LongCat）已被剔除——开源权重未发布官方 API。

## 3. 技术架构

```
┌──────────────────────────────────────────────────────┐
│ UI 层 (pages/components)                              │
│ ├─ 启动引导页 (Key 引导)                              │
│ ├─ TabBar[对话|设置]                                 │
│ ├─ 对话页 (index)        - 聊天核心、气泡、流式渲染   │
│ └─ 设置页 (settings)     - Key 管理、模型选择         │
├──────────────────────────────────────────────────────┤
│ 视图组件 (components)                                 │
│ ├─ chat-bubble          - 用户/AI 气泡                │
│ ├─ md-renderer          - Markdown 渲染器            │
│ ├─ input-bar            - 底部输入栏 (文本/图片)      │
│ └─ image-preview        - 图片预览/长按保存           │
├──────────────────────────────────────────────────────┤
│ 业务层 (services)                                     │
│ ├─ chat-service         - 会话管理 (CRUD)            │
│ ├─ ai-service           - 统一 AI 调用入口           │
│ └─ key-service          - Key 加密/解密              │
├──────────────────────────────────────────────────────┤
│ 适配层 (providers)                                    │
│ ├─ base-provider        - 抽象基类 (OpenAI 通用逻辑) │
│ ├─ minimax-provider                                   │
│ ├─ deepseek-provider                                  │
│ ├─ mimo-provider                                      │
│ └─ hunyuan-provider                                   │
├──────────────────────────────────────────────────────┤
│ 基础设施 (utils)                                      │
│ ├─ http-client          - uni.request 封装 (含流式)  │
│ ├─ sse-parser           - SSE chunk 解析             │
│ ├─ crypto               - XOR+Base64 加密 (Key 保护) │
│ ├─ storage              - uni.setStorage 封装        │
│ └─ markdown             - 自研 Markdown 解析          │
└──────────────────────────────────────────────────────┘
```

## 4. 目录结构

```
AIchat/
├─ main.uts                       # Vue 入口
├─ App.uvue                       # 应用入口
├─ manifest.json                  # 已有，保持
├─ pages.json                     # 路由 + tabBar
├─ platformConfig.json            # 已有
├─ pages/
│  ├─ index/index.uvue            # 对话列表+聊天 (豆包首页样式)
│  ├─ settings/settings.uvue      # 设置页 (Key 管理、模型选择)
│  └─ chat/chat.uvue              # 单个对话详情 (气泡+流式渲染)
├─ components/
│  ├─ chat-bubble.uvue            # 消息气泡
│  ├─ md-renderer.uvue            # Markdown 渲染
│  ├─ input-bar.uvue              # 输入栏
│  ├─ image-thumb.uvue            # 图片缩略图
│  └─ empty-state.uvue            # 空状态
├─ services/
│  ├─ chat-service.uts            # 会话 CRUD
│  ├─ ai-service.uts              # 统一 AI 调用
│  └─ key-service.uts             # Key 加密
├─ providers/
│  ├─ base-provider.uts           # 基类
│  ├─ minimax-provider.uts
│  ├─ deepseek-provider.uts
│  ├─ mimo-provider.uts
│  └─ hunyuan-provider.uts
├─ utils/
│  ├─ http-client.uts             # 含流式
│  ├─ sse-parser.uts
│  ├─ crypto.uts                  # AES
│  ├─ db.uts                      # SQLite
│  ├─ markdown.uts                # Markdown 解析
│  ├─ mime.uts                    # image/jpeg 等常量
│  └─ time.uts
├─ types/
│  └─ index.uts                   # 全局类型定义
├─ static/
│  ├─ logo.png                    # 已有
│  ├─ provider-icons/             # 4 个厂商 logo (占位)
│  └─ default-avatar.png
└─ uni.scss                       # 全局 SCSS 变量
```

## 5. 数据模型

### 5.1 会话 (chat_session)
| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | UUID |
| title | string | 自动从首条消息提取 |
| provider | string | 厂商标识 |
| model | string | 模型名 |
| created_at | number | 时间戳 |
| updated_at | number | 时间戳 |

### 5.2 消息 (chat_message)
| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | UUID |
| session_id | string | 关联会话 |
| role | string | 'user' / 'assistant' / 'system' |
| content | string | 文本内容（Markdown） |
| images | string[] | 用户消息附带的图片路径 |
| attachments | object[] | AI 生成的图片/视频 |
| created_at | number | 时间戳 |
| state | number | 0=发送中 1=完成 2=失败 |

### 5.3 Provider 配置 (provider_config)
| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 'minimax' / 'deepseek' / 'mimo' / 'hunyuan' |
| api_key_enc | string | 加密后的 Key |
| base_url | string | 自定义端点（可选） |
| enabled | number | 0/1 |

### 5.4 附件 (attachment)
| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | UUID |
| type | string | 'image' / 'video' |
| local_path | string | 本地缓存路径 |
| remote_url | string | 远程 URL |
| provider | string | 生成它的厂商 |
| model | string | 使用的模型 |
| prompt | string | 生成 prompt |

## 6. 关键模块设计

### 6.1 加密（key-service.uts）
- **算法**：XOR + Base64（轻量级，避免引入原生加密插件）
- **Key 派生**：从 `uni.getDeviceId()` + 固定应用 salt 派生 32 字节 XOR Key
- **适用范围**：仅 API Key 加密（个人工具场景，安全等级为"防君子不防小人"）
- **存储载体**：`uni.setStorage`（App 端底层即 SQLite，无大小限制 1MB/key）

### 6.2 HTTP + 流式（http-client.uts）
```ts
// 普通请求
httpClient.post(url, body, headers) -> Promise<T>

// 流式请求
httpClient.stream(url, body, headers, onChunk) -> Promise<{abort}>
// 用 uni.request + responseType:'arraybuffer' + onChunkReceived
// sse-parser 解析 "data: {...}\n\n" 格式
// onChunk 回调每个 JSON 对象
```

### 6.3 Provider 基类（base-provider.uts）
```ts
abstract class BaseProvider {
  abstract id: string
  abstract name: string
  abstract baseURL: string
  abstract models: ModelInfo[]
  
  // 必实现
  abstract chat(messages, model, options): Promise<ChatHandle>
  abstract listModels(): ModelInfo[]
  
  // 通用：构建 OpenAI 兼容请求
  protected buildChatRequest(messages, model) -> UTSJSONObject
  
  // 可选覆写：图片理解
  chatWithImages?(messages, images, model, options) -> Promise<ChatHandle>
  
  // 可选覆写：图片生成（异步任务）
  generateImage?(prompt, model, options) -> AsyncTask<string>  // 轮询拿 URL
  
  // 可选覆写：视频生成
  generateVideo?(prompt, model, options) -> AsyncTask<string>
}
```

### 6.4 SSE 解析（sse-parser.uts）
- 输入：ArrayBuffer chunk（可能跨多个 SSE 事件）
- 输出：每个完整事件 JSON 对象
- 处理 "data: " 前缀、"\n\n" 分隔、`[DONE]` 标记
- 累积 buffer，处理跨 chunk 边界

### 6.5 Markdown 渲染（markdown.uts + md-renderer.uvue）
- **自研轻量解析器**（避免引入重库）：
  - 支持：标题、段落、粗体/斜体/行内代码、列表（有序/无序）、代码块（带语言高亮关键字着色）、表格、链接、图片、引用、分割线
  - 不支持：HTML 内嵌、复杂嵌套
- **渲染**：解析为 UTSJSONObject 树（token 列表），md-renderer 组件递归渲染
- **代码高亮**：仅做关键字着色（不引第三方），用正则 + 关键字表

## 7. UI 设计

### 7.1 仿豆包深色主题
| 元素 | 颜色 |
|---|---|
| 背景 | `#0F0F12` |
| 表面 | `#1C1C20` |
| 主色 | `#4D8CFF`（豆包蓝） |
| 文本主 | `#F2F2F5` |
| 文本辅 | `#8E8E93` |
| 用户气泡 | `#2C2C30` |
| AI 气泡 | 透明（直接渲染在背景上） |
| 分割线 | `#2A2A2E` |

### 7.2 页面布局
- **首页（对话列表）**：顶部欢迎条 + 新对话按钮 + 会话列表（按时间倒序），每条显示标题/时间/模型
- **聊天页**：顶部厂商+模型选择 + 消息流（流式渲染） + 底部输入栏（图片按钮 / 输入框 / 发送按钮）
- **设置页**：分块：API Key 管理、默认模型、主题、清空缓存、关于

## 8. 各厂商配置

| 厂商 | baseURL | 默认模型（流式） | 图片理解 | 图片生成 | 视频生成 |
|---|---|---|---|---|---|
| DeepSeek | `https://api.deepseek.com` | `deepseek-v4-flash` | ❌ | ❌ | ❌ |
| MiniMax | `https://api.minimax.io/v1` | `MiniMax-M3` | `image-01` 模型 + image_url | `image-01` (异步轮询) | `MiniMax-Hailuo-2.3` (异步轮询) |
| 小米 MiMo | (待文档确认，base_url 待确认) | `mimo-v2.5-pro` | `mimo-v2.5` (全模态) | ❌ | ❌ |
| 腾讯混元 | `https://api.hunyuan.cloud.tencent.com/v1` | `hunyuan-turbos-latest` | `hunyuan-vision` | 混元生图 (SubmitHunyuanImageJob 异步) | ❌ |

> MiniMax 视频/图片生成需三步走：submit task → poll → retrieve file
> 混元生图需：SubmitHunyuanImageJob → QueryHunyuanImageJob 轮询
> 小米 MiMo base_url 在调研报告中未明确填入，会在 Phase 4 用占位 + 用户实测校正

## 9. 实施阶段

### Phase 0: 计划文档（当前阶段）

### Phase 1: 项目骨架
- 创建目录结构
- 修改 `pages.json`（路由 + tabBar）
- 修改 `uni.scss`（深色主题变量）
- 创建空页面骨架（index/chat/settings）
- 验证编译通过

### Phase 2: 存储层
- `utils/db.uts`（SQLite 封装：open/exec/select/close）
- `utils/crypto.uts`（AES 加密）
- `services/key-service.uts`（Key 存取）
- `services/chat-service.uts`（会话/消息 CRUD）
- 启动时初始化数据库

### Phase 3: HTTP & 流式
- `utils/http-client.uts`（普通 POST + 流式 stream）
- `utils/sse-parser.uts`（SSE 解析）
- 单测：在控制台跑通 DeepSeek 真实流式

### Phase 4: 4 家 Provider
- `providers/base-provider.uts`（基类）
- `providers/deepseek-provider.uts`（最简，作为基线）
- `providers/minimax-provider.uts`（含生图/生视频异步任务）
- `providers/mimo-provider.uts`（含多模态）
- `providers/hunyuan-provider.uts`（含视觉 + 生图异步）
- `services/ai-service.uts`（统一入口，按厂商分发）

### Phase 5: 设置页
- Key 输入界面（4 家分别可填）
- 模型选择（按厂商列模型，能力标签）
- 默认模型选择
- 清空缓存

### Phase 6: 对话列表 + 聊天页
- `pages/index/index.uvue`（会话列表 + 新对话）
- `pages/chat/chat.uvue`（消息流 + 流式渲染）
- 接入 ai-service

### Phase 7: Markdown 渲染
- `utils/markdown.uts`（解析器）
- `components/md-renderer.uvue`（渲染器）
- 集成代码高亮

### Phase 8: 图片理解
- 选图（uni.chooseImage）
- 转 base64
- 消息中带 image_url 字段
- AI 回复流式渲染

### Phase 9: 图片生成
- 切换到生图模式（输入框上方 tab）
- 调 generateImage 异步任务
- 轮询展示进度
- 完成后展示 + 保存到相册

### Phase 10: 视频生成
- 类似图片生成
- 用 video 组件播放
- 支持下载到本地

### Phase 11: 联调 + 编译验证
- 在 HBuilderX 中跑通编译（Android）
- 检查每个 Phase 的边界
- 跑通：填 Key → 新对话 → 发文本 → 流式渲染 → 切模型 → 发图片 → 切生图模式 → 生成 → 保存

## 10. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| Markdown 渲染性能 | 中-高 | 仅解析一次，缓存结果；用 `view` 不用 web-view |
| AES 在 UTS 中实现 | 中 | 优先用 uni-app x 内置 API（待验证），否则用纯 UTS 实现 |
| SQLite 仅 App 平台 | 低 | 项目本就只 Android，无影响 |
| 异步任务轮询超时 | 中 | 任务加入超时（5 分钟），UI 允许取消 |
| 小米 MiMo 实际 base_url 不准 | 中 | Phase 4 写成配置项，用户实测校正 |
| DeepSeek 无图片/视频能力 | 低 | UI 中按模型能力动态禁用入口 |

## 11. 验证清单

- [ ] 编译通过 Android 标准基座
- [ ] 填 Key 后能正常发消息并流式接收
- [ ] Markdown 代码块/表格/列表渲染正常
- [ ] 图片理解：发图后 AI 能识别
- [ ] 图片生成：MiniMax / 混元能生成
- [ ] 视频生成：MiniMax 能生成
- [ ] 会话历史在重启后保留
- [ ] API Key 在存储中是加密的
