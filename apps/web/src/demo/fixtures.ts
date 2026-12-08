// PROTOTYPE ONLY. Synthetic case, claims, counts and relationships. Never production evidence.
export type Source = {
  id: string;
  title: string;
  publisher: string;
  type: string;
  date: string;
  excerpt: string;
  url: string;
  quality: "Primary reference" | "Context reference";
  relation: "supports" | "contradicts" | "context";
};
export const caseTitle = "The open research infrastructure landscape";
export const sources: Source[] = [
  {
    id: "S01",
    title: "Open research, connected by evidence",
    publisher: "Illustrative research brief",
    type: "Web",
    date: "2026-12-07",
    excerpt:
      "Fictional exercise: Project Atlas brings discovery, extraction and provenance into a shared research workflow. This statement demonstrates a cited finding; it is not a real-world claim.",
    url: "https://www.mediawiki.org/wiki/API:Search",
    quality: "Primary reference",
    relation: "supports",
  },
  {
    id: "S02",
    title: "A modular approach to public knowledge",
    publisher: "Illustrative engineering note",
    type: "GitHub",
    date: "2026-12-06",
    excerpt:
      "Fictional exercise: Atlas uses independent adapters for public knowledge sources. The original link is a real reference for interface review, not evidence for this fictional project.",
    url: "https://github.com/searxng/searxng",
    quality: "Primary reference",
    relation: "supports",
  },
  {
    id: "S03",
    title: "What does reliable discovery actually mean?",
    publisher: "Illustrative public discussion",
    type: "Social",
    date: "2026-12-05",
    excerpt:
      "Fictional discussion: participants favor transparent coverage and visible failure states over unexplained confidence scores. All participants and engagement values in this exercise are synthetic.",
    url: "https://docs.bsky.app/",
    quality: "Context reference",
    relation: "context",
  },
  {
    id: "S04",
    title: "Coverage remains an open question",
    publisher: "Illustrative counterpoint",
    type: "News",
    date: "2026-12-04",
    excerpt:
      "Fictional counterpoint: the reported breadth of Atlas cannot be independently established. Available metadata does not demonstrate complete platform coverage.",
    url: "https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
    quality: "Context reference",
    relation: "contradicts",
  },
  {
    id: "S05",
    title: "Source provenance and reproducible research",
    publisher: "Illustrative methodology",
    type: "Academic",
    date: "2026-12-03",
    excerpt:
      "Fictional methodology: each assertion has a passage ID and preserved retrieval context. This reference illustrates the interface for source metadata and evidence spans.",
    url: "https://www.crossref.org/",
    quality: "Primary reference",
    relation: "supports",
  },
  {
    id: "S06",
    title: "A practical guide to bounded investigation",
    publisher: "Illustrative technical guide",
    type: "Web",
    date: "2026-12-02",
    excerpt:
      "Fictional exercise: investigation depth is constrained by source, time and token budgets. Missing information is recorded rather than silently filled in.",
    url: "https://github.com/assafelovic/gpt-researcher",
    quality: "Context reference",
    relation: "context",
  },
];
export const entities = [
  {
    id: "atlas",
    label: "Project Atlas",
    type: "Organization",
    detail:
      "A fictional research organization used exclusively for this interface demonstration.",
    sources: ["S01", "S02"],
    x: 320,
    y: 210,
  },
  {
    id: "discovery",
    label: "Public discovery",
    type: "Technology",
    detail:
      "An illustrative discovery layer, associated with Atlas in the fictional case.",
    sources: ["S02"],
    x: 30,
    y: 70,
  },
  {
    id: "evidence",
    label: "Evidence ledger",
    type: "Technology",
    detail:
      "An illustrative source-provenance layer. Its connection is supported within the demonstration only.",
    sources: ["S05"],
    x: 610,
    y: 70,
  },
  {
    id: "community",
    label: "Research community",
    type: "Organization",
    detail:
      "An invented community node. The relationship is inferred in the fictional exercise, not verified.",
    sources: ["S03"],
    x: 40,
    y: 360,
  },
  {
    id: "coverage",
    label: "Coverage debate",
    type: "Event",
    detail:
      "A fictional disagreement about research coverage; inspect the counterpoint before drawing a conclusion.",
    sources: ["S04"],
    x: 610,
    y: 360,
  },
  {
    id: "methods",
    label: "Research methods",
    type: "Publication",
    detail:
      "An illustrative publication node, revealed when expanding the Atlas node.",
    sources: ["S06"],
    x: 320,
    y: 490,
  },
];
export const relationships = [
  {
    id: "e1",
    source: "atlas",
    target: "discovery",
    label: "uses",
    inferred: false,
    evidence: "S02",
  },
  {
    id: "e2",
    source: "atlas",
    target: "evidence",
    label: "documents",
    inferred: false,
    evidence: "S05",
  },
  {
    id: "e3",
    source: "community",
    target: "atlas",
    label: "discusses · inferred",
    inferred: true,
    evidence: "S03",
  },
  {
    id: "e4",
    source: "coverage",
    target: "atlas",
    label: "questions scope",
    inferred: false,
    evidence: "S04",
  },
  {
    id: "e5",
    source: "atlas",
    target: "methods",
    label: "references",
    inferred: false,
    evidence: "S06",
  },
];
export const trace = [
  {
    stage: "planning",
    title: "Research plan prepared",
    detail:
      "Map the landscape, inspect primary references and record coverage gaps.",
    time: "00:02",
    ids: [],
  },
  {
    stage: "searching",
    title: "Source discovery",
    detail:
      'Queries: "open research infrastructure" and "evidence provenance".',
    time: "00:08",
    ids: ["S01", "S02", "S03"],
  },
  {
    stage: "extracting",
    title: "Evidence passages organized",
    detail: "Six synthetic reference records are ready for inspection.",
    time: "00:16",
    ids: ["S01", "S02", "S03", "S04", "S05", "S06"],
  },
  {
    stage: "analyzing",
    title: "Conflicting coverage claim identified",
    detail:
      "S04 questions the scope suggested in S01. The disagreement remains visible.",
    time: "00:23",
    ids: ["S01", "S02", "S03", "S04", "S05", "S06"],
  },
  {
    stage: "writing",
    title: "Report composed from demonstration evidence",
    detail:
      "Overview, supporting passages, counterpoint and information gaps assembled.",
    time: "00:31",
    ids: ["S01", "S02", "S03", "S04", "S05", "S06"],
  },
  {
    stage: "completed",
    title: "Demonstration complete",
    detail:
      "No live searches or inference calls were made. Review the illustrative report.",
    time: "00:36",
    ids: ["S01", "S02", "S03", "S04", "S05", "S06"],
  },
];
export const observations = [
  { day: "Dec 02", references: 1, discussions: 0 },
  { day: "Dec 03", references: 3, discussions: 1 },
  { day: "Dec 04", references: 2, discussions: 3 },
  { day: "Dec 05", references: 4, discussions: 2 },
  { day: "Dec 06", references: 3, discussions: 4 },
  { day: "Dec 07", references: 6, discussions: 3 },
];
export const modes = [
  "Universal Search",
  "Deep Research",
  "Social Intelligence",
  "Image Intelligence",
  "Market Intelligence",
  "Blockchain Intelligence",
  "Academic Research",
  "News Intelligence",
];
export const platforms = [
  "Web",
  "GitHub",
  "Wikipedia",
  "RSS",
  "Bluesky",
  "YouTube",
  "Reddit",
  "X / Twitter",
  "Facebook",
  "Instagram",
  "LinkedIn",
  "Telegram",
  "TikTok",
  "Crossref",
  "SEC",
  "DeFi",
];
export const providerRecords = [
  {
    name: "Google Gemini",
    initial: "G",
    tier: "Free candidate",
    reason:
      "Selected free models; account entitlement and data policy must be verified.",
  },
  {
    name: "Groq",
    initial: "g",
    tier: "Free candidate",
    reason: "Free plan candidate; no account or model has been tested.",
  },
  {
    name: "Cloudflare Workers AI",
    initial: "C",
    tier: "Free candidate",
    reason:
      "Free allocation candidate; model exceptions and account limits require verification.",
  },
  {
    name: "OpenRouter",
    initial: "O",
    tier: "Free candidate",
    reason:
      "Explicit free variants only; catalog and routing remain unverified.",
  },
  {
    name: "NVIDIA NIM",
    initial: "N",
    tier: "Prototyping only",
    reason: "Production-use entitlement is not established.",
  },
  {
    name: "Cerebras",
    initial: "c",
    tier: "Trial only",
    reason: "Expiring trial is excluded from recurring zero-cost routing.",
  },
  {
    name: "GitHub Models",
    initial: "GH",
    tier: "Retired",
    reason:
      "Planning audit records this service as retired; no active integration.",
  },
  {
    name: "Hugging Face",
    initial: "HF",
    tier: "Excluded",
    reason:
      "No recurring free inference entitlement established in the planning audit.",
  },
  {
    name: "Mistral",
    initial: "M",
    tier: "Excluded",
    reason: "No free API entitlement established in the planning audit.",
  },
];
