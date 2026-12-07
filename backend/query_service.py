"""Multilingual term retrieval framework.

Copyright (c) 2026 Yifan Feng
SPDX-License-Identifier: MIT
"""

import json
import re
from typing import Any, Dict, NamedTuple, Optional, Sequence
import mysql.connector
import requests
import os
import faiss
from pathlib import Path
from embedding_service import EmbeddingService
from faiss_index import FaissConceptIndex
from neo4j_service import get_term_graph

BACKEND_ROOT = Path(__file__).resolve().parent


# ===============================
# 后端相对路径转换函数
# ===============================
def _backend_path(value: str) -> str:
    path = Path(value)
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    return str(path)


# ===============================
# 常量/开关
# ===============================
SIM_THRESHOLD = 0.34      # 低相似度阈值
DIFF_THRESHOLD = 0.02     # 分差阈值

FAISS_RECALL_K = int(os.getenv("FAISS_RECALL_K", "15"))
FAISS_DISPLAY_K = int(os.getenv("FAISS_DISPLAY_K", "4"))

ENABLE_LLM_RETRIEVAL = os.getenv("ENABLE_LLM_RETRIEVAL", "1").strip() == "1"
ENABLE_LLM_EXPLAIN = os.getenv("ENABLE_LLM_EXPLAIN", "1").strip() == "1"
ENABLE_KNOWLEDGE_GRAPH = os.getenv("ENABLE_KNOWLEDGE_GRAPH", "1").strip() == "1"


# ===============================
# 查询意图分类
# ===============================
class QueryAssessment(NamedTuple):
    search_term: Optional[str]
    rejected: bool
    query_type: str

VALID_QUERY_TYPES = frozenset({
    "herb", "formula", "diagnosis", "therapy", "disease",
    "acupuncture", "theory", "literature", "rehabilitation", "general",
})

# query_type → MySQL category_term.category_name（disease 见 _category_matches_query_type）
QUERY_TYPE_EXACT_CATEGORIES: dict[str, str] = {
    "herb": "中药类",
    "formula": "方剂类",
    "diagnosis": "诊断类",
    "therapy": "治疗类",
    "acupuncture": "针灸类",
    "theory": "基础理论",
    "literature": "医史文献",
    "rehabilitation": "推拿养生康复类",
}


# ===============================
# 分类专项召回配置
# ===============================
TYPED_RECALL_MIN_POOL = 2      # 池内同类别术语达到此数则跳过 LLM 推断

TYPED_RECALL_META: dict[str, dict[str, str | list[str]]] = {
    "herb": {
        "role": "中药学助手",
        "intent": "用功效/主治描述在问「是哪一味药」或「…的药物」",
        "target": "单味中药名（2-4 字常见药名）",
        "examples": ["苍耳子", "辛夷"],
        "exclude": "治法、证候、方剂",
        "type_rule": "问具体中药/药物/哪味药/本草；句末「的药物」→ herb",
        "term_rule": "若能推断具体药名则优先药名（如「苍耳子」），否则核心功效词",
    },
    "formula": {
        "role": "方剂学助手",
        "intent": "用功效/主治描述在问「是哪个方剂/处方」或句末带「的方剂」「的处方」",
        "target": "经典方剂名或成药名",
        "examples": ["桂附地黄丸", "右归丸"],
        "exclude": "单味药、治法、证候",
        "type_rule": "问方剂、处方；句末「的方剂/处方」→ formula",
        "term_rule": "若能推断具体方剂名则优先（如「桂附地黄丸」），否则核心功效词",
    },
    "diagnosis": {
        "role": "中医辨证助手",
        "intent": "在问证候、辨证或句末带「…证」",
        "target": "证候标准名",
        "examples": ["肾阳虚证", "肝郁脾虚证"],
        "exclude": "治法、方剂、单味药",
        "type_rule": "问证候、辨证；句末「…证」→ diagnosis",
        "term_rule": "若能推断具体证候名则优先（如「肾阳虚证」），否则核心辨证词",
    },
    "therapy": {
        "role": "中医治法助手",
        "intent": "在问治法、治则或功效归类（非具体药名/方剂名）",
        "target": "治法/治则标准名",
        "examples": ["温补肾阳", "疏肝理气"],
        "exclude": "具体药名、方剂名、证候名",
        "type_rule": "问治法、治则、功效归类 → therapy",
        "term_rule": "若能推断治法名则优先（如「温补肾阳」），否则核心治则词",
    },
    "disease": {
        "role": "中医疾病术语助手",
        "intent": "在问某专科疾病或病名",
        "target": "疾病标准名",
        "examples": ["消渴", "胸痹"],
        "exclude": "证候、治法、方剂",
        "type_rule": "问某专科疾病/病名 → disease",
        "term_rule": "若能推断疾病名则优先，否则核心病名关键词",
    },
    "acupuncture": {
        "role": "针灸学助手",
        "intent": "在问经穴、经络或针灸相关术语",
        "target": "经穴名/经络名/针灸术语",
        "examples": ["足三里", "手太阴肺经"],
        "exclude": "中药、方剂、证候",
        "type_rule": "问经穴、经络、腧穴 → acupuncture",
        "term_rule": "若能推断穴名或经络名则优先，否则核心关键词",
    },
    "theory": {
        "role": "中医基础理论助手",
        "intent": "在问阴阳五行、脏腑气血等基础理论概念",
        "target": "基础理论标准术语",
        "examples": ["肾阳", "气血"],
        "exclude": "具体疾病、证候、药名",
        "type_rule": "问基础理论概念 → theory",
        "term_rule": "若能推断术语名则优先，否则核心概念词",
    },
    "literature": {
        "role": "中医文献助手",
        "intent": "在问古籍、医书或医史文献",
        "target": "文献/古籍标准名",
        "examples": ["伤寒论", "金匮要略"],
        "exclude": "现代疾病、证候、药名",
        "type_rule": "问古籍、医书、文献 → literature",
        "term_rule": "若能推断书名则优先，否则核心词",
    },
    "rehabilitation": {
        "role": "推拿养生康复助手",
        "intent": "在问推拿手法、养生功法或康复疗法",
        "target": "推拿/养生/康复标准术语",
        "examples": ["推拿", "五禽戏"],
        "exclude": "中药、方剂、证候",
        "type_rule": "问推拿、养生、康复疗法 → rehabilitation",
        "term_rule": "若能推断术语名则优先，否则核心词",
    },
}


