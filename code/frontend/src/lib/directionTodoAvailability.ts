export type DirectionTodoAvailability =
  | "checking"
  | "available"
  | "invalid"
  | "unverified";

interface DirectionTodoFailure {
  status: number;
  code: string;
}

export function directionTodoAvailabilityForError(
  error: DirectionTodoFailure,
): "invalid" | "unverified" {
  if (
    error.status === 404 ||
    (error.status === 409 && error.code === "result_unavailable")
  ) {
    return "invalid";
  }
  return "unverified";
}

export function directionTodoAvailabilityLabel(
  availability: DirectionTodoAvailability | undefined,
): string | null {
  if (availability === "invalid") {
    return "原分析已失效";
  }
  if (availability === "unverified") {
    return "暂时无法校验原分析";
  }
  if (availability === "checking") {
    return "正在校验原分析";
  }
  return null;
}
