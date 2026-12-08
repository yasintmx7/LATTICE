# Component library

Owned visual primitives follow shadcn's composable class/variant approach without copying a dashboard template. Upstream MIT attribution is retained if component source is adapted. Tailwind utilities support small layout details; semantic CSS variables are the visual contract.

| Component | Responsibility / states | Accessibility |
| --- | --- | --- |
| Button / IconButton | Primary, secondary, ghost, danger; pending/disabled | Native button; icon buttons have names; disabled reason nearby |
| Badge | Demonstration, supported, inferred, restricted, unknown | Text accompanies color |
| ApplicationShell | Header, navigation, resizable center/inspector, mobile drawers | Landmarks, skip link, focusable separators |
| ResearchComposer | Multiline input, input-type hints, local attachments, mode and progressive controls | Explicit labels, Enter/Shift+Enter, inline error |
| SourcePicker | Platform toggles with actual unverified/restricted state | Named checkboxes; no false connected status |
| EvidenceRow | Source title, type, date, excerpt, quality criteria | Source selection and original URL are distinct controls |
| EvidenceInspector | Selected entity/source, supporting/contradicting evidence, metadata | Drawer dialog on mobile; close/return-focus |
| ExecutionTrace | Plan, ordered queries/events, counts, limitations, elapsed fixture time | Log/status semantics, no fabricated production progress |
| StateNotice | Empty/loading/error/partial/quota/cancelled explanations | Appropriate status/alert roles; actionable recovery |
| IntelligenceGraph | Typed nodes, solid/dashed relationships, layout/filter/expand/fullscreen | Keyboard nodes, controls and parallel entity/relationship list |
| AnalyticsChart | Source observations over time and distribution | Recharts, adjacent accessible data table and units |
| Timeline | Chronological source events | Ordered semantic list with evidence controls |
| ReportView | Headings, cited assertions, gaps/conflicts, export | Evidence buttons resolve into inspector; printable view |
| AttachmentTray / ImageWorkbench | Local file preview, remove, sample asset, capability states | Labeled file input/drop area and visible file validation |
| ProviderRow | Eligibility, no verified catalog, unknown health/limits, priority | Native selection/reordering controls; key entry disabled |
| CommandPalette | Navigation, mode/source selection, theme, report search | cmdk dialog, keyboard search, Escape and focus return |
| Preferences | Theme, density, reduced motion, local review budgets | Labeled controls, explicit persistence and reset |

No placeholder buttons: actions either change local state, navigate, download an explicitly demo export, or show an honest capability explanation. Production-unavailable actions are disabled with visible reasons. Tooltips are supplementary, never the only explanation. Shared status vocabulary and evidence IDs synchronize tables, reports, graph and inspector.
