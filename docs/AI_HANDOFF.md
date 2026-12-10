# SonaLab — AI 开发交接与实施规范

> 本文是 SonaLab 的长期项目上下文、已确认决策、当前实现状态和后续开发约束。后续 AI 编程助手开始工作前必须先阅读本文，并结合仓库当前代码核实状态。本文用于减少跨会话信息丢失，不能替代代码事实。

## 1. 项目定位

SonaLab（声音实验室）是一个**本地优先、通用型音频标注与数据集管理平台**，不是婴儿哭声专用软件。婴儿哭声只是平台可能处理的一类声音数据；平台还应能处理人声、环境声、电视/音乐、动物声、机械声以及混合录音。

核心工作流：
1. 导入和管理原始音频。
2. 浏览音频、试听、查看波形。
3. 在时间轴上创建、编辑和管理声音事件标注。
4. 管理标签体系、项目和数据集。
5. 对标注进行质量检查、修订和审核。
6. 导出可用于训练/分析的数据集。
7. 在不破坏人工标注的前提下，逐步接入 AI 预标注、模型推理和训练工作流。

产品原则：
- Local-first：个人本地使用优先，数据默认留在用户自己的机器或部署环境。
- General-purpose：数据模型和 UI 不得绑定单一声音类别。
- Human-in-the-loop：AI 结果是建议或预标注，不能无条件覆盖人工标注。
- Non-destructive：原始音频只读保存；派生文件、缓存和导出物与原始文件分开。
- Traceable：关键标注修改应能追踪；后续阶段加入撤销/重做和变更记录。
- Explicit uncertainty：允许不确定、待复核和未知标签，不强迫标注员猜测。

## 2. 已确认的产品与技术决策

以下决策来自项目需求确认。除非用户明确要求变更，不得自行推翻。

| 项目 | 已确认方案 |
|---|---|
| 部署方式 | both：Windows 本地运行 + Docker Compose |
| 使用模式 | single：单用户本地使用，当前不做多用户登录/协作 |
| 前端 | Vue 3 + TypeScript + Vite + Element Plus |
| 后端 | Python + FastAPI |
| 本地 Python | 3.14.8 |
| 数据库 | SQLite（当前阶段） |
| ORM | SQLAlchemy 2.x |
| 音频元数据 | Mutagen |
| 原始音频 | 本地文件系统，数据库只保存元数据和存储键 |
| 默认分支 | main |
| 仓库 | https://github.com/zt1115798334/SonaLab |

### 2.1 Python 版本约束

- 用户本地开发环境明确为 Python 3.14.8。
- Windows 本地启动脚本应检查本地解释器版本，并清楚报告版本不匹配。
- requirements 中依赖必须选择支持 Python 3.14 的版本范围。
- Docker 镜像当前使用 python:3.14-slim；这不等于保证容器补丁版本恰好为 3.14.8。不要在文档中声称 Docker 容器一定是 3.14.8。
- 不得为了兼容旧版本而悄悄将项目 Python 目标降级。

### 2.2 单用户范围

当前 single 是有意选择，不是遗漏：
- 不要擅自加入注册、登录、租户、组织、角色权限或多租户隔离。
- 不要引入 tenantId、TenantContext 等概念，除非用户明确提出。
- 仍应保持模块边界清晰，避免把单用户实现写成难以扩展的巨型模块。

## 3. 最重要的数据建模规则：标注事件允许重叠

这是 SonaLab 最关键的业务约束，后续任何 AI 助手都必须遵守。

**一段录音中可以同时出现多个声音事件，事件之间允许时间重叠。**

例如同一时间范围内可能同时存在婴儿哭声、成人说话、电视背景声和环境噪声。这些必须是相互独立的标注事件。不能采用“每个时间片只能有一个标签”的互斥分类设计，不能因为一个事件存在就阻止另一个事件在相同时间段创建。

推荐的概念模型：
- AudioFile：原始音频资产。
- AnnotationProject：标注项目。
- Label / LabelCategory：标签及分类体系。
- AnnotationEvent：一个独立声音事件。
- Dataset / DatasetItem：数据集及其音频/标注关联。

