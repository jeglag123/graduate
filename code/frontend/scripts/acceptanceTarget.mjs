const PRODUCTION_PORTS = new Set([8000, 5173]);


export function parseAcceptanceBaseUrl(rawUrl) {
  let url;
  try {
    url = new URL(rawUrl);
  } catch {
    throw new Error(`验收地址无效：${rawUrl}`);
  }
  if (!["http:", "https:"].includes(url.protocol)) {
    throw new Error(`验收地址必须使用 HTTP：${rawUrl}`);
  }
  const defaultPort = url.protocol === "https:" ? "443" : "80";
  const port = url.port || defaultPort;
  if (PRODUCTION_PORTS.has(Number(port))) {
    throw new Error(
      `端口 ${port} 是正式服务保留端口；浏览器验收必须使用隔离端口。`,
    );
  }
  return url.origin;
}


export function assertAcceptanceHealth(payload) {
  if (
    payload?.status !== "ok" ||
    payload?.service !== "wenmai-api" ||
    payload?.runtime !== "acceptance"
  ) {
    throw new Error(
      "验收地址不是假 fetcher 验收服务；拒绝把正式后端当作验收服务。",
    );
  }
}


export async function requireAcceptanceTarget(baseUrl) {
  const response = await fetch(`${baseUrl}/api/health`);
  if (!response.ok) {
    throw new Error(`验收服务健康检查失败：HTTP ${response.status}`);
  }
  const payload = await response.json();
  assertAcceptanceHealth(payload);
  return payload;
}