# ===============================
# 分类专项召回 Prompt 模板函数
# ===============================
def _typed_suggest_system_prompt(query_type: str) -> str:
    meta = TYPED_RECALL_META[query_type]
    ex = meta["examples"]
    assert isinstance(ex, list)
    ex_json = json.dumps(ex, ensure_ascii=False)
    return (
        f"你是{meta['role']}。用户{meta['intent']}。"
        f"根据描述列出最可能匹配的{meta['target']}，最多 {FAISS_DISPLAY_K} 个，按可能性从高到低。"
        f'只输出 JSON：{{"concept_labels": {ex_json}}}'
        f"不要输出{meta['exclude']}或解释文字。"
    )


def _typed_assess_rules_block() -> str:
    lines = ["【query_type 判定】（句末类型词优先于功效描述）"]
    for qt, meta in TYPED_RECALL_META.items():
        lines.append(f"- {qt}：{meta['type_rule']}")
    lines.append("- general：标准术语直查、无法细分类")
    return "\n".join(lines)


def _typed_search_term_hints_block() -> str:
    lines = ["【search_term 提炼规则】（按 query_type，2-8 字）"]
    for qt, meta in TYPED_RECALL_META.items():
        lines.append(f"- {qt}：{meta['term_rule']}")
    return "\n".join(lines)


_category_cache: dict[str, Optional[str]] = {}


# ===============================
# 语言支持
# ===============================
LANG_KEYWORD_PATTERN = r"英文|英语|阿语|阿拉伯语|日语|日文|日本语|韩语|韩文|韩国语|法语|法文"
LANG_PATTERNS = [
    ("ar", r"阿语|阿拉伯语"),
    ("en", r"英文|英语"),
    ("ja", r"日语|日文|日本语"),
    ("ko", r"韩语|韩文|韩国语"),
    ("fr", r"法语|法文"),
]
LANG_TERM_CONFIG = {
    "zh": {"field": "zh_term", "label": "中文", "fallback_to_concept": True},
    "en": {"field": "en_term", "label": "英文", "fallback_to_concept": False},
    "ar": {"field": "ar_term", "label": "阿语", "fallback_to_concept": False},
    "ja": {"field": "ja_term", "label": "日语", "fallback_to_concept": False},
    "ko": {"field": "ko_term", "label": "韩语", "fallback_to_concept": False},
    "fr": {"field": "fr_term", "label": "法语", "fallback_to_concept": False},
}
TRANSLATION_SELECT_SQL = ",\n            ".join(
    f"MAX(CASE WHEN mt.lang='{lang}' THEN mt.meaning END) AS {config['field']}"
    for lang, config in LANG_TERM_CONFIG.items()
)

_CONCEPT_SELECT_HEAD = f"""
    SELECT
        c.id AS concept_id,
        c.concept_label,
        ct.category_name,
        {TRANSLATION_SELECT_SQL}"""


# ===============================
# MySQL和deepseek配置
# ===============================
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "term_demo"),
    "charset": "utf8mb4",
}

LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_API_URL = os.getenv("LLM_API_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()

FAISS_INDEX_PATH = _backend_path(os.getenv("FAISS_INDEX_PATH", "./indexes/concept.faiss"))
FAISS_META_PATH = _backend_path(os.getenv("FAISS_META_PATH", "./indexes/concept_meta.json"))
_embedding_service = None
_faiss_index = None


# ===============================
# LLM API 调用封装
# ===============================
def call_llm(messages, temperature: float = 0.2) -> str:
    if not LLM_API_KEY:
        raise RuntimeError("未配置 LLM_API_KEY。")
    if not LLM_API_URL:
        raise RuntimeError("未配置 LLM_API_URL：请填写与 OpenAI Chat Completions 兼容的接口地址。")
    if not LLM_MODEL:
        raise RuntimeError("未配置 LLM_MODEL。")
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    resp = requests.post(LLM_API_URL, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


# ===============================
# 容错 JSON 解析函数
# ===============================
def _safe_json_loads(s: str) -> Dict[str, Any]:
    s = s.strip()
    try:
        return json.loads(s)
    except Exception:
        pass

    m = re.search(r"\{[\s\S]*\}", s)
    if not m:
        raise ValueError(f"LLM did not return JSON. Raw: {s[:400]}")
    return json.loads(m.group(0))


# ===============================
# MySQL 单条记录查询函数
# ===============================
def fetch_one(sql: str, params: Sequence[Any] = ()) -> Optional[Dict[str, Any]]:
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, tuple(params))
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        conn.close()


# ===============================
# 用户意图解析模块
# ===============================
def parse_user_intent(question: str) -> Dict[str, Any]:
    q = question.strip()

    # ==========================
    # 初级解析
    # ==========================

    need_explain = "解释" in q

    for lang, pattern in LANG_PATTERNS:
        if re.search(pattern, q):
            return {"output_lang": lang, "need_explain": need_explain}

    if need_explain:
        return {"output_lang": "zh", "need_explain": True}

    # ==========================
    # 高级解析
    # ==========================

    system_prompt = """
你是医学术语查询系统的意图分析器。

请判断：
1. 用户需要哪种语言输出？ zh / en / ar / ja / ko / fr
2. 用户是否需要解释？

只输出 JSON：
{
  "output_lang": "zh" | "en" | "ar" | "ja" | "ko" | "fr",
  "need_explain": true/false
}
"""

    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": question},
    ]

    raw = call_llm(messages, temperature=0.1)
    obj = _safe_json_loads(raw)

    return {
        "output_lang": obj.get("output_lang", "zh"),
        "need_explain": bool(obj.get("need_explain", False)),
    }


# ===============================
# 概念归一化模块（Concept Normalization）
# ===============================
def _clean_zh_concept_hint(text: str) -> Optional[str]:
    """从「XX的韩语术语是什么…」类问句中提炼可检索的中文概念名。"""
    cleaned = re.sub(rf"({LANG_KEYWORD_PATTERN}).*", "", text).strip()
    cleaned = re.sub(r"的$", "", cleaned)
    if len(cleaned) >= 2:
        return cleaned
    return None


def _resolve_label_from_hint(hint: str) -> Optional[str]:
    row = query_concept_exact(hint)
    if row:
        return row["concept_label"]
    if len(hint) >= 2:
        row = query_concept_by_zh_term(hint)
        if row:
            return row["concept_label"]
    row = query_concept_from_db(hint)
    if row:
        return row["concept_label"]
    return None


def extract_concept_label(question: str) -> Optional[str]:
    candidates = re.findall(r'[\u4e00-\u9fa5]+', question)
    if not candidates:
        return None

    candidates = sorted(set(candidates), key=len, reverse=True)

    for c in candidates:
        row = query_concept_exact(c)
        if row:
            return row["concept_label"]

    for c in candidates:
        if len(c) >= 2:
            row = query_concept_by_zh_term(c)
            if row:
                return row["concept_label"]

    for c in candidates:
        if len(c) >= 2:
            row = query_concept_from_db(c)
            if row:
                return row["concept_label"]

    hint = _clean_zh_concept_hint(question)
    if hint:
        return _resolve_label_from_hint(hint)

    return None


# ===============================
# 概念精确匹配查询函数
# ===============================
def query_concept_exact(concept_label: str) -> Optional[Dict[str, Any]]:
    sql = f"""{_CONCEPT_SELECT_HEAD}
    FROM concept c
    JOIN category_term ct ON c.category_id = ct.id
    LEFT JOIN medical_translations mt
        ON c.id = mt.concept_id
    WHERE c.concept_label = %s
    GROUP BY c.id
    LIMIT 1
    """
    return fetch_one(sql, (concept_label,))


# ===============================
# 正则表达式提取函数
# ===============================
def extract_zh_keyword(text: str) -> Optional[str]:
    matches = re.findall(r'[\u4e00-\u9fa5]{2,10}', text)
    if not matches:
        return None
    return max(matches, key=len)


# ===============================
# MySQL取值函数
# ===============================
def query_concept_from_db(concept_label: str) -> Optional[Dict[str, Any]]:
    if len(concept_label) < 2:
        return None
    sql = f"""{_CONCEPT_SELECT_HEAD}
    FROM concept c
    JOIN category_term ct ON c.category_id = ct.id
    LEFT JOIN medical_translations mt
        ON c.id = mt.concept_id
    WHERE c.concept_label LIKE %s
    GROUP BY c.id
    LIMIT 1
    """
    return fetch_one(sql, (f"%{concept_label}%",))


