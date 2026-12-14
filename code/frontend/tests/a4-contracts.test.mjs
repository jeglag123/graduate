import assert from "node:assert/strict";
import test from "node:test";

import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const vite = await createServer({
  root: process.cwd(),
  appType: "custom",
  logLevel: "silent",
  server: { middlewareMode: true },
});

test.after(async () => {
  await vite.close();
});

async function loadModule(path) {
  return vite.ssrLoadModule(path);
}

function render(element) {
  return renderToStaticMarkup(element);
}

function paperFixture(overrides = {}) {
  return {
    paper_id: "paper-1",
    doi: "10.1000/example",
    arxiv_id: null,
    title: "Reliable service paper",
    year: 2024,
    venue: "Reliable Systems",
    authors: ["Alice Chen"],
    keywords: ["reliability"],
    abstract: "A study of reliable services.",
    citation_count: 10,
    source: ["crossref"],
    merged_paper_ids: [],
    authors_available: true,
    metadata_completeness: {
      authors: true,
      abstract: true,
      doi: true,
      venue: true,
      year: true,
      keywords: true,
    },
    quality_flags: [],
    ...overrides,
  };
}

test("A4 paper selection supports single, visible, clear, and job isolation", async () => {
  const {
    clearPaperSelection,
    createPaperSelection,
    paperIdsForJob,
    selectVisiblePapers,
    togglePaperSelection,
  } = await loadModule("/src/lib/paperSelection.ts");

  let state = createPaperSelection("job-a");
  state = togglePaperSelection(state, "job-a", "paper-1");
  state = togglePaperSelection(state, "job-a", "paper-2");
  state = togglePaperSelection(state, "job-a", "paper-2");
  assert.deepEqual([...paperIdsForJob(state, "job-a")].sort(), [
    "paper-1",
  ]);

  state = selectVisiblePapers(state, "job-a", [
    "paper-1",
    "paper-2",
    "paper-3",
  ]);
  assert.deepEqual([...paperIdsForJob(state, "job-a")].sort(), [
    "paper-1",
    "paper-2",
    "paper-3",
  ]);
  assert.deepEqual([...paperIdsForJob(state, "job-b")], []);

  state = clearPaperSelection(state, "job-a");
  assert.deepEqual([...paperIdsForJob(state, "job-a")], []);
});

