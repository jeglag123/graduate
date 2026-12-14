import type { Paper } from "../types/api";

const BIBTEX_ESCAPE_MAP: Record<string, string> = {
  "\\": "\\textbackslash{}",
  "{": "\\{",
  "}": "\\}",
  "%": "\\%",
  "&": "\\&",
  "#": "\\#",
  "_": "\\_",
  "$": "\\$",
  "^": "\\textasciicircum{}",
  "~": "\\textasciitilde{}",
};

export function escapeBibTeX(value: string | null | undefined): string {
  const clean = (value ?? "").replace(/\s+/g, " ").trim();
  return Array.from(clean, (character) =>
    BIBTEX_ESCAPE_MAP[character] ?? character,
  ).join("");
}

export function buildBibTeX(papers: readonly Paper[]): string {
  const usedKeys = new Map<string, number>();
  const entries = papers.map((paper) => {
    const base = citationKeyBase(paper);
    const identityHash = stableHash(
      [
        paper.paper_id,
        paper.doi ?? "",
        paper.arxiv_id ?? "",
        paper.title,
        paper.year ?? "",
        paper.authors[0] ?? "",
      ].join("\u0000"),
    );
    const stableBase = `${base}_${identityHash}`;
    const occurrence = (usedKeys.get(stableBase) ?? 0) + 1;
    usedKeys.set(stableBase, occurrence);
    const citeKey =
      occurrence === 1 ? stableBase : `${stableBase}_${occurrence}`;
    return formatEntry(paper, citeKey);
  });
  return entries.length > 0 ? `${entries.join("\n\n")}\n` : "";
}

export function citationKeyBase(paper: Paper): string {
  if (paper.doi?.trim()) {
    return limitKey(`doi_${asciiToken(paper.doi)}`);
  }
  if (paper.arxiv_id?.trim()) {
    return limitKey(`arxiv_${asciiToken(paper.arxiv_id)}`);
  }

  const author = asciiToken(paper.authors[0] ?? "")
    .split("_")
    .filter(Boolean)
    .at(-1);
  const year =
    paper.year === null ? "" : String(Math.trunc(paper.year));
  const title = firstTitleToken(paper.title);
  const readable = `${author ?? ""}${year}${title}`;
  if (readable) {
    return limitKey(readable);
  }
  return limitKey(`paper_${asciiToken(paper.paper_id) || "record"}`);
}

function formatEntry(paper: Paper, citeKey: string): string {
  const arxivOnly = Boolean(paper.arxiv_id && !paper.doi);
  const entryType =
    arxivOnly || !paper.venue?.trim() ? "misc" : "article";
  const fields: string[] = [];
  const authors = paper.authors.filter((author) => author.trim());
  if (authors.length > 0) {
    fields.push(
      `  author = {${escapeBibTeX(authors.join(" and "))}}`,
    );
  }
  fields.push(`  title = {${escapeBibTeX(paper.title)}}`);
  if (paper.year !== null && Number.isFinite(paper.year)) {
    fields.push(`  year = {${Math.trunc(paper.year)}}`);
  }
  if (paper.venue?.trim()) {
    const field = entryType === "article" ? "journal" : "howpublished";
    fields.push(`  ${field} = {${escapeBibTeX(paper.venue)}}`);
  }
  if (paper.doi?.trim()) {
    fields.push(`  doi = {${escapeBibTeX(paper.doi)}}`);
  }
  if (paper.arxiv_id?.trim()) {
    fields.push(`  eprint = {${escapeBibTeX(paper.arxiv_id)}}`);
    fields.push("  archivePrefix = {arXiv}");
  }
  return `@${entryType}{${citeKey},\n${fields.join(",\n")}\n}`;
}

function asciiToken(value: string): string {
  return value
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

function firstTitleToken(title: string): string {
  return (
    asciiToken(title)
      .split("_")
      .find((token) => token.length >= 3) ?? ""
  );
}

function limitKey(value: string): string {
  const cleaned = value.replace(/^_+|_+$/g, "").slice(0, 48);
  return cleaned || "record";
}

function stableHash(value: string): string {
  let hash = 0x811c9dc5;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 0x01000193);
  }
  return (hash >>> 0).toString(16).padStart(8, "0");
}
