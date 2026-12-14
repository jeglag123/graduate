import type { Paper } from "../types/api";

type CitationKind = "J" | "J/OL" | "C" | "EB/OL" | "Z";

const CONFERENCE_PATTERN =
  /\b(conference|proceedings|workshop|symposium|congress|colloquium)\b|会议|论文集/i;

export function formatGBTCitation(
  paper: Paper,
  sequence = 1,
): string {
  const number =
    Number.isInteger(sequence) && sequence > 0 ? sequence : 1;
  const authors = citationAuthors(paper.authors);
  const title = cleanPart(paper.title) || "题名未收录";
  const venue = optionalCleanPart(paper.venue);
  const kind = citationKind(paper, venue);
  const year =
    paper.year !== null && Number.isFinite(paper.year)
      ? String(Math.trunc(paper.year))
      : null;
  const doi = optionalCleanPart(paper.doi);
  const arxivId = optionalCleanPart(paper.arxiv_id);

  let text = `[${number}] `;
  if (authors) {
    text += `${authors}. `;
  }

  if (kind === "C" && venue) {
    text += `${title}[C]//${venue}`;
    if (year) {
      text += `, ${year}`;
    }
    text += ".";
  } else {
    text += `${title}[${kind}].`;
    if (kind === "J" && venue) {
      text += ` ${venue}`;
      if (year) {
        text += `, ${year}`;
      }
      text += ".";
    } else if (kind === "EB/OL" && arxivId) {
      text += ` arXiv: ${arxivId}.`;
      if (year) {
        text += ` ${year}.`;
      }
    } else if (year) {
      text += ` ${year}.`;
    }
  }

  if (kind !== "EB/OL" && arxivId) {
    text += ` arXiv: ${arxivId}.`;
  }
  if (doi) {
    text += ` DOI: ${doi}.`;
  }
  return text.replace(/\s+/g, " ").trim();
}

function citationAuthors(authors: readonly string[]): string | null {
  const normalized = authors
    .map(cleanPart)
    .filter((author): author is string => Boolean(author));
  if (normalized.length === 0) {
    return null;
  }
  if (normalized.length <= 3) {
    return normalized.join(", ");
  }
  return `${normalized.slice(0, 3).join(", ")}, 等`;
}

function citationKind(
  paper: Paper,
  venue: string | null,
): CitationKind {
  if (venue && CONFERENCE_PATTERN.test(venue)) {
    return "C";
  }
  if (optionalCleanPart(paper.arxiv_id) && !optionalCleanPart(paper.doi)) {
    return "EB/OL";
  }
  if (venue) {
    return "J";
  }
  if (optionalCleanPart(paper.doi)) {
    return "J/OL";
  }
  return "Z";
}

function optionalCleanPart(value: string | null | undefined): string | null {
  const cleaned = cleanPart(value);
  return cleaned || null;
}

function cleanPart(value: string | null | undefined): string {
  return (value ?? "").replace(/[\u0000-\u001f\u007f]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}
