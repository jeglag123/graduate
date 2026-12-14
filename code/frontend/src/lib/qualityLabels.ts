const QUALITY_LABELS: Record<string, string> = {
  low_quality_included: "低质量记录",
  cover_page: "封面页",
  table_of_contents: "目录",
  editorial_board: "编委会",
  front_matter: "前页",
  index_page: "索引页",
  isbn_page: "ISBN 页",
  publisher_note: "出版说明",
  ieee_computer_society_front_matter: "IEEE 前页",
  placeholder_title: "占位题名",
};

export function qualityLabel(flag: string): string {
  return QUALITY_LABELS[flag] ?? flag;
}
