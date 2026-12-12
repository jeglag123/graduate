import { FileDown } from "lucide-react";

import { downloadCsv } from "../../lib/csv";
import { Button } from "./Button";

interface CsvDownloadButtonProps {
  content: string;
  filename: string;
  label: string;
}

export function CsvDownloadButton({
  content,
  filename,
  label,
}: CsvDownloadButtonProps) {
  return (
    <Button
      variant="secondary"
      size="sm"
      onClick={() => downloadCsv(content, filename)}
      aria-label={`下载${label}数据 CSV`}
      title={`下载${label}数据 CSV`}
      leadingIcon={
        <FileDown size={14} strokeWidth={1.9} aria-hidden="true" />
      }
    >
      CSV
    </Button>
  );
}