AnnotationEvent 至少应考虑：
- id
- audio_file_id
- project_id（若项目关系适用）
- label_id 或可扩展的标签引用
- start_seconds
- end_seconds
- description / notes
- confidence（可空）
- status（例如 draft、confirmed、needs_review；具体枚举需结合 UI 设计确认）
- created_at、updated_at

约束：
- start_seconds >= 0
- end_seconds > start_seconds
- end_seconds 不应超过音频总时长（服务端校验）
- 同一音频上不同事件可以任意重叠；不得增加禁止重叠的数据库唯一约束或业务校验。
- 不要把整条录音切成单一标签区间作为唯一事实来源。
- 如需时间片、帧级标签或模型训练窗口，应由事件派生，不应取代事件本身。
- 一个事件可以进一步支持多个标签/属性时，应通过关联实体建模，不要把多个标签拼成不可查询的字符串。

## 4. 当前仓库实现状态

以下为最近一次开发交接时已确认的状态。后续助手应先查看 main 最新代码和 Git 历史，再继续开发；不要只依赖本文判断代码仍然完全一致。

### Stage 01 — 基础工程

已建立：
- Vue 3 + TypeScript + Vite + Element Plus 前端基础。
- FastAPI 后端基础。
- SQLAlchemy + SQLite。
- Docker Compose 与前后端 Dockerfile。
- Windows PowerShell 本地启动脚本。
- README、架构和开发文档。
- 项目管理基础 API / 工作台和项目页面。
- 主要目录：frontend/、backend/、storage/、docs/、docker/、scripts/。

### Stage 02 — 音频文件管理

已编写的功能：
- WAV、MP3、FLAC 上传。
- 上传文件扩展名和基础文件签名校验。
- Mutagen 元数据读取（时长、采样率、声道、码率等可用字段）。
- SHA-256 计算。
- 分块写入磁盘，避免将完整大文件一次性载入内存。
- 默认单文件上限 500 MB，可通过 SONALAB_MAX_AUDIO_FILE_SIZE_MB 配置。
- 使用 UUID 存储键；原始文件名仅作为元数据，不直接用于磁盘路径。
- 原始音频写入 storage/raw/。
- 音频列表、搜索、内容流式读取、删除 API。
- Vue 音频库页面：多文件上传、搜索、试听、元数据显示、删除和错误反馈。

已确认的 API：
- GET /api/v1/audio-files：列表；支持 q、project_id、limit、offset。
- POST /api/v1/audio-files：multipart 上传，字段 file，可选 project_id（当前实现为 query 参数，前端尚未提供项目选择器）。
- GET /api/v1/audio-files/{id}/content：读取原始音频。
- DELETE /api/v1/audio-files/{id}：删除记录和对应原始文件。

当前相关文档：
- docs/audio-library.md
- docs/development.md
- README.md

### 验证状态（必须如实表述）

截至本交接文档编写时，已通过 GitHub API 确认部分关键文件存在并包含预期路由/模型；但尚未在用户真实 Windows 环境完成依赖安装、后端启动、前端构建、pytest、Docker build 或真实音频上传端到端测试。

因此：
- 可以说“代码已写入仓库”或“实现已提交”，前提是再次核实提交。
- 不可以说“已运行成功”“测试全部通过”或“生产可用”。
- 后续开发应优先补齐自动化测试和运行验证。

## 5. 推荐仓库结构与分层边界

以当前实际结构为准，新增代码尽量遵循：

### Backend
- app/api/：HTTP 路由、请求/响应编排，不承载复杂业务逻辑。
- app/core/：配置、通用基础设施。
- app/db/：数据库会话、初始化。
- app/models/：SQLAlchemy ORM 模型。
- app/schemas/：Pydantic 请求/响应模型。
- app/services/：业务逻辑、文件处理、元数据解析。
- 后续可按实际复杂度增加 repositories/、tasks/、domain/，不要提前过度设计。

### Frontend
- src/api/：API 客户端和接口封装。
- src/router/：路由。
- src/views/：页面级组件。
- src/components/：可复用 UI。
- 后续建议将音频波形、时间轴、事件轨道、事件编辑器拆分为独立组件。
- 类型定义和业务状态应与大型页面组件分离，避免单文件承担所有逻辑。

