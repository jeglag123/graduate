# 手机与可信局域网访问

> A8 状态：手机部署、`-Lan`、二维码、`/mobile` 自检页和 `qrcode` 依赖已下线。本文只保留 A6 历史实现与网络排错记录，不再代表当前产品入口。

本文说明如何让同一局域网内的手机访问正式单端口工作台、如何检查 `/mobile` 自检页，以及防火墙、网络配置文件、代理、端口和临时公网隧道的排错边界。

正式入口仍是 FastAPI 单端口。项目没有账号、权限和公网加固系统，因此只应在可信局域网短时演示；不要把 8000 端口长期暴露到公网。

## 1. 默认模式与 `-Lan`

默认启动保持安全的本机回环绑定：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

默认只监听 `127.0.0.1:8000`，手机不能通过局域网 IP 访问。

需要手机访问时，显式使用 `-Lan`：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -Lan -SkipInstall
```

`-Lan` 会让同一台电脑上的 Uvicorn 监听 `0.0.0.0:8000`。启动脚本会：

1. 优先从带默认网关的物理网卡选择实际 RFC1918 IPv4，不会把 `127.0.0.1` 当作手机地址。
2. 打印手机工作台和自检页的完整 URL。
3. 尝试在 `code/.tmp/wenmai-mobile-qr.png` 重新生成稳定文件名二维码。`.tmp/` 已被 Git 忽略，不提交该 PNG。
4. 打印管理员防火墙命令和当前网络配置文件提醒。

典型输出只包含以下公开网络信息：

```text
本机内网 IPv4：192.168.1.49
手机工作台：http://192.168.1.49:8000/
手机自检页：http://192.168.1.49:8000/mobile
```

真实地址以本机输出为准，不要照抄示例。

## 2. 二维码依赖与回退

二维码默认使用项目依赖 `qrcode[pil]`：

```powershell
python -m pip install "qrcode[pil]"
```

依赖缺失或二维码生成失败时，`start.ps1` 仍会正常启动服务，只打印安装/手动打开提示。回退方式是在手机浏览器直接打开脚本打印的“手机自检页” URL。

## 3. 同网段手机连接步骤

1. 确认电脑和手机连在同一个可信 Wi-Fi/局域网，不要使用访客网络或启用了终端隔离的网络。
2. 在电脑 `code` 目录运行 `.\start.ps1 -Lan -SkipInstall`。
3. 记录输出中的“本机内网 IPv4”和“手机自检页” URL。
4. 手机先打开 `http://<本机IPv4>:8000/mobile`，确认服务、三源能力、viewport、触屏和触控目标检查。
5. 自检通过后打开 `http://<本机IPv4>:8000/` 使用工作台。
6. 演示结束后停止后台 Uvicorn 进程，不要把 `0.0.0.0` 长期留在运行状态。

如果 `-Lan` 提示现有 8000 服务只监听回环地址，先停止该服务，再重新运行 `-Lan`。脚本不会把已有的本机回环服务误报成手机可访问。

## 4. `/mobile` 自检页

`/mobile` 是 React 工作台中的真实 SPA 页面，不是静态 HTML 帮助页。它显示：

- `/api/health` 的 `service`、`runtime`、`version`。
- Crossref、OpenAlex、arXiv 三个来源能力的布尔状态。
- 当前 viewport 宽高、是否触屏和 `devicePixelRatio`。
- 页面关键触控目标的实际测量结果，要求宽高均不少于 40px。
- 客户端与服务端时间差。

当前 `/api/health` 没有单独的 `server_time` 字段，因此 `/mobile` 使用响应的 HTTP `Date` header，并以请求往返中点估算客户端时钟差。HTTP Date 只有秒级精度，结果只能作为连通性诊断，不能当作高精度授时。若响应没有可解析的 Date header，页面显示“无法计算时间差”，不会伪造服务端时间。

健康或能力接口失败时，设备环境与触控检查仍可显示；错误卡片提供“重新检查”并恢复请求。

## 5. 防火墙与网络配置文件

管理员 PowerShell 中可按需放行 TCP 8000：

