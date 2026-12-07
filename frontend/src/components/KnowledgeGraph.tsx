/*
 * Multilingual term retrieval framework.
 * Copyright (c) 2026 Yifan Feng
 * SPDX-License-Identifier: MIT
 */

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";

type GraphNode = {
  id: string;
  name?: string;
  label?: string;
  labels?: string[];
  isCenter?: boolean;
};

type GraphEdge = {
  id?: string;
  source: string;
  target: string;
  type?: string;
};

type GraphData = {
  nodes: GraphNode[];
  edges: GraphEdge[];
};

type LayoutNode = GraphNode & {
  x: number;
  y: number;
  r: number;
  color: string;
};

type Props = {
  graph: unknown;
  onNodeSelect?: (term: string) => void;
};

const WIDTH = 1000;
const HEIGHT = 520;
const CENTER_X = WIDTH / 2;
const CENTER_Y = HEIGHT / 2 + 6;
const PALETTE = ["#6fbf68", "#d8aa3b", "#d96a62", "#5caac0", "#8f78c8"];

/** translate(view) + scale(s) 以左上角为缩放原点会把图形挤向右下；改为绕图谱中心缩放，中心节点始终在 viewBox 中心附近 */
function graphGroupTransform(viewX: number, viewY: number, scale: number): string {
  const tx = viewX + CENTER_X * (1 - scale);
  const ty = viewY + CENTER_Y * (1 - scale);
  return `translate(${tx} ${ty}) scale(${scale})`;
}

function isGraphData(value: unknown): value is GraphData {
  if (!value || typeof value !== "object") return false;
  const candidate = value as GraphData;
  return Array.isArray(candidate.nodes) && Array.isArray(candidate.edges);
}

function labelOf(node: GraphNode): string {
  return node.name || node.label || node.labels?.[0] || "节点";
}

function shortText(value: string, max = 8): string {
  const text = value.trim();
  if (text.length <= max) return text;
  return `${text.slice(0, max)}...`;
}

function hash(value: string): number {
  let out = 0;
  for (let i = 0; i < value.length; i += 1) {
    out = (out * 31 + value.charCodeAt(i)) % 9973;
  }
  return out;
}

function hashUnit(value: string, salt = 0): number {
  return ((hash(`${value}:${salt}`) % 1000) / 1000) * 2 - 1;
}

function colorFor(node: GraphNode): string {
  if (node.isCenter) return "#c92524";
  const label = `${node.label ?? ""} ${node.labels?.join(" ") ?? ""}`;
  if (/disease|symptom|病|证|症|疾病/i.test(label)) return "#d96a62";
  if (/category|class|类|分类|部类/i.test(label)) return "#d8aa3b";
  return PALETTE[hash(labelOf(node)) % PALETTE.length];
}

function nodeTypeText(label?: string): string {
  const normalized = (label ?? "").trim();
  const map: Record<string, string> = {
    Concept: "概念",
    Category: "类别",
    Disease: "疾病",
    Symptom: "症状",
    Term: "术语",
  };
  return map[normalized] ?? normalized ?? "节点";
}

function relationTypeText(type?: string): string {
  const normalized = (type ?? "").trim();
  const map: Record<string, string> = {
    IS_A: "归属",
    PART_OF: "组成部分",
    RELATED_TO: "相关",
    SAME_AS: "同义",
    SIBLING_OF: "同级",
  };
  return map[normalized] ?? normalized.replaceAll("_", " ").toLowerCase();
}

/** 窄屏上 viewBox 很宽，`meet` 适配后画布偏小 —— 手机默认尽量「铺满」中心区，少依赖手势缩放 */
function initialGraphScale(): number {
  if (typeof window === "undefined") return 1;
  if (window.matchMedia("(max-width: 430px)").matches) return 2.04;
  if (window.matchMedia("(max-width: 767px)").matches) return 1.86;
  if (window.matchMedia("(max-width: 1024px)").matches) return 1.22;
  return 1;
}

