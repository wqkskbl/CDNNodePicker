# CDN Node Picker

[简体中文](README.md) · [English](README_EN.md)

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
