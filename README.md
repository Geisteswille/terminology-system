<p align="center">
  <img src="./cover.png" alt="Terminology System cover" width="100%">
</p>

<p align="center">
  <a href="https://www.python.org/"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white"></a>
  <a href="https://nodejs.org/"><img alt="Node.js 20+" src="https://img.shields.io/badge/node.js-20%2B-339933?logo=nodedotjs&logoColor=white"></a>
  <a href="https://github.com/Geisteswille/terminology-system/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Geisteswille/terminology-system?logo=github&label=stars&color=yellow"></a>
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
</p>

<p align="center">
  <img alt="FAISS semantic recall" src="https://img.shields.io/badge/FAISS-semantic_recall-2ea44f">
  <img alt="MySQL" src="https://img.shields.io/badge/MySQL-terms_%26_translations-4479A1?logo=mysql&logoColor=white">
  <img alt="Neo4j optional" src="https://img.shields.io/badge/Neo4j-optional-018BFF?logo=neo4j&logoColor=white">
  <img alt="LLM optional" src="https://img.shields.io/badge/LLM-OpenAI_compatible-111111">
</p>

<p align="center">
  <strong>Bronze Award</strong> — AI Agent for Education group, AI for Teaching and Learning track<br>
  <a href="https://diidea.pku.edu.cn/competition2026/education.html">3rd Global Digital Intelligence Education Innovation Competition</a>
</p>

<p align="center">
  <strong>铜奖</strong> — AI教育智能体赛组，AI for Teaching and Learning 赛道<br>
  <a href="https://diidea.pku.edu.cn/competition2026/education.html">第三届全球数智教育创新大赛</a>
</p>

# Terminology System