function scaleBounds(): { min: number; max: number } {
  if (typeof window === "undefined") return { min: 0.72, max: 1.55 };
  if (window.matchMedia("(max-width: 430px)").matches) return { min: 0.88, max: 2.85 };
  if (window.matchMedia("(max-width: 767px)").matches) return { min: 0.86, max: 2.75 };
  if (window.matchMedia("(max-width: 1024px)").matches) return { min: 0.82, max: 1.9 };
  return { min: 0.72, max: 1.55 };
}

/** 移动端双指拖移画布时略增益，指腹位移更能在图上反映出来 */
function touchGesturePanGain(): number {
  if (typeof window === "undefined") return 1;
  if (window.matchMedia("(max-width: 767px)").matches) return 1.26;
  if (window.matchMedia("(max-width: 1024px)").matches) return 1.1;
  return 1;
}

function buildLayout(nodes: GraphNode[], edges: GraphEdge[]): LayoutNode[] {
  const center =
    nodes.find((node) => node.isCenter) ??
    nodes.find((node) =>
      edges.some((edge) => edge.source === node.id || edge.target === node.id),
    ) ??
    nodes[0];

  const degree = new Map<string, number>();
  edges.forEach((edge) => {
    degree.set(edge.source, (degree.get(edge.source) ?? 0) + 1);
    degree.set(edge.target, (degree.get(edge.target) ?? 0) + 1);
  });

  const neighbors = nodes
    .filter((node) => node.id !== center.id)
    .sort((a, b) => (degree.get(b.id) ?? 0) - (degree.get(a.id) ?? 0));

  const layout = neighbors.map((node, index) => {
    const seedX = hashUnit(node.id, 1);
    const seedY = hashUnit(node.id, 2);
    const initialAngle = index * Math.PI * (3 - Math.sqrt(5));
    const initialRadius = 92 + Math.sqrt(index + 1) * 48;
    const targetX =
      CENTER_X +
      seedX * 370 +
      Math.cos(initialAngle) * Math.min(initialRadius, 155) * 0.38;
    const targetY =
      CENTER_Y +
      seedY * 205 +
      Math.sin(initialAngle) * Math.min(initialRadius, 155) * 0.28;
    const dist = Math.hypot(targetX - CENTER_X, targetY - CENTER_Y);
    const safe = dist < 84 ? 84 / Math.max(dist, 0.01) : 1;

    return {
      node,
      targetX: CENTER_X + (targetX - CENTER_X) * safe,
      targetY: CENTER_Y + (targetY - CENTER_Y) * safe,
      x: CENTER_X + (targetX - CENTER_X) * safe,
      y: CENTER_Y + (targetY - CENTER_Y) * safe,
      vx: 0,
      vy: 0,
      r: Math.min(31, 21 + (degree.get(node.id) ?? 1) * 2),
    };
  });

  for (let step = 0; step < 220; step += 1) {
    for (let i = 0; i < layout.length; i += 1) {
      const current = layout[i];
      let fx = (current.targetX - current.x) * 0.025;
      let fy = (current.targetY - current.y) * 0.025;

      const centerDx = current.x - CENTER_X;
      const centerDy = current.y - CENTER_Y;
      const centerDist = Math.max(Math.hypot(centerDx, centerDy), 0.01);
      if (centerDist < 116) {
        const push = (116 - centerDist) * 0.08;
        fx += (centerDx / centerDist) * push;
        fy += (centerDy / centerDist) * push;
      }

      for (let j = 0; j < layout.length; j += 1) {
        if (i === j) continue;
        const other = layout[j];
        const dx = current.x - other.x;
        const dy = current.y - other.y;
        const d2 = Math.max(dx * dx + dy * dy, 80);
        const minDistance = current.r + other.r + 24;
        if (d2 < minDistance * minDistance) {
          const d = Math.sqrt(d2);
          const force = (minDistance - d) * 0.035;
          fx += (dx / d) * force;
          fy += (dy / d) * force;
        }
      }

      current.vx = (current.vx + fx) * 0.74;
      current.vy = (current.vy + fy) * 0.74;
    }

    layout.forEach((item) => {
      item.x = Math.max(82, Math.min(WIDTH - 82, item.x + item.vx));
      item.y = Math.max(84, Math.min(HEIGHT - 76, item.y + item.vy));
    });
  }

  return [
    {
      ...center,
      isCenter: true,
      x: CENTER_X,
      y: CENTER_Y,
      r: 38,
      color: colorFor({ ...center, isCenter: true }),
    },
    ...layout.map((item) => ({
      ...item.node,
      x: item.x,
      y: item.y,
      r: item.r,
      color: colorFor(item.node),
    })),
  ];
}

