# CDN Node Picker

[简体中文](README.md) · [English](README_EN.md)

> 一体化网络调试与测试工具 · Windows · 单文件 · 零依赖（Pillow 可选）
> UI supports **简体中文 / English**, auto-detects system language, switchable in Settings.

一个图形化的网络排查工具箱：**找出某个域名有哪些节点、哪个最快、当前进程在连谁、连得快不快、为什么慢**，并且能直接把优选结果写进 hosts 生效。

最初是为了解决「游戏启动器下载速度被 CDN 调度到跨省节点，只有 26 KB/s」而写的，后来逐步长成了完整的网络调试工具。

---

## 中文文档

### 它解决什么问题

| 症状 | 传统做法 | 本工具 |
|---|---|---|
| 下载只有几十 KB/s，不知道换哪个 IP | 手动 ping / nslookup 猜 | 多源聚合全部节点 → 并发测速 → 一键绑定最快 IP |
| 不知道启动器在连哪个服务器 | 抓包 / 任务管理器看不出来 | 按进程抓 TCP 连接 + DNS 缓存反查域名 |
| 分不清进程是哪个（一堆 launcher.exe） | 靠 PID 猜 | 显示图标 + 版本信息里的中文名（与任务管理器一致） |
| 网站打不开，不知道卡在哪一层 | 反复刷新 | DNS / TCP / TLS / TTFB 分段计时，一眼定位 |
| 某个 IP 到底服不服务于这个域名 | 只能试 | 用候选 IP + 指定 Host 发起真实请求，看返回码 |

### 功能

#### 1. 节点优选 · 连通性

![节点优选](screenshots/01-nodes.png)

- **多源发现**：同时查询 8 个公共 DNS（DNSPod / 百度 / 阿里 / 114 / CNNIC / Google / Cloudflare / Quad9）+ 2 个 DoH 端点（阿里 / DNSPod），聚合去重。实测一个域名能从 7 个 IP 扩到 29 个
- **并发测速**：每个节点发 `Range` 请求拉取指定字节数，算稳态速度，最优自动标绿
- **连通性探测**：用候选 IP + 目标域名做 SNI/Host 发起真实请求，返回 TCP / TLS / TTFB / HTTP 状态码。`200/206` 正常，`418/403` 说明该 IP 不服务这个域名
- **一键绑定**：把最优 IP 写进 hosts（机器级，对该域名所有请求生效）
- 支持自定义 IP 列表、导入导出、`#` 注释

#### 2. 进程监控

![进程监控](screenshots/02-monitor.png)

- 列出所有**有 TCP 连接的进程**，显示图标 + 中文名（读 exe 版本信息的 `FileDescription`，与任务管理器同源）
- 按 PID 抓取全部连接：远程 IP / 端口 / 状态 / **每连接实时收发速度** / 累计流量
- **DNS 缓存反查**：解析 `ipconfig /displaydns`，把 IP 映射回域名（含 CNAME 链）
- 选中连接 → 一键把域名填入目标地址、加入候选 IP、或直接绑定

> 每连接速度依赖 `SetPerTcpConnectionEStats`，需要管理员权限。非管理员仍可看到连接列表和反查域名。

#### 3. HTTP / TLS 诊断

![HTTP 诊断](screenshots/03-http.png)

- 完整耗时分解：**DNS → TCP → TLS → TTFB → 总计**
- 完整响应头、响应体预览（前 2 KB）
- 自动跟随重定向（最多 5 跳），显示跳转链
- TLS 详情：协议版本、加密套件、证书主体/颁发者、生效与过期时间、序列号、SAN 列表

#### 4. 端口探测

![端口探测](screenshots/04-port.png)

- 批量 TCP 连接探测，支持 `80,443,8000-8100` 写法
- 并发 32 路，显示开放 / 关闭 / 超时 + 耗时
- 内置常见服务名映射（HTTP / SSH / MySQL / RDP …）

#### 5. DNS 管理

![DNS 管理](screenshots/05-dns.png)

