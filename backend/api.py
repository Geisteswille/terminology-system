"""Multilingual term retrieval framework.

Copyright (c) 2026 Yifan Feng
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
load_dotenv(PROJECT_ROOT / ".env", override=True)

from query_service import ask_medical_question, warmup_query_stack  # noqa: E402
WEBLOG_DIR = PROJECT_ROOT / "weblog"
QUERY_LOG_FILE = WEBLOG_DIR / "query.log"
USER_ERROR_EMPTY = "问题不能为空"
USER_ERROR_TOO_LONG = "问题长度不能超过50字"
USER_ERROR_GENERIC = "程序出现未知问题，请联系管理员处理"
MAX_QUESTION_LENGTH = 50


# ===============================
# 提取知识图谱节点显示名称
# ===============================
def _node_display_name(node: dict) -> str | None:
    name = node.get("name") or node.get("label")
    if not name:
        props = node.get("properties")
        if isinstance(props, dict):
            name = props.get("label")
    if name is None:
        return None
    text = str(name).strip()
    return text or None


# ===============================
# 生成用于日志记录的知识图谱摘要
# ===============================
def _graph_summary_for_log(graph: dict | None) -> dict[str, float] | dict[str, str] | None:
    """知识图谱日志：仅保留节点名称及其 confidence。"""
    if not graph or not isinstance(graph, dict):
        return None
    if graph.get("error"):
        return {"error": str(graph["error"])}

    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []
    if not nodes:
        return None

    center_id = next((n.get("id") for n in nodes if n.get("isCenter")), None)
    if center_id is None:
        center_id = nodes[0].get("id")

    id_to_name: dict[str, str] = {}
    for node in nodes:
        if not isinstance(node, dict):
            continue
        node_id = node.get("id")
        if not node_id:
            continue
        display = _node_display_name(node)
        if display:
            id_to_name[node_id] = display

    confidence_by_id: dict[str, float] = {}
    if center_id:
        confidence_by_id[center_id] = 1.0

    for edge in edges:
        if not isinstance(edge, dict):
            continue
        props = edge.get("properties") or {}
        raw_conf = props.get("confidence")
        if raw_conf is None:
            continue
        try:
            conf = float(raw_conf)
        except (TypeError, ValueError):
            continue
        src, tgt = edge.get("source"), edge.get("target")
        if src == center_id and tgt in id_to_name:
            confidence_by_id.setdefault(tgt, conf)
        elif tgt == center_id and src in id_to_name:
            confidence_by_id.setdefault(src, conf)

    summary: dict[str, float] = {}
    for node_id, name in id_to_name.items():
        if node_id in confidence_by_id:
            summary[name] = confidence_by_id[node_id]

    return summary or None


# ===============================
# 生成用于日志记录的查询结果副本
# ===============================
def _result_for_log(result: dict) -> dict:
    payload = dict(result)
    if "graph" in payload:
        graph_summary = _graph_summary_for_log(payload.get("graph"))
        if graph_summary is not None:
            payload["graph"] = graph_summary
        else:
            payload.pop("graph", None)
    return payload


def _setup_file_logger(name: str, log_file: Path) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(log_file, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)
    return logger


WEBLOG_DIR.mkdir(parents=True, exist_ok=True)

_query_logger = _setup_file_logger("term.query", QUERY_LOG_FILE)@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        warmup_query_stack()
        _query_logger.info("startup warmup ok | faiss and embedding model loaded")
    except Exception:
        _query_logger.exception("startup warmup failed")
    yield


app = FastAPI(
    title="Terminology System API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.exception_handler(RequestValidationError)
async def request_validation_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    if request.url.path == "/api/query":
        for err in exc.errors():
            if err.get("loc") != ("body", "question"):
                continue
            if err.get("type") in {"string_too_long", "too_long"}:
                return JSONResponse(
                    status_code=200,
                    content={"ok": False, "error": USER_ERROR_TOO_LONG, "result": None},
                )
            if err.get("type") in {"string_too_short", "too_short", "missing"}:
                return JSONResponse(
                    status_code=200,
                    content={"ok": False, "error": USER_ERROR_EMPTY, "result": None},
                )
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=MAX_QUESTION_LENGTH,
        description="用户问题或术语",
    )


class QueryResponse(BaseModel):
    ok: bool
    result: dict | None = None
    error: str | None = None

# ===============================
# 健康检查接口
# ===============================
@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "terminology-system"}


# ===============================
# 术语查询接口
# ===============================@app.post("/api/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    q = req.question.strip()
    if not q:
        return QueryResponse(ok=False, error=USER_ERROR_EMPTY, result=None)
    if len(q) > MAX_QUESTION_LENGTH:
        return QueryResponse(ok=False, error=USER_ERROR_TOO_LONG, result=None)

    _query_logger.info("query | question=%r", q)
    try:
        result = ask_medical_question(q)
        log_payload = _result_for_log(result)
        try:
            answer_json = json.dumps(log_payload, ensure_ascii=False, default=str)
        except TypeError:
            answer_json = repr(log_payload)
        _query_logger.info("query ok | question=%r | answer=%s", q, answer_json)
        return QueryResponse(ok=True, result=result, error=None)
    except Exception:
        _query_logger.exception("query failed | question=%r", q)
        return QueryResponse(ok=False, error=USER_ERROR_GENERIC, result=None)


# ===============================
# API 未匹配路由处理
# ===============================
@app.api_route(
    "/api/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    include_in_schema=False,
)
def api_not_found(path: str, response: Response) -> dict[str, str]:
    response.status_code = 404
    return {"detail": "Not Found"}


dist_dir = PROJECT_ROOT / "frontend" / "dist"
if dist_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="spa")