# ===============================
# 中文译名反查概念函数
# ===============================
def query_concept_by_zh_term(zh_term: str) -> Optional[Dict[str, Any]]:
    sql = f"""{_CONCEPT_SELECT_HEAD}
    FROM medical_translations mt
    JOIN concept c ON mt.concept_id = c.id
    JOIN category_term ct ON c.category_id = ct.id
    WHERE mt.lang='zh' AND mt.meaning LIKE %s
    GROUP BY c.id
    LIMIT 1
    """
    return fetch_one(sql, (f"%{zh_term}%",))


# ===============================
# FAISS 初始化模块
# ===============================
def _init_faiss():
    global _embedding_service, _faiss_index
    if _embedding_service is not None and _faiss_index is not None:
        return

    _embedding_service = EmbeddingService("BAAI/bge-m3")

    idx = faiss.read_index(FAISS_INDEX_PATH)
    dim = idx.d

    _faiss_index = FaissConceptIndex(dim=dim, index_path=FAISS_INDEX_PATH, meta_path=FAISS_META_PATH)
    _faiss_index.load()


def warmup_query_stack() -> None:
    """Preload embedding model and FAISS index to avoid cold-start timeouts."""
    _init_faiss()


# ===============================
# 向量检索模块
# ===============================
def faiss_concept_candidates(text: str, top_k: int = FAISS_RECALL_K):
    _init_faiss()
    q_vec = _embedding_service.encode([text])
    results = _faiss_index.search(q_vec, top_k=top_k)
    return results


# ===============================
# LLM 检索开关函数
# ===============================
def _llm_retrieval_enabled() -> bool:
    return ENABLE_LLM_RETRIEVAL and bool(LLM_API_KEY)


# ===============================
# FAISS 检索文本构建函数
# ===============================
def build_faiss_search_text(question_clean: str) -> str:
    text = (question_clean or "").strip()
    if len(text) < 2:
        return text
    if len(text) <= 12 and re.search(r"[\u4e00-\u9fa5]", text):
        kw = extract_zh_keyword(text)
        if kw and len(kw) >= 2:
            return kw
    return text


# ===============================
# 召回标签列表函数
# ===============================
def _recall_labels(results) -> list[str]:
    return [label for label, _ in results[:FAISS_RECALL_K]]


# ===============================
# 评估结果解析函数
# ===============================
def _normalize_query_type(raw: Any) -> str:
    qt = str(raw or "general").strip().lower()
    return qt if qt in VALID_QUERY_TYPES else "general"


def _assessment_query_type(assessment: Optional[QueryAssessment]) -> str:
    if not assessment:
        return "general"
    return assessment.query_type


# ===============================
# 术语类别查询函数
# ===============================
def _category_for_label(label: str) -> Optional[str]:
    if label in _category_cache:
        return _category_cache[label]
    row = query_concept_exact(label)
    cat = row.get("category_name") if row else None
    _category_cache[label] = cat
    return cat


# ===============================
# 候选池 LLM 格式化函数
# ===============================
def _format_pool_for_llm(pool: list[str]) -> str:
    lines: list[str] = []
    for i, label in enumerate(pool, 1):
        cat = _category_for_label(label) or "未知"
        lines.append(f"{i}. {label} [{cat}]")
    return "\n".join(lines)


# ===============================
# 查询意图类别匹配函数
# ===============================
def _category_matches_query_type(category_name: Optional[str], query_type: str) -> bool:
    if not category_name:
        return False
    if query_type == "disease":
        return category_name.endswith("疾病")
    expected = QUERY_TYPE_EXACT_CATEGORIES.get(query_type)
    if expected is not None:
        return category_name == expected
    return True


# ===============================
# 意图类别召回扩展函数
# ===============================
def _append_typed_faiss_labels(
    pool: list[str],
    seen: set[str],
    search_term: str,
    query_type: str,
) -> None:
    if query_type not in VALID_QUERY_TYPES or query_type in ("general",):
        return
    term = (search_term or "").strip()
    if not term:
        return
    extra_results = faiss_concept_candidates(term, top_k=max(FAISS_RECALL_K * 4, 60))
    for label, _ in extra_results:
        if label in seen:
            continue
        if _category_matches_query_type(_category_for_label(label), query_type):
            pool.append(label)
            seen.add(label)


# ===============================
# 分类专项召回函数
# ===============================
def _pool_typed_count(pool: list[str], query_type: str) -> int:
    return sum(
        1 for label in pool
        if _category_matches_query_type(_category_for_label(label), query_type)
    )


def _llm_suggest_typed_labels(
    question: str,
    query_type: str,
    limit: int = FAISS_DISPLAY_K,
) -> list[str]:
    if query_type not in TYPED_RECALL_META or not _llm_retrieval_enabled():
        return []
    messages = [
        {"role": "system", "content": _typed_suggest_system_prompt(query_type)},
        {"role": "user", "content": question},
    ]
    try:
        raw = call_llm(messages, temperature=0.0)
        obj = _safe_json_loads(raw)
        names = obj.get("concept_labels")
        if not isinstance(names, list):
            return []
    except Exception:
        return []

    validated: list[str] = []
    for item in names:
        name = str(item).strip()
        if not name or name in validated:
            continue
        row = query_concept_exact(name)
        if row and _category_matches_query_type(row.get("category_name"), query_type):
            validated.append(name)
        if len(validated) >= limit:
            break
    return validated