- 8 个公共 DNS 解析速度对比，最快自动标绿
- 一键设为系统 DNS（`netsh`），一键恢复 DHCP 自动获取
- 自己实现 UDP 53 原始报文构造与解析，不依赖 dnspython

#### 6. 绑定管理

![绑定管理](screenshots/06-bind.png)

- hosts 规则编辑，`域名 IP` 一行一条，支持注释
- 独立托管块（`# >>> CDNNodePicker managed begin`），不破坏原有 hosts
- 每次写入自动备份 `hosts.bak_时间戳`
- 支持单独移除某个域名，或一键恢复全部

#### 7. 设置 / Settings

![设置](screenshots/08-settings.png)

- **界面语言**：跟随系统 / 简体中文 / English，切换后立即重载界面
- 首次启动自动识别 Windows 界面语言（`GetUserDefaultUILanguage`），中文系统默认中文，其余默认英文
- 选择结果写入配置，下次启动保持

### 快速开始

#### 方式一：直接运行 exe（推荐）

从 [Releases](https://github.com/wqkskbl/CDNNodePicker/releases) 下载 `CDNNodePicker.exe`，双击即可，**不需要安装 Python**。

exe 为单文件、无控制台窗口，内置 Pillow，进程图标正常显示。
使用 hosts 绑定、DNS 修改、进程实时速度等管理员功能时 Windows 会弹 UAC，确认即可。

> 仓库里的 `启动.bat` 会优先使用 `dist\CDNNodePicker.exe`，找不到时自动回退到 Python 源码运行。

#### 方式二：源码运行

环境：Windows 10 / 11，Python 3.10+（自带 tkinter），可选 `pip install -r requirements.txt`（Pillow，用于进程图标）。

```bash
git clone https://github.com/wqkskbl/CDNNodePicker.git
cd CDNNodePicker
pip install -r requirements.txt   # 可选
python cdn_picker.py
```

或直接双击 `启动.bat`。

命令行自检：

```bash
python cdn_picker.py --cli
```

会跑一遍：DNS 解析 → 多源聚合 → 节点测速 → DNS 测速 → 连通性测试，输出到终端。

从源码构建 exe：

```bash
pip install pyinstaller
build_exe.bat
```

产物：`dist\CDNNodePicker.exe`（单文件，约 20 MB）。也可以手动执行：

```bash
py -m PyInstaller --clean --noconfirm -F -w --name CDNNodePicker --hidden-import PIL.ImageTk cdn_picker.py
```

管理员权限：以下功能需要管理员（程序内点「以管理员重启」会自动提权）：

| 功能 | 原因 |
|---|---|
| 进程监控的实时速度 | `SetPerTcpConnectionEStats` 属管理员 API |
| 写入 hosts | `C:\Windows\System32\drivers\etc\hosts` 受保护 |
| 修改系统 DNS | `netsh interface ipv4 set dnsservers` |

### 典型场景

**场景一：下载慢，换 IP**

1. 节点优选页填入下载地址
2. 点「多源发现」拉全部节点
3. 「开始测速」→ 最优自动标绿
4. 「绑定最优」→ 启动器暂停再继续

实测某游戏启动器：默认节点 `26 KB/s`，绑定优选节点后 `32 MB/s`。

**场景二：不知道启动器连的是哪个站**

1. 启动器开始下载
2. 进程监控 → 刷新 → 选中启动器（看图标和中文名）
3. 开始监控 → 连接表里「域名」列就是下载域名
4. 双击该行 → 域名自动填入目标地址
5. 回节点优选页做测速

**场景三：排查某站点为什么打不开**

1. HTTP/TLS 页填地址
2. 看耗时：DNS 有值但 TCP 超时 → 被阻断；TLS 失败 → 证书/中间人；TTFB 大 → 服务端慢
3. 端口探测确认 443 是否可达

### 技术实现

| 能力 | 实现 |
|---|---|
| TCP 连接枚举 | `GetExtendedTcpTable` (`iphlpapi`) |
| 每连接字节统计 | `SetPerTcpConnectionEStats` + `TCP_ESTATS_DATA` |
| 进程 IO 兜底 | `GetProcessIoCounters` |
| 进程中文名 | `GetFileVersionInfoW` + `VerQueryValueW` → `FileDescription` |
| 进程图标 | `SHGetFileInfoW` → `GetIconInfo` → `GetDIBits` → PIL |
| DNS 查询 | 手写 UDP 53 报文（`struct` 打包/解包），支持 A 记录 |
| DoH | `dns.alidns.com/resolve` / `doh.pub/dns-query` JSON API |
| 指定 IP 发请求 | 自定义 `HTTPSConnection`，TCP 连 IP、TLS SNI 用域名 |
| 证书解析 | `ssl.DER_cert_to_PEM_cert` + `_test_decode_cert` |
| hosts 管理 | 独立托管块 + 时间戳备份 |
| DNS 修改 | `netsh interface ipv4 set dnsservers` |

**关键坑**：64 位 Python 调用 Win32 API 必须显式声明 `argtypes` / `restype`，否则 `HICON`、`HDC` 等句柄会被截断成 32 位，表现为「有时成功有时失败」。

### 项目结构

```
CDNNodePicker/
├── cdn_picker.py        # 全部代码 (单文件, ~3700 行)
├── CDNNodePicker.exe    # 打包成品 (dist/ 目录, 单文件无控制台)
├── build_exe.bat        # 一键重新打包 exe
├── 启动.bat             # 双击启动 (优先 exe, 回退源码)
├── requirements.txt     # 可选依赖 (Pillow)
├── screenshots/         # 界面截图 (含英文界面)
├── LICENSE
└── README.md / README_EN.md
```

### 常见问题

**Q: 测连通性全是 418 / 403？**
A: 候选 IP 不属于目标域名。CDN 边缘节点收到不匹配的 Host 会拒绝。点「解析此站 IP」换成该域名自己的 IP 再测。

**Q: 进程监控看不到速度？**
A: 需要管理员权限。点右上角「以管理员重启」。

**Q: 域名列显示 `-`？**
A: 该 IP 不在 DNS 缓存里。让程序重新发一次请求（或重启启动器）触发 DNS 查询，再刷新监控。

**Q: 绑了 hosts 浏览器还是打不开？**
A: 浏览器如果走代理，域名会被代理自己解析，hosts 被绕过。需要浏览器直连，或改用 DNS 优选。

**Q: 绑了 hosts 反而更慢？**
A: hosts 只对「同域名多 IP 质量差异大」有效。跨境站点慢是国际出口问题，绑 IP 没用，应该走代理。

---

## English Documentation

### What it solves

| Symptom | Traditional approach | This tool |
|---|---|---|
| Downloads stuck at tens of KB/s, no idea which IP to use | Manual `ping` / `nslookup` guessing | Aggregate nodes from multiple sources → concurrent speed test → one-click bind the fastest IP |
| No idea which server the launcher talks to | Packet capture / Task Manager tells little | Enumerate TCP connections per process + reverse-map domains from DNS cache |
| Cannot tell identical `launcher.exe` entries apart | Guess by PID | Show icon + localized name from exe version info (same source as Task Manager) |
| Website will not open, no clue where it hangs | Keep refreshing | DNS / TCP / TLS / TTFB timing breakdown pinpoints the layer |
| Unsure whether an IP actually serves a domain | Trial and error | Real request with candidate IP + target Host, check the HTTP status |

### Features

#### 1. Node picker / Connectivity

![Node picker](screenshots/01-nodes.png)

- **Multi-source discovery**: queries 8 public DNS servers (DNSPod / Baidu / Ali / 114 / CNNIC / Google / Cloudflare / Quad9) plus 2 DoH endpoints (Ali / DNSPod), then deduplicates. One domain expanded from 7 to 29 IPs in testing.
- **Concurrent speed test**: sends a `Range` request to each node, measures steady-state throughput, highlights the best in green.
- **Connectivity probe**: real request using candidate IP + target domain as SNI/Host, reporting TCP / TLS / TTFB / HTTP status. `200/206` means healthy; `418/403` means that IP does not serve this domain.
- **One-click bind**: writes the best IP into hosts (machine-wide, affects every request for that domain).
- Custom IP lists, import/export, and `#` comments supported.

#### 2. Process monitor

![Process monitor](screenshots/02-monitor.png)

- Lists every process **with TCP connections**, showing icon + localized name (read from `FileDescription` in exe version info, identical to Task Manager).
- Enumerates all connections by PID: remote IP / port / state / **per-connection live upload-download speed** / total traffic.
- **DNS cache reverse lookup**: parses `ipconfig /displaydns` and maps IPs back to domains, including CNAME chains.
- Select a connection to fill the target URL, add candidate IPs, or bind directly in one click.

> Per-connection speed relies on `SetPerTcpConnectionEStats` and requires administrator privileges. Without elevation you still see the connection list and reverse-mapped domains.

#### 3. HTTP / TLS diagnostics

![HTTP diagnostics](screenshots/03-http.png)

- Full timing breakdown: **DNS → TCP → TLS → TTFB → total**.
- Complete response headers and body preview (first 2 KB).
- Follows redirects automatically (up to 5 hops) and shows the redirect chain.
- TLS details: protocol version, cipher suite, subject/issuer, validity period, serial number, SAN list.

#### 4. Port scanning

![Port scan](screenshots/04-port.png)

- Batch TCP connect scanning, supports notation like `80,443,8000-8100`.
- 32 parallel workers, reports open / closed / timeout with latency.
- Built-in service name mapping (HTTP / SSH / MySQL / RDP …).

#### 5. DNS management

![DNS management](screenshots/05-dns.png)

- Compares resolution speed across 8 public DNS servers, highlights the fastest.
- One-click set system DNS via `netsh`, one-click restore DHCP automatic assignment.
- Hand-built UDP 53 packets and parser; no `dnspython` dependency.

#### 6. Hosts binding

![Hosts binding](screenshots/06-bind.png)

- Edit hosts rules as `domain IP`, one per line, comments allowed.
- Isolated managed block (`# >>> CDNNodePicker managed begin`) leaves existing hosts untouched.
- Automated timestamped backup `hosts.bak_<timestamp>` on every write.
- Remove a single domain or restore everything in one click.

#### 7. Settings

![Settings](screenshots/08-settings.png)

- **UI language**: follow system / Simplified Chinese / English, reloads instantly on change.
- Detects Windows UI language on first launch via `GetUserDefaultUILanguage`; Chinese systems default to Chinese, others to English.
- Selection is persisted in the config file.

### Quick start

#### Option 1: run the exe (recommended)

Download `CDNNodePicker.exe` from [Releases](https://github.com/wqkskbl/CDNNodePicker/releases) and double-click it. **No Python installation required.**

Single-file, no console window, Pillow bundled so process icons render normally.
Windows will show a UAC prompt for admin-only actions (hosts binding, DNS changes, per-connection speed).

> `启动.bat` prefers `dist\CDNNodePicker.exe` and automatically falls back to the Python source when the exe is missing.

#### Option 2: run from source

Requirements: Windows 10 / 11, Python 3.10+ (with tkinter), optional `pip install -r requirements.txt` (Pillow, for process icons).

```bash
git clone https://github.com/wqkskbl/CDNNodePicker.git
cd CDNNodePicker
pip install -r requirements.txt   # optional
python cdn_picker.py
```

Or simply double-click `启动.bat`.

CLI self-check:

```bash
python cdn_picker.py --cli
```

Runs DNS resolution → multi-source aggregation → node speed test → DNS speed test → connectivity test and prints results to the terminal.

Build the exe from source:

```bash
pip install pyinstaller
build_exe.bat
```

Output: `dist\CDNNodePicker.exe` (single file, about 20 MB). Manual equivalent:

```bash
py -m PyInstaller --clean --noconfirm -F -w --name CDNNodePicker --hidden-import PIL.ImageTk cdn_picker.py
```

Administrator privileges are needed for:

| Feature | Reason |
|---|---|
| Live per-connection speed in process monitor | `SetPerTcpConnectionEStats` is admin-only |
| Writing hosts | `C:\Windows\System32\drivers\etc\hosts` is protected |
| Changing system DNS | `netsh interface ipv4 set dnsservers` |

> The in-app "Restart as administrator" button handles elevation.

### Typical workflows

**Case 1: slow download, switch IP**

1. Enter the download URL on the Node Picker tab.
2. Click "Multi-source discovery" to collect all nodes.
3. Click "Start test"; the best node turns green.
4. Click "Bind best", then pause and resume the launcher.

In one real game launcher case: default node `26 KB/s`, after binding the picked node `32 MB/s`.

**Case 2: find out which site the launcher uses**

1. Start the download in the launcher.
2. Process monitor → Refresh → select the launcher (identify by icon and localized name).
3. Start monitoring; the "Domain" column reveals the download host.
4. Double-click that row to fill the target URL automatically.
5. Go back to Node Picker and run the speed test.

**Case 3: diagnose why a site will not open**

1. Enter the URL on the HTTP/TLS tab.
2. Read the timing: DNS resolves but TCP times out → blocked; TLS fails → certificate / MITM issue; large TTFB → slow server.
3. Use Port Scan to confirm 443 reachability.

### Implementation notes

| Capability | Implementation |
|---|---|
| TCP connection enumeration | `GetExtendedTcpTable` (`iphlpapi`) |
| Per-connection byte counters | `SetPerTcpConnectionEStats` + `TCP_ESTATS_DATA` |
| Process IO fallback | `GetProcessIoCounters` |
| Localized process name | `GetFileVersionInfoW` + `VerQueryValueW` → `FileDescription` |
| Process icon | `SHGetFileInfoW` → `GetIconInfo` → `GetDIBits` → PIL |
| DNS queries | Hand-built UDP 53 packets (`struct` pack/unpack), A records |
| DoH | `dns.alidns.com/resolve` / `doh.pub/dns-query` JSON APIs |
| Request to a pinned IP | Custom `HTTPSConnection`: TCP connects to the IP, TLS SNI uses the domain |
| Certificate parsing | `ssl.DER_cert_to_PEM_cert` + `_test_decode_cert` |
| Hosts management | Isolated managed block + timestamped backup |
| DNS changes | `netsh interface ipv4 set dnsservers` |

**Gotcha**: on 64-bit Python, Win32 calls must declare `argtypes` / `restype` explicitly. Otherwise handles such as `HICON` and `HDC` get truncated to 32 bits, producing intermittent failures.

### Project structure

```
CDNNodePicker/
├── cdn_picker.py        # all code in one file (~3700 lines)
├── CDNNodePicker.exe    # packaged build (dist/, single file, no console)
├── build_exe.bat        # one-click exe rebuild
├── 启动.bat             # double-click launcher (exe first, source fallback)
├── requirements.txt     # optional dependency (Pillow)
├── screenshots/         # UI screenshots (including English UI)
├── LICENSE
└── README.md / README_EN.md
```

### FAQ

**Q: Connectivity results are all 418 / 403.**
A: The candidate IPs do not serve the target domain. CDN edge nodes reject mismatched Host headers. Click "Resolve this site's IPs" to replace the list with the domain's own IPs and retest.

**Q: No speed shown in process monitor.**
A: Administrator privileges are required. Click "Restart as administrator" in the top-right corner.

**Q: Domain column shows `-`.**
A: That IP is not in the DNS cache. Trigger a fresh DNS lookup (or restart the launcher), then refresh the monitor.

**Q: Hosts is bound but the browser still cannot open the site.**
A: If the browser uses a proxy, the proxy resolves the domain itself and bypasses hosts. Use direct connection, or switch to DNS-based optimization.

**Q: Binding hosts made it slower.**
A: hosts only helps when one domain has multiple IPs with very different quality. Cross-border slowness is an international transit issue; bind an IP will not help—use a proxy instead.

---

## License

MIT