test("A4 BibTeX emits stable legal unique keys and real identifiers", async () => {
  const { buildBibTeX } = await loadModule("/src/lib/bibtex.ts");
  const doiPaper = paperFixture();
  const arxivPaper = paperFixture({
    paper_id: "arxiv-paper",
    doi: null,
    arxiv_id: "2401.00001",
    title: "Preprint reliability",
    venue: null,
    source: ["arxiv"],
  });
  const missingPaper = paperFixture({
    paper_id: "missing-fields",
    doi: null,
    arxiv_id: null,
    title: "Only a known title",
    venue: null,
    year: null,
    authors: [],
  });
  const duplicateBase = paperFixture({
    paper_id: "duplicate-record",
    title: "Reliable service paper",
  });

  const first = buildBibTeX([
    doiPaper,
    arxivPaper,
    missingPaper,
    duplicateBase,
  ]);
  const second = buildBibTeX([
    doiPaper,
    arxivPaper,
    missingPaper,
    duplicateBase,
  ]);
  const keys = [...first.matchAll(/^@\w+\{([^,]+),$/gm)].map(
    (match) => match[1],
  );

  assert.equal(first, second);
  assert.equal(keys.length, 4);
  assert.equal(new Set(keys).size, 4);
  assert.ok(keys.every((key) => /^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(key)));
  assert.match(first, /doi = \{10\.1000\/example\}/);
  assert.match(first, /eprint = \{2401\.00001\}/);
  assert.match(first, /archivePrefix = \{arXiv\}/);
  assert.doesNotMatch(first, /doi = \{(?:null|undefined|)\}/);
  assert.doesNotMatch(first, /journal = \{(?:null|undefined|)\}/);
  assert.doesNotMatch(first, /publisher|volume|number|pages/);
  assert.equal(buildBibTeX([]), "");
});

test("A4 BibTeX escapes braces, separators, commands, and line breaks", async () => {
  const { buildBibTeX, escapeBibTeX } = await loadModule(
    "/src/lib/bibtex.ts",
  );
  const hostile = paperFixture({
    paper_id: "hostile",
    title: "A }\n@article{evil, title={pwn} & 100%_safe",
    authors: ["Curl {Braces}", "Back\\Slash"],
  });
  const content = buildBibTeX([hostile]);

  assert.doesNotMatch(content, /\n@article\{evil/);
  assert.match(content, /\\\}/);
  assert.match(content, /\\&/);
  assert.match(content, /\\%/);
  assert.match(content, /\\_/);
  assert.equal(escapeBibTeX("a\r\nb\tc"), "a b c");
});

test("A4 GB/T 7714 formats journal, conference, preprint, and missing fields", async () => {
  const { formatGBTCitation } = await loadModule(
    "/src/lib/gbtCitation.ts",
  );
  const journal = paperFixture({
    authors: ["Alice Chen", "Bob Li"],
  });
  const conference = paperFixture({
    paper_id: "conference",
    doi: null,
    venue: "Proceedings of the International Conference on Testing",
  });
  const preprint = paperFixture({
    paper_id: "preprint",
    doi: null,
    arxiv_id: "2401.00001",
    venue: null,
    source: ["arxiv"],
  });
  const noVenue = paperFixture({
    paper_id: "no-venue",
    venue: null,
    year: null,
  });

  assert.equal(
    formatGBTCitation(journal),
    "[1] Alice Chen, Bob Li. Reliable service paper[J]. Reliable Systems, 2024. DOI: 10.1000/example.",
  );
  assert.match(
    formatGBTCitation(conference),
    /\[C\]\/\/Proceedings of the International Conference on Testing, 2024\./,
  );
  assert.equal(
    formatGBTCitation(preprint),
    "[1] Alice Chen. Reliable service paper[EB/OL]. arXiv: 2401.00001. 2024.",
  );
  assert.match(
    formatGBTCitation(noVenue),
    /^\[1\] Alice Chen\. Reliable service paper\[J\/OL\]\. DOI: 10\.1000\/example\.$/,
  );
  assert.doesNotMatch(
    formatGBTCitation(noVenue),
    /null|undefined|出版社|卷|期|页码/,
  );
});

test("A4 GB/T 7714 preserves special characters and does not invent authors", async () => {
  const { formatGBTCitation } = await loadModule(
    "/src/lib/gbtCitation.ts",
  );
  const paper = paperFixture({
    authors: ["A & B", "C {D}", "E_1", "Forth Author"],
    title: "Testing {safe} & <tags>",
    venue: "Journal % Reliability",
  });
  const citation = formatGBTCitation(paper);

  assert.match(citation, /^\[1\] A & B, C \{D\}, E_1, 等\./);
  assert.match(citation, /Testing \{safe\} & <tags>\[J\]\./);
  assert.match(citation, /Journal % Reliability, 2024\./);

  const anonymous = paperFixture({ authors: [] });
  assert.doesNotMatch(formatGBTCitation(anonymous), /佚名|未知作者/);
});

test("A4 clipboard uses the Clipboard API and falls back when it fails", async () => {
  const { copyTextWithFallback } = await loadModule(
    "/src/lib/clipboard.ts",
  );
  let clipboardValue = null;
  await copyTextWithFallback("first", {
    clipboard: {
      writeText: async (value) => {
        clipboardValue = value;
      },
    },
  });
  assert.equal(clipboardValue, "first");

  let fallbackValue = null;
  let removed = false;
  const field = {
    value: "",
    style: {},
    setAttribute() {},
    select() {},
    remove() {
      removed = true;
    },
  };
  await copyTextWithFallback("fallback", {
    clipboard: {
      writeText: async () => {
        throw new Error("permission denied");
      },
    },
    document: {
      body: { appendChild() {} },
      createElement: () => field,
      execCommand: (command) => {
        assert.equal(command, "copy");
        fallbackValue = field.value;
        return true;
      },
    },
  });
  assert.equal(fallbackValue, "fallback");
  assert.equal(removed, true);

  await assert.rejects(
    copyTextWithFallback("failure", {
      document: {
        body: { appendChild() {} },
        createElement: () => field,
        execCommand: () => false,
      },
    }),
    /copy/,
  );
});

test("A4 pull refresh has a threshold and rejects duplicate touch starts", async () => {
  const {
    canStartPullRefresh,
    pullRefreshDistance,
    pullRefreshReachedThreshold,
  } = await loadModule("/src/lib/pullToRefresh.ts");

  assert.equal(canStartPullRefresh({
    isTouchDevice: true,
    atTop: true,
    refreshing: false,
  }), true);
  assert.equal(canStartPullRefresh({
    isTouchDevice: true,
    atTop: true,
    refreshing: true,
  }), false);
  assert.equal(canStartPullRefresh({
    isTouchDevice: false,
    atTop: true,
    refreshing: false,
  }), false);
  assert.equal(canStartPullRefresh({
    isTouchDevice: true,
    atTop: false,
    refreshing: false,
  }), false);
  assert.ok(pullRefreshDistance(180) < 180);
  assert.equal(pullRefreshReachedThreshold(
    pullRefreshDistance(180),
  ), true);
  assert.equal(pullRefreshReachedThreshold(
    pullRefreshDistance(20),
  ), false);
});

test("A4 mobile auto-load uses observer when available and manual fallback otherwise", async () => {
  const { autoLoadMode } = await loadModule("/src/lib/pagination.ts");

  assert.equal(autoLoadMode({
    isMobile: true,
    intersectionObserverAvailable: true,
  }), "observer");
  assert.equal(autoLoadMode({
    isMobile: true,
    intersectionObserverAvailable: false,
  }), "manual");
  assert.equal(autoLoadMode({
    isMobile: false,
    intersectionObserverAvailable: true,
  }), "manual");
});

test("A4 paper view exposes selection and export controls", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const markup = render(
    React.createElement(PapersView, {
      jobId: "a".repeat(32),
      papers: [paperFixture()],
      authors: [],
      venues: [],
      onSelectPaper: () => {},
    }),
  );

  assert.match(markup, /选择本页可见论文/);
  assert.match(markup, /清空选择/);
  assert.match(markup, /导出 BibTeX/);
  assert.match(markup, /已选择 0 篇/);
  assert.match(
    markup,
    /<button[^>]*disabled=""[^>]*>.*导出 BibTeX/s,
  );
});

test("A4 paper detail exposes direct GB/T copy with sequence explanation", async () => {
  const { PaperDetailContent } = await loadModule(
    "/src/features/papers/PaperDetailDrawer.tsx",
  );
  const markup = render(
    React.createElement(PaperDetailContent, {
      paper: paperFixture(),
    }),
  );

  assert.match(markup, /复制引用/);
  assert.match(markup, /\[1\]/);
  assert.match(markup, /不影响正文编号/);
  assert.match(markup, /aria-live="polite"/);
});