```powershell
New-NetFirewallRule -DisplayName "Wenmai-8000" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

只应临时添加该规则，并在演示后按需删除同名规则。

如果 Windows 当前网络配置文件是“公用”，入站访问可能被防火墙拦截。演示网络应改为“专用”：

```powershell
Set-NetConnectionProfile -InterfaceAlias "WLAN" -NetworkCategory Private
```

将 `WLAN` 替换为实际网卡别名；该命令需要管理员权限。不要在咖啡厅、酒店、机场等不可信公共网络把网络改为专用或开放 8000 端口。

## 6. 系统代理与 `NO_PROXY`

系统浏览器代理主要用于外部 HTTP(S) 请求，不应代替局域网绑定。若电脑上的代理/VPN 影响学术 API，可在启动终端临时保留直连域名：

```powershell
$env:NO_PROXY = "127.0.0.1,localhost,api.openalex.org,api.crossref.org,export.arxiv.org"
```

手机访问电脑的 `http://<电脑IPv4>:8000` 时，手机本身不应配置指向这台电脑的失效系统代理。

## 7. Uvicorn host

正式脚本由 `-Lan` 选择 host：

```text
默认：127.0.0.1
-Lan：0.0.0.0
```

手动启动时，合法等价命令是：

```powershell
python -m uvicorn web.app:app --host 0.0.0.0 --port 8000
```

手机访问时不能把 Uvicorn 继续绑定在 `127.0.0.1`。手工启动不会自动生成二维码或执行 `start.ps1` 的内网 IP 提示。

## 8. 端口占用排查树

### 第一步：确认谁监听 8000

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

### 第二步：按结果处理

```text
没有监听
└─ 重新运行 .\start.ps1 -Lan -SkipInstall，并查看 code/.runtime/backend.stderr.log

监听地址只有 127.0.0.1
├─ 这是默认本机模式
└─ 停止该 Wenmai 进程后重新运行 -Lan

监听地址是 0.0.0.0 且 /api/health 正常
├─ 检查 Windows 网络配置文件是否为“专用”
├─ 检查防火墙是否阻止 TCP 8000
├─ 检查手机和电脑是否同网段
├─ 检查 Wi-Fi 是否开启 AP/客户端隔离
└─ 检查代理、VPN 或安全软件是否改写局域网流量

8000 被非 Wenmai 进程占用
├─ 查看 OwningProcess 的命令行
├─ 停止明确属于旧调试任务的进程，或
└─ 为该进程释放端口；不要直接覆盖未知服务
```

查看 PID 命令行：

```powershell
Get-CimInstance Win32_Process -Filter "ProcessId = <PID>" |
  Select-Object ProcessId,Name,CommandLine
```

如果电脑 IPv4 在启动后发生变化，重新运行 `-Lan`，不要继续使用二维码中的旧地址。

## 9. 临时公网备用通道

当手机无法处于同一局域网，且仅需短时远程演示时，可在服务已运行于 `127.0.0.1:8000` 后使用 Cloudflare 临时隧道：

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

注意：

- 这是临时 URL，用完立即按 `Ctrl+C` 关闭 `cloudflared`。
- 禁止长期暴露。
- 项目没有账号和权限系统，隧道会把工作台暴露给拿到 URL 的人。
- 不要把含 `OPENALEX_MAILTO`、API Key、邮箱或任何敏感环境变量的日志、截图或请求参数带进隧道。
- `/api/health`、`/api/capabilities` 和 `/mobile` 只展示公开身份/布尔/设备状态；不要自行扩展为环境变量页面。

如果本机没有 `cloudflared`，安装和命令执行属于可选外部步骤；未安装不影响 `-Lan`、二维码和局域网自检。

## 10. 安全清单

- 只在可信局域网短时运行 `-Lan`。
- 不把 `0.0.0.0` 服务留给无人值守演示。
- 不提交 `.tmp/` 二维码、日志、邮箱、Key 或真实环境文件。
- 不把“公用”网络改“专用”后再连接不可信公共 Wi-Fi。
- 不在公网隧道存在时处理敏感数据。
- 演示完成后停止 Uvicorn，并按需关闭/删除临时防火墙规则和隧道。

## 11. 相关文档

- [项目 README](../../../README.md)
- [用户手册](../../USER_GUIDE.md)
- [代码、API 与运行说明](../../../code/README.md)
- [项目当前状态](../../PROJECT_STATUS.md)
- [最终验收记录](../../FINAL_ACCEPTANCE.md)