### Storage
- 原始音频、处理产物、缓存、导出物、数据库文件均属于运行时数据。
- 不得将用户音频、数据库、缓存或模型文件提交到 Git。
- 建议逐步明确 storage/raw/、storage/processed/、storage/exports/、storage/cache/ 等目录用途；新增目录前检查现有配置和忽略规则。

## 6. 后续开发路线图

阶段顺序是建议实施顺序。每阶段开始前先核对当前代码，完成后更新本文和相关功能文档。

### Stage 03 — 波形与时间轴标注工作台（进行中）

目标：让用户能打开一段音频，在波形时间轴上创建和维护可重叠的声音事件。

功能范围：
1. 波形数据获取与渲染。
2. 时间轴缩放、平移、定位、播放头。
3. 播放、暂停、跳转、当前时间显示。
4. 独立事件轨道/事件块展示。
5. 创建、编辑、删除事件。
6. 事件开始/结束时间编辑，支持精确数值输入。
7. 事件标签、描述、置信度和状态编辑。
8. 多事件重叠显示与交互。
9. 自动保存或明确的保存状态提示。
10. 撤销/重做（若本阶段复杂度过高，可先实现可靠的编辑状态管理，再完善历史栈）。
11. 键盘快捷键应有可发现的帮助说明。
12. 空状态、加载状态、错误状态和长音频性能处理。

关键交互规则：
- 波形是音频振幅随时间变化的可视化，不是标签区间。
- 事件轨道必须允许多个事件在相同时间范围内叠放或分层显示。
- 视觉布局可以将重叠事件分配到不同的显示行，但这只是 UI 排布，不意味着业务互斥。
- 拖拽创建/调整时间范围后，仍应允许精确输入时间值。
- 播放头、选区和事件区间是不同概念。
- 时间轴缩放或平移不得改变事件真实时间。
- 长音频不能简单地把整个音频解码成超大前端数组；应考虑后端生成多分辨率波形峰值或分块加载。
- 波形缓存属于派生数据，可删除并重建，不得替代原始音频。

建议后端接口（最终命名以代码风格为准）：
- GET /api/v1/audio-files/{id}/waveform：获取波形概览或指定分辨率/区间的峰值数据。
- GET /api/v1/audio-files/{id}/annotations：获取该音频的事件标注。
- POST /api/v1/audio-files/{id}/annotations：创建事件。
- PATCH /api/v1/annotations/{annotation_id}：更新事件。
- DELETE /api/v1/annotations/{annotation_id}：删除事件。

建议实现顺序：
1. 先设计 AnnotationEvent 数据模型、Pydantic schema 和迁移/建表策略。
2. 为重叠事件写后端单元测试，明确证明同一音频相同时间段可以保存多个事件。
3. 实现 CRUD API 和边界校验。
4. 再实现波形数据服务；确认 Python 3.14.8 下所选音频处理依赖可用。
5. 前端实现播放器与波形组件。
6. 实现事件轨道和编辑交互。
7. 补充自动保存、撤销/重做和端到端检查。

波形方案选择注意：
- 不要未经验证就引入大型或维护不活跃的依赖。
- 先比较浏览器 Web Audio API、WaveSurfer.js（及其版本）和后端峰值生成方案。
- 原始音频播放优先使用现有 content API；波形可用独立峰值 API。
- 对超长音频，推荐服务端/后台生成分辨率分层峰值，前端按视窗请求。
- 对 WAV/MP3/FLAC 的解码支持要有真实样本测试；不要只按扩展名推断兼容。

Stage 03 验收标准：
- 能从音频库打开一条音频并播放。
- 能看见与播放时间对应的波形和播放头。
- 能新增、修改、删除标注事件。
- 同一时间范围能保存至少两个不同事件，刷新后仍同时存在。
- 事件的时间边界、标签和描述能正确回显。
- 无效时间范围会收到明确错误。
- 长音频加载不会导致浏览器明显卡死；若暂未实现分块加载，应明确记录限制。
- 有后端测试覆盖重叠事件与时间边界。
- README / docs 更新了实际完成状态，不能提前把未完成能力写成已实现。


### Stage 03 当前进展 — 后端事件基础已写入仓库