[English](#english) | [中文](#zhongwen)

**Contents:** [Scope](#scope) · [Requirements](#requirements) · [Configuration](#configuration) · [Getting started](#getting-started) · [Replacing the sample terms](#replacing-the-sample-terms) · [Adapting prompts for another domain](#adapting-prompts-for-another-domain) · [What not to commit](#what-not-to-commit)

Terminology System is a multilingual terminology retrieval framework. It provides a reusable retrieval pipeline rather than a complete terminology database. The core path uses FAISS for semantic recall and MySQL for term records, categories, and multilingual translations. A knowledge graph and a language model are optional and are not required for a minimal setup.

The project is released as source code and does not include container orchestration. Runtime environment, ports, database accounts, and deployment are left to the user. This repository contains the retrieval implementation and a small set of invented Traditional Chinese Medicine (TCM) style sample terms for verifying the pipeline. It does not include a complete terminology database, a pre-built full-scale vector index, credentials, or production configuration.

The sample data and the default prompts are oriented toward TCM terminology (for example, the categories “中药类” and “方剂类”). For use in another domain, both the data and the category mappings and prompts in `backend/query_service.py` must be revised.

### Scope

Required components:

- MySQL 8 (or a compatible implementation), for categories, canonical term names, and multilingual translations
- A FAISS index and the embedding model `BAAI/bge-m3`, for semantic recall
- A Python backend (FastAPI) and a frontend (Vite / React)

Optional components:

- Neo4j: a one-hop neighborhood graph for a matched canonical term. If `NEO4J_URI` is not set, retrieval and term details are returned as usual, and the frontend does not display a graph
- Language model: intent parsing, term normalization, and explanation. The service must expose an HTTP API compatible with the OpenAI Chat Completions protocol; the vendor is not prescribed. If it is not configured, vector recall and database queries still work, but the language-model features above are unavailable

### Requirements

- Python 3.10 or later
- Node.js 20 or later
- A reachable MySQL 8 instance (or a compatible version)
- Optional: a reachable Neo4j 5 instance (Bolt protocol)
- Optional: a Chat Completions-compatible language-model service and the corresponding API key

How MySQL and Neo4j are installed or hosted is not prescribed. The instructions below assume that the relevant services are already running and that the `mysql` client is available. If the graph is enabled, `cypher-shell` or Neo4j Browser may be used to run the import script.

### Configuration

Copy the environment-variable template in the repository root and fill in values for the local environment:

```bash
cp .env.example .env
```

The principal variables are as follows.

**MySQL (required)**

- `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`: backend connection parameters. If the sample setup is used, the database name is `term_demo`, and the account must have read and write privileges on that database.

**Vector index**

- `FAISS_INDEX_PATH`, `FAISS_META_PATH`: paths to the index and its metadata, relative to the working directory in which `uvicorn` is started (by default, under `backend/`).
- `HF_ENDPOINT`: the mirror used when downloading the embedding model; it may be changed according to network conditions.

**Frontend CORS**

- `CORS_ORIGINS`: allowed frontend origins. The default includes `http://127.0.0.1:5173` and `http://localhost:5173`. If the frontend port is changed, this variable and the proxy target in `frontend/vite.config.ts` must be updated together.

**Neo4j (optional)**

- Enabled only when `NEO4J_URI` is set, for example `bolt://127.0.0.1:7687`.
- Also set `NEO4J_USER`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE` (the default database name is usually `neo4j`).
- If `NEO4J_URI` is not set, the backend does not attempt to connect to a graph database.

**Language model (optional)**

- `LLM_API_KEY`: the API key.
- `LLM_API_URL`: the full URL of the Chat Completions endpoint. It must be compatible with OpenAI’s `POST /v1/chat/completions` request and response format (`messages`, `model`, and `choices[0].message.content`).
- `LLM_MODEL`: the model name accepted by that endpoint.
- `ENABLE_LLM_RETRIEVAL`, `ENABLE_LLM_EXPLAIN`: `1` or `0`, to disable the model call in the retrieval stage or the explanation stage independently. Both default to on; if no key is configured, no request is sent even when the value is `1`.

`LLM_API_KEY`, `LLM_API_URL`, and `LLM_MODEL` must all be provided for the language-model features to be enabled. Configuration examples (format only; replace with a reachable URL, model name, and key):

```bash
# OpenAI
LLM_API_URL=https://api.openai.com/v1/chat/completions
LLM_MODEL=gpt-4o-mini

# DeepSeek (protocol-compatible; not a required dependency)
LLM_API_URL=https://api.deepseek.com/chat/completions
LLM_MODEL=deepseek-chat

# A local or other compatible gateway
LLM_API_URL=http://127.0.0.1:11434/v1/chat/completions
LLM_MODEL=your-model-name
```

Do not commit a `.env` file that contains keys or passwords to a public repository.

### Getting started

#### 1. Import the sample data into MySQL

Run the following with an account that is allowed to create databases (`01_schema.sql` creates the database `term_demo`):

```bash
mysql -h 127.0.0.1 -u root -p < samples/mysql/01_schema.sql
mysql -h 127.0.0.1 -u root -p < samples/mysql/02_seed.sql
```

If the backend does not connect as `root`, grant privileges after the import and set `MYSQL_USER` and `MYSQL_PASSWORD` in `.env` to that account. For example:

```sql
CREATE USER IF NOT EXISTS 'termuser'@'localhost' IDENTIFIED BY 'demopass';
GRANT ALL ON term_demo.* TO 'termuser'@'localhost';
FLUSH PRIVILEGES;
```

To rename the database, change `term_demo` in `01_schema.sql` and `02_seed.sql`, and set `MYSQL_DATABASE` in `.env` to the same name.

#### 2. Build the sample FAISS index

The first run downloads `BAAI/bge-m3`; time and size depend on the network. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
python scripts/build_faiss_index.py
```

On success, the following files are written:

- `backend/indexes/concept.faiss`
- `backend/indexes/concept_meta.json`

Without these files, the backend cannot perform semantic recall.

#### 3. Start the backend and the frontend

Use two terminals. In each, start from the repository root and enter the corresponding directory.

Backend:

```bash
source .venv/bin/activate
cd backend
uvicorn api:app --reload --port 8000
```

The process must be started in `backend/` so that the default `FAISS_INDEX_PATH=./indexes/concept.faiss` resolves correctly. The `.env` file in the repository root is loaded automatically.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The frontend development server is at http://127.0.0.1:5173 and proxies `/api` to `http://127.0.0.1:8000`. Backend status can be checked at http://127.0.0.1:8000/api/health.

To verify the sample data, enter `演示本草甲` or `演示本草甲的英文` in the search box.

If the ports are changed: update the `--port` argument of `uvicorn`, the proxy target in `frontend/vite.config.ts`, and `CORS_ORIGINS` in `.env`. The frontend port is set by `server.port` in `vite.config.ts`.

#### 4. Import the sample Neo4j graph (optional)

Perform this step only if a knowledge graph is required. The import script deletes existing `Concept` nodes and must not be run against a database that holds production data.

After setting `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE` in `.env`:

```bash
cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -p 'your-password' -f samples/neo4j/01_import.cypher
```

For a non-default database, add `-d database-name`, matching `NEO4J_DATABASE`. The contents of `samples/neo4j/01_import.cypher` may also be executed in Neo4j Browser. Restart the backend after the import.

### Replacing the sample terms

Retrieval aligns three sources on `concept_label`. All three must be identical:

1. `concept_label` in the MySQL table `concept`
2. Neo4j nodes `(:Concept {label: ...})` (if the graph is enabled)
3. Labels in the FAISS metadata (built from `samples/terms.json` or a JSON file of the same structure)

#### Term JSON format

Each record has the same shape as in `samples/terms.json`:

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

Language codes in `translations` may be included or omitted as needed. The framework reads zh, en, ar, ja, ko, and fr by default.

#### MySQL schema

The table schema is defined in `samples/mysql/01_schema.sql`:

- `category_term(id, category_name)`
- `concept(id, concept_label, category_id)`
- `medical_translations(concept_id, lang, meaning)`

When replacing the data, keep `01_schema.sql` and revise `02_seed.sql` with your own categories, terms, and translations, then re-import:

```bash
mysql -h 127.0.0.1 -u root -p < samples/mysql/01_schema.sql
mysql -h 127.0.0.1 -u root -p < samples/mysql/02_seed.sql
```

`02_seed.sql` truncates the three tables above before inserting. If the target database already contains data that must not be overwritten, do not run this script; import custom SQL instead.

#### Neo4j (if enabled)

The import script is `samples/neo4j/01_import.cypher`. Each term must have a node `(:Concept {label: 'a name identical to concept_label'})`. Relationship types may be defined by the user; the backend queries only one-hop neighbors for the frontend graph.

The script begins with `MATCH (n:Concept) DETACH DELETE n`, which deletes all `Concept` nodes. Before revising and re-running it, confirm that the target database can accept this operation.

#### Rebuilding the index

```bash
python scripts/build_faiss_index.py --terms path/to/your_terms.json
```

The default output is `backend/indexes/concept.faiss` and `backend/indexes/concept_meta.json`. Alternative paths may be passed with `--index` and `--meta`, and must be mirrored in `.env` as `FAISS_INDEX_PATH` and `FAISS_META_PATH`. Restart the backend after changing the index; even with `--reload`, index files usually need a manual restart to be reloaded.

If category names remain those used in the sample—“中药类”, “方剂类”, “诊断类”, “治疗类”, “针灸类”, “基础理论”, “医史文献”, “推拿养生康复类”, and categories ending in “疾病”—replacing the data is usually sufficient, and the prompts need not be changed. If category names are changed without updating the mappings, category-specific recall will not align.

### Adapting prompts for another domain

The default intent types, category mappings, and prompts are in `backend/query_service.py` and are oriented toward TCM terminology. They generally need no change if the system continues to be used for TCM term retrieval. For another domain, at least the following should be revised:

- `QUERY_TYPE_EXACT_CATEGORIES`: map `query_type` values such as `herb` and `formula` to the `category_name` values actually used in MySQL
- `TYPED_RECALL_META`: the role, intent description, and matching rules used for each type of recall
- `_category_matches_query_type()`: `disease` is currently identified by whether the category name ends with “疾病”; this can be replaced with a domain-specific rule
- The two prompts later in that file (term normalization and term retrieval), including role descriptions, category notes, and examples

Restart the backend after these changes. Frontend titles are in `frontend/src/siteMeta.ts` (`SITE_TITLE_ZH`, `SITE_TITLE`, `SITE_TAB_TITLE`).

### What not to commit

- A `.env` file that contains passwords or API keys
- `weblog/` and any runtime logs (query logs are written to this directory by default)
- An unauthorized complete terminology database, and any full-scale index built from it

This project is released under the MIT License. See `LICENSE`.

---

<a id="zhongwen"></a>

# 术语系统

[English](#english) | [中文](#zhongwen)

**目录：** [功能范围](#功能范围) · [运行环境](#运行环境) · [配置](#配置) · [启动](#启动) · [替换为自有术语](#替换为自有术语) · [按领域修订提示词](#按领域修订提示词) · [发布时不得纳入版本库的内容](#发布时不得纳入版本库的内容)

Terminology System 是一套多语言术语检索框架，提供可复用的检索流程，而非完整术语库。核心链路为：以 FAISS 做语义召回，以 MySQL 提供术语条目、分类及多语言译文。知识图谱与语言模型为可选项，不构成最小运行条件。

项目以源代码形式发布，不附带容器编排。运行时环境、端口、数据库账号与部署方式由使用者自行决定。仓库仅包含检索实现，以及一组自行构造的中医风格示例术语，用于验证流程。其中不含完整术语库、预构建的全量向量索引、凭证或生产环境配置。

示例数据与默认提示词面向中医术语（如分类「中药类」「方剂类」）。若用于其他领域，须同时替换数据，并修订 `backend/query_service.py` 中的分类映射与提示词。

### 功能范围

必需组件：

- MySQL 8（或兼容实现），用于分类、标准术语名及多语言译文
- FAISS 索引与嵌入模型 `BAAI/bge-m3`，用于语义召回
- Python 后端（FastAPI）与前端（Vite / React）

可选组件：

- Neo4j：为命中的标准术语提供一跳邻域图。未配置 `NEO4J_URI` 时，检索与详条照常返回，前端不展示图谱
- 语言模型：用于意图解析、术语归一化与解释。须提供与 OpenAI Chat Completions 协议兼容的 HTTP 接口，不限定供应商。未配置时，向量召回与数据库查询仍可使用，但上述语言能力不可用

### 运行环境

- Python 3.10 或更高版本
- Node.js 20 或更高版本
- 可访问的 MySQL 8（或兼容版本）
- 可选：可访问的 Neo4j 5（Bolt 协议）
- 可选：兼容 Chat Completions 的语言模型服务及相应密钥

MySQL 与 Neo4j 的安装与托管方式不限。以下说明假定相关服务已运行，且可使用 `mysql` 客户端；若启用图谱，可使用 `cypher-shell` 或 Neo4j Browser 执行导入脚本。

### 配置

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

### 启动

#### 1. 导入示例数据至 MySQL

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

#### 2. 构建示例 FAISS 索引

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

#### 3. 启动后端与前端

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

#### 4. （可选）导入 Neo4j 示例图

仅在需要知识图谱时执行。导入脚本会删除已有的 `Concept` 节点，不得在存有正式数据的数据库上运行。

配置 `.env` 中的 `NEO4J_URI`、`NEO4J_USER`、`NEO4J_PASSWORD` 与 `NEO4J_DATABASE` 后，执行：

```bash
cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -p '你的密码' -f samples/neo4j/01_import.cypher
```

若使用非默认数据库，须附加 `-d 库名`，并与 `NEO4J_DATABASE` 保持一致。亦可将 `samples/neo4j/01_import.cypher` 的内容在 Neo4j Browser 中执行。导入完成后重启后端。

### 替换为自有术语

检索依据 `concept_label` 对齐三处数据，三者必须一致：

1. MySQL 表 `concept` 的 `concept_label`
2. Neo4j 节点 `(:Concept {label: ...})`（若启用图谱）
3. FAISS 元数据中的标签（由 `samples/terms.json` 或同等结构的 JSON 构建）

#### 术语 JSON 格式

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

#### MySQL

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

#### Neo4j（若启用）

导入脚本见 `samples/neo4j/01_import.cypher`。每个术语须创建一个 `(:Concept {label: '与 concept_label 完全一致的名称'})`。关系类型可由使用者自定义；后端只查询一跳邻居，供前端绘图。

脚本开头包含 `MATCH (n:Concept) DETACH DELETE n`，将删除全部 `Concept` 节点。修订并重新执行前，须确认目标库可以接受这一操作。

#### 重建索引

```bash
python scripts/build_faiss_index.py --terms path/to/your_terms.json
```

默认输出为 `backend/indexes/concept.faiss` 与 `backend/indexes/concept_meta.json`。可通过 `--index`、`--meta` 指定路径，并在 `.env` 中同步 `FAISS_INDEX_PATH` 与 `FAISS_META_PATH`。更改索引后须重启后端；即使使用了 `--reload`，索引文件通常仍需手动重启后才会重新载入。

若分类名仍采用示例中的「中药类」「方剂类」「诊断类」「治疗类」「针灸类」「基础理论」「医史文献」「推拿养生康复类」，以及以「疾病」结尾的分类，一般只需替换数据，不必修改提示词。若更改分类名却不更新映射，分类专项召回将无法对齐。

### 按领域修订提示词

默认的意图类型、分类映射与提示词位于 `backend/query_service.py`，面向中医术语。若继续用于中医术语检索，通常无需修改。用于其他领域时，至少应修订：

- `QUERY_TYPE_EXACT_CATEGORIES`：将 `herb`、`formula` 等 `query_type` 映射到 MySQL 中实际使用的 `category_name`
- `TYPED_RECALL_META`：各类召回所使用的角色、意图说明与匹配规则
- `_category_matches_query_type()`：其中 `disease` 目前依据分类名是否以「疾病」结尾进行判断，可按自有规则修改
- 该文件后部的两段提示词（术语归一化、术语检索），包括角色描述、分类说明与示例

修改后须重启后端。前端标题在 `frontend/src/siteMeta.ts`（`SITE_TITLE_ZH`、`SITE_TITLE`、`SITE_TAB_TITLE`）。

### 发布时不得纳入版本库的内容

- 已填写密码或接口密钥的 `.env`
- `weblog/` 及任何运行日志（查询日志默认写入该目录）
- 未获授权的完整术语库，以及由其生成的全量索引

本项目采用 MIT 许可证，见 `LICENSE`。
