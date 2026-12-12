import type { SearchDraft } from "../../types/api";

export function createDefaultSearchDraft(): SearchDraft {
  const currentYear = new Date().getFullYear();
  return {
    topic: "",
    startYear: String(currentYear - 5),
    endYear: String(currentYear),
    sources: ["crossref", "openalex", "semantic_scholar", "arxiv"],
    limitPerSource: "20",
    timeoutSeconds: "30",
    forceRefresh: false,
    includeReferences: true,
    includeLowQuality: false,
  };
}
