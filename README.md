# Terminology System

Terminology System 是一套多语言术语检索框架，提供可复用的检索流程，而非完整术语库。核心链路为：以 FAISS 做语义召回，以 MySQL 提供术语条目、分类及多语言译文。知识图谱与语言模型为可选项，不构成最小运行条件。

项目以源代码形式发布，不附带容器编排。运行时环境、端口、数据库账号与部署方式由使用者自行决定。仓库仅包含检索实现，以及一组自行构造的中医风格示例术语，用于验证流程。其中不含完整术语库、预构建的全量向量索引、凭证或生产环境配置。

示例数据与默认提示词面向中医术语（如分类「中药类」「方剂类」）。若用于其他领域，须同时替换数据，并修订 `backend/query_service.py` 中的分类映射与提示词。

## 功能范围

必需组件：

- MySQL 8（或兼容实现），用于分类、标准术语名及多语言译文
- FAISS 索引与嵌入模型 `BAAI/bge-m3`，用于语义召回
- Python 后端（FastAPI）与前端（Vite / React）

可选组件：

- Neo4j：为命中的标准术语提供一跳邻域图。未配置 `NEO4J_URI` 时，检索与详条照常返回，前端不展示图谱
- 语言模型：用于意图解析、术语归一化与解释。须提供与 OpenAI Chat Completions 协议兼容的 HTTP 接口，不限定供应商。未配置时，向量召回与数据库查询仍可使用，但上述语言能力不可用

## 运行环境

- Python 3.10 或更高版本
- Node.js 20 或更高版本
- 可访问的 MySQL 8（或兼容版本）
- 可选：可访问的 Neo4j 5（Bolt 协议）
- 可选：兼容 Chat Completions 的语言模型服务及相应密钥

MySQL 与 Neo4j 的安装与托管方式不限。以下说明假定相关服务已运行，且可使用 `mysql` 客户端；若启用图谱，可使用 `cypher-shell` 或 Neo4j Browser 执行导入脚本。

## 配置

在仓库根目录复制环境变量模板并按实际环境填写：

```bash
cp .env.example .env
```

主要变量如下。

**MySQL（必需）**

- `MYSQL_HOST`、`MYSQL_USER`、`MYSQL_PASSWORD`、`MYSQL_DATABASE`：后端连接参数。沿用示例时，数据库名为 `term_demo`，账号须对该库具有读写权限。

**向量索引**

- `FAISS_INDEX_PATH`、`FAISS_META_PATH`：索引与元数据路径，相对于启动 `uvicorn` 时的工作目录（默认在 `backend/` 下启动）。
- `HF_ENDPOINT`：下载嵌入模型时使用的镜像，可按网络条件修改。

**前端跨域**

- `CORS_ORIGINS`：允许的前端来源。默认包含 `http://127.0.0.1:5173` 与 `http://localhost:5173`。若修改前端端口，须同步更新此项，以及 `frontend/vite.config.ts` 中的代理目标。

**Neo4j（可选）**

- 仅当设置 `NEO4J_URI` 时启用，例如 `bolt://127.0.0.1:7687`。
- 同时配置 `NEO4J_USER`、`NEO4J_PASSWORD`、`NEO4J_DATABASE`（默认数据库名通常为 `neo4j`）。
- 未设置 `NEO4J_URI` 时，后端不会尝试连接图数据库。

**语言模型（可选）**

- `LLM_API_KEY`：接口密钥。
- `LLM_API_URL`：Chat Completions 端点的完整 URL，须兼容 OpenAI 的 `POST /v1/chat/completions` 请求与响应格式（`messages`、`model`，以及 `choices[0].message.content`）。
- `LLM_MODEL`：该接口所接受的模型名称。
- `ENABLE_LLM_RETRIEVAL`、`ENABLE_LLM_EXPLAIN`：分别为 `1` 或 `0`，用于单独关闭检索阶段或解释阶段的模型调用。默认开启；在未配置密钥时，即使为 `1` 也不会发起请求。