本次已在 main 分支加入第一批后端实现，具体文件：
- backend/app/models/annotation_event.py：AnnotationEvent ORM 模型。
- backend/app/schemas/annotation_event.py：创建、更新、读取 schema，含时间/置信度校验。
- backend/app/api/annotations.py：事件 CRUD API。
- backend/tests/test_annotations_api.py：API 测试，覆盖完全重叠事件、时间边界、更新和删除。
- backend/requirements-dev.txt：pytest 与 httpx 开发测试依赖。
- .github/workflows/backend-tests.yml：GitHub Actions 在 Python 3.14.8 下执行后端测试。
- backend/app/models/__init__.py：注册 ORM 模型。
- backend/app/main.py：注册标注路由，API 版本更新为 0.3.0。
- docs/annotations.md：本阶段数据模型、API、错误行为和测试说明。

已实现的接口：
- GET /api/v1/audio-files/{audio_file_id}/annotations
- POST /api/v1/audio-files/{audio_file_id}/annotations
- PATCH /api/v1/annotations/{annotation_id}
- DELETE /api/v1/annotations/{annotation_id}

当前实现决策：
- AnnotationEvent 以独立数据库记录保存；完全相同或部分相交的时间区间均允许。
- label 暂时使用必填文本字段，Stage 04 再接入可复用标签库。
- status 支持 draft、confirmed、needs_review。
- confidence 可空，取值范围 0 到 1。
- 事件时间以音频起点为零点，单位为秒。
- 校验结束时间不得超过音频时长。
- 当前仍使用 Base.metadata.create_all 创建新增表；没有引入 Alembic。新增表不会要求清空已有 SQLite 数据库。未来修改既有表结构时必须补正式迁移方案。

验证状态：
- 已将测试代码写入仓库。
- GitHub Actions 已在 Python 3.14.8 下成功执行后端测试：3 passed，1 warning。成功运行编号为 #4，run ID 48488880008；测试包含完全重叠事件、非法/越界区间、更新和删除。
- 警告来自 Starlette TestClient 对 httpx 的弃用提示，不影响本次测试结果；后续可评估切换 httpx2。
- 尚未在用户 Windows 本机执行 pytest，也未执行完整前端构建或 Docker 构建。
- 因此测试结果当前标记为“待执行”，不能宣称通过。

下一步：
1. 在 Python 3.14.8 环境运行 pytest 并修复实际暴露的问题。
2. 补充波形峰值生成方案及音频波形 API。
3. 开发前端音频标注工作台、播放头、缩放时间轴和重叠事件轨道。
4. 完成后端/前端自动化构建与手工验收。

### Stage 03 增量 — 波形峰值 API 已实现

本次在事件 CRUD 基础上加入第一版后端波形数据服务：

- `backend/app/services/waveform.py`：使用 SoundFile/libSndFile 解码音频，使用 NumPy 按块计算每声道 min/max 峰值。
- `backend/app/schemas/waveform.py`：波形响应模型。
- `backend/app/api/audio_files.py`：新增 `GET /api/v1/audio-files/{audio_file_id}/waveform?points=2000`。
- `backend/tests/test_waveform_service.py`：覆盖立体声 WAV 峰值、FLAC 解码、短音频点数上限和缓存命中。
- `backend/requirements.txt`：新增 NumPy 与 SoundFile。
- `docs/waveform.md`：接口契约、算法、缓存和当前限制。

当前接口规则：
- points 默认 2000，允许 64–12000；实际点数不会超过音频帧数。
- 每个声道分别返回 min/max 数组，保留声道，不进行静默混音。
- 通过固定大小的音频块读取，并按时间桶聚合峰值；不会将整个解码后的音频载入内存。
- 缓存写入 `storage/processed/waveforms/`，以存储键、缓存版本和 points 区分；音频删除时清理对应缓存。
- 首次请求同步生成波形；目前没有后台预计算或多分辨率金字塔。
- MP3 解码依赖当前安装的 libsndfile 构建能力。上传时的 Mutagen 元数据读取成功不代表所有编码变体都一定能被 libsndfile 解码；解码失败时 API 返回 422，不能伪称所有 MP3 均已验证。
- 本次新增的自动化测试主要使用 WAV 和 FLAC 真实生成样本；MP3 编码变体、超长录音性能和 Windows 本机尚未完成验证。