def _append_typed_recall_labels(
    pool: list[str],
    seen: set[str],
    question: str,
    search_term: Optional[str],
    query_type: str,
) -> None:
    if query_type not in TYPED_RECALL_META:
        return

    term = (search_term or "").strip()
    if term:
        row = query_concept_exact(term)
        if (
            row
            and _category_matches_query_type(row.get("category_name"), query_type)
            and term not in seen
        ):
            pool.insert(0, term)
            seen.add(term)

    if _pool_typed_count(pool, query_type) >= TYPED_RECALL_MIN_POOL:
        return
    for label in _llm_suggest_typed_labels(question, query_type):
        if label not in seen:
            pool.insert(0, label)
            seen.add(label)


# ===============================
# 召回池合并函数
# ===============================
def _build_recall_pool(
    results,
    assessment: Optional[QueryAssessment] = None,
    question: Optional[str] = None,
) -> list[str]:
    pool: list[str] = []
    seen: set[str] = set()
    for label, _ in results[:FAISS_RECALL_K]:
        if label not in seen:
            pool.append(label)
            seen.add(label)
    search_term = None
    query_type = "general"
    if assessment and not assessment.rejected:
        search_term = assessment.search_term
        query_type = assessment.query_type
    if search_term:
        term = str(search_term).strip()
        if term:
            extra_results = faiss_concept_candidates(term, top_k=FAISS_RECALL_K)
            for label, _ in extra_results:
                if label not in seen:
                    pool.append(label)
                    seen.add(label)
            _append_typed_faiss_labels(pool, seen, term, query_type)
    if question and query_type in TYPED_RECALL_META:
        _append_typed_recall_labels(pool, seen, question, search_term, query_type)
    return pool


# ===============================
# 上位概念补入函数
# ===============================
def _inject_parent_concepts(ranked: list[str], pool: list[str], k: int) -> list[str]:
    if not ranked or not pool:
        return ranked[:k]

    pool_set = set(pool)
    out: list[str] = []

    def add(label: str) -> None:
        if label not in out and len(out) < k:
            out.append(label)

    for label in ranked:
        add(label)
        if len(out) >= k:
            break
        parents = sorted(
            (
                p for p in pool_set
                if p != label and len(p) >= 2 and p in label and len(p) < len(label)
            ),
            key=len,
            reverse=True,
        )
        for parent in parents:
            add(parent)
            break

    for label in ranked:
        if len(out) >= k:
            break
        add(label)
    for label in pool:
        if len(out) >= k:
            break
        add(label)
    return out[:k]


# ===============================
# LLM 候选排序函数
# ===============================
def llm_rank_candidates(
    question: str,
    pool: list[str],
    k: int = FAISS_DISPLAY_K,
    query_type: str = "general",
) -> list[str]:
    if not pool:
        return []
    if not _llm_retrieval_enabled():
        return _inject_parent_concepts(pool[:k], pool, k)

    query_type = _normalize_query_type(query_type)
    numbered = _format_pool_for_llm(pool)
    system_prompt = f"""
你是中医术语归一化助手。根据用户描述，从【候选列表】中选出最匹配的标准术语，按匹配度从高到低排序。

【库类别说明】
- 中药类：单味药；用户问药物/哪味药/本草/…的药物 时优先选此类
- 方剂类：复方处方名；用户问方剂/处方时优先
- 诊断类、各**疾病类：证候与专科疾病；用户问证/病/辨证时优先
- 治疗类：治法、治则、功效归类；不含具体药物名——用户明确问药时不要选治疗类
- 针灸类：经穴、经络；基础理论/医史文献：理论与古籍

【排序规则】
1. 结合用户 query_type 意图排序（见 user 消息）
2. 只能输出候选列表中出现过的术语（逐字一致），最多 {k} 个
3. query_type=herb：优先中药类，功效词仅在无合适药名时靠后
4. query_type=formula：优先方剂类；query_type=diagnosis：优先诊断类；query_type=therapy：优先治疗类
5. query_type=disease：优先各专科疾病类；query_type=acupuncture：优先针灸类
6. query_type=theory：优先基础理论；query_type=literature：优先医史文献；query_type=rehabilitation：优先推拿养生康复类
7. 【上位概念保留】若选了下位证候且池中有上位概念，须同时保留，下位在前、上位紧随其后
8. 禁止输出候选以外的术语

只输出 JSON：
{{"concept_labels": ["候选之一", "候选之二"]}}
"""
    intent_line = f"用户 query_type：{query_type}"
    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": f"用户问题：{question}\n{intent_line}\n\n候选列表：\n{numbered}"},
    ]
    try:
        raw = call_llm(messages, temperature=0.0)
        obj = _safe_json_loads(raw)
        labels = obj.get("concept_labels")
        if not isinstance(labels, list):
            return _inject_parent_concepts(pool[:k], pool, k)
        pool_set = set(pool)
        ranked: list[str] = []
        for item in labels:
            label = str(item).strip()
            if label in pool_set and label not in ranked:
                ranked.append(label)
            if len(ranked) >= k:
                break
        if ranked:
            for label in pool:
                if label not in ranked:
                    ranked.append(label)
                if len(ranked) >= k:
                    break
            return _inject_parent_concepts(ranked[:k], pool, k)
    except Exception:
        pass
    return _inject_parent_concepts(pool[:k], pool, k)


