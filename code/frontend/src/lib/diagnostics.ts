export interface CitationDiagnostic {
  code: string;
  title: string;
  explanation: string;
  suggestion: string;
  known: boolean;
}

const CITATION_DIAGNOSTICS: Record<
  string,
  Omit<CitationDiagnostic, "code" | "known">
> = {
  reference_not_in_result_set: {
    title: "参考文献不在当前结果集",
    explanation:
      "引用记录中的参考文献没有出现在本次去重结果里，因此无法在图中建立指向它的边。",
    suggestion:
      "可扩大每源返回上限、放宽年份范围或增加数据来源；启用 Semantic Scholar 引用元数据也有助于补全参考文献。",
  },
  reference_identifier_missing: {
    title: "参考文献缺少可匹配标识",
    explanation:
      "该引用记录没有提供可识别的 DOI、题名或论文编号，系统无法判断它对应哪篇论文。",
    suggestion:
      "建议启用 Semantic Scholar 引用元数据，并在结果中优先使用含 DOI 的论文；若仍然缺少标识，可回到原始来源核对记录。",
  },
  ambiguous_reference: {
    title: "同一引用匹配到多篇论文",
    explanation:
      "参考文献的标识同时命中了多篇去重结果，系统没有擅自选择其中一篇。",
    suggestion:
      "可缩小检索主题或年份范围，并核对论文 DOI、题名和作者信息；元数据更完整时歧义通常会减少。",
  },
};

export function citationDiagnostic(code: string): CitationDiagnostic {
  const known = CITATION_DIAGNOSTICS[code];
  if (known) {
    return { code, ...known, known: true };
  }
  return {
    code,
    title: "引用记录未能建立关系",
    explanation:
      "系统保留了这条未匹配记录，但当前诊断词典没有它的详细解释。",
    suggestion:
      "可先查看引用关系表和原始论文元数据，并尝试扩大结果集或增加数据来源。",
    known: false,
  };
}

export function rankedCitationDiagnostics(
  reasons: Record<string, number>,
): Array<CitationDiagnostic & { count: number }> {
  return Object.entries(reasons)
    .map(([code, count]) => ({
      ...citationDiagnostic(code),
      count: Number.isFinite(Number(count)) ? Number(count) : 0,
    }))
    .sort(
      (left, right) =>
        right.count - left.count ||
        left.title.localeCompare(right.title, "zh-CN"),
    );
}