验证状态：
- GitHub Actions run #18（ID 48490892058）已在 Python 3.14.8 下成功执行：6 passed，1 Starlette TestClient/httpx 弃用警告。
- CI 成功验证了新增 NumPy、SoundFile 在 Python 3.14.8 环境中的安装，以及本次 WAV/FLAC 波形服务测试。
- 尚未实现 Vue 波形渲染、播放器同步、时间轴缩放/平移和重叠事件轨道。

下一步：
1. 检查 GitHub Actions 的 Python 3.14.8 依赖安装和全部后端测试结果，按实际日志修复问题。
2. 增加音频波形 API 的集成测试与错误路径覆盖。
3. 前端实现音频播放器和波形视图，再接入播放头及时间轴交互。
4. 实现允许重叠的事件轨道与标注编辑。

### Stage 04 — 标签体系与数据集管理

- 标签分类、标签名称、说明、颜色/显示属性。
- 标签可复用，避免每个事件自由输入导致同义词泛滥。
- 支持项目级标签集；当前单用户，不引入组织权限。
- 数据集由音频资产及标注筛选结果组成。
- 明确数据集版本和导出快照，避免后续修改标注后无法复现旧数据集。
- 支持按标签、时间范围、状态、音频属性筛选。
- 保留未知/其他/待复核等工作流状态。

### Stage 05 — 导入导出与质量控制

- 设计稳定、文档化的 JSON 标注格式。
- 根据实际目标训练框架再增加 CSV、JSONL、Audacity/ELAN 等格式适配，不要一次性堆入无明确需求的格式。
- 导入时进行 schema 版本识别、字段校验、错误报告。
- 导出时保留音频与标注的关联、时间单位、标签映射和数据集版本。
- 质量检查包括：时间越界、空事件、非法标签、重复事件提示、未完成/待复核事件等。
- “重复事件”应是可配置提示，不得默认禁止所有重叠事件。

### Stage 06 — AI 辅助预标注扩展

- AI 预标注必须作为独立来源/草稿记录，不能静默覆盖人工确认事件。
- 记录模型名称、版本、参数、推理时间和置信度（可用时）。
- 支持人工接受、修改、拒绝 AI 建议。
- 允许不同模型给出重叠事件。
- 先定义通用推理接口，再接入具体音频分类、声音事件检测或语音识别模型。
- 不要把平台绑定到单一模型、单一标签体系或 BabyCry。

## 7. 测试与质量门禁

后续每个阶段都应补测试，不要只提交 UI 页面。

最低建议：
- Backend：pytest；API 测试使用临时 SQLite 数据库和临时 storage 目录。
- 文件上传：空文件、超限文件、扩展名/签名不匹配、损坏文件、合法 WAV/MP3/FLAC。
- 路径安全：原始文件名包含路径分隔符、Unicode、特殊字符时不得影响存储路径。
- 音频元数据：时长、采样率、声道等字段缺失或无法解析时应有明确处理。
- Annotation：时间范围合法性、音频边界、并发/重复创建、重叠事件允许。
- Frontend：至少执行 TypeScript 检查和 production build；关键组件增加测试。
- Docker：执行 compose 配置检查和镜像构建。
- Windows：使用用户指定的 Python 3.14.8 实际启动验证。
- 每次提交说明“已执行的测试”和“未执行/未验证的测试”，禁止虚报。

建议质量门禁（按项目实际脚本调整）：
- Backend：安装依赖、pytest、应用启动/health 检查。
- Frontend：npm ci、npm run build（如项目定义 typecheck，也执行）。
- Docker：docker compose config、docker compose build。
- 手工验收：上传真实样本、播放、刷新、删除和数据库持久化。

## 8. 安全、数据完整性与性能要求

- 上传文件必须有大小限制、格式校验和安全文件名策略。
- 文件系统路径只能由服务端生成的安全存储键构造，不能直接拼接用户文件名。
- 删除数据库记录与删除文件时考虑失败补偿，避免数据库与文件系统长期不一致。
- API 错误信息应可理解，但不泄露服务器绝对路径、堆栈或敏感配置。
- 不要把音频内容、密钥、.env、数据库文件或用户个人数据提交到仓库。
- 长音频处理尽量采用流式、分块或后台任务。
- 数据库结构变化必须考虑已有本地数据；不要随意删除数据库或在启动时清空表。
- 对破坏性操作（批量删除、覆盖原始文件、重置数据库）必须有明确确认和安全策略。