上述三项（`LLM_API_KEY`、`LLM_API_URL`、`LLM_MODEL`）须同时提供，语言模型功能才会启用。配置示例（仅作格式说明，须替换为实际可用的地址、模型与密钥）：

```bash
# OpenAI
LLM_API_URL=https://api.openai.com/v1/chat/completions
LLM_MODEL=gpt-4o-mini

# DeepSeek（协议兼容，非强制依赖）
LLM_API_URL=https://api.deepseek.com/chat/completions
LLM_MODEL=deepseek-chat

# 本地或其他兼容网关
LLM_API_URL=http://127.0.0.1:11434/v1/chat/completions
LLM_MODEL=your-model-name
```

请勿将已填写密钥或密码的 `.env` 提交至公开版本库。

## 启动

### 1. 导入示例数据至 MySQL

使用具备建库权限的账号执行（`01_schema.sql` 将创建数据库 `term_demo`）：

```bash
mysql -h 127.0.0.1 -u root -p < samples/mysql/01_schema.sql
mysql -h 127.0.0.1 -u root -p < samples/mysql/02_seed.sql
```

若后端不以 `root` 连接，导入后应另行授权，并将 `.env` 中的 `MYSQL_USER` 与 `MYSQL_PASSWORD` 改为该账号。例如：

```sql
CREATE USER IF NOT EXISTS 'termuser'@'localhost' IDENTIFIED BY 'demopass';
GRANT ALL ON term_demo.* TO 'termuser'@'localhost';
FLUSH PRIVILEGES;
```

如需更改数据库名，须同时修改 `01_schema.sql`、`02_seed.sql` 中的 `term_demo` 以及 `.env` 中的 `MYSQL_DATABASE`。

### 2. 构建示例 FAISS 索引

首次运行将下载 `BAAI/bge-m3`，耗时与体积取决于网络条件。在仓库根目录执行：

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
python scripts/build_faiss_index.py
```

成功后生成：

- `backend/indexes/concept.faiss`
- `backend/indexes/concept_meta.json`

缺少上述文件时，后端无法进行语义召回。

### 3. 启动后端与前端

使用两个终端，均从仓库根目录进入相应目录。

后端：

```bash
source .venv/bin/activate
cd backend
uvicorn api:app --reload --port 8000
```

须在 `backend/` 目录下启动，以使默认的 `FAISS_INDEX_PATH=./indexes/concept.faiss` 生效。位于仓库根目录的 `.env` 会被自动加载。

前端：

```bash
cd frontend
npm install
npm run dev
```

前端开发地址为 http://127.0.0.1:5173 ，并将 `/api` 代理至 `http://127.0.0.1:8000`。可用 http://127.0.0.1:8000/api/health 检查后端状态。

可在检索框输入 `演示本草甲` 或 `演示本草甲的英文`，以验证示例数据是否可用。

变更端口时：修改 `uvicorn` 的 `--port`，并同步更新 `frontend/vite.config.ts` 中的代理目标与 `.env` 中的 `CORS_ORIGINS`；前端端口在 `vite.config.ts` 的 `server.port` 中修改。

### 4. （可选）导入 Neo4j 示例图

仅在需要知识图谱时执行。导入脚本会删除已有的 `Concept` 节点，不得在存有正式数据的数据库上运行。

配置 `.env` 中的 `NEO4J_URI`、`NEO4J_USER`、`NEO4J_PASSWORD` 与 `NEO4J_DATABASE` 后，执行：

```bash
cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -p '你的密码' -f samples/neo4j/01_import.cypher
```

若使用非默认数据库，须附加 `-d 库名`，并与 `NEO4J_DATABASE` 保持一致。亦可将 `samples/neo4j/01_import.cypher` 的内容在 Neo4j Browser 中执行。导入完成后重启后端。

## 替换为自有术语

