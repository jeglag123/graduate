interface ClipboardWriter {
  writeText: (value: string) => Promise<void>;
}

interface ClipboardField {
  value: string;
  style: {
    position: string;
    opacity: string;
    pointerEvents: string;
  };
  setAttribute: (name: string, value: string) => void;
  select: () => void;
  remove: () => void;
  focus?: () => void;
}

interface ClipboardDocument {
  activeElement?: { focus?: () => void } | null;
  body: { appendChild: (field: ClipboardField) => unknown };
  createElement: (tagName: "textarea") => ClipboardField;
  execCommand?: (command: string) => boolean;
}

export interface ClipboardEnvironment {
  clipboard?: ClipboardWriter | null;
  document?: ClipboardDocument;
}

export async function copyTextWithFallback(
  value: string,
  environment?: ClipboardEnvironment,
): Promise<void> {
  const navigationClipboard =
    environment?.clipboard ??
    (typeof navigator === "undefined" ? null : navigator.clipboard);
  if (navigationClipboard?.writeText) {
    try {
      await navigationClipboard.writeText(value);
      return;
    } catch {
      // Permission failures still use the legacy selection fallback.
    }
  }

  const activeDocument =
    environment?.document ??
    (typeof document === "undefined"
      ? null
      : (document as unknown as ClipboardDocument));
  if (!activeDocument) {
    throw new Error("copy is unavailable");
  }

  const previousFocus = activeDocument.activeElement;
  const field = activeDocument.createElement("textarea");
  field.value = value;
  field.setAttribute("readonly", "");
  field.style.position = "fixed";
  field.style.opacity = "0";
  field.style.pointerEvents = "none";
  activeDocument.body.appendChild(field);
  try {
    field.focus?.();
    field.select();
    const copied = activeDocument.execCommand?.("copy") ?? false;
    if (!copied) {
      throw new Error("copy command was rejected");
    }
  } finally {
    field.remove();
    previousFocus?.focus?.();
  }
}