## 9. 后续 AI 助手的工作协议

每次接手任务时，按以下顺序执行：
1. 阅读本文件、README.md、docs/architecture.md、docs/development.md 和相关功能文档。
2. 通过 GitHub 读取 main 当前版本；本文的状态描述可能落后于代码。
3. 明确用户本轮要求属于修复、功能开发、重构还是文档工作。
4. 先检查现有目录、依赖、接口和调用关系，避免重复造轮子。
5. 对不明确且会影响数据结构/产品行为的决策，先向用户询问；不要擅自改变已确认决策。
6. 采用小步提交，提交信息说明实际变更。
7. 变更 API 时同步更新 schema、前端 API 类型、文档和测试。
8. 变更数据模型时考虑已有 SQLite 数据和升级策略。
9. 结束前检查 GitHub 最新文件和提交结果。
10. 向用户汇报：变更文件、实现内容、提交 SHA、测试结果、尚未验证事项和下一步建议。
11. 完成阶段后更新本文件中的“当前实现状态”、路线图和验收状态；不要只更新 README。

### 明确禁止的错误方向

- 不要将 SonaLab 改造成只识别婴儿哭声的专用工具。
- 不要限制每个时间片只能存在一个声音标签。
- 不要把重叠事件合并成单个互斥类别。
- 不要擅自引入多租户、登录和团队协作。
- 不要将所有后端逻辑放进一个文件，或将前端做成一个巨型 Vue 页面。
- 不要未经验证宣称代码可运行或测试通过。
- 不要提交真实音频、数据库、密钥或运行时产物。
- 不要在未确认的情况下进行破坏性数据迁移。



### Stage 03 增量 — Vue 播放器与波形预览基础已提交

前端本轮新增：

- `frontend/src/api/client.ts`：增加 `WaveformChannel`、`Waveform` 类型和 `getAudioWaveform()` API 方法。
- `frontend/src/views/AnnotationWorkspaceView.vue`：新增独立标注工作台页面。
- `frontend/src/router/index.ts`：`/annotation` 路由切换到新工作台。

当前页面能力：
- 加载音频库并选择一条音频。
- 调用后端 waveform API 请求 2000 个峰值点。
- 使用 SVG 显示各声道的 min/max 振幅，保留立体声的分声道展示。
- 使用浏览器原生 audio 元素播放原始音频。
- 播放头随 timeupdate 更新。
- 点击波形按时间比例跳转播放器。
- 提供音频选择、波形加载、空音频库和错误状态。

当前明确未实现：
- 标注事件的列表加载、创建、编辑、拖动、删除。
- 时间轴缩放、平移和局部视窗加载。
- 事件轨道自动分层布局、重叠事件的可视化编辑。
- 撤销/重做、自动保存和快捷键。
- 前端 build/type-check 尚待本轮 GitHub Actions 确认；尚未进行用户 Windows 本机浏览器验收。

前端技术选择：
- 沿用 Vue 3 + TypeScript + Element Plus，不新增波形可视化依赖。
- 当前用 SVG 绘制 2000 点/声道的峰值，避免把原始音频解码工作转移到浏览器。
- 原始音频仍由既有 content API 提供，波形只作为派生显示数据。
- 页面组件独立于音频库页面，避免把播放器和时间轴逻辑塞进 AudioFilesView。

验证结果：GitHub Actions Frontend build run #3（ID 48494327270）成功，执行 `npm install` 和 `npm run build`，其中包含 `vue-tsc -b` 与 `vite build`。同一提交的 Backend tests run #30（ID 48494327296）也成功。初次构建曾暴露 Vite 配置缺少 Node 类型定义的问题；已添加 `@types/node` 并在后续构建中通过。上述是 GitHub-hosted runner 验证，不等于用户 Windows 本机验收。