function edgePath(source: LayoutNode, target: LayoutNode): string {
  const midX = (source.x + target.x) / 2;
  const midY = (source.y + target.y) / 2;
  const dx = target.x - source.x;
  const dy = target.y - source.y;
  const length = Math.max(Math.hypot(dx, dy), 1);
  const bend = Math.min(28, length * 0.08) * (hash(target.id) % 2 ? 1 : -1);
  const cx = midX + (-dy / length) * bend;
  const cy = midY + (dx / length) * bend;
  return `M ${source.x} ${source.y} Q ${cx} ${cy} ${target.x} ${target.y}`;
}

export function KnowledgeGraph({ graph, onNodeSelect }: Props) {
  const graphAreaRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  /** 双指手势：先写 DOM transform 再 setState，减少「跟手滞后」体感 */
  const mainGraphGroupRef = useRef<SVGGElement | null>(null);
  /** 两指拖/缩过程中不写 React view，跳过整棵树重渲染，避免卡顿 */
  const touchTwoFingerGestureRef = useRef(false);
  const [graphPointer, setGraphPointer] = useState<{ x: number; y: number } | null>(null);
  const [activeNodeId, setActiveNodeId] = useState<string | null>(null);
  const [view, setView] = useState(() => ({
    x: 0,
    y: 0,
    scale: initialGraphScale(),
  }));
  const viewRef = useRef(view);
  /** touchmove/pointermove 频次很高，每次都 setState 会整 SVG 重复渲染而发卡；先写 ref，再按帧合并更新 */
  const viewFlushRafRef = useRef<number | null>(null);

  const scheduleSyncViewFromRef = () => {
    if (viewFlushRafRef.current !== null) return;
    viewFlushRafRef.current = requestAnimationFrame(() => {
      viewFlushRafRef.current = null;
      const v = viewRef.current;
      setView({ x: v.x, y: v.y, scale: v.scale });
    });
  };

  const flushViewImmediately = () => {
    if (viewFlushRafRef.current !== null) {
      cancelAnimationFrame(viewFlushRafRef.current);
      viewFlushRafRef.current = null;
    }
    const v = viewRef.current;
    setView({ x: v.x, y: v.y, scale: v.scale });
  };

  const [nodePositions, setNodePositions] = useState<Record<string, { x: number; y: number }>>({});
  const dragRef = useRef<{
    dragging: boolean;
    moved: boolean;
    x: number;
    y: number;
    viewX: number;
    viewY: number;
  }>({ dragging: false, moved: false, x: 0, y: 0, viewX: 0, viewY: 0 });
  const nodeDragRef = useRef<{
    dragging: boolean;
    moved: boolean;
    nodeId: string | null;
    x: number;
    y: number;
    nodeX: number;
    nodeY: number;
  }>({ dragging: false, moved: false, nodeId: null, x: 0, y: 0, nodeX: 0, nodeY: 0 });

  const { nodes, edges, layoutNodes } = useMemo(() => {
    if (!isGraphData(graph)) {
      return {
        nodes: [] as GraphNode[],
        edges: [] as GraphEdge[],
        layoutNodes: [] as LayoutNode[],
      };
    }

    const cleanNodes = graph.nodes.filter((node) => node?.id);
    const nodeIds = new Set(cleanNodes.map((node) => node.id));
    const cleanEdges = graph.edges.filter(
      (edge) => nodeIds.has(edge.source) && nodeIds.has(edge.target),
    );
    if (cleanNodes.length < 2 || cleanEdges.length === 0) {
      return {
        nodes: cleanNodes,
        edges: cleanEdges,
        layoutNodes: [] as LayoutNode[],
      };
    }

    const laidOut = buildLayout(cleanNodes, cleanEdges);

    return {
      nodes: cleanNodes,
      edges: cleanEdges,
      layoutNodes: laidOut,
    };
  }, [graph]);

  const layoutKey = useMemo(
    () => layoutNodes.map((node) => node.id).join("|"),
    [layoutNodes],
  );

  /** 移动端 GPU 吃不消大量 feDropShadow，跟手缩放时更明显掉帧 */
  const liteMobileSvgGfx = useMemo(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia("(max-width: 767px)").matches;
  }, []);

  useEffect(() => {
    viewRef.current = view;
  }, [view]);

  /** 非双指手势时把 view 写进 <g>；双指过程中跳过，避免每帧 setState 重绘整图 */
  useLayoutEffect(() => {
    if (touchTwoFingerGestureRef.current) return;
    const g = mainGraphGroupRef.current;
    if (!g) return;
    g.setAttribute("transform", graphGroupTransform(view.x, view.y, view.scale));
  }, [view]);

  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return undefined;

    const handleWheel = (event: WheelEvent) => {
      event.preventDefault();
      event.stopPropagation();
      const current = viewRef.current;
      const { min, max } = scaleBounds();
      const delta = event.deltaY > 0 ? -0.08 : 0.08;
      const nextScale = Math.max(min, Math.min(max, current.scale + delta));
      setView({ ...current, scale: nextScale });
    };

    svg.addEventListener("wheel", handleWheel, { passive: false });
    return () => {
      svg.removeEventListener("wheel", handleWheel);
    };
  }, [layoutKey]);

  useEffect(() => {
    if (viewFlushRafRef.current !== null) {
      cancelAnimationFrame(viewFlushRafRef.current);
      viewFlushRafRef.current = null;
    }
    touchTwoFingerGestureRef.current = false;
    setNodePositions({});
    const init = { x: 0, y: 0, scale: initialGraphScale() };
    viewRef.current = init;
    setView(init);
  }, [layoutKey]);

  /** 移动端双指：拖拽平移 + 捏合适度缩放（单指触控仅用于节点） */
  useEffect(() => {
    const el = graphAreaRef.current;
    if (!el) return undefined;

    let twoActive = false;
    let lastMidX = 0;
    let lastMidY = 0;
    let lastDist = 1;

    function midpoint(touches: TouchList): { x: number; y: number } | null {
      if (touches.length < 2) return null;
      const a = touches.item(0);
      const b = touches.item(1);
      if (!a || !b) return null;
      return { x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 };
    }

    function touchDist(touches: TouchList): number {
      if (touches.length < 2) return 0;
      const a = touches.item(0);
      const b = touches.item(1);
      if (!a || !b) return 0;
      return Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
    }

    function onTouchStart(e: TouchEvent) {
      if (e.touches.length === 2) {
        touchTwoFingerGestureRef.current = true;
        if (viewFlushRafRef.current !== null) {
          cancelAnimationFrame(viewFlushRafRef.current);
          viewFlushRafRef.current = null;
        }
        twoActive = true;
        const mid = midpoint(e.touches);
        if (mid) {
          lastMidX = mid.x;
          lastMidY = mid.y;
        }
        lastDist = Math.max(touchDist(e.touches), 1);
        if (typeof e.cancelable === "boolean" && e.cancelable) e.preventDefault();
      }
    }

    /** 指尖间距若有变化即参与缩放（略灵敏）；纯平移时误触缩放仍偏弱 */
    const PINCH_RATIO_EPS = 0.0034;

    function onTouchMove(e: TouchEvent) {
      if (!twoActive || e.touches.length < 2) return;
      if (viewFlushRafRef.current !== null) {
        cancelAnimationFrame(viewFlushRafRef.current);
        viewFlushRafRef.current = null;
      }
      if (typeof e.cancelable === "boolean" && e.cancelable) e.preventDefault();
      const mid = midpoint(e.touches);
      const d = Math.max(touchDist(e.touches), 1);
      if (!mid) return;

      const v = viewRef.current;
      const { min, max } = scaleBounds();

      const dx = mid.x - lastMidX;
      const dy = mid.y - lastMidY;
      const panGain = touchGesturePanGain();

      let nextScale = v.scale;
      const pinchRatio = d / lastDist;
      if (Math.abs(pinchRatio - 1) > PINCH_RATIO_EPS) {
        nextScale = Math.max(min, Math.min(max, v.scale * pinchRatio));
      }

      const nextX = v.x + (dx / v.scale) * panGain;
      const nextY = v.y + (dy / v.scale) * panGain;

      lastMidX = mid.x;
      lastMidY = mid.y;
      lastDist = d;

      const nextView = { x: nextX, y: nextY, scale: nextScale };
      viewRef.current = nextView;
      mainGraphGroupRef.current?.setAttribute(
        "transform",
        graphGroupTransform(nextX, nextY, nextScale),
      );
    }

    function resetTwoFingerAnchors(e: TouchEvent) {
      if (!twoActive || e.touches.length < 2) return;
      const mid = midpoint(e.touches);
      if (mid) {
        lastMidX = mid.x;
        lastMidY = mid.y;
      }
      lastDist = Math.max(touchDist(e.touches), 1);
    }

    function onTouchEnd(e: TouchEvent) {
      if (e.touches.length < 2) {
        twoActive = false;
        touchTwoFingerGestureRef.current = false;
        flushViewImmediately();
      } else {
        resetTwoFingerAnchors(e);
      }
    }

    el.addEventListener("touchstart", onTouchStart, { passive: false });
    el.addEventListener("touchmove", onTouchMove, { passive: false });
    el.addEventListener("touchend", onTouchEnd);
    el.addEventListener("touchcancel", onTouchEnd);

    return () => {
      touchTwoFingerGestureRef.current = false;
      if (viewFlushRafRef.current !== null) {
        cancelAnimationFrame(viewFlushRafRef.current);
        viewFlushRafRef.current = null;
      }
      el.removeEventListener("touchstart", onTouchStart);
      el.removeEventListener("touchmove", onTouchMove);
      el.removeEventListener("touchend", onTouchEnd);
      el.removeEventListener("touchcancel", onTouchEnd);
    };
  }, [layoutKey]);

  const displayNodes = useMemo(
    () =>
      layoutNodes.map((node) => ({
        ...node,
        ...(nodePositions[node.id] ?? {}),
      })),
    [layoutNodes, nodePositions],
  );

  const byId = useMemo(
    () => new Map(displayNodes.map((node) => [node.id, node])),
    [displayNodes],
  );

  const activeNode = activeNodeId ? byId.get(activeNodeId) ?? null : null;

  if (nodes.length < 2 || edges.length === 0 || layoutNodes.length === 0) return null;

  function updateGraphPointer(clientX: number, clientY: number) {
    const rect = graphAreaRef.current?.getBoundingClientRect();
    if (!rect) return;
    setGraphPointer({ x: clientX - rect.left, y: clientY - rect.top });
  }

  function clientToGraphPoint(event: React.PointerEvent<SVGSVGElement | SVGGElement>) {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    const { x: vx, y: vy, scale: vs } = viewRef.current;
    const svgX = ((event.clientX - rect.left) / rect.width) * WIDTH;
    const svgY = ((event.clientY - rect.top) / rect.height) * HEIGHT;
    const gx = svgX - vx - CENTER_X * (1 - vs);
    const gy = svgY - vy - CENTER_Y * (1 - vs);
    return {
      x: gx / vs,
      y: gy / vs,
    };
  }

  const activeEdgeTypes = activeNodeId
    ? edges
        .filter((edge) => edge.source === activeNodeId || edge.target === activeNodeId)
        .map((edge) => edge.type)
        .filter(Boolean)
    : [];

  return (
    <motion.section
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="overflow-hidden rounded-2xl border border-zinc-200 bg-white text-zinc-900 shadow-sm"
    >
      <motion.div
        ref={graphAreaRef}
        className="relative min-h-[520px] max-md:min-h-[min(600px,90dvh)] bg-[radial-gradient(circle_at_50%_50%,rgba(201,37,36,0.04),transparent_32%),linear-gradient(180deg,#ffffff_0%,#f8f8f9_100%)] md:min-h-[560px]"
        onPointerMove={(event) => updateGraphPointer(event.clientX, event.clientY)}
        onPointerLeave={() => setGraphPointer(null)}
      >
        <div className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between gap-4 p-4 md:p-5">
          <div>
            <p className="font-serif-display text-base font-semibold tracking-wide text-zinc-900">相关术语</p>
          </div>
          {activeNode && (
            <div className="max-w-[58%] rounded-lg border border-zinc-200 bg-white/90 px-3 py-2 text-right shadow-sm backdrop-blur">
              <p className="truncate text-sm font-medium text-zinc-900">{labelOf(activeNode)}</p>
              <p className="truncate text-xs text-zinc-500">
                {nodeTypeText(activeNode.label ?? activeNode.labels?.[0])}
                {activeEdgeTypes.length
                  ? ` · ${Array.from(
                      new Set(activeEdgeTypes.map((type) => relationTypeText(type))),
                    ).join(" / ")}`
                  : ""}
              </p>
            </div>
          )}
        </div>

        <svg
          ref={svgRef}
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label="术语知识图谱"
          className="absolute inset-0 h-full w-full touch-none cursor-none"
          onPointerDown={(event) => {
            if (nodeDragRef.current.dragging) return;
            if (event.pointerType === "touch") return;
            dragRef.current = {
              dragging: true,
              moved: false,
              x: event.clientX,
              y: event.clientY,
              viewX: viewRef.current.x,
              viewY: viewRef.current.y,
            };
            event.currentTarget.setPointerCapture(event.pointerId);
          }}
          onPointerMove={(event) => {
            const nodeDrag = nodeDragRef.current;
            if (nodeDrag.dragging && nodeDrag.nodeId) {
              const point = clientToGraphPoint(event);
              const dx = point.x - nodeDrag.x;
              const dy = point.y - nodeDrag.y;
              if (Math.abs(dx) + Math.abs(dy) > 2) nodeDrag.moved = true;
              setNodePositions((current) => ({
                ...current,
                [nodeDrag.nodeId as string]: {
                  x: Math.max(48, Math.min(WIDTH - 48, nodeDrag.nodeX + dx)),
                  y: Math.max(58, Math.min(HEIGHT - 48, nodeDrag.nodeY + dy)),
                },
              }));
              return;
            }

            const drag = dragRef.current;
            if (!drag.dragging) return;
            const v = viewRef.current;
            const dx = (event.clientX - drag.x) / v.scale;
            const dy = (event.clientY - drag.y) / v.scale;
            if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
            viewRef.current = { ...v, x: drag.viewX + dx, y: drag.viewY + dy };
            scheduleSyncViewFromRef();
          }}
          onPointerUp={(event) => {
            const nodeDrag = nodeDragRef.current;
            if (nodeDrag.dragging) {
              const node = nodeDrag.nodeId ? byId.get(nodeDrag.nodeId) : null;
              if (node && !nodeDrag.moved) {
                onNodeSelect?.(labelOf(node));
              }
              nodeDragRef.current = {
                dragging: false,
                moved: false,
                nodeId: null,
                x: 0,
                y: 0,
                nodeX: 0,
                nodeY: 0,
              };
              event.currentTarget.releasePointerCapture(event.pointerId);
              return;
            }

            dragRef.current.dragging = false;
            flushViewImmediately();
            event.currentTarget.releasePointerCapture(event.pointerId);
          }}
        >
          {!liteMobileSvgGfx ? (
            <defs>
              <filter id="kg-node-shadow" x="-60%" y="-60%" width="220%" height="220%">
                <feDropShadow dx="0" dy="8" stdDeviation="8" floodColor="#18181b" floodOpacity="0.12" />
              </filter>
              <filter id="kg-soft-line" x="-10%" y="-10%" width="120%" height="120%">
                <feDropShadow dx="0" dy="1" stdDeviation="1.5" floodColor="#71717a" floodOpacity="0.08" />
              </filter>
            </defs>
          ) : null}

          {/* transform 仅由 ref + useLayoutEffect / 双指 touchmove 写入，避免与 React 争抢属性 */}
          <g ref={mainGraphGroupRef}>
            {edges.map((edge) => {
              const source = byId.get(edge.source);
              const target = byId.get(edge.target);
              if (!source || !target) return null;
              const active =
                activeNodeId === edge.source || activeNodeId === edge.target;
              return (
                <path
                  key={edge.id ?? `${edge.source}-${edge.target}-${edge.type}`}
                  d={edgePath(source, target)}
                  fill="none"
                  stroke={active ? "#a1a1aa" : "#d9dde4"}
                  strokeWidth={active ? 1.7 : 1.15}
                  strokeLinecap="round"
                  opacity={activeNodeId && !active ? 0.26 : 0.82}
                  filter={liteMobileSvgGfx ? undefined : "url(#kg-soft-line)"}
                />
              );
            })}

            {displayNodes.map((node) => {
              const isActive = activeNodeId === node.id;
              const connected =
                !activeNodeId ||
                isActive ||
                edges.some(
                  (edge) =>
                    (edge.source === activeNodeId && edge.target === node.id) ||
                    (edge.target === activeNodeId && edge.source === node.id),
                );
              const label = shortText(labelOf(node), node.isCenter ? 8 : 5);

              return (
                <g
                  key={node.id}
                  role="button"
                  tabIndex={0}
                  className="cursor-none outline-none"
                  opacity={connected ? 1 : 0.34}
                  onPointerEnter={() => setActiveNodeId(node.id)}
                  onPointerLeave={() => setActiveNodeId(null)}
                  onPointerDown={(event) => {
                    event.stopPropagation();
                    setActiveNodeId(node.id);
                    const point = clientToGraphPoint(event);
                    nodeDragRef.current = {
                      dragging: true,
                      moved: false,
                      nodeId: node.id,
                      x: point.x,
                      y: point.y,
                      nodeX: node.x,
                      nodeY: node.y,
                    };
                    svgRef.current?.setPointerCapture(event.pointerId);
                  }}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      onNodeSelect?.(labelOf(node));
                    }
                  }}
                >
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={node.r + (isActive ? 8 : 5)}
                    fill={node.color}
                    opacity={node.isCenter ? 0.12 : 0.1}
                  />
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={node.r + (isActive ? 3 : 0)}
                    fill={node.color}
                    stroke="#ffffff"
                    strokeWidth={node.isCenter ? 4 : 3}
                    filter={liteMobileSvgGfx ? undefined : "url(#kg-node-shadow)"}
                  />
                  <text
                    x={node.x}
                    y={node.y + (label.length > 3 ? 3 : 4)}
                    textAnchor="middle"
                    className={`select-none fill-zinc-950 ${
                      node.isCenter
                        ? "text-[16px] font-bold md:text-[13px]"
                        : "text-[13px] font-semibold md:text-[10px]"
                    }`}
                    paintOrder="stroke"
                    stroke="rgba(255,255,255,0.88)"
                    strokeWidth={3}
                    strokeLinejoin="round"
                  >
                    {label}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>

        {graphPointer && (
          <div
            className="pointer-events-none absolute z-20"
            style={{
              left: graphPointer.x,
              top: graphPointer.y,
              transform: "translate(-50%, -50%)",
            }}
            aria-hidden
          >
            <span className="block h-3.5 w-3.5 rounded-full border-2 border-[#c92524] bg-white shadow-[0_0_0_1px_rgba(24,24,27,0.08)]" />
          </div>
        )}

        <div className="pointer-events-none absolute inset-x-0 bottom-0 flex flex-wrap justify-between gap-x-3 gap-y-1 p-4 text-xs text-zinc-500 md:flex-nowrap md:p-5">
          <span className="max-w-[76%]">
            <span className="md:hidden">双指拖移画布</span>
            <span className="hidden md:inline">拖拽移动</span>
            <span> / </span>
            <span className="md:hidden">张开捏合缩放</span>
            <span className="hidden md:inline">滚轮缩放</span>
          </span>
          <span>点击节点继续查询</span>
        </div>
      </motion.div>
    </motion.section>
  );
}