检索依据 `concept_label` 对齐三处数据，三者必须一致：

1. MySQL 表 `concept` 的 `concept_label`
2. Neo4j 节点 `(:Concept {label: ...})`（若启用图谱）
3. FAISS 元数据中的标签（由 `samples/terms.json` 或同等结构的 JSON 构建）

### 术语 JSON 格式

每条记录与 `samples/terms.json` 相同：

```json
{
  "concept_label": "演示本草甲",
  "category_name": "中药类",
  "translations": {
    "zh": "演示本草甲",
    "en": "Demo Herb Alpha",
    "ar": "...",
    "ja": "...",
    "ko": "...",
    "fr": "..."
  }
}
```

`translations` 中的语言代码可按需要取舍。框架默认读取 zh、en、ar、ja、ko、fr。

### MySQL

表结构见 `samples/mysql/01_schema.sql`：

- `category_term(id, category_name)`
- `concept(id, concept_label, category_id)`
- `medical_translations(concept_id, lang, meaning)`

替换数据时，应保留 `01_schema.sql`，并将 `02_seed.sql` 改为自有分类、术语与译文后重新导入：

```bash
mysql -h 127.0.0.1 -u root -p < samples/mysql/01_schema.sql
mysql -h 127.0.0.1 -u root -p < samples/mysql/02_seed.sql
```

`02_seed.sql` 会先清空上述三张表再写入。若目标库中已有不得覆盖的数据，不得直接执行该脚本，应改为导入自拟的 SQL。

### Neo4j（若启用）

导入脚本见 `samples/neo4j/01_import.cypher`。每个术语须创建一个 `(:Concept {label: '与 concept_label 完全一致的名称'})`。关系类型可由使用者自定义；后端只查询一跳邻居，供前端绘图。

脚本开头包含 `MATCH (n:Concept) DETACH DELETE n`，将删除全部 `Concept` 节点。修订并重新执行前，须确认目标库可以接受这一操作。

### 重建索引

```bash
python scripts/build_faiss_index.py --terms path/to/your_terms.json
```

默认输出为 `backend/indexes/concept.faiss` 与 `backend/indexes/concept_meta.json`。可通过 `--index`、`--meta` 指定路径，并在 `.env` 中同步 `FAISS_INDEX_PATH` 与 `FAISS_META_PATH`。更改索引后须重启后端；即使使用了 `--reload`，索引文件通常仍需手动重启后才会重新载入。

若分类名仍采用示例中的「中药类」「方剂类」「诊断类」「治疗类」「针灸类」「基础理论」「医史文献」「推拿养生康复类」，以及以「疾病」结尾的分类，一般只需替换数据，不必修改提示词。若更改分类名却不更新映射，分类专项召回将无法对齐。

## 按领域修订提示词

默认的意图类型、分类映射与提示词位于 `backend/query_service.py`，面向中医术语。若继续用于中医术语检索，通常无需修改。用于其他领域时，至少应修订：

- `QUERY_TYPE_EXACT_CATEGORIES`：将 `herb`、`formula` 等 `query_type` 映射到 MySQL 中实际使用的 `category_name`
- `TYPED_RECALL_META`：各类召回所使用的角色、意图说明与匹配规则
- `_category_matches_query_type()`：其中 `disease` 目前依据分类名是否以「疾病」结尾进行判断，可按自有规则修改
- 该文件后部的两段提示词（术语归一化、术语检索），包括角色描述、分类说明与示例

修改后须重启后端。前端标题在 `frontend/src/siteMeta.ts`（`SITE_TITLE_ZH`、`SITE_TITLE`、`SITE_TAB_TITLE`）。

## 发布时不得纳入版本库的内容

- 已填写密码或接口密钥的 `.env`
- `weblog/` 及任何运行日志（查询日志默认写入该目录）
- 未获授权的完整术语库，以及由其生成的全量索引

本项目采用 MIT 许可证，见 `LICENSE`。