下一步：
1. 确认前端 TypeScript 检查和生产构建通过；按构建日志修复类型或模板问题。
2. 新增标注事件 API 客户端类型与方法，并在工作台加载事件。
3. 实现允许重叠的多行事件轨道、事件创建和精确时间编辑。
4. 增加前端测试或至少完善可重复的手工验收清单。

## 10. 当前建议的下一步

当前最合理的下一步是完善前端标注事件轨道与编辑：

1. 检查前端 TypeScript 和生产构建 workflow 结果，修复构建问题。
2. 接入标注事件 list/create/update/delete API。
3. 实现支持任意重叠的多行事件轨道和精确时间编辑。
4. 加入时间轴缩放、平移、拖动创建/调整和保存状态提示。
5. 完成前后端构建、Docker 检查和 Windows 本机手工验收。

> 本文中的路线图是经确认的项目方向和推荐实施方案；除“当前仓库实现状态”明确标为已写入的部分外，其余均为规划，不代表已经实现。

---

## 最新开发记录 — Stage 03 前端标注事件轨道与 CRUD（2026-12-10）

本轮已在 `main` 写入以下实现：

### 新增与修改文件

- `frontend/src/api/client.ts`
  - 增加 `AnnotationStatus`、`AnnotationEvent`、`AnnotationPayload`、`AnnotationUpdatePayload`。
  - 增加 `getAnnotations`、`createAnnotation`、`updateAnnotation`、`deleteAnnotation`，路径与后端现有 API 一致。
- `frontend/src/components/AnnotationTimeline.vue`（新增）
  - 时间刻度、事件多行轨道、播放头和拖动选区。
  - 拖动空白区域触发创建事件；点击事件跳转到事件起点。
  - 事件块 hover 后提供编辑和删除入口。
  - 采用 interval partitioning：事件按开始时间、结束时间、ID 排序，分配到最早可用的视觉行；重叠或完全相同的事件独立显示。
- `frontend/src/components/AnnotationEventDialog.vue`（新增）
  - 编辑标签、开始/结束秒数、描述、置信度、状态。
  - 客户端校验 `0 <= start < end <= duration`、标签非空、置信度 0–1。
- `frontend/src/views/AnnotationWorkspaceView.vue`
  - 切换音频时并行加载波形和该音频事件。
  - 使用请求序号避免较早的异步请求覆盖新选音频的数据。
  - 支持拖动创建、播放头位置新建、编辑、确认删除。
  - 仅在 API 成功后更新本地事件列表；错误会显示，不伪造成功。
- `docs/annotation-workspace.md`（新增）
  - 记录组件边界、API、交互、视觉分轨算法、限制和手工验收清单。
- 更新 `README.md`、`docs/development.md`、`docs/annotations.md`。

### 关键产品约束

- 标注仍是后端独立事件记录；没有修改 ORM、Pydantic schema 或数据库结构。
- 同一时间区间的多个事件可以同时存在，视觉上分配不同轨道仅为可读性，不构成互斥约束。
- 事件的时间精度以秒为单位，保存到毫秒精度的数值。
- 目前时间轴一次显示整段音频；尚无缩放、平移、局部波形加载和已有事件拖动改边界。

### 本轮提交

- API 客户端：`fa105f30289fd44ceb0dfc417c9c1a96ae3468a7`
- 时间轨道组件：`1b7da3dbbabf7324f73862b60b2ef95fb94ab87f`
- 事件编辑对话框：`84adb3534ff5c701ec88e04df6cc82708734fd3b`
- 时间轨道编辑/删除入口：`bcab50ae9f2c951556fa705cd96eb062b8fe783b`
- 工作台集成：`1da8a3e9e2b490b395ca118789c0a15afc104a17`
- 工作台文档：`8c7abc30c570d3092ff5df3e0db818d2b6d0a0e0`
- README：`85d99e81580463a8fb54964bf447ad2df9d9b63c`
- Development 文档：`5c3314bdc8bbd2817070f2987d00dc02bdbad052`
- Annotation 文档：`44aad70430b03afcbfef858ff36f10ec46d5171e`

### 验证状态（已回查 GitHub Actions）