# ===============================
# LLM 候选消歧函数
# ===============================
def llm_pick_from_candidates(
    question: str,
    candidates: list[str],
    query_type: str = "general",
) -> Optional[str]:
    ranked = llm_rank_candidates(question, candidates, k=1, query_type=query_type)
    return ranked[0] if ranked else None


# ===============================
# 长描述查询判断函数
# ===============================
def _needs_llm_candidate_choice(question: str) -> bool:
    q = (question or "").strip()
    if len(q) > 10:
        return True
    if re.search(r"[,，、；;：:]", q):
        return True
    return False


# ===============================
# 歧义候选列表构建函数
# ===============================
def _ranked_candidates_or_fallback(
    question: str,
    pool: list[str],
    query_type: str,
) -> list[str]:
    ranked = llm_rank_candidates(question, pool, query_type=query_type)
    if ranked:
        return ranked
    return _inject_parent_concepts(pool[:FAISS_DISPLAY_K], pool, FAISS_DISPLAY_K)


def _ambiguous_llm_ranked_response(
    question: str,
    pool: list[str],
    query_type: str,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    response: Dict[str, Any] = {
        "status": "ambiguous",
        "candidates": _ranked_candidates_or_fallback(question, pool, query_type),
    }
    if message is not None:
        response["message"] = message
    return response


# ===============================
# LLM 候选响应函数
# ===============================
def _ambiguous_with_llm_candidates(
    question: str,
    results,
    assessment: Optional[QueryAssessment] = None,
) -> Dict[str, Any]:
    pool = _build_recall_pool(results, assessment, question)
    query_type = _assessment_query_type(assessment)
    return _ambiguous_llm_ranked_response(
        question,
        pool,
        query_type,
        message="系统根据您的描述匹配到多个相近术语，请从下列选项中选择。",
    )


# ===============================
# 歧义候选响应函数
# ===============================
def _ambiguous_faiss_candidates(
    results,
    assessment: Optional[QueryAssessment] = None,
    message: str = "系统检索到多个相近术语，请从下列选项中选择。",
    question: Optional[str] = None,
) -> Dict[str, Any]:
    pool = _build_recall_pool(results, assessment, question)
    candidates = _inject_parent_concepts(pool[:FAISS_DISPLAY_K], pool, FAISS_DISPLAY_K)
    return {
        "status": "ambiguous",
        "message": message,
        "candidates": candidates if candidates else None,
    }


# ===============================
# LLM 相关性评估函数
# ===============================
def llm_assess_query(
    question: str,
    candidates: list[str] | None = None,
) -> QueryAssessment:
    if not _llm_retrieval_enabled():
        return QueryAssessment(None, False, "general")

    candidate_block = ""
    if candidates:
        numbered = _format_pool_for_llm(candidates)
        candidate_block = f"""

向量检索 Top 候选（供参考，可能被误召回）：
{numbered}

请结合候选及类别判断：用户是否在查询其中某个术语/概念。"""
    system_prompt = f"""
你是中医术语检索助手。库内概念分多类：医史文献、基础理论、诊断类、治疗类、中药类、方剂类、针灸类、推拿养生康复类、各专科疾病类等。

{_typed_assess_rules_block()}

视为【无关 relevant: false】：
- 闲聊、天气、编程、外卖、测试乱码、纯符号、域外话题
- 无具体概念指向的泛泛抱怨（如「不太舒服」「老觉得累」）
- 空壳指令（如「帮我看看」「能不能查一下」）且未指明要查的术语
- 虽有中医口语但无法对应到可检索的具体术语名（如单独说「有点虚」）

视为【相关 relevant: true】：
- 标准术语、译名、明确指向某类概念的描述、要求解释某具体概念

若 relevant 为 true：输出 query_type；提炼 search_term（2-8 字，与 query_type 一致）。
{_typed_search_term_hints_block()}
{candidate_block}

只输出 JSON（不要解释）：
{{"relevant": true, "query_type": "herb", "search_term": "苍耳子"}}
{{"relevant": true, "query_type": "formula", "search_term": "桂附地黄丸"}}
{{"relevant": true, "query_type": "diagnosis", "search_term": "肾阳虚证"}}
{{"relevant": true, "query_type": "therapy", "search_term": "温补肾阳"}}
{{"relevant": false}}
"""
    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": question},
    ]
    try:
        raw = call_llm(messages, temperature=0.0)
        obj = _safe_json_loads(raw)
        if not bool(obj.get("relevant", True)):
            return QueryAssessment(None, True, "general")
        query_type = _normalize_query_type(obj.get("query_type"))
        term = obj.get("search_term")
        if term is None:
            return QueryAssessment(None, False, query_type)
        term = str(term).strip()
        if len(term) >= 2:
            return QueryAssessment(term, False, query_type)
        return QueryAssessment(None, False, query_type)
    except Exception:
        return QueryAssessment(None, False, "general")


