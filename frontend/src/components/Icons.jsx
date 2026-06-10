// Inline SVG icon set (Lucide-style, 1.75 stroke) — no emoji as structural icons.
// Each icon inherits `currentColor` and a shared `.icon` sizing class.

const base = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.75,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  viewBox: "0 0 24 24",
  "aria-hidden": true,
};

export const IconLogo = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 3a4 4 0 0 1 4 4v1a4 4 0 0 1-1.2 2.86A5 5 0 0 1 12 21a5 5 0 0 1-2.8-10.14A4 4 0 0 1 8 8V7a4 4 0 0 1 4-4Z" />
    <path d="M12 11v6" />
    <circle cx="12" cy="8" r="1" />
  </svg>
);

export const IconOrchestrator = (p) => (
  <svg {...base} className="icon" {...p}>
    <circle cx="6" cy="6" r="2.5" />
    <circle cx="18" cy="6" r="2.5" />
    <circle cx="12" cy="18" r="2.5" />
    <path d="M6 8.5v3a2 2 0 0 0 2 2h2.5M18 8.5v3a2 2 0 0 1-2 2h-2.5" />
  </svg>
);

export const IconResearch = (p) => (
  <svg {...base} className="icon" {...p}>
    <circle cx="11" cy="11" r="6" />
    <path d="m20 20-3.2-3.2" />
  </svg>
);

export const IconSummarize = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M4 6h16M4 12h16M4 18h10" />
  </svg>
);

export const IconWriter = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 20h9" />
    <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />
  </svg>
);

export const IconEditor = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 3 4 6v5c0 4.5 3.2 8 8 10 4.8-2 8-5.5 8-10V6Z" />
    <path d="m9 11.5 2 2 4-4.5" />
  </svg>
);

export const IconLink = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1" />
    <path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1" />
  </svg>
);

export const IconCopy = (p) => (
  <svg {...base} className="icon" {...p}>
    <rect x="9" y="9" width="11" height="11" rx="2" />
    <path d="M5 15V5a2 2 0 0 1 2-2h10" />
  </svg>
);

export const IconDownload = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 3v12m0 0 4-4m-4 4-4-4" />
    <path d="M5 21h14" />
  </svg>
);

export const IconCheck = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="m5 12 5 5L20 7" />
  </svg>
);

export const IconLoop = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M3 12a9 9 0 0 1 15-6.7L21 8" />
    <path d="M21 3v5h-5" />
    <path d="M21 12a9 9 0 0 1-15 6.7L3 16" />
    <path d="M3 21v-5h5" />
  </svg>
);

export const IconSpinner = (p) => (
  <svg {...base} className="icon spin" {...p}>
    <path d="M12 3a9 9 0 1 0 9 9" />
  </svg>
);

export const IconArrow = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M5 12h14m0 0-6-6m6 6-6 6" />
  </svg>
);

export const IconSparkle = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 3v4M12 17v4M3 12h4M17 12h4" />
    <path d="M12 8a4 4 0 0 0 4 4 4 4 0 0 0-4 4 4 4 0 0 0-4-4 4 4 0 0 0 4-4Z" />
  </svg>
);

export const IconWarning = (p) => (
  <svg {...base} className="icon" {...p}>
    <path d="M12 4 2.5 20h19L12 4Z" />
    <path d="M12 10v4M12 17.5v.5" />
  </svg>
);

// Map agent id -> icon component, used by the timeline.
export const AGENT_ICONS = {
  orchestrator: IconOrchestrator,
  researcher: IconResearch,
  summarizer: IconSummarize,
  writer: IconWriter,
  editor: IconEditor,
};