- 前端工作台实现提交 `1da8a3e9e2b490b395ca118789c0a15afc104a17`：Frontend build run #8（ID `48496325592`）成功，Node.js 22 下依赖安装、`vue-tsc -b` 和 `vite build` 全部完成。
- 同一代码提交：Backend tests run #38（ID `48496325561`）成功。
- 文档提交 `55aca2da9cf1169ca1f690ec50a6dfaaab847304`：Backend tests run #43（ID `48496597467`）成功。
- 这些是 GitHub-hosted runner 结果；没有在用户 Windows 本机运行 Python 3.14.8、浏览器手工验收或 Docker build。

### 下一步

1. 检查前端 build/type-check 和后端测试 CI，按实际日志修复。
2. 增加前端组件测试（尤其相同区间/交叠区间分轨和时间范围交互）。
3. 实现时间轴缩放、平移和已有事件拖动调整边界。
4. 评估长音频的多分辨率波形/视窗加载。
5. 进行 Windows Python 3.14.8、本地浏览器和 Docker 手工验收；未实际执行前保持“未验证”。

---

## 最新开发记录 — Stage 03 时间轴缩放、平移与事件边界拖动（2026-12-10）

### 本轮实现

- `frontend/src/components/AnnotationTimeline.vue`
  - 增加 1×、2×、4×、8×、16×固定缩放档位。
  - 增加水平滚动条、Shift + 滚轮横向平移，以及“适应全长”复位。
  - 放大/缩小时尽量保持当前视口中心位置。
  - 事件块左右边缘增加拖动手柄，可分别调整开始时间和结束时间。
  - 事件时间调整保持在音频时长范围内，并维持正的最小区间长度。
  - 拖动空白轨道创建事件和多轨重叠布局继续保留。
- `frontend/src/views/AnnotationWorkspaceView.vue`
  - 接收 timeline 的 `resize` 事件。
  - 调用既有 `PATCH /api/v1/annotations/{annotation_id}` 更新 start/end。
  - 只有服务器成功返回后才替换本地事件；失败时提示错误，不做假成功。
- 文档：
  - 更新 `docs/annotation-workspace.md`，记录缩放、平移、边界拖动和验收步骤。
  - 更新 `docs/development.md` 与 `README.md`。
  - 本文件同步记录本轮功能与验证状态。

### 关键实现约束

- 没有新增数据库字段、后端 API 或迁移。
- 调整的是单个独立事件的时间边界，不会移动或合并其他事件。
- 多事件重叠继续被允许；视觉分轨仍只是布局策略。
- 当前缩放只改变时间轴横向显示宽度，尚未做视口波形请求、波形重采样或事件虚拟化，因此超长音频和极大量事件的性能仍需后续评估。
- 固定缩放档位为 1×/2×/4×/8×/16×，横向浏览依赖滚动容器。

### 本轮代码提交

- 时间轴缩放/平移/边界拖动：`674dc3947b257db3e4b39a9d05e56027f5b13908`
- 工作台持久化事件边界调整：`191d0bea9de5e390228ec5d2c124b0c4f2ff53d0`
- 时间轴文档：`7ee5c9ad160ca271058e93a453c61dbb62fd692d`
- Development 文档：`c37a3bc750ea40571d4e6b679b306889c502b0ce`
- README：`1cc5c4367d2124d5446f4579cb253a854753c2f2`

### 验证状态（GitHub Actions 已完成）

代码提交 `191d0bea9de5e390228ec5d2c124b0c4f2ff53d0` 对应：
- Frontend build run #10（ID `48498105719`）成功；Node.js 环境中的依赖安装与 TypeScript 检查/生产构建步骤均成功。
- Backend tests run #47（ID `48498105731`）成功；Python 3.14.8 环境中的依赖安装和 pytest 步骤均成功。

以上是 GitHub-hosted runner 结果。Windows 本机浏览器交互、Python 3.14.8 本机启动和 Docker 构建仍未由助手执行。

### 下一步建议

1. 为时间轴交互增加组件测试，重点覆盖缩放范围、重叠事件分轨、拖动边界后的区间校验。
2. 评估长音频的视口波形请求和多分辨率峰值金字塔，避免缩放时仅拉伸同一份全长波形。
3. 加入撤销/重做和键盘快捷键前，先设计统一的操作历史模型，避免各交互分别实现互不兼容的撤销逻辑。
4. 完成 Windows 本机和 Docker 验收。
