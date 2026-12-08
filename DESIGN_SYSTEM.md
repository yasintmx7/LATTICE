# Design system — Lattice Intelligence

Phase 2, 2026-12-08. Lattice is the prototype product identity for the Universal Research & Intelligence Engine. The earlier backend roadmap remains separate: this phase authorizes interface implementation only.

## Direction

An editorial intelligence desk: graphite surfaces, fine rules, cyan selection, compact metadata, generous reading columns. The interface places the question, evidence and uncertainty ahead of metrics. No neon walls, terminal fiction, ornamental maps or fabricated operational status. A persistent **Demonstration workspace** ribbon distinguishes synthetic case material from actual research. Production mode starts empty and shows zero verified connectors.

## Tokens

| Role | Dark | Light |
| --- | --- | --- |
| Canvas | #0b0f12 | #f3f6f7 |
| Panel | #10161a | #ffffff |
| Raised/control | #172026 | #e9eff2 |
| Rule | #28353d | #cbd5dc |
| Text | #e9f0f3 | #15232c |
| Secondary | #a3b3be | #4b606e |
| Accent | #80d7e5 | #12677a |
| Accent background | #15313a | #dceff3 |
| Warning | #e6b979 | #795118 |
| Supported | #88c5ad | #22634e |

Spacing uses 4/8/12/16/24/32/48/64 px steps. Controls have 6–8px corners; content panes are rectangular with 1px borders. Most actions are 36–40px tall; mobile targets reach 44px. Body text 16px; task labels 14px; secondary mono metadata 12–13px. Geist Sans and Geist Mono are locally bundled through the `geist` package. Main headings 32–56px responsive, report headings 24–32px, reading line length ≤76ch.

## Interaction and accessibility

Visible cyan focus ring, semantic headings/buttons/labels, no color-only statuses. Graph inferred edges are dashed and labeled; supported edges are solid. Quality badges reveal criteria rather than unexplained numeric credibility. All synthetic evidence is labeled illustrative. Reduced motion disables ambient/transition effects and automatic demo playback. Animation is short opacity/transform feedback, generally 120–180ms; no endless animated counters. Real progress never uses elapsed-time estimates as completed work.

Desktop shell: left navigation 220px, flexible center ≥480px, right evidence inspector ~300px. Horizontal separators are draggable and keyboard operable. Panels collapse independently; center supports focus mode. Tablet uses an overlay navigation and optional inspector. Mobile uses one content column and an evidence drawer; graph has a textual entity list as an accessible alternative. Tabs scroll horizontally without scrolling the entire viewport.

## Content rules

Use plain status labels: Not connected, Unverified, Restricted, Demonstration, Waiting for quota, Partial, Failed. Never show a green connected badge for an untested service. User uploads are local preview only; explicitly state that OCR/reverse search/face identification are not performed. No API-key entry is enabled in this frontend-only phase. Empty, loading, error, quota, cancelled and partial states each provide a clear explanation and a useful next action.
