"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  ReactFlow,
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  Position,
  useNodesState,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  Building2,
  FileText,
  Network,
  Maximize2,
  RotateCcw,
  Plus,
  Layers3,
} from "lucide-react";
import { entities, relationships } from "@/demo/fixtures";
import { Button } from "./ui/button";
type EntityNode = Node<
  { label: string; type: string; sources: string[] },
  "entity"
>;
function GraphNode({ data, selected }: NodeProps<EntityNode>) {
  const Icon =
    data.type === "Organization"
      ? Building2
      : data.type === "Publication"
        ? FileText
        : Layers3;
  return (
    <div className={`entity-node ${selected ? "entity-selected" : ""}`}>
      <Handle type="target" position={Position.Top} />
      <div className="entity-node-top">
        <span className="entity-icon">
          <Icon size={19} />
        </span>
        <span className="entity-type">{data.type}</span>
      </div>
      <strong>{data.label}</strong>
      <span className="entity-evidence">
        {data.sources.join(" · ")}
        <span>DEMO</span>
      </span>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
const nodeTypes = { entity: GraphNode };
export default function IntelligenceGraph({
  onSelect,
  onEvidence,
  reducedMotion,
}: {
  onSelect: (id: string) => void;
  onEvidence: (id: string) => void;
  reducedMotion: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const [filter, setFilter] = useState("All relationships");
  const [type, setType] = useState("All entities");
  const [layout, setLayout] = useState("Layered");
  const [list, setList] = useState(false);
  const [full, setFull] = useState(false);
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setFull(false);
    };
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, []);
  const [nodes, setNodes, onNodesChange] = useNodesState<EntityNode>(
    entities.slice(0, 5).map((e) => ({
      id: e.id,
      type: "entity",
      position: { x: e.x, y: e.y },
      data: { label: e.label, type: e.type, sources: e.sources },
    })),
  );
  const visibleIds = useMemo(
    () =>
      new Set(
        entities
          .filter(
            (e) =>
              (expanded || e.id !== "methods") &&
              (type === "All entities" || type === e.type),
          )
          .map((e) => e.id),
      ),
    [expanded, type],
  );
  const edges = relationships
    .filter(
      (e) =>
        visibleIds.has(e.source) &&
        visibleIds.has(e.target) &&
        (filter === "All relationships" ||
          (filter === "Supported only" ? !e.inferred : e.inferred)),
    )
    .map((e) => ({
      ...e,
      type: "smoothstep",
      animated: false,
      style: {
        stroke: e.inferred ? "#bda881" : "#588e9f",
        strokeWidth: 1.5,
        strokeDasharray: e.inferred ? "5 5" : undefined,
      },
      labelStyle: { fill: "#b8c9d3", fontSize: 12 },
      labelBgStyle: { fill: "#131d23", fillOpacity: 1 },
      labelBgPadding: [7, 5] as [number, number],
      labelBgBorderRadius: 3,
    }));
  function arrange(next = layout, expand = expanded) {
    setLayout(next);
    setNodes(
      entities
        .filter((e) => expand || e.id !== "methods")
        .map((e, i) => ({
          id: e.id,
          type: "entity",
          position:
            next === "Radial"
              ? {
                  x: 350 + Math.cos((i * Math.PI) / 3) * 270,
                  y: 260 + Math.sin((i * Math.PI) / 3) * 200,
                }
              : { x: e.x, y: e.y },
          data: { label: e.label, type: e.type, sources: e.sources },
        })),
    );
  }
  return (
    <div
      ref={container}
      className={`graph-workspace ${full ? "graph-fullscreen" : ""}`}
    >
      <div className="graph-toolbar">
        <div>
          <Network size={17} />
          <strong>Entity relationships</strong>
          <span className="badge badge-cyan">Demonstration graph</span>
        </div>
        <div>
          <Button
            variant="ghost"
            size="small"
            onClick={() => setList((v) => !v)}
          >
            {list ? "Graph canvas" : "Accessible list"}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            aria-label={full ? "Exit graph fullscreen" : "Fullscreen graph"}
            onClick={() => setFull((v) => !v)}
          >
            <Maximize2 size={16} />
          </Button>
        </div>
      </div>
      <div className="graph-filters">
        <select
          aria-label="Relationship filter"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option>All relationships</option>
          <option>Supported only</option>
          <option>Inferred only</option>
        </select>
        <select
          aria-label="Entity type filter"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option>All entities</option>
          <option>Organization</option>
          <option>Technology</option>
          <option>Publication</option>
          <option>Event</option>
        </select>
        <select
          aria-label="Graph automatic layout"
          value={layout}
          onChange={(e) => arrange(e.target.value)}
        >
          <option>Layered</option>
          <option>Radial</option>
        </select>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Reset graph layout"
          onClick={() => arrange()}
        >
          <RotateCcw size={15} />
        </Button>
      </div>
      {list ? (
        <div className="graph-accessible-list">
          <h3>Entities and supporting references</h3>
          {entities
            .filter((e) => visibleIds.has(e.id))
            .map((e) => (
              <div key={e.id}>
                <button onClick={() => onSelect(e.id)}>
                  <strong>{e.label}</strong>
                  <span>{e.type}</span>
                </button>
                {e.sources.map((s) => (
                  <button
                    className="citation"
                    key={s}
                    onClick={() => onEvidence(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
            ))}
          <h3>Relationships</h3>
          {edges.map((e) => (
            <button key={e.id} onClick={() => onEvidence(e.evidence)}>
              {entities.find((x) => x.id === e.source)?.label} — {e.label} —{" "}
              {entities.find((x) => x.id === e.target)?.label}
              <code>{e.evidence}</code>
            </button>
          ))}
        </div>
      ) : (
        <div className="graph-canvas">
          <ReactFlow
            nodes={nodes.filter((n) => visibleIds.has(n.id))}
            edges={edges}
            nodeTypes={nodeTypes}
            onNodesChange={onNodesChange}
            onNodeClick={(_, n) => onSelect(n.id)}
            onEdgeClick={(_, e) => {
              const edge = relationships.find((r) => r.id === e.id);
              if (edge) onEvidence(edge.evidence);
            }}
            fitView
            fitViewOptions={{ padding: 0.22 }}
            minZoom={0.35}
            maxZoom={1.7}
            nodesConnectable={false}
            elementsSelectable
            ariaLabelConfig={{
              "node.a11yDescription.default":
                "Select entity to inspect its demonstration evidence. Use arrow keys to move selected nodes.",
            }}
          >
            <Background
              variant={BackgroundVariant.Dots}
              gap={22}
              size={1}
              color="#2c3a43"
            />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      )}
      <div className="graph-footer">
        <div className="graph-legend">
          <span>
            <i />
            Supported in demo
          </span>
          <span>
            <i className="inferred" />
            Inferred in demo
          </span>
        </div>
        <Button
          variant="secondary"
          size="small"
          onClick={() => {
            setExpanded((v) => !v);
            arrange(layout, !expanded);
          }}
        >
          <Plus size={13} />
          {expanded ? "Collapse neighbors" : "Expand Atlas neighbors"}
        </Button>
      </div>
      <p className="graph-disclaimer">
        Fictional entities and relationships. Select a connection to inspect its
        reference.{" "}
        {reducedMotion
          ? "Reduced motion enabled."
          : "No live entity discovery."}
      </p>
    </div>
  );
}