# ===============================
# LLM 相关性评估封装函数
# ===============================
def _maybe_assess_query(
    question: str,
    results,
) -> QueryAssessment:
    if not _llm_retrieval_enabled():
        return QueryAssessment(None, False, "general")
    candidates = _recall_labels(results) if results else None
    return llm_assess_query(question, candidates)


# ===============================
# 无关查询拒答响应函数
# ===============================
def _reject_irrelevant_response() -> Dict[str, Any]:
    return {
        "status": "not_found",
        "category": None,
        "message": "未找到相关概念",
    }


# ===============================
# 术语标签解析函数
# ===============================
def _resolve_row_by_label(label: str) -> Optional[Dict[str, Any]]:
    return query_concept_exact(label)


def _ensure_assessment(
    question: str,
    assessment: Optional[QueryAssessment],
) -> QueryAssessment:
    if assessment is not None:
        return assessment
    return llm_assess_query(question)


def _row_from_llm_pick(
    question: str,
    pool: list[str],
    query_type: str,
) -> Optional[Dict[str, Any]]:
    picked = llm_pick_from_candidates(question, pool, query_type=query_type)
    if not picked:
        return None
    return _resolve_row_by_label(picked)


def _return_if_resolved(
    row: Optional[Dict[str, Any]],
    fallback: Optional[Dict[str, Any]],
) -> Optional[tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]]:
    if fallback is not None:
        return None, fallback
    if row is not None:
        return row, None
    return None


# ===============================
# LLM 提炼检索词二次检索函数
# ===============================
def _retry_with_llm_search_term(
    question: str,
    assessment: Optional[QueryAssessment] = None,
) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    if not _llm_retrieval_enabled():
        return None, None

    assessment = _ensure_assessment(question, assessment)
    if assessment.rejected:
        return None, _reject_irrelevant_response()
    if not assessment.search_term:
        return None, None

    needs_choice = _needs_llm_candidate_choice(question)
    if not needs_choice:
        row = _resolve_row_by_label(assessment.search_term)
        if row:
            return row, None

    results = faiss_concept_candidates(assessment.search_term, top_k=FAISS_RECALL_K)
    if not results or results[0][1] < SIM_THRESHOLD:
        return None, None
    if needs_choice:
        return None, _ambiguous_with_llm_candidates(question, results, assessment)

    pool = _build_recall_pool(results, assessment, question)
    row = _row_from_llm_pick(question, pool, assessment.query_type)
    return (row, None) if row else (None, None)


# ===============================
# FAISS 结果门控解析函数
# ===============================
def _resolve_from_faiss_results(
    question: str,
    results,
    assessment: Optional[QueryAssessment] = None,
) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    pool = _build_recall_pool(results, assessment, question)
    query_type = _assessment_query_type(assessment)
    top1_score = results[0][1]
    top2_score = results[1][1] if len(results) > 1 else results[0][1]
    llm_on = _llm_retrieval_enabled()

    if top1_score < SIM_THRESHOLD:
        resolved = _return_if_resolved(*_retry_with_llm_search_term(question, assessment))
        if resolved is not None:
            return resolved
        return None, _ambiguous_faiss_candidates(
            results,
            assessment,
            message="问题过于模糊，请明确具体术语。",
            question=question,
        )

    if llm_on and _needs_llm_candidate_choice(question):
        return None, _ambiguous_with_llm_candidates(question, results, assessment)

    diff_close = abs(top1_score - top2_score) < DIFF_THRESHOLD

    if diff_close:
        if llm_on:
            row = _row_from_llm_pick(question, pool, query_type)
            if row:
                return row, None
            resolved = _return_if_resolved(*_retry_with_llm_search_term(question, assessment))
            if resolved is not None:
                return resolved
            return None, _ambiguous_llm_ranked_response(question, pool, query_type)
        return None, _ambiguous_faiss_candidates(results, assessment, question=question)

    if llm_on:
        row = _row_from_llm_pick(question, pool, query_type)
        if row:
            return row, None
        return None, _ambiguous_llm_ranked_response(
            question,
            pool,
            query_type,
            message="系统根据您的描述匹配到多个相近术语，请从下列选项中选择。",
        )

    if not _needs_llm_candidate_choice(question):
        row = _resolve_row_by_label(results[0][0])
        if row:
            return row, None

    return None, _ambiguous_faiss_candidates(
        results,
        assessment,
        message="召回到候选概念，但无法精确命中数据库。请从候选中选择。",
        question=question,
    )


# ===============================
# LLM的术语含义解析函数
# ===============================
EXPLAIN_PROMPTS: dict[str, str] = {
    "zh": """请用学术、简洁、可读的中文解释以下医学概念（2-5 句话即可）：
术语：{term}
类别：{category}
要求：不要编造数据库不存在的“译名/术语”，这里只输出释义。""",
    "ar": """اشرح المصطلح الطبي التالي باللغة العربية الفصحى شرحًا علميًا موجزًا (جملتان إلى خمس جمل):
المصطلح: {term}
التصنيف: {category}
تنبيه: لا تخترع "ترجمات/مصطلحات" جديدة، المطلوب شرح (meaning) فقط。""",
    "en": """
Explain the following traditional Chinese medicine concept in academic English (2-5 sentences):

Term: {term}
Category: {category}

Only provide explanation.
""",
    "ja": """次の伝統中国医学の概念について、学術的で簡潔な日本語で説明してください（2〜5文）。
用語：{term}
分類：{category}
注意：データベースに存在しない翻訳名や用語を作らず、意味の説明だけを書いてください。""",
    "ko": """다음 전통 중국 의학 개념을 학술적이고 간결한 한국어로 설명하세요(2~5문장).
용어: {term}
분류: {category}
주의: 데이터베이스에 없는 번역명이나 용어를 새로 만들지 말고, 의미 설명만 작성하세요.""",
    "fr": """Expliquez le concept suivant de médecine traditionnelle chinoise en français académique et concis (2 à 5 phrases).
Terme : {term}
Catégorie : {category}
Consigne : n'inventez pas de traductions ou de termes absents de la base de données ; fournissez uniquement l'explication du sens.""",
}


def generate_explain(lang: str, term: str, category: str) -> str:
    prompt = EXPLAIN_PROMPTS[lang].format(term=term, category=category)
    return call_llm([{"role": "user", "content": prompt}], temperature=0.4).strip()


EXPLAIN_GENERATORS = {
    lang: (lambda term, category, l=lang: generate_explain(l, term, category))
    for lang in EXPLAIN_PROMPTS
}


# ===============================
# 用户点选候选术语后的精确命中
# ===============================
def _try_user_pinned_concept(question: str) -> Optional[Dict[str, Any]]:
    """前端候选二次请求格式为「{选中术语} {原问题}」，应直接命中选中项。"""
    q = (question or "").strip()
    if not q:
        return None
    label = extract_concept_label(q)
    if not label:
        return None
    if q.startswith(label):
        return query_concept_exact(label)
    return None


# ===============================
# 主查询流程
# ===============================
def resolve_concept_row(question: str) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    pinned = _try_user_pinned_concept(question)
    if pinned:
        return pinned, None

    concept_label = extract_concept_label(question)
    db_row = query_concept_exact(concept_label) if concept_label else None
    if not db_row and concept_label:
        db_row = query_concept_from_db(concept_label)
    if db_row:
        return db_row, None

    question_clean = re.sub(rf"({LANG_KEYWORD_PATTERN}).*", "", question).strip()
    search_key = build_faiss_search_text(question_clean)
    if isinstance(search_key, str) and len(search_key) < 2:
        return None, {
            "status": "ambiguous",
            "message": "术语过短，请输入更完整的术语。"
        }

    results = faiss_concept_candidates(search_key, top_k=FAISS_RECALL_K)

    assessment = _maybe_assess_query(question, results)
    if assessment.rejected:
        return None, _reject_irrelevant_response()

    if not results:
        resolved = _return_if_resolved(*_retry_with_llm_search_term(question, assessment))
        if resolved is not None:
            return resolved
        return None, {
            "status": "not_found",
            "category": None,
            "message": "未找到相关概念",
        }

    return _resolve_from_faiss_results(question, results, assessment)


# ===============================
# 查询结果组装函数
# ===============================
def build_query_result(db_row: Dict[str, Any], output_lang: str, need_explain: bool) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "status": "found",
        "category": db_row.get("category_name"),
        "_concept_label": db_row.get("concept_label"),
    }

    lang_config = LANG_TERM_CONFIG.get(output_lang, LANG_TERM_CONFIG["zh"])
    term_value = db_row.get(lang_config["field"])
    if term_value:
        result["term"] = term_value
    elif lang_config["fallback_to_concept"]:
        result["term"] = db_row.get("concept_label")
    else:
        result["term"] = f"⚠ 数据库未配置{lang_config['label']}术语"

    if ENABLE_LLM_EXPLAIN and need_explain:
        explain_generator = EXPLAIN_GENERATORS.get(output_lang)
        can_explain = output_lang == "zh" or bool(term_value)
        if explain_generator and can_explain:
            explain_term = db_row.get("concept_label") if output_lang == "zh" else term_value
            result["explanation"] = explain_generator(
                term=explain_term,
                category=db_row.get("category_name"),
            )

    if ENABLE_KNOWLEDGE_GRAPH:
        graph = get_term_graph(db_row.get("concept_label"), limit=36)
        if graph.get("nodes") or graph.get("edges"):
            result["graph"] = graph

    return result


# ===============================
# 对外主查询入口函数
# ===============================
def ask_medical_question(question: str) -> Dict[str, Any]:
    intent = parse_user_intent(question)
    db_row, fallback_result = resolve_concept_row(question)
    if fallback_result is not None:
        return fallback_result

    return build_query_result(
        db_row=db_row,
        output_lang=intent["output_lang"],
        need_explain=intent["need_explain"],
    )
