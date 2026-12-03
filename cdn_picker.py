# -*- coding: utf-8 -*-
"""
CDN Node Picker v2.1
====================
一体化网络调试与测试工具 (Windows)

六个模块
--------
1. 节点优选   多 DNS + DoH 聚合发现 CDN 节点, 并发测速, 用候选 IP 探测任意站点
2. 进程监控   按 PID 抓取全部 TCP 连接, 每连接实时收发速度, DNS 缓存反查域名
3. HTTP/TLS   完整请求诊断: 耗时分解 + 响应头 + 重定向链 + 证书详情
4. 端口探测   批量 TCP 端口连通性探测, 内置常见服务名
5. DNS 管理   公共 DNS 解析速度对比, 一键设置网卡 DNS / 恢复自动获取
6. 绑定管理   hosts 全局绑定, 支持多域名, 一键恢复

依赖: 仅 Python 标准库 (tkinter / socket / ssl / http.client / struct)
运行: python cdn_picker.py        图形界面
      python cdn_picker.py --cli  命令行自检
"""

import os
import re
import sys
import json
import time
import struct
import random
import socket
import ssl
import ctypes
from ctypes import wintypes
import threading
import queue
import subprocess
import http.client
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk
    _HAS_PIL = True
except Exception:
    Image = ImageTk = None
    _HAS_PIL = False


# ============================================================================
# 国际化
# ============================================================================

STRINGS_EN = {
    # 通用
    "状态": "Status", "超时": "Timeout", "端口": "Port", "连接": "Conns",
    "名称": "Name", "地址": "Address", "耗时": "Time", "清空": "Clear",
    "刷新": "Refresh", "完成": "Done", "失败": "Failed", "导入": "Import",
    "导出": "Export", "加入": "Add", "去重": "Unique", "扫描": "Scan",
    "主机": "Host", "每节点": "Size", "并发": "Threads",
    "文本文件": "Text file", "所有文件": "All files", "保存到": "Save to",
    "日志": "Log", "管理员下自检: 能否读取每连接字节统计": "Self-check: per-connection byte stats",
    "● 管理员": "● Administrator", "● 普通权限": "● Standard user",
    "以管理员重启": "Restart as admin", "当前已是管理员权限": "Already running as administrator",
    "提权失败, 请右键以管理员身份运行": "Elevation failed. Right-click and run as administrator.",

    # 页签
    "  节点优选 · 连通性  ": "  Nodes · Connectivity  ",
    "  进程监控  ": "  Process Monitor  ",
    "  HTTP / TLS  ": "  HTTP / TLS  ",
    "  端口探测  ": "  Port Scan  ",
    "  DNS 管理  ": "  DNS  ",
    "  绑定管理  ": "  Hosts  ",
    "  设置  ": "  Settings  ",

    # 节点优选
    "目标地址  测速 / 测连通性 / 下载 共用这一个": "Target   shared by speed test / connectivity / download",
    "解析域名": "Resolve", "多源发现": "Multi-DNS", "测连通性": "Probe",
    "解析此站 IP": "Resolve site IPs", "绑定域名 (空格分隔多个)": "Bind domain (space-separated)",
    "候选节点 IP": "Candidate IPs", "0 个": "0", "测速结果": "Results",
    "尚未测速": "Not tested", "节点 IP": "IP", "运营商": "Carrier",
    "下载速度": "Speed", "仅连通性 (快)": "Probe only (fast)",
    "开始测速": "Start test", "绑定最优": "Bind best", "绑定选中": "Bind selected",
    "复制 IP": "Copy IP", "用最优节点下载…": "Download via best IP…",
    "取消下载": "Cancel download", "正在取消下载…": "Cancelling…",
    "地址格式无效": "Invalid address", "节点列表为空": "IP list is empty",
    "测速参数必须是数字": "Test parameters must be numbers",
    "已有任务进行中, 请稍候": "A task is already running, please wait",
    "请先测速, 或选中一行": "Run a test first, or select a row",
    "请填写要绑定的域名": "Please enter the domain to bind",
    "还没有可用节点": "No usable node yet", "没有可复制的 IP": "No IP to copy",
    "测试中…": "Testing…", "连通性": "Probe", "测速": "Speed",
    "可下载": "OK", "有响应": "Responds", "不可达": "Unreachable",
    "暂无可用节点": "No usable node",
    "提示: 4xx 表示这些 IP 不服务于该域名 · 点『解析此站 IP』换成目标网站自己的 IP 再测":
        "Hint: 4xx means these IPs do not serve this domain. Use [Resolve site IPs] to switch to its own IPs.",
    "还没有解析结果, 先点『解析域名』或『多源发现』":
        "No resolution result yet. Click [Resolve] or [Multi-DNS] first.",
    "解析结果已在列表中": "Already in the list",
    "导入节点列表": "Import IP list", "导出节点列表": "Export IP list",
    "模式: 仅连通性 · 每节点只拉 64 KB, 只判断能否访问, 不计算速度":
        "Mode: probe only · 64 KB per node, reachability only, no speed",
    "模式: 测速 · 真实下载取样并计算速度":
        "Mode: speed test · real download sampling",

    # 进程监控
    "刷新进程": "Refresh", "停止": "Stop", "开始监控": "Start monitor",
    "监控中…": "Monitoring…", "监控已停止": "Monitoring stopped",
    "监控进行中": "Monitoring in progress",
    "← 在左侧选择要监控的进程": "← Select a process on the left",
    "进程 (带网络连接)": "Processes (with connections)",
    "远程地址": "Remote", "下行": "Down", "上行": "Up",
    "累计接收": "Total in", "累计发送": "Total out",
    "域名 (DNS 缓存反查)": "Domain (from DNS cache)",
    "加入候选 IP": "Add to candidates", "填入目标地址": "Fill target",
    "对这些 IP 测连通性": "Probe these IPs", "绑定反查域名到该 IP": "Bind domain to this IP",
    "选中连接后操作 · 找到慢连接就换 IP": "Select a connection · swap the slow IP",
    "管理员模式下可读取每个连接的实时收发速度 · 非管理员只能看连接列表":
        "Admin mode reads per-connection speed · Standard user sees the list only",
    "读不到实时速度 · 请点右上角『以管理员重启』后再监控":
        "Cannot read speed · click [Restart as admin] at top right",
    "请先在左侧列表选择进程 (点『刷新进程』)":
        "Select a process on the left (click [Refresh])",
    "请先选中连接": "Select a connection first", "请选中一条连接": "Select one connection",
    "可在『绑定管理』页手动填写域名": "You can enter the domain manually in the Hosts tab",
    "点『测连通性』或『开始测速』即可开始": "Click [Probe] or [Start test] to begin",
    "扫描有网络连接的进程 …": "Scanning processes with connections …",
    "是否以管理员身份重启?": "Restart as administrator?",

    # HTTP / TLS
    "请求地址": "Request URL", "发送请求": "Send", "尚未发送": "Not sent yet",
    "响应头": "Response headers", "TLS 证书": "TLS certificate",
    "响应体预览 (前 2 KB)": "Body preview (first 2 KB)",
    "请求中 …": "Requesting …",
    "(非 HTTPS 或未取得证书)": "(not HTTPS, or no certificate)",

    # 端口探测
    "支持 80,443,8000-8100 写法 · 并发 TCP 连接探测":
        "Supports 80,443,8000-8100 · concurrent TCP probe",
    "常见服务": "Service", "请填写主机和端口": "Please enter host and ports",
    "端口太多, 建议不超过 2000 个": "Too many ports, keep it under 2000",

    # DNS
    "当前网卡 DNS": "Interface DNS", "恢复自动获取": "Reset to DHCP",
    "公共 DNS 测速": "Public DNS benchmark", "测试域名": "Test domain",
    "开始测试": "Start", "DNS 服务": "DNS", "解析耗时": "Latency",
    "结果数": "Records", "解析结果": "Resolved IPs",
    "设为系统 DNS (选中项)": "Set as system DNS (selected)",
    "设为系统 DNS (最优项)": "Set as system DNS (fastest)",
    "修改 DNS 会立即改变本机解析结果, 可随时点『恢复自动获取』":
        "Changing DNS takes effect immediately. Use [Reset to DHCP] to undo.",
    "自动获取 (DHCP) / 未配置": "DHCP / not configured",
    "未读取到 (需管理员)": "Unavailable (needs admin)",
    "请填写测试域名": "Please enter a test domain", "无结果": "No result",
    "正常": "OK", "请先选择网卡": "Select an interface first",
    "请先选中一行 DNS": "Select a DNS row first", "请先测试 DNS": "Run the DNS test first",
    "请先在『节点优选』页测速": "Run a speed test in the Nodes tab first",

    # 绑定管理
    "当前 hosts 托管条目": "Managed hosts entries", "绑定规则": "Binding rules",
    "每行一条:  域名  IP      # 支持注释": "One per line:  domain  IP   # comment",
    "应用规则": "Apply rules", "从测速结果填入": "Fill from best",
    "清空规则": "Clear rules", "移除选中域名": "Remove selected",
    "恢复全部 hosts": "Restore all hosts",
    "写入前自动备份 hosts.bak_时间戳": "Auto-backup to hosts.bak_timestamp before writing",
    "请在列表中选中一行": "Select a row in the list",

    # 日志 / 其他
    "hosts 托管: ": "hosts managed: ", "hosts 无托管条目": "hosts: no managed entries",
    "进程监控: 非管理员, 只能看连接列表 (无速度) · 点『以管理员重启』解锁":
        "Monitor: standard user, list only (no speed) · use [Restart as admin]",
    "进程监控: 管理员已就绪 (当前无 ESTAB 连接可自检)":
        "Monitor: admin ready (no ESTAB connection to self-check)",
    "进程监控: ESTATS 可用, 能读取每连接实时速度":
        "Monitor: ESTATS available, per-connection speed enabled",

    "在 DNS 缓存里没有对应域名\n可在『绑定管理』页手动填写域名":
        "not found in DNS cache\nYou can enter the domain manually in the Hosts tab",
    "读取每个连接的实时收发速度需要管理员权限。\n不提权也能看到连接列表、远程 IP 和反查域名, 但没有速度数据。\n\n是否以管理员身份重启?":
        "Reading per-connection speed requires administrator rights.\n"
        "Without elevation you still see connections and resolved domains, but no speed.\n\n"
        "Restart as administrator?",

    # 设置
    "个": "items",
    "Language · 界面语言": "Language",
    "Python 3.10+ / tkinter / 单文件零依赖": "Python 3.10+ / tkinter / single file, no deps",
    "关于": "About",
    "域名 {h}   端口 {p}   路径长度 {n}": "Domain {h}   Port {p}   Path len {n}",
    "语言 / Language": "Language / 语言", "跟随系统": "Follow system",
    "应用并重启界面": "Apply and reload UI",
    "语言已切换, 界面即将重载 …": "Language switched, reloading UI …",
    "关于": "About", "版本": "Version",
}

_LANG = "zh"


def detect_lang():
    """按 Windows 界面语言判断: 中文环境用 zh, 其它用 en"""
    try:
        langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        primary = langid & 0x3FF
        if primary == 0x04:      # LANG_CHINESE
            return "zh"
        return "en"
    except Exception:
        return "zh"


def T(text):
    """英文环境查表, 中文原样返回; 缺词条时回退中文。"""
    if _LANG == "en":
        return STRINGS_EN.get(text, text)
    return text

APP_NAME = "CDN Node Picker"
APP_VER = "2.1.0"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

CONFIG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "CDNNodePicker"
CONFIG_FILE = CONFIG_DIR / "config.json"

HOSTS_PATH = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"
HOSTS_BEGIN = "# >>> CDNNodePicker managed begin"
HOSTS_END = "# <<< CDNNodePicker managed end"

DEFAULT_URL = (
    "https://syncstation.manjuu.com/azurpromilia/launcher/c000/"
    "20261124220849_kehudsjwjewqwgog/"
    "AzurPromilia_manjuu_installer_1.0.2.2_35_SC000_202611242140.exe"
)

DEFAULT_IPS = """\
125.88.187.150
183.60.163.14
183.61.169.129
61.160.238.205
39.136.116.201
39.135.62.83
39.135.60.80"""

PUBLIC_DNS = [
    ("腾讯 DNSPod", "119.29.29.29"),
    ("百度 DNS", "180.76.76.76"),
    ("阿里 AliDNS", "223.5.5.5"),
    ("114 DNS", "114.114.114.114"),
    ("CNNIC sDNS", "1.2.4.8"),
    ("Google", "8.8.8.8"),
    ("Cloudflare", "1.1.1.1"),
    ("Quad9", "9.9.9.9"),
]

DOH_ENDPOINTS = [
    ("阿里 DoH", "https://dns.alidns.com/resolve"),
    ("DNSPod DoH", "https://doh.pub/dns-query"),
]

TEST_SITES = [
    ("YouTube", "https://www.youtube.com/"),
    ("Google", "https://www.google.com/"),
    ("GitHub", "https://github.com/"),
    ("X / Twitter", "https://x.com/"),
    ("Telegram", "https://telegram.org/"),
    ("Wikipedia", "https://www.wikipedia.org/"),
    ("OpenAI", "https://chat.openai.com/"),
    ("Discord", "https://discord.com/"),
    ("Steam", "https://store.steampowered.com/"),
    ("Cloudflare", "https://1.1.1.1/"),
    ("Bilibili", "https://www.bilibili.com/"),
    ("百度", "https://www.baidu.com/"),
]

PORT_SERVICES = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 80: "HTTP",
    110: "POP3", 135: "RPC", 139: "NetBIOS", 143: "IMAP", 443: "HTTPS",
    445: "SMB", 1433: "MSSQL", 1521: "Oracle", 3306: "MySQL", 3389: "RDP",
    5432: "PostgreSQL", 6379: "Redis", 8080: "HTTP-Alt", 8443: "HTTPS-Alt",
    9200: "Elasticsearch", 27017: "MongoDB",
}

CARRIER_HINTS = [
    ("中国移动", ("39.", "111.", "120.", "211.136", "211.137", "211.138", "211.139",
                  "221.130", "221.176", "125.88", "183.6")),
    ("中国联通", ("60.", "61.135", "61.240", "112.80", "119.248", "123.125",
                  "202.99", "210.21", "221.192")),
    ("中国电信", ("1.180", "1.181", "1.182", "1.183", "14.16", "14.17", "14.18",
                  "14.19", "27.8", "36.32", "58.60", "59.32", "61.140", "113.64",
                  "116.16", "121.32", "183.60", "183.61", "202.96")),
]


# ============================================================================
# 基础工具
# ============================================================================

def guess_carrier(ip):
    for name, prefixes in CARRIER_HINTS:
        for p in prefixes:
            if ip.startswith(p):
                return name
    return ""


def ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
    except Exception:
        pass
    return ctx


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """TCP 连指定 IP, TLS SNI 与 Host 头仍用域名。记录 TCP / TLS 分段耗时。"""

    def __init__(self, host, ip, port=443, timeout=10.0, context=None):
        super().__init__(host, port, timeout=timeout, context=context)
        self._ip = ip
        self.tcp_ms = 0.0
        self.tls_ms = 0.0

    def connect(self):
        t0 = time.perf_counter()
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.tcp_ms = (time.perf_counter() - t0) * 1000.0
        if self._context is None:
            self._context = ssl_context()
        t1 = time.perf_counter()
        self.sock = self._context.wrap_socket(self.sock, server_hostname=self.host)
        self.tls_ms = (time.perf_counter() - t1) * 1000.0


def split_url(url):
    u = urllib.parse.urlsplit((url or "").strip())
    if u.scheme not in ("http", "https"):
        raise ValueError("只支持 http/https 链接")
    if not u.hostname:
        raise ValueError("链接缺少域名")
    host = u.hostname
    path = u.path or "/"
    if u.query:
        path += "?" + u.query
    port = u.port or (443 if u.scheme == "https" else 80)
    return u.scheme, host, port, path


def resolve_ips(host):
    seen, out = set(), []
    try:
        infos = socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)
    except Exception as exc:
        return [], str(exc)
    for item in infos:
        ip = item[4][0]
        if ip not in seen:
            seen.add(ip)
            out.append(ip)
    return out, ""


def parse_ip_lines(text):
    seen, out = set(), []
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        for token in re.split(r"[\s,;]+", line):
            token = token.strip()
            if not token:
                continue
            if re.fullmatch(r"(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})", token):
                if all(0 <= int(x) <= 255 for x in token.split(".")):
                    if token not in seen:
                        seen.add(token)
                        out.append(token)
    return out


def fmt_speed(bps):
    if bps <= 0:
        return "0 B/s"
    if bps >= 1024 * 1024:
        return f"{bps / 1024 / 1024:.2f} MB/s"
    if bps >= 1024:
        return f"{bps / 1024:.0f} KB/s"
    return f"{bps:.0f} B/s"


def fmt_size(n):
    if n >= 1024 ** 3:
        return f"{n / 1024 ** 3:.2f} GB"
    if n >= 1024 ** 2:
        return f"{n / 1024 ** 2:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"


# ============================================================================
# DNS 客户端 (UDP 53 原始报文 + DoH)
# ============================================================================

def _skip_dns_name(data, off):
    while off < len(data):
        length = data[off]
        if length == 0:
            return off + 1
        if length & 0xC0 == 0xC0:
            return off + 2
        off += length + 1
    return off


def dns_query_a(server, name, timeout=3.0):
    """向指定 DNS 服务器查询 A 记录, 返回 (ips, rtt_ms)。"""
    tid = random.randint(0, 0xFFFF)
    header = struct.pack(">HHHHHH", tid, 0x0100, 1, 0, 0, 0)
    qname = b""
    for part in name.rstrip(".").split("."):
        encoded = part.encode("idna") if part else b""
        qname += bytes([len(encoded)]) + encoded
    qname += b"\x00"
    packet = header + qname + struct.pack(">HH", 1, 1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        t0 = time.perf_counter()
        sock.sendto(packet, (server, 53))
        data, _ = sock.recvfrom(4096)
        rtt = (time.perf_counter() - t0) * 1000.0
    finally:
        sock.close()

    if len(data) < 12:
        return [], rtt
    _, flags, qd, an, _, _ = struct.unpack(">HHHHHH", data[:12])
    if flags & 0x000F:
        return [], rtt

    off = 12
    for _ in range(qd):
        off = _skip_dns_name(data, off)
        off += 4
    ips = []
    for _ in range(an):
        if off >= len(data):
            break
        off = _skip_dns_name(data, off)
        if off + 10 > len(data):
            break
        rtype, rclass, ttl, rdlen = struct.unpack(">HHIH", data[off:off + 10])
        off += 10
        rdata = data[off:off + rdlen]
        off += rdlen
        if rtype == 1 and rdlen == 4:
            ips.append(".".join(str(b) for b in rdata))
    return ips, rtt


def doh_query_a(endpoint, name, timeout=6.0):
    """DoH (JSON API) 查询, 绕过本地 DNS 污染。"""
    url = f"{endpoint}?name={urllib.parse.quote(name)}&type=A"
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl_context()),
    )
    req = urllib.request.Request(url, headers={"Accept": "application/dns-json", "User-Agent": UA})
    t0 = time.perf_counter()
    with opener.open(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", "ignore"))
    rtt = (time.perf_counter() - t0) * 1000.0
    ips = [a.get("data") for a in payload.get("Answer", []) if a.get("type") == 1]
    return [ip for ip in ips if ip], rtt


def multi_source_resolve(host, timeout=4.0, use_doh=True):
    """多源解析: 公共 DNS + DoH, 聚合去重。返回 (all_ips, detail_rows)"""
    detail, all_ips, seen = [], [], set()

    def add(ips):
        for ip in ips:
            if ip not in seen:
                seen.add(ip)
                all_ips.append(ip)

    def task(item):
        label, server = item
        try:
            ips, rtt = dns_query_a(server, host, timeout=timeout)
            return (f"{label} {server}", ips, rtt, bool(ips), "" if ips else "无结果")
        except socket.timeout:
            return (f"{label} {server}", [], 0.0, False, "超时")
        except Exception as exc:
            return (f"{label} {server}", [], 0.0, False, exc.__class__.__name__)

    with ThreadPoolExecutor(max_workers=8) as pool:
        for row in pool.map(task, PUBLIC_DNS):
            detail.append(row)
            add(row[1])

    if use_doh:
        def doh_task(item):
            label, endpoint = item
            try:
                ips, rtt = doh_query_a(endpoint, host)
                return (f"{label}", ips, rtt, bool(ips), "" if ips else "无结果")
            except Exception as exc:
                return (f"{label}", [], 0.0, False, exc.__class__.__name__)

        with ThreadPoolExecutor(max_workers=4) as pool:
            for row in pool.map(doh_task, DOH_ENDPOINTS):
                detail.append(row)
                add(row[1])

    return all_ips, detail


# ============================================================================
# 节点测速
# ============================================================================

def measure_node(host, path, ip, limit_mb=8.0, timeout=8.0, probe_only=False):
    """
    对单个节点发起一次真实请求, 同时得到:
      - 连通性: TCP 握手 / TLS 握手 / TTFB / HTTP 状态码
      - 传输性能: 下载速度
    probe_only=True 时只拉极少量数据, 用于快速探测连通性。
    """
    limit = max(1024, int(limit_mb * 1024 * 1024))
    result = {"ip": ip, "ok": False, "speed": 0.0, "bytes": 0,
              "latency": 0.0, "elapsed": 0.0, "error": "",
              "tcp_ms": 0.0, "tls_ms": 0.0, "ttfb_ms": 0.0,
              "code": 0, "reachable": False, "redirect": False}
    conn = None
    try:
        conn = PinnedHTTPSConnection(host, ip, timeout=timeout, context=ssl_context())
        conn.connect()
        result["tcp_ms"] = conn.tcp_ms
        result["tls_ms"] = conn.tls_ms

        conn.putrequest("GET", path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", host)
        conn.putheader("Range", f"bytes=0-{limit - 1}")
        conn.putheader("User-Agent", UA)
        conn.putheader("Accept", "*/*")
        conn.putheader("Accept-Encoding", "identity")
        conn.putheader("Connection", "close")

        t_req = time.perf_counter()
        conn.endheaders()
        resp = conn.getresponse()
        result["ttfb_ms"] = (time.perf_counter() - t_req) * 1000.0
        result["code"] = resp.status
        result["latency"] = result["tcp_ms"] + result["tls_ms"] + result["ttfb_ms"]
        result["reachable"] = 200 <= resp.status < 500

        if resp.status not in (200, 206):
            if 300 <= resp.status < 400:
                result["redirect"] = True
                result["ok"] = True
                return result
            result["error"] = f"HTTP {resp.status}"
            return result

        if probe_only:
            result["ok"] = True
            return result

        total = 0
        t0 = time.perf_counter()
        deadline = t0 + timeout
        while total < limit:
            if time.perf_counter() > deadline:
                break
            chunk = resp.read(262144)
            if not chunk:
                break
            total += len(chunk)
        elapsed = time.perf_counter() - t0
        result["bytes"] = total
        result["elapsed"] = elapsed
        if elapsed <= 0:
            result["error"] = "计时异常"
            return result
        if total >= limit and elapsed < 0.25:
            elapsed = 0.25
        result["speed"] = total / elapsed
        result["ok"] = total > 0
        if total == 0:
            result["error"] = "无数据返回"
    except socket.timeout:
        result["error"] = "超时"
    except ConnectionRefusedError:
        result["error"] = "连接被拒绝"
    except socket.gaierror as exc:
        result["error"] = f"解析失败 {exc}"
    except ssl.SSLError as exc:
        result["error"] = "TLS 握手失败"
    except Exception as exc:
        result["error"] = f"{exc.__class__.__name__}: {exc}"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return result


def probe_size(host, path, ip, timeout=12.0):
    conn = None
    try:
        conn = PinnedHTTPSConnection(host, ip, timeout=timeout, context=ssl_context())
        conn.putrequest("GET", path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", host)
        conn.putheader("Range", "bytes=0-0")
        conn.putheader("User-Agent", UA)
        conn.putheader("Accept-Encoding", "identity")
        conn.putheader("Connection", "close")
        conn.endheaders()
        resp = conn.getresponse()
        cr = resp.getheader("Content-Range") or ""
        m = re.search(r"/(\d+)", cr)
        if m:
            return int(m.group(1))
        cl = resp.getheader("Content-Length")
        if cl and cl.isdigit() and resp.status == 200:
            return int(cl)
        return 0
    except Exception:
        return 0
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


# ============================================================================
# 多线程分段下载
# ============================================================================

class SegmentDownloader:
    def __init__(self, url, ip, out_path, threads=16):
        self.url = url
        self.ip = ip
        self.out_path = Path(out_path)
        self.threads = max(1, int(threads))
        self.total = 0
        self.done = 0
        self.lock = threading.Lock()
        self.stop_flag = threading.Event()
        self.errors = []
        self.started = 0.0

    def _open(self, host, path, start, end):
        conn = PinnedHTTPSConnection(host, self.ip, timeout=30.0, context=ssl_context())
        conn.putrequest("GET", path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", host)
        conn.putheader("Range", f"bytes={start}-{end}")
        conn.putheader("User-Agent", UA)
        conn.putheader("Accept-Encoding", "identity")
        conn.putheader("Connection", "close")
        conn.endheaders()
        resp = conn.getresponse()
        if resp.status not in (200, 206):
            conn.close()
            raise IOError(f"HTTP {resp.status}")
        return conn, resp

    def _worker(self, host, path, start, end):
        if self.stop_flag.is_set():
            return
        fh = conn = None
        try:
            fh = open(self.out_path, "r+b")
            conn, resp = self._open(host, path, start, end)
            pos = start
            while pos <= end:
                if self.stop_flag.is_set():
                    break
                data = resp.read(min(262144, end - pos + 1))
                if not data:
                    break
                fh.seek(pos)
                fh.write(data)
                pos += len(data)
                with self.lock:
                    self.done += len(data)
        except Exception as exc:
            with self.lock:
                self.errors.append(f"{start}-{end}: {exc.__class__.__name__} {exc}")
        finally:
            for obj in (conn, fh):
                if obj is not None:
                    try:
                        obj.close()
                    except Exception:
                        pass

    def run(self, progress=None):
        scheme, host, port, path = split_url(self.url)
        self.total = probe_size(host, path, self.ip)
        if self.total <= 0:
            raise RuntimeError("无法获取文件大小, 该节点可能不可用")

        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.out_path, "wb") as f:
            f.truncate(self.total)

        n = self.threads
        base = self.total // n
        ranges = []
        for i in range(n):
            start = i * base
            end = self.total - 1 if i == n - 1 else (start + base - 1)
            ranges.append((start, end))

        self.started = time.perf_counter()
        self.done = 0
        self.errors.clear()
        self.stop_flag.clear()

        threads = []
        for start, end in ranges:
            t = threading.Thread(target=self._worker, args=(host, path, start, end), daemon=True)
            t.start()
            threads.append(t)

        while any(t.is_alive() for t in threads):
            if progress is not None:
                elapsed = max(time.perf_counter() - self.started, 0.001)
                with self.lock:
                    done = self.done
                progress(done, self.total, done / elapsed)
            time.sleep(0.2)

        for t in threads:
            t.join(timeout=1.0)

        if progress is not None:
            elapsed = max(time.perf_counter() - self.started, 0.001)
            with self.lock:
                done = self.done
            progress(done, self.total, done / elapsed)

        if self.done < self.total:
            raise RuntimeError(
                f"下载不完整: {fmt_size(self.done)} / {fmt_size(self.total)}"
                + (f"\n{' ; '.join(self.errors[:3])}" if self.errors else "")
            )
        return self.done

    def cancel(self):
        self.stop_flag.set()


# ============================================================================
# hosts 管理
# ============================================================================

def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate():
    if is_admin():
        return True
    try:
        script = os.path.abspath(sys.argv[0])
        params = " ".join(f'"{a}"' for a in sys.argv[1:])
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{script}" {params}', None, 1)
        return ret > 32
    except Exception:
        return False


def read_hosts():
    try:
        with open(HOSTS_PATH, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception:
        return ""


def strip_managed_block(text):
    out, skip = [], False
    for line in text.splitlines():
        s = line.strip()
        if s == HOSTS_BEGIN:
            skip = True
            continue
        if s == HOSTS_END:
            skip = False
            continue
        if skip:
            continue
        out.append(line)
    return "\n".join(out).rstrip("\n") + "\n"


def backup_hosts():
    try:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        bak = HOSTS_PATH.with_name(f"hosts.bak_{stamp}")
        with open(HOSTS_PATH, "rb") as src, open(bak, "wb") as dst:
            dst.write(src.read())
        return str(bak)
    except Exception:
        return ""


def read_managed_entries():
    text = read_hosts()
    out, inside = [], False
    for line in text.splitlines():
        s = line.strip()
        if s == HOSTS_BEGIN:
            inside = True
            continue
        if s == HOSTS_END:
            inside = False
            continue
        if inside and s and not s.startswith("#"):
            parts = s.split()
            if len(parts) >= 2:
                out.append((parts[0], parts[1]))
    return out


def apply_hosts(entries):
    """entries: [(host, ip)]  机器级绑定, 同域名覆盖, 其他条目保留。"""
    if not is_admin():
        return False, "需要管理员权限"
    try:
        merged = {}
        for ip, host in read_managed_entries():
            merged[host.lower()] = (ip, host)
        for host, ip in entries:
            host = (host or "").strip().lower()
            ip = (ip or "").strip()
            if host and ip:
                merged[host] = (ip, host)
        if not merged:
            return False, "没有可绑定的条目"

        cleaned = strip_managed_block(read_hosts())
        lines = [HOSTS_BEGIN]
        for ip, host in merged.values():
            lines.append(f"{ip}\t{host}")
        lines.append(HOSTS_END)

        bak = backup_hosts()
        with open(HOSTS_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(cleaned + "\n" + "\n".join(lines) + "\n")
        flush_dns()

        detail = "\n".join(f"  {host}  ->  {ip}" for ip, host in merged.values())
        msg = f"已写入 hosts (机器级, 共 {len(merged)} 个域名):\n{detail}"
        if bak:
            msg += f"\n备份: {bak}"
        return True, msg
    except PermissionError:
        return False, "写入 hosts 被拒绝, 请以管理员身份运行"
    except Exception as exc:
        return False, f"写入失败: {exc}"


def remove_hosts_entries(hosts):
    if not is_admin():
        return False, "需要管理员权限"
    try:
        keep = []
        target = {h.lower() for h in hosts}
        for ip, host in read_managed_entries():
            if host.lower() not in target:
                keep.append((ip, host))
        cleaned = strip_managed_block(read_hosts())
        block = ""
        if keep:
            block = "\n" + HOSTS_BEGIN + "\n" + "\n".join(f"{ip}\t{h}" for ip, h in keep) + "\n" + HOSTS_END + "\n"
        with open(HOSTS_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(cleaned + block)
        flush_dns()
        return True, f"已移除 {len(hosts)} 个域名绑定, 剩余 {len(keep)} 条"
    except Exception as exc:
        return False, f"移除失败: {exc}"


def restore_hosts():
    if not is_admin():
        return False, "需要管理员权限"
    try:
        original = read_hosts()
        if HOSTS_BEGIN not in original:
            return True, "hosts 中没有托管条目, 无需恢复"
        cleaned = strip_managed_block(original)
        with open(HOSTS_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(cleaned)
        flush_dns()
        return True, "已移除全部 CDN Node Picker 托管条目"
    except Exception as exc:
        return False, f"恢复失败: {exc}"


def flush_dns():
    try:
        ctypes.windll.iphlpapi.DnsFlushResolverCache()
    except Exception:
        pass


# ============================================================================
# 进程网络监控 (GetExtendedTcpTable + TCP ESTATS)
# ============================================================================

AF_INET = 2
TCP_TABLE_OWNER_PID_ALL = 5
TCP_ESTATS_DATA = 1
NO_ERROR = 0

TCP_STATES = {
    1: "ESTAB", 2: "SYN_SENT", 3: "SYN_RECV", 4: "FIN_WAIT1", 5: "FIN_WAIT2",
    6: "TIME_WAIT", 7: "CLOSE", 8: "CLOSE_WAIT", 9: "LAST_ACK", 10: "LISTEN",
    11: "CLOSING", 12: "DELETE_TCB",
}


class MIB_TCPROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
        ("dwOwningPid", wintypes.DWORD),
    ]


class MIB_TCPROW(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
    ]


class TCP_ESTATS_DATA_ROD_v0(ctypes.Structure):
    _fields_ = [
        ("DataBytesOut", ctypes.c_ulonglong),
        ("DataSegsOut", ctypes.c_ulonglong),
        ("DataBytesIn", ctypes.c_ulonglong),
        ("DataSegsIn", ctypes.c_ulonglong),
        ("SegsOut", ctypes.c_ulonglong),
        ("SegsIn", ctypes.c_ulonglong),
        ("SoftErrors", wintypes.ULONG),
        ("SoftErrorReason", wintypes.ULONG),
        ("SndUna", wintypes.ULONG),
        ("SndNxt", wintypes.ULONG),
        ("SndMax", wintypes.ULONG),
        ("ThruBytesAcked", ctypes.c_ulonglong),
        ("RcvNxt", wintypes.ULONG),
        ("ThruBytesReceived", ctypes.c_ulonglong),
    ]


_iphlpapi = ctypes.WinDLL("iphlpapi.dll")
_kernel32 = ctypes.WinDLL("kernel32.dll")


def _ip_str(dw):
    try:
        return socket.inet_ntoa(struct.pack("<L", dw))
    except Exception:
        return "0.0.0.0"


def _port_num(dw):
    return socket.ntohs(dw & 0xFFFF)


def list_tcp_connections(pid=None):
    """返回当前所有 TCP 连接 (可按 PID 过滤)。"""
    size = wintypes.DWORD(0)
    _iphlpapi.GetExtendedTcpTable(None, ctypes.byref(size), False, AF_INET,
                                  TCP_TABLE_OWNER_PID_ALL, 0)
    if size.value <= 4:
        return []
    buf = ctypes.create_string_buffer(size.value)
    ret = _iphlpapi.GetExtendedTcpTable(buf, ctypes.byref(size), False, AF_INET,
                                        TCP_TABLE_OWNER_PID_ALL, 0)
    if ret != NO_ERROR:
        return []
    count = ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD)).contents.value
    if count == 0:
        return []
    item_size = ctypes.sizeof(MIB_TCPROW_OWNER_PID)
    arr = (MIB_TCPROW_OWNER_PID * count).from_buffer_copy(buf[4:4 + count * item_size])
    out = []
    for r in arr:
        if pid is not None and r.dwOwningPid != pid:
            continue
        out.append({
            "state": r.dwState,
            "state_name": TCP_STATES.get(r.dwState, str(r.dwState)),
            "lip": _ip_str(r.dwLocalAddr), "lport": _port_num(r.dwLocalPort),
            "rip": _ip_str(r.dwRemoteAddr), "rport": _port_num(r.dwRemotePort),
            "pid": r.dwOwningPid,
            "row": MIB_TCPROW(r.dwState, r.dwLocalAddr, r.dwLocalPort,
                              r.dwRemoteAddr, r.dwRemotePort),
        })
    return out


def enable_conn_estats(row):
    """启用该连接的字节统计。需要管理员权限。返回 0 表示成功。"""
    rw = (ctypes.c_ubyte * 1)(1)
    try:
        return _iphlpapi.SetPerTcpConnectionEStats(ctypes.byref(row),
                                                   TCP_ESTATS_DATA, rw, 0, 1, 0)
    except Exception:
        return -1


def read_conn_estats(row):
    """返回 (bytes_in, bytes_out), 失败返回 None。"""
    rod = TCP_ESTATS_DATA_ROD_v0()
    try:
        ret = _iphlpapi.GetPerTcpConnectionEStats(
            ctypes.byref(row), TCP_ESTATS_DATA,
            None, 0, 0, None, 0, 0,
            ctypes.byref(rod), 0, ctypes.sizeof(rod))
    except Exception:
        return None
    if ret != NO_ERROR:
        return None
    return (rod.DataBytesIn, rod.DataBytesOut)


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


def get_process_io(pid):
    """返回 (read_bytes, write_bytes), 含网络与磁盘。"""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None
    try:
        c = IO_COUNTERS()
        if _kernel32.GetProcessIoCounters(h, ctypes.byref(c)):
            return (c.ReadTransferCount, c.WriteTransferCount)
        return None
    finally:
        _kernel32.CloseHandle(h)


def get_process_path(pid):
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if _kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
        return ""
    finally:
        _kernel32.CloseHandle(h)


def get_process_name(pid):
    return os.path.basename(get_process_path(pid)) or ""


_version_dll = ctypes.WinDLL("version.dll")
_shell32 = ctypes.WinDLL("shell32.dll")
_user32 = ctypes.WinDLL("user32.dll")
_gdi32 = ctypes.WinDLL("gdi32.dll")


def get_file_description(exe_path):
    """读 exe 版本信息里的『文件说明』, 就是任务管理器显示的那个名字。"""
    try:
        size = _version_dll.GetFileVersionInfoSizeW(exe_path, None)
        if not size:
            return ""
        buf = ctypes.create_string_buffer(size)
        if not _version_dll.GetFileVersionInfoW(exe_path, 0, size, buf):
            return ""
        ptr = ctypes.c_void_p()
        ln = wintypes.UINT()
        if not _version_dll.VerQueryValueW(buf, "\\VarFileInfo\\Translation",
                                           ctypes.byref(ptr), ctypes.byref(ln)):
            return ""
        if not ptr.value or ln.value < 4:
            return ""
        words = ctypes.cast(ptr, ctypes.POINTER(wintypes.WORD))
        lang, cp = words[0], words[1]
        sub = f"\\StringFileInfo\\{lang:04x}{cp:04x}\\FileDescription"
        if _version_dll.VerQueryValueW(buf, sub, ctypes.byref(ptr), ctypes.byref(ln)):
            if ptr.value and ln.value:
                return ctypes.wstring_at(ptr.value).strip()
    except Exception:
        pass
    return ""


def get_window_title(pid):
    titles = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        p = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and _user32.IsWindowVisible(hwnd):
            ln = _user32.GetWindowTextLengthW(hwnd)
            if ln > 0:
                b = ctypes.create_unicode_buffer(ln + 1)
                _user32.GetWindowTextW(hwnd, b, ln + 1)
                t = b.value.strip()
                if t:
                    titles.append(t)
        return True

    try:
        _user32.EnumWindows(WNDENUMPROC(cb), 0)
    except Exception:
        pass
    return titles[0] if titles else ""


class _ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD),
                ("yHotspot", wintypes.DWORD), ("hbmMask", wintypes.HBITMAP),
                ("hbmColor", wintypes.HBITMAP)]


class _SHFILEINFOW(ctypes.Structure):
    _fields_ = [("hIcon", wintypes.HICON), ("iIcon", ctypes.c_int),
                ("dwAttributes", wintypes.DWORD),
                ("szDisplayName", ctypes.c_wchar * 260),
                ("szTypeName", ctypes.c_wchar * 80)]


class _BITMAP(ctypes.Structure):
    _fields_ = [("bmType", wintypes.LONG), ("bmWidth", wintypes.LONG),
                ("bmHeight", wintypes.LONG), ("bmWidthBytes", wintypes.LONG),
                ("bmPlanes", wintypes.WORD), ("bmBitsPixel", wintypes.WORD),
                ("bmBits", ctypes.c_void_p)]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def _hicon_to_image(hicon):
    if not _HAS_PIL:
        return None
    ii = _ICONINFO()
    if not _user32.GetIconInfo(hicon, ctypes.byref(ii)):
        return None
    try:
        bm = _BITMAP()
        src = ii.hbmColor or ii.hbmMask
        if not src:
            return None
        _gdi32.GetObjectW(src, ctypes.sizeof(_BITMAP), ctypes.byref(bm))
        w, h = bm.bmWidth, bm.bmHeight
        if w <= 0 or h <= 0:
            return None
        hdc = _user32.GetDC(None)
        try:
            bmi = _BITMAPINFOHEADER()
            bmi.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
            bmi.biWidth = w
            bmi.biHeight = -h
            bmi.biPlanes = 1
            bmi.biBitCount = 32
            buf = ctypes.create_string_buffer(w * h * 4)
            _gdi32.GetDIBits(hdc, src, 0, h, buf, ctypes.byref(bmi), 0)
        finally:
            _user32.ReleaseDC(None, hdc)
        return Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).copy()
    except Exception:
        return None
    finally:
        if ii.hbmColor:
            _gdi32.DeleteObject(ii.hbmColor)
        if ii.hbmMask:
            _gdi32.DeleteObject(ii.hbmMask)


def get_file_icon_image(exe_path, size=20):
    """提取 exe 图标, 返回指定尺寸的 PIL Image 或 None。
    统一取 32x32 大图标再缩放: 小图标可能是单色掩码, GetDIBits 读不出颜色。"""
    if not _HAS_PIL:
        return None
    try:
        img = None
        for _ in range(2):
            info = _SHFILEINFOW()
            if _shell32.SHGetFileInfoW(exe_path, 0, ctypes.byref(info),
                                       ctypes.sizeof(info), 0x100) and info.hIcon:
                try:
                    img = _hicon_to_image(info.hIcon)
                finally:
                    _user32.DestroyIcon(info.hIcon)
                if img is not None:
                    break
            time.sleep(0.02)
        if img is None:
            return None
        if size and img.size != (size, size):
            img = img.resize((size, size), Image.LANCZOS)
        return img
    except Exception:
        return None


def _setup_winapi():
    """64 位下必须声明签名, 否则句柄/指针会被截断成 32 位。"""
    try:
        _kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        _kernel32.OpenProcess.restype = wintypes.HANDLE
        _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        _kernel32.CloseHandle.restype = wintypes.BOOL
        _kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD)]
        _kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        _kernel32.GetProcessIoCounters.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        _kernel32.GetProcessIoCounters.restype = wintypes.BOOL

        _shell32.SHGetFileInfoW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(_SHFILEINFOW),
            wintypes.UINT, wintypes.UINT]
        _shell32.SHGetFileInfoW.restype = ctypes.c_size_t

        _user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(_ICONINFO)]
        _user32.GetIconInfo.restype = wintypes.BOOL
        _user32.DestroyIcon.argtypes = [wintypes.HICON]
        _user32.DestroyIcon.restype = wintypes.BOOL
        _user32.GetDC.argtypes = [wintypes.HWND]
        _user32.GetDC.restype = wintypes.HDC
        _user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        _user32.ReleaseDC.restype = ctypes.c_int

        _gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
        _gdi32.GetObjectW.restype = ctypes.c_int
        _gdi32.GetDIBits.argtypes = [
            wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
            ctypes.c_void_p, ctypes.POINTER(_BITMAPINFOHEADER), wintypes.UINT]
        _gdi32.GetDIBits.restype = ctypes.c_int
        _gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
        _gdi32.DeleteObject.restype = wintypes.BOOL
    except Exception:
        pass


_setup_winapi()


def list_network_processes():
    """返回进程字典列表, 只包含有 TCP 连接的进程。"""
    counts = {}
    for c in list_tcp_connections():
        pid = c["pid"]
        if pid in (0, 4):
            continue
        counts[pid] = counts.get(pid, 0) + 1

    out = []
    for pid, n in counts.items():
        path = get_process_path(pid)
        if not path:
            continue
        exe = os.path.basename(path)
        desc = get_file_description(path)
        title = "" if desc else get_window_title(pid)
        display = desc or title or exe
        out.append({
            "pid": pid, "exe": exe, "path": path,
            "desc": desc, "title": title,
            "display": display, "conns": n,
            "icon": get_file_icon_image(path, 20),
        })
    out.sort(key=lambda x: (-x["conns"], x["display"].lower()))
    return out


def load_dns_cache():
    """解析 ipconfig /displaydns, 返回 {ip: [domain, ...]} (含 CNAME 源域名)"""
    text = _run(["ipconfig", "/displaydns"])
    records, current = [], None

    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"(?:记录名称|Record Name)\s*[.\s]*:\s*(\S+)", s)
        if m:
            current = m.group(1)
            continue
        if not current:
            continue

        m_a = re.match(r"A\s*\(主机\)\s*记录\s*[.\s]*:\s*(\d{1,3}(?:\.\d{1,3}){3})", s)
        if not m_a:
            m_a = re.match(r"A\s*\(Host\)\s*Record\s*[.\s]*:\s*(\d{1,3}(?:\.\d{1,3}){3})", s)
        if m_a:
            records.append((current, 1, m_a.group(1)))
            continue

        m_c = re.match(r"CNAME\s*记录\s*[.\s]*:\s*(\S+)", s)
        if not m_c:
            m_c = re.match(r"CNAME\s*Record\s*[.\s]*:\s*(\S+)", s)
        if m_c:
            records.append((current, 5, m_c.group(1)))

    cname_src = {}
    for name, typ, data in records:
        if typ == 5:
            cname_src.setdefault(data, []).append(name)

    mapping = {}
    for name, typ, data in records:
        if typ != 1:
            continue
        lst = mapping.setdefault(data, [])
        for n in [name] + cname_src.get(name, []):
            if n not in lst:
                lst.append(n)
    return mapping


# ============================================================================
# 系统 DNS 管理
# ============================================================================

def _run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=15,
                           creationflags=0x08000000)
        raw = p.stdout or b""
        for enc in ("gbk", "utf-8", "latin-1"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("latin-1", "ignore")
    except Exception as exc:
        return f"__ERROR__ {exc}"


def list_interfaces():
    text = _run(["netsh", "interface", "ipv4", "show", "interfaces"])
    out = []
    for line in text.splitlines():
        parts = line.split(None, 4)
        if len(parts) == 5 and parts[0].isdigit():
            out.append((parts[4].strip(), parts[3].strip()))
    return out


def get_dns_servers():
    text = _run(["netsh", "interface", "ipv4", "show", "dns"])
    result, current = [], None
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r'^接口\s+"(.+?)"\s+的配置$', s)
        if not m:
            m = re.match(r'^Configuration for interface "(.+?)"$', s)
        if m:
            current = m.group(1)
            result.append((current, []))
            continue
        if current:
            for ip in re.findall(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", s):
                if ip not in result[-1][1]:
                    result[-1][1].append(ip)
    return result


def set_dns_servers(interface, servers):
    if not is_admin():
        return False, "需要管理员权限"
    servers = [s for s in servers if s]
    if not servers:
        return False, "DNS 列表为空"
    _run(["netsh", "interface", "ipv4", "set", "dnsservers",
          f"name={interface}", "static", servers[0], "primary"])
    for idx, srv in enumerate(servers[1:], start=2):
        _run(["netsh", "interface", "ipv4", "add", "dnsservers",
              f"name={interface}", srv, f"index={idx}"])
    flush_dns()
    return True, f"{interface} 的 DNS 已设为: {', '.join(servers)}"


def reset_dns_servers(interface):
    if not is_admin():
        return False, "需要管理员权限"
    _run(["netsh", "interface", "ipv4", "set", "dnsservers",
          f"name={interface}", "dhcp"])
    flush_dns()
    return True, f"{interface} 的 DNS 已恢复为自动获取 (DHCP)"


# ============================================================================
# 连通性测试
# ============================================================================

def test_site(url, timeout=8.0):
    res = {"url": url, "host": "", "ip": "", "dns_ms": 0.0, "tcp_ms": 0.0,
           "tls_ms": 0.0, "http_ms": 0.0, "total_ms": 0.0,
           "code": 0, "status": "", "ok": False, "error": "", "label": ""}
    t0 = time.perf_counter()
    sock = None
    try:
        u = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
        host = u.hostname
        if not host:
            res["error"] = "URL 无效"
            return res
        res["host"] = host
        port = u.port or (443 if u.scheme == "https" else 80)

        t = time.perf_counter()
        infos = socket.getaddrinfo(host, port, socket.AF_UNSPEC, socket.SOCK_STREAM)
        res["dns_ms"] = (time.perf_counter() - t) * 1000
        if not infos:
            res["error"] = "DNS 无结果"
            return res
        ip = infos[0][4][0]
        res["ip"] = ip

        t = time.perf_counter()
        sock = socket.create_connection((ip, port), timeout)
        res["tcp_ms"] = (time.perf_counter() - t) * 1000

        if u.scheme == "https":
            t = time.perf_counter()
            sock = ssl_context().wrap_socket(sock, server_hostname=host)
            res["tls_ms"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        path = u.path or "/"
        req = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {UA}\r\n"
               f"Accept: */*\r\nConnection: close\r\n\r\n")
        sock.sendall(req.encode())
        data = sock.recv(8192)
        res["http_ms"] = (time.perf_counter() - t) * 1000

        line = data.split(b"\r\n", 1)[0].decode("latin-1", "ignore").strip()
        m = re.match(r"HTTP/[\d.]+\s+(\d+)", line)
        if m:
            res["code"] = int(m.group(1))
            res["status"] = line
            res["ok"] = 200 <= res["code"] < 500
        else:
            res["error"] = "无 HTTP 响应"
    except socket.timeout:
        res["error"] = "超时"
    except socket.gaierror:
        res["error"] = "DNS 解析失败"
    except ssl.SSLError:
        res["error"] = "TLS 握手失败"
    except ConnectionResetError:
        res["error"] = "连接被重置"
    except ConnectionRefusedError:
        res["error"] = "连接被拒绝"
    except Exception as exc:
        res["error"] = exc.__class__.__name__
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
        res["total_ms"] = (time.perf_counter() - t0) * 1000
    return res


# ============================================================================
# HTTP / TLS 诊断
# ============================================================================

def _flatten_name(parts):
    out = []
    for rdn in parts or ():
        for k, v in rdn:
            out.append(f"{k}={v}")
    return ", ".join(out)


def _tls_details(sock):
    info = {}
    try:
        info["version"] = sock.version() or ""
        c = sock.cipher()
        info["cipher"] = c[0] if c else ""
        info["bits"] = c[2] if c else 0
        der = sock.getpeercert(binary_form=True)
        if der:
            import tempfile
            pem = ssl.DER_cert_to_PEM_cert(der)
            path = None
            try:
                fd, path = tempfile.mkstemp(suffix=".pem")
                with os.fdopen(fd, "w", encoding="ascii") as f:
                    f.write(pem)
                d = ssl._ssl._test_decode_cert(path)
            finally:
                if path and os.path.exists(path):
                    os.unlink(path)
            info["subject"] = _flatten_name(d.get("subject"))
            info["issuer"] = _flatten_name(d.get("issuer"))
            info["notBefore"] = d.get("notBefore", "")
            info["notAfter"] = d.get("notAfter", "")
            info["san"] = [v for t, v in d.get("subjectAltName", ()) if t == "DNS"]
            info["serial"] = d.get("serialNumber", "")
    except Exception as exc:
        info["error"] = f"{exc.__class__.__name__}: {exc}"
    return info


def http_diagnose(url, method="GET", timeout=15.0, max_redirects=5, extra_headers=None):
    """完整 HTTP 诊断: 耗时分解 + 响应头 + 重定向链 + TLS 证书。"""
    res = {
        "url": url, "final_url": url, "ip": "", "status": 0, "reason": "",
        "dns_ms": 0.0, "tcp_ms": 0.0, "tls_ms": 0.0, "ttfb_ms": 0.0, "total_ms": 0.0,
        "resp_headers": [], "redirects": [], "tls": {},
        "body_preview": "", "body_size": 0, "error": "",
    }
    t_start = time.perf_counter()
    current = url if "://" in url else "https://" + url
    sock = None
    try:
        for _ in range(max_redirects + 1):
            u = urllib.parse.urlsplit(current)
            host = u.hostname
            if not host:
                raise ValueError("URL 无效")
            port = u.port or (443 if u.scheme == "https" else 80)
            path = (u.path or "/") + (("?" + u.query) if u.query else "")

            t = time.perf_counter()
            infos = socket.getaddrinfo(host, port, socket.AF_UNSPEC, socket.SOCK_STREAM)
            res["dns_ms"] += (time.perf_counter() - t) * 1000
            if not infos:
                raise RuntimeError("DNS 无结果")
            res["ip"] = infos[0][4][0]

            t = time.perf_counter()
            sock = socket.create_connection((res["ip"], port), timeout)
            res["tcp_ms"] += (time.perf_counter() - t) * 1000

            if u.scheme == "https":
                t = time.perf_counter()
                sock = ssl_context().wrap_socket(sock, server_hostname=host)
                res["tls_ms"] += (time.perf_counter() - t) * 1000
                res["tls"] = _tls_details(sock)

            t = time.perf_counter()
            req = (f"{method} {path} HTTP/1.1\r\nHost: {host}\r\n"
                   f"User-Agent: {UA}\r\nAccept: */*\r\nConnection: close\r\n")
            for k, v in (extra_headers or {}).items():
                req += f"{k}: {v}\r\n"
            req += "\r\n"
            sock.sendall(req.encode())

            raw = b""
            while b"\r\n\r\n" not in raw:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                raw += chunk
            res["ttfb_ms"] = (time.perf_counter() - t) * 1000

            head, _, body = raw.partition(b"\r\n\r\n")
            lines = head.decode("latin-1", "ignore").split("\r\n")
            m = re.match(r"HTTP/[\d.]+\s+(\d+)\s*(.*)", lines[0] if lines else "")
            code = int(m.group(1)) if m else 0
            reason = m.group(2) if m else ""

            headers = []
            for ln in lines[1:]:
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    headers.append((k.strip(), v.strip()))

            try:
                sock.settimeout(1.0)
                while len(body) < 4096:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    body += chunk
            except Exception:
                pass
            sock.close()
            sock = None

            if 300 <= code < 400:
                loc = next((v for k, v in headers if k.lower() == "location"), "")
                if loc:
                    nxt = urllib.parse.urljoin(current, loc)
                    res["redirects"].append((code, current, nxt))
                    current = nxt
                    continue

            res.update({
                "final_url": current, "status": code, "reason": reason,
                "resp_headers": headers,
                "body_preview": body[:2048].decode("utf-8", "replace"),
                "body_size": len(body),
            })
            break
    except socket.timeout:
        res["error"] = "超时"
    except socket.gaierror:
        res["error"] = "DNS 解析失败"
    except ssl.SSLError as exc:
        res["error"] = f"TLS 失败: {exc.__class__.__name__}"
    except Exception as exc:
        res["error"] = f"{exc.__class__.__name__}: {exc}"
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
        res["total_ms"] = (time.perf_counter() - t_start) * 1000
    return res


# ============================================================================
# 端口探测
# ============================================================================

def parse_ports(text):
    ports = []
    for token in re.split(r"[\s,;]+", text or ""):
        token = token.strip()
        if not token:
            continue
        m = re.match(r"^(\d{1,5})\s*-\s*(\d{1,5})$", token)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            ports.extend(range(max(1, a), min(65535, b) + 1))
        elif token.isdigit():
            ports.append(int(token))
    return sorted({p for p in ports if 1 <= p <= 65535})


def probe_ports(host, ports, timeout=2.0, parallel=32):
    """TCP 连接探测。返回 [(port, state, ms)]"""
    def one(port):
        t0 = time.perf_counter()
        s = None
        try:
            s = socket.create_connection((host, port), timeout)
            return (port, "open", (time.perf_counter() - t0) * 1000)
        except socket.timeout:
            return (port, "timeout", timeout * 1000)
        except ConnectionRefusedError:
            return (port, "closed", (time.perf_counter() - t0) * 1000)
        except socket.gaierror:
            return (port, "dns-fail", 0.0)
        except Exception:
            return (port, "error", (time.perf_counter() - t0) * 1000)
        finally:
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=max(1, min(parallel, len(ports) or 1))) as pool:
        return list(pool.map(one, ports))


# ============================================================================
# 配置
# ============================================================================

def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(data):
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ============================================================================
# GUI
# ============================================================================

BG = "#f5f6f8"
CARD = "#ffffff"
FG = "#1f2328"
SUB = "#5b6472"
LINE = "#d8dde5"
ACCENT = "#2563eb"
OKC = "#0f8a4d"
WARNC = "#b45309"
BADC = "#c0392b"


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} v{APP_VER}")

        global _LANG
        self.cfg = load_config()
        lang_pref = self.cfg.get("lang", "auto")
        _LANG = detect_lang() if lang_pref == "auto" else lang_pref

        self.root.geometry(self.cfg.get("geometry") or "1280x920")
        self.root.minsize(1120, 820)
        self.root.configure(bg=BG)

        self.results = {}
        self.ui_queue = queue.Queue()
        self.scanning = False
        self.scan_token = 0
        self.downloader = None
        self._last_dns = []
        self._best = None
        self._site_results = {}
        self._dns_test_results = {}

        self._build_style()
        self._build_ui()
        self._load_defaults()
        self.root.after(60, self._drain_queue)
        self.log(f"就绪 · 管理员: {'是' if is_admin() else '否 (hosts / DNS 修改需提权)'}")
        entries = read_managed_entries()
        if entries:
            self.log("hosts 托管: " + "  ".join(f"{h}->{i}" for i, h in entries))
        else:
            self.log("hosts 无托管条目")
        self._check_estats()

    # ---------------- 样式 ----------------
    def _build_style(self):
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.configure(".", background=BG, foreground=FG, font=("Microsoft YaHei UI", 9))
        st.configure("TFrame", background=BG)
        st.configure("TLabel", background=BG, foreground=FG)
        st.configure("TButton", padding=(12, 6), font=("Microsoft YaHei UI", 9))
        st.configure("Accent.TButton", padding=(14, 7), font=("Microsoft YaHei UI", 9, "bold"))
        st.configure("Treeview", background="#ffffff", fieldbackground="#ffffff",
                     foreground=FG, rowheight=26, borderwidth=0)
        st.configure("Treeview.Heading", background="#eef1f5", foreground=FG,
                     font=("Microsoft YaHei UI", 9, "bold"), relief="flat", padding=6)
        st.map("Treeview", background=[("selected", "#dbeafe")],
               foreground=[("selected", "#0b3d91")])
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", padding=(18, 8), font=("Microsoft YaHei UI", 9))
        st.map("TNotebook.Tab",
               background=[("selected", CARD), ("!selected", "#e9ecf1")],
               foreground=[("selected", ACCENT), ("!selected", SUB)])
        st.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#e6eaf0",
                     bordercolor="#e6eaf0", lightcolor=ACCENT, darkcolor=ACCENT)

    def _card(self, parent):
        return tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1)

    # ---------------- 界面 ----------------
    def _build_ui(self):
        root = self.root
        pad = 12

        top = tk.Frame(root, bg=BG)
        top.pack(fill="x", padx=pad, pady=(pad, 4))
        tk.Label(top, text=APP_NAME, bg=BG, fg=FG,
                 font=("Microsoft YaHei UI", 15, "bold")).pack(side="left")
        self.admin_badge = tk.Label(top, text="", bg=BG, fg=SUB,
                                    font=("Microsoft YaHei UI", 8))
        self.admin_badge.pack(side="left", padx=(10, 0), pady=(6, 0))
        tk.Button(top, text=T("以管理员重启"), bg=BG, fg=ACCENT, bd=0, cursor="hand2",
                  activebackground=BG, activeforeground=ACCENT,
                  font=("Microsoft YaHei UI", 9, "underline"),
                  command=self._restart_admin).pack(side="right")

        self.nb = ttk.Notebook(root)

        self.tab_nodes = tk.Frame(self.nb, bg=BG)
        self.tab_mon = tk.Frame(self.nb, bg=BG)
        self.tab_http = tk.Frame(self.nb, bg=BG)
        self.tab_port = tk.Frame(self.nb, bg=BG)
        self.tab_dns = tk.Frame(self.nb, bg=BG)
        self.tab_bind = tk.Frame(self.nb, bg=BG)
        self.tab_set = tk.Frame(self.nb, bg=BG)
        self.nb.add(self.tab_nodes, text=T("  节点优选 · 连通性  "))
        self.nb.add(self.tab_mon, text=T("  进程监控  "))
        self.nb.add(self.tab_http, text="  HTTP / TLS  ")
        self.nb.add(self.tab_port, text=T("  端口探测  "))
        self.nb.add(self.tab_dns, text=T("  DNS 管理  "))
        self.nb.add(self.tab_bind, text=T("  绑定管理  "))
        self.nb.add(self.tab_set, text=T("  设置  "))

        self._build_nodes_tab(self.tab_nodes)
        self._build_monitor_tab(self.tab_mon)
        self._build_http_tab(self.tab_http)
        self._build_port_tab(self.tab_port)
        self._build_dns_tab(self.tab_dns)
        self._build_bind_tab(self.tab_bind)
        self._build_settings_tab(self.tab_set)

        prog = tk.Frame(root, bg=BG)
        # 稍后 pack, 让日志卡片占据最底部
        self.progress = ttk.Progressbar(prog, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_label = tk.Label(prog, text="", bg=BG, fg=SUB,
                                       font=("Consolas", 8), width=46, anchor="e")
        self.progress_label.pack(side="right", padx=(8, 0))

        log_card = self._card(root)
        log_card.pack(side="bottom", fill="x", padx=pad, pady=(2, pad))
        prog.pack(side="bottom", fill="x", padx=pad, pady=(4, 2))
        lh = tk.Frame(log_card, bg=CARD)
        lh.pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(lh, text=T("日志"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        tk.Button(lh, text=T("清空"), bg=CARD, fg=SUB, bd=0, cursor="hand2",
                  activebackground=CARD, font=("Microsoft YaHei UI", 8),
                  command=lambda: self.log_text.delete("1.0", "end")).pack(side="right")
        self.log_text = tk.Text(log_card, height=5, relief="flat", bg="#fbfcfd",
                                fg="#333a44", font=("Consolas", 8), wrap="word",
                                padx=8, pady=4, highlightbackground=LINE,
                                highlightthickness=1)
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        self.nb.pack(fill="both", expand=True, padx=pad, pady=(0, 4))

        self._refresh_admin_badge()

    # ---- Tab1 节点优选 ----
    def _build_nodes_tab(self, parent):
        pad = 10

        url_card = self._card(parent)
        url_card.pack(fill="x", padx=pad, pady=(pad, 6))
        inner = tk.Frame(url_card, bg=CARD)
        inner.pack(fill="x", padx=12, pady=10)
        tk.Label(inner, text=T("目标地址  测速 / 测连通性 / 下载 共用这一个"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(anchor="w")
        row = tk.Frame(inner, bg=CARD)
        row.pack(fill="x", pady=(4, 0))
        self.url_var = tk.StringVar(value=DEFAULT_URL)
        self.url_entry = tk.Entry(row, textvariable=self.url_var, relief="solid", bd=1,
                                  bg="#ffffff", fg=FG, insertbackground=FG,
                                  font=("Consolas", 9))
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=6)
        ttk.Button(row, text=T("解析域名"), command=self.on_resolve).pack(side="left", padx=(8, 0))
        ttk.Button(row, text=T("多源发现"), command=self.on_multi_resolve).pack(side="left", padx=(6, 0))
        ttk.Button(row, text=T("测连通性"), style="Accent.TButton",
                   command=self.on_probe_site).pack(side="left", padx=(6, 0))
        ttk.Button(row, text=T("解析此站 IP"),
                   command=self.on_resolve_probe_site).pack(side="left", padx=(6, 0))

        meta = tk.Frame(inner, bg=CARD)
        meta.pack(fill="x", pady=(6, 0))
        self.host_label = tk.Label(meta, text="", bg=CARD, fg=SUB,
                                   font=("Microsoft YaHei UI", 8))
        self.host_label.pack(side="left")
        self.domain_var = tk.StringVar()
        tk.Entry(meta, textvariable=self.domain_var, width=30, relief="solid", bd=1,
                 bg="#ffffff", fg=FG, insertbackground=FG,
                 font=("Consolas", 9)).pack(side="right", ipady=3)
        tk.Label(meta, text=T("绑定域名 (空格分隔多个)"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="right", padx=(0, 6))
        self.url_var.trace_add("write", lambda *a: self._sync_domain())

        body = tk.Frame(parent, bg=BG)
        self.body = body
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=0, minsize=430)
        body.columnconfigure(1, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.pack_propagate(False)

        head = tk.Frame(left, bg=CARD)
        head.pack(side="top", fill="x", padx=12, pady=(10, 6))
        tk.Label(head, text=T("候选节点 IP"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.ip_count = tk.Label(head, text=T("0 个"), bg=CARD, fg=SUB,
                                 font=("Microsoft YaHei UI", 8))
        self.ip_count.pack(side="right")
        tk.Button(head, text=T("导出"), bg=CARD, fg=ACCENT, bd=0, cursor="hand2",
                  activebackground=CARD, activeforeground=ACCENT,
                  font=("Microsoft YaHei UI", 8),
                  command=self.on_export_ips).pack(side="right", padx=(8, 6))
        tk.Button(head, text=T("导入"), bg=CARD, fg=ACCENT, bd=0, cursor="hand2",
                  activebackground=CARD, activeforeground=ACCENT,
                  font=("Microsoft YaHei UI", 8),
                  command=self.on_import_ips).pack(side="right")

        param = tk.Frame(left, bg=CARD)
        param.pack(side="bottom", fill="x", padx=12, pady=(2, 10))
        tk.Label(param, text=T("每节点"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).grid(row=0, column=0, sticky="w")
        self.mb_var = tk.StringVar(value=str(self.cfg.get("mb", 8)))
        tk.Spinbox(param, from_=1, to=200, width=4, textvariable=self.mb_var,
                   relief="solid", bd=1, font=("Consolas", 9)).grid(row=0, column=1, padx=(4, 2))
        tk.Label(param, text="MB", bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).grid(row=0, column=2, sticky="w")
        tk.Label(param, text=T("超时"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).grid(row=0, column=3, padx=(10, 0))
        self.timeout_var = tk.StringVar(value=str(self.cfg.get("timeout", 8)))
        tk.Spinbox(param, from_=2, to=60, width=3, textvariable=self.timeout_var,
                   relief="solid", bd=1, font=("Consolas", 9)).grid(row=0, column=4, padx=(4, 2))
        tk.Label(param, text="s", bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).grid(row=0, column=5, sticky="w")
        tk.Label(param, text=T("并发"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).grid(row=0, column=6, padx=(10, 0))
        self.par_var = tk.StringVar(value=str(self.cfg.get("parallel", 6)))
        tk.Spinbox(param, from_=1, to=32, width=3, textvariable=self.par_var,
                   relief="solid", bd=1, font=("Consolas", 9)).grid(row=0, column=7, padx=(4, 0))

        btn_row = tk.Frame(left, bg=CARD)
        btn_row.pack(side="bottom", fill="x", padx=12, pady=(0, 6))
        ttk.Button(btn_row, text=T("加入"), command=self.on_append_dns).pack(side="left")
        ttk.Button(btn_row, text=T("清空"), command=self._clear_ips).pack(side="left", padx=6)
        ttk.Button(btn_row, text=T("去重"), command=self.on_dedupe).pack(side="left")

        self.ip_text = tk.Text(left, height=8, relief="solid", bd=1, bg="#ffffff",
                               fg=FG, insertbackground=FG, font=("Consolas", 9),
                               wrap="none", padx=8, pady=6)
        self.ip_text.pack(side="top", fill="both", expand=True, padx=12, pady=(0, 8))
        self.ip_text.bind("<KeyRelease>", lambda e: self._update_ip_count())

        right = self._card(body)
        right.grid(row=0, column=1, sticky="nsew")

        rhead = tk.Frame(right, bg=CARD)
        rhead.pack(fill="x", padx=12, pady=(10, 6))
        tk.Label(rhead, text=T("测速结果"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.target_label = tk.Label(rhead, text="", bg=CARD, fg=ACCENT,
                                     font=("Microsoft YaHei UI", 8))
        self.target_label.pack(side="left", padx=(8, 0))
        self.summary_label = tk.Label(rhead, text=T("尚未测速"), bg=CARD, fg=SUB,
                                      font=("Microsoft YaHei UI", 8))
        self.summary_label.pack(side="right")

        wrap = tk.Frame(right, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        cols = ("ip", "carrier", "tcp", "tls", "ttfb", "code", "speed", "status")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings", selectmode="browse")
        headings = {"ip": (T("节点 IP"), 145), "carrier": (T("运营商"), 78),
                    "tcp": ("TCP", 62), "tls": ("TLS", 62), "ttfb": ("TTFB", 62),
                    "code": ("HTTP", 68), "speed": (T("下载速度"), 118),
                    "status": (T("状态"), 122)}
        for key, (title, width) in headings.items():
            self.tree.heading(key, text=title, command=lambda k=key: self._sort_by(k))
            anchor = "w" if key in ("ip", "carrier", "status") else "e"
            self.tree.column(key, width=width, anchor=anchor, stretch=(key == "ip"))
        self.tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.tag_configure("best", background="#e8f5ec", foreground="#0f6b3c")
        self.tree.tag_configure("warn", foreground="#b45309")
        self.tree.tag_configure("bad", foreground="#9aa3ae")
        self.tree.bind("<Double-1>", self._on_tree_double)

        act = tk.Frame(parent, bg=BG)
        self.scan_btn = ttk.Button(act, text=T("开始测速"), style="Accent.TButton",
                                   command=self.on_scan)
        self.scan_btn.pack(side="left")
        self.probe_only = tk.BooleanVar(value=bool(self.cfg.get("probe_only", False)))
        tk.Checkbutton(act, text=T("仅连通性 (快)"), variable=self.probe_only, bg=BG, fg=SUB,
                       activebackground=BG, selectcolor=CARD, bd=0, cursor="hand2",
                       font=("Microsoft YaHei UI", 8),
                       command=self._on_mode_toggle).pack(side="left", padx=(10, 0))
        ttk.Button(act, text=T("绑定最优"), command=self.on_bind_best).pack(side="left", padx=(8, 0))
        ttk.Button(act, text=T("绑定选中"), command=self.on_bind_selected).pack(side="left", padx=(8, 0))
        ttk.Button(act, text=T("复制 IP"), command=self.on_copy).pack(side="left", padx=(8, 0))
        self.dl_btn = ttk.Button(act, text=T("用最优节点下载…"), command=self.on_download)
        self.dl_btn.pack(side="right")

        act.pack(side="bottom", fill="x", padx=pad, pady=(4, 4))

        body.pack(fill="both", expand=True, padx=pad)

    # ---- Tab2 进程监控 ----
    def _build_monitor_tab(self, parent):
        pad = 10
        self.mon_running = False
        self.mon_pid = None
        self.mon_prev = {}
        self.mon_rows = {}
        self.mon_thread = None
        self._proc_map = {}
        self._icon_cache = {}
        self._dns_cache = {}
        self._dns_cache_ts = 0
        self.mon_enabled = set()
        self._io_prev = None

        bar = self._card(parent)
        bar.pack(fill="x", padx=pad, pady=(pad, 6))
        b = tk.Frame(bar, bg=CARD)
        b.pack(fill="x", padx=12, pady=10)

        row1 = tk.Frame(b, bg=CARD)
        row1.pack(fill="x")
        ttk.Button(row1, text=T("刷新进程"), command=self.on_refresh_procs).pack(side="left")
        self.mon_btn = ttk.Button(row1, text=T("开始监控"), style="Accent.TButton",
                                  command=self.on_start_monitor)
        self.mon_btn.pack(side="left", padx=(8, 0))
        ttk.Button(row1, text=T("停止"), command=self.on_stop_monitor).pack(side="left", padx=(6, 0))
        self.proc_label = tk.Label(row1, text=T("← 在左侧选择要监控的进程"), bg=CARD, fg=SUB,
                                   font=("Microsoft YaHei UI", 9))
        self.proc_label.pack(side="left", padx=(14, 0))

        hintrow = tk.Frame(b, bg=CARD)
        hintrow.pack(fill="x", pady=(8, 0))
        self.mon_hint = tk.Label(
            hintrow, text=T("管理员模式下可读取每个连接的实时收发速度 · 非管理员只能看连接列表"),
            bg=CARD, fg=SUB, font=("Microsoft YaHei UI", 8))
        self.mon_hint.pack(side="left")
        self.mon_summary = tk.Label(hintrow, text="", bg=CARD, fg=ACCENT,
                                    font=("Consolas", 10, "bold"))
        self.mon_summary.pack(side="right")

        body = tk.Frame(parent, bg=BG)
        body.pack(fill="both", expand=True, padx=pad, pady=(0, 6))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=0, minsize=376)
        body.columnconfigure(1, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        lh = tk.Frame(left, bg=CARD)
        lh.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(lh, text=T("进程 (带网络连接)"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.proc_count = tk.Label(lh, text="", bg=CARD, fg=SUB,
                                   font=("Microsoft YaHei UI", 8))
        self.proc_count.pack(side="right")

        lwrap = tk.Frame(left, bg=CARD)
        lwrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.proc_tree = ttk.Treeview(lwrap, columns=("conn",), show="tree headings",
                                      selectmode="browse")
        self.proc_tree.heading("#0", text=T("名称"))
        self.proc_tree.heading("conn", text=T("连接"))
        self.proc_tree.column("#0", width=268, anchor="w")
        self.proc_tree.column("conn", width=52, anchor="e")
        self.proc_tree.pack(side="left", fill="both", expand=True)
        psb = ttk.Scrollbar(lwrap, orient="vertical", command=self.proc_tree.yview)
        psb.pack(side="right", fill="y")
        self.proc_tree.configure(yscrollcommand=psb.set)
        self.proc_tree.bind("<<TreeviewSelect>>", lambda e: self._on_proc_select())

        right = self._card(body)
        right.grid(row=0, column=1, sticky="nsew")
        wrap = tk.Frame(right, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=10, pady=8)
        cols = ("rip", "rport", "state", "down", "up", "bin", "bout", "domain")
        self.mon_tree = ttk.Treeview(wrap, columns=cols, show="headings",
                                     selectmode="extended")
        mh = {"rip": (T("远程地址"), 145), "rport": (T("端口"), 52), "state": (T("状态"), 84),
              "down": (T("下行"), 90), "up": (T("上行"), 84), "bin": (T("累计接收"), 86),
              "bout": (T("累计发送"), 80), "domain": (T("域名 (DNS 缓存反查)"), 232)}
        for key, (title, width) in mh.items():
            self.mon_tree.heading(key, text=title)
            anchor = "w" if key in ("rip", "state", "domain") else "e"
            self.mon_tree.column(key, width=width, anchor=anchor,
                                 stretch=(key == "domain"))
        self.mon_tree.pack(side="left", fill="both", expand=True)
        msb = ttk.Scrollbar(wrap, orient="vertical", command=self.mon_tree.yview)
        msb.pack(side="right", fill="y")
        self.mon_tree.configure(yscrollcommand=msb.set)
        self.mon_tree.tag_configure("active", background="#e8f5ec", foreground="#0f6b3c")
        self.mon_tree.tag_configure("idle", foreground="#9aa3ae")
        self.mon_tree.bind("<Double-1>", lambda e: self.on_conn_fill_target())

        act = tk.Frame(parent, bg=BG)
        act.pack(fill="x", padx=pad, pady=(0, 4))
        ttk.Button(act, text=T("加入候选 IP"), command=self.on_conn_to_candidates).pack(side="left")
        ttk.Button(act, text=T("填入目标地址"), style="Accent.TButton",
                   command=self.on_conn_fill_target).pack(side="left", padx=(8, 0))
        ttk.Button(act, text=T("对这些 IP 测连通性"), command=self.on_conn_probe).pack(side="left", padx=(8, 0))
        ttk.Button(act, text=T("复制 IP"), command=self.on_conn_copy).pack(side="left", padx=(8, 0))
        ttk.Button(act, text=T("绑定反查域名到该 IP"), command=self.on_conn_bind).pack(side="left", padx=(8, 0))
        tk.Label(act, text=T("选中连接后操作 · 找到慢连接就换 IP"),
                 bg=BG, fg=SUB, font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(12, 0))

    def _on_proc_select(self):
        sel = self.proc_tree.selection()
        if not sel:
            return
        p = self._proc_map.get(sel[0])
        if p:
            self.proc_label.config(
                text=f'{p["display"]}  ·  PID {p["pid"]}  ·  {p["conns"]} 连接')

    def on_refresh_procs(self):
        self.log(T("扫描有网络连接的进程 …"))
        threading.Thread(target=self._procs_worker, daemon=True).start()

    def _procs_worker(self):
        try:
            procs = list_network_processes()
        except Exception as exc:
            procs = []
            self.ui_queue.put(("log", f"扫描进程失败: {exc}"))
        self.ui_queue.put(("procs", procs))

    def _fill_procs(self, procs):
        for iid in self.proc_tree.get_children():
            self.proc_tree.delete(iid)
        self._proc_map = {}

        for p in procs:
            iid = str(p["pid"])
            self._proc_map[iid] = p
            photo = self._icon_cache.get(p["path"], "missing")
            if photo == "missing":
                photo = None
                if p.get("icon") is not None and _HAS_PIL:
                    try:
                        photo = ImageTk.PhotoImage(p["icon"])
                    except Exception:
                        photo = None
                self._icon_cache[p["path"]] = photo

            label = p["display"]
            self.proc_tree.insert("", "end", iid=iid, text=" " + label,
                                  image=photo if photo else "",
                                  values=(p["conns"],))

        self.proc_count.config(text=f"{len(procs)} 个")
        self.log(f"发现 {len(procs)} 个有网络连接的进程")

    def on_start_monitor(self):
        if self.mon_running:
            self.log("监控进行中")
            return
        sel = self.proc_tree.selection()
        if not sel or sel[0] not in self._proc_map:
            messagebox.showinfo(APP_NAME, "请先在左侧列表选择进程 (点『刷新进程』)")
            return
        if not is_admin():
            go = messagebox.askyesno(
                APP_NAME,
                T("读取每个连接的实时收发速度需要管理员权限。\n"
                  "不提权也能看到连接列表、远程 IP 和反查域名, 但没有速度数据。\n\n"
                  "是否以管理员身份重启?"))
            if go:
                self._restart_admin()
                return

        proc = self._proc_map[sel[0]]
        pid = proc["pid"]
        self.mon_pid = pid
        self.mon_prev.clear()
        self.mon_rows.clear()
        self.mon_enabled.clear()
        self._io_prev = None
        self.mon_running = True
        self.mon_btn.config(text="监控中…", state="disabled")
        self.log(f"开始监控 {proc['display']} (PID {pid}) · {proc['conns']} 个连接")
        self.mon_thread = threading.Thread(target=self._monitor_worker, daemon=True)
        self.mon_thread.start()

    def on_stop_monitor(self):
        if not self.mon_running:
            return
        self.mon_running = False
        self.mon_btn.config(text="开始监控", state="normal")
        self.log("监控已停止")

    def _monitor_worker(self):
        pid = self.mon_pid
        while self.mon_running:
            now = time.time()
            if now - self._dns_cache_ts > 30:
                try:
                    self._dns_cache = load_dns_cache()
                except Exception:
                    self._dns_cache = {}
                self._dns_cache_ts = now

            try:
                conns = list_tcp_connections(pid)
            except Exception:
                conns = []
            loopback = ("0.0.0.0", "127.0.0.1", "::1", "::")
            conns = [c for c in conns
                     if c["state"] in (1, 2, 3, 4, 5, 8)
                     and c["rip"] not in loopback]

            rows, alive_keys = [], set()
            total_in = total_out = 0.0
            stats_ok = False

            for c in conns:
                key = (c["lip"], c["lport"], c["rip"], c["rport"])
                alive_keys.add(key)

                # 只有 SetPerTcpConnectionEStats 成功, 读出的字节数才可信
                stats = None
                if key in self.mon_enabled:
                    stats = read_conn_estats(c["row"])
                else:
                    if enable_conn_estats(c["row"]) == 0:
                        self.mon_enabled.add(key)
                        stats = read_conn_estats(c["row"])
                if stats is not None:
                    stats_ok = True

                down = up = 0.0
                prev = self.mon_prev.get(key)
                if stats:
                    if prev and stats[0] >= prev[0] and stats[1] >= prev[1]:
                        dt = now - prev[2]
                        if dt > 0:
                            down = (stats[0] - prev[0]) / dt
                            up = (stats[1] - prev[1]) / dt
                    self.mon_prev[key] = (stats[0], stats[1], now)
                    total_in += down
                    total_out += up

                domains = self._dns_cache.get(c["rip"], [])
                rows.append({
                    "iid": f'{c["rip"]}:{c["rport"]}:{c["lport"]}',
                    "rip": c["rip"], "rport": c["rport"], "state": c["state_name"],
                    "down": down, "up": up,
                    "bin": stats[0] if stats else 0,
                    "bout": stats[1] if stats else 0,
                    "domain": ", ".join(domains[:2]),
                    "carrier": guess_carrier(c["rip"]),
                    "has_stats": stats is not None,
                })

            for k in list(self.mon_prev.keys()):
                if k not in alive_keys:
                    self.mon_prev.pop(k, None)

            io_speed = 0.0
            io_now = get_process_io(pid)
            if io_now:
                if self._io_prev:
                    dt = now - self._io_prev[2]
                    if dt > 0:
                        delta = (io_now[0] + io_now[1]) - (self._io_prev[0] + self._io_prev[1])
                        io_speed = max(0.0, delta / dt)
                self._io_prev = (io_now[0], io_now[1], now)

            self.ui_queue.put(("mon_rows", (rows, total_in, total_out, stats_ok, io_speed)))
            time.sleep(1.0)

    def _render_monitor(self, payload):
        rows, tin, tout, stats_ok, io_speed = payload
        selected = set(self.mon_tree.selection())
        for item in self.mon_tree.get_children():
            self.mon_tree.delete(item)

        self.mon_rows = {}
        for r in sorted(rows, key=lambda x: -x["down"]):
            self.mon_rows[r["iid"]] = r
            tag = ("active",) if r["down"] > 1024 else ("idle",)
            self.mon_tree.insert("", "end", iid=r["iid"], values=(
                r["rip"], r["rport"], r["state"],
                fmt_speed(r["down"]) if r["has_stats"] else "-",
                fmt_speed(r["up"]) if r["has_stats"] else "-",
                fmt_size(r["bin"]) if r["bin"] else "-",
                fmt_size(r["bout"]) if r["bout"] else "-",
                r["domain"] or "-"), tags=tag)

        for iid in selected:
            if self.mon_tree.exists(iid):
                self.mon_tree.selection_add(iid)

        if stats_ok:
            self.mon_summary.config(text=f"↓ {fmt_speed(tin)}   ↑ {fmt_speed(tout)}   ·   {len(rows)} 连接")
        else:
            self.mon_summary.config(
                text=f"进程 IO {fmt_speed(io_speed)} (含磁盘)  ·  {len(rows)} 连接")
        if rows and not stats_ok:
            self.mon_hint.config(text="读不到实时速度 · 请点右上角『以管理员重启』后再监控", fg=BADC)
        else:
            self.mon_hint.config(text="管理员模式下可读取每个连接的实时收发速度 · 非管理员只能看连接列表", fg=SUB)

    def _selected_conns(self):
        out = []
        for iid in self.mon_tree.selection():
            r = self.mon_rows.get(iid)
            if r:
                out.append(r)
        return out

    def on_conn_to_candidates(self):
        rows = self._selected_conns()
        if not rows:
            messagebox.showinfo(APP_NAME, "请先选中连接")
            return
        ips = []
        for r in rows:
            if r["rip"] not in ips:
                ips.append(r["rip"])
        self._append_ips(ips)
        self.nb.select(self.tab_nodes)

    def on_conn_fill_target(self):
        """把反查到的域名填进目标地址, 并把该连接的 IP 放进候选列表 (不自动测试)。"""
        rows = self._selected_conns()
        if not rows:
            messagebox.showinfo(APP_NAME, "请先选中连接")
            return

        domain, ips = "", []
        for r in rows:
            if r["domain"] and not domain:
                domain = r["domain"].split(",")[0].strip()
            if r["rip"] not in ips:
                ips.append(r["rip"])

        if domain:
            self.url_var.set(f"https://{domain}/")
        if ips:
            self.ip_text.delete("1.0", "end")
            self.ip_text.insert("1.0", "\n".join(ips) + "\n")
            self._update_ip_count()

        self.nb.select(self.tab_nodes)
        if domain:
            self.log(f"目标地址已填入 https://{domain}/ · 候选 IP 换成该连接的 {len(ips)} 个")
            self.log("点『测连通性』或『开始测速』即可开始")
        else:
            self.log(f"该连接没有反查到域名 · 只填入了 {len(ips)} 个 IP, 目标地址请手动填写")

    def on_conn_probe(self):
        rows = self._selected_conns()
        if not rows:
            messagebox.showinfo(APP_NAME, "请先选中连接")
            return
        ips = []
        domains = []
        for r in rows:
            if r["rip"] not in ips:
                ips.append(r["rip"])
            if r["domain"]:
                d = r["domain"].split(",")[0].strip()
                if d and d not in domains:
                    domains.append(d)
        self.ip_text.delete("1.0", "end")
        self.ip_text.insert("1.0", "\n".join(ips) + "\n")
        self._update_ip_count()
        if domains:
            self.url_var.set(f"https://{domains[0]}/")
            self.log(f"目标地址已设为 https://{domains[0]}/")
        self.nb.select(self.tab_nodes)
        self.on_probe_site()

    def on_conn_copy(self):
        rows = self._selected_conns()
        if not rows:
            return
        text = "\n".join(r["rip"] for r in rows)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.log(f"已复制 {len(rows)} 个 IP")

    def on_conn_bind(self):
        rows = self._selected_conns()
        if len(rows) != 1:
            messagebox.showinfo(APP_NAME, "请选中一条连接")
            return
        r = rows[0]
        domain = (r["domain"] or "").split(",")[0].strip()
        if not domain:
            messagebox.showinfo(
                APP_NAME,
                f"{r['rip']} " + "在 DNS 缓存里没有对应域名\n可在『绑定管理』页手动填写域名")
            return
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "绑定 hosts 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = apply_hosts([(domain, r["rip"])])
        self.log(msg.replace("\n", " | "))
        self.refresh_bind_list()
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg)

    # ---- Tab3 DNS ----
    # ---- Tab3 HTTP / TLS ----
    def _build_http_tab(self, parent):
        pad = 10

        bar = self._card(parent)
        bar.pack(fill="x", padx=pad, pady=(pad, 6))
        b = tk.Frame(bar, bg=CARD)
        b.pack(fill="x", padx=12, pady=10)

        tk.Label(b, text="请求地址", bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(anchor="w")
        r1 = tk.Frame(b, bg=CARD)
        r1.pack(fill="x", pady=(4, 0))
        self.http_url = tk.StringVar(value="https://www.baidu.com/")
        tk.Entry(r1, textvariable=self.http_url, relief="solid", bd=1, bg="#ffffff",
                 fg=FG, insertbackground=FG, font=("Consolas", 9)).pack(
            side="left", fill="x", expand=True, ipady=6)
        self.http_method = tk.StringVar(value="GET")
        ttk.Combobox(r1, textvariable=self.http_method, state="readonly", width=9,
                     values=["GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS"]).pack(
            side="left", padx=(8, 0))
        ttk.Button(r1, text=T("发送请求"), style="Accent.TButton",
                   command=self.on_http_send).pack(side="left", padx=(6, 0))

        self.http_timing = tk.Label(b, text=T("尚未发送"), bg=CARD, fg=SUB,
                                    font=("Consolas", 9), anchor="w")
        self.http_timing.pack(fill="x", pady=(8, 0))

        body = tk.Frame(parent, bg=BG)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        lh = tk.Frame(left, bg=CARD)
        lh.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(lh, text=T("响应头"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.http_status_label = tk.Label(lh, text="", bg=CARD, fg=ACCENT,
                                          font=("Consolas", 9, "bold"))
        self.http_status_label.pack(side="right")
        self.http_headers = tk.Text(left, relief="flat", bg="#fbfcfd", fg="#333a44",
                                    font=("Consolas", 9), wrap="none", padx=8, pady=6,
                                    highlightbackground=LINE, highlightthickness=1)
        self.http_headers.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        right = self._card(body)
        right.grid(row=0, column=1, sticky="nsew")
        rh = tk.Frame(right, bg=CARD)
        rh.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(rh, text=T("TLS 证书"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.tls_text = tk.Text(right, relief="flat", bg="#fbfcfd", fg="#333a44",
                                font=("Consolas", 9), wrap="word", padx=8, pady=6,
                                highlightbackground=LINE, highlightthickness=1)
        self.tls_text.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        bcard = self._card(parent)
        bcard.pack(side="bottom", fill="x", padx=pad, pady=(0, 6))
        bh = tk.Frame(bcard, bg=CARD)
        bh.pack(fill="x", padx=10, pady=(8, 2))
        tk.Label(bh, text=T("响应体预览 (前 2 KB)"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.body_size_label = tk.Label(bh, text="", bg=CARD, fg=SUB,
                                        font=("Microsoft YaHei UI", 8))
        self.body_size_label.pack(side="right")
        self.http_body = tk.Text(bcard, height=7, relief="flat", bg="#fbfcfd", fg="#333a44",
                                 font=("Consolas", 9), wrap="word", padx=8, pady=6,
                                 highlightbackground=LINE, highlightthickness=1)
        self.http_body.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        self.redirect_label = tk.Label(parent, text="", bg=BG, fg=WARNC,
                                       font=("Consolas", 9), anchor="w", justify="left")
        self.redirect_label.pack(side="bottom", fill="x", padx=pad, pady=(0, 4))

        body.pack(fill="both", expand=True, padx=pad, pady=(0, 6))

    def on_http_send(self):
        url = self.http_url.get().strip()
        if not url:
            return
        self.http_timing.config(text=T("请求中 …"), fg=SUB)
        self.http_status_label.config(text="")
        self.http_headers.delete("1.0", "end")
        self.tls_text.delete("1.0", "end")
        self.http_body.delete("1.0", "end")
        self.redirect_label.config(text="")
        threading.Thread(target=self._http_worker,
                         args=(url, self.http_method.get()), daemon=True).start()

    def _http_worker(self, url, method):
        try:
            res = http_diagnose(url, method=method)
        except Exception as exc:
            res = {"url": url, "final_url": url, "error": str(exc), "status": 0,
                   "reason": "", "dns_ms": 0, "tcp_ms": 0, "tls_ms": 0, "ttfb_ms": 0,
                   "total_ms": 0, "resp_headers": [], "redirects": [], "tls": {},
                   "body_preview": "", "body_size": 0}
        self.ui_queue.put(("http_result", res))

    def _render_http(self, r):
        if r.get("error"):
            self.http_timing.config(text=f"失败: {r['error']}", fg=BADC)
        else:
            self.http_timing.config(
                text=f"DNS {r['dns_ms']:.0f} ms    TCP {r['tcp_ms']:.0f} ms    "
                     f"TLS {r['tls_ms']:.0f} ms    TTFB {r['ttfb_ms']:.0f} ms    "
                     f"总计 {r['total_ms']:.0f} ms", fg=OKC)

        code = r.get("status", 0)
        if code:
            color = OKC if 200 <= code < 400 else (WARNC if code < 500 else BADC)
            self.http_status_label.config(text=f"{code} {r.get('reason', '')}", fg=color)
        else:
            self.http_status_label.config(text="-", fg=BADC)

        self.http_headers.delete("1.0", "end")
        if r.get("final_url") and r["final_url"] != r.get("url"):
            self.http_headers.insert("end", f"# 最终地址 {r['final_url']}\n\n")
        for k, v in r.get("resp_headers", []):
            self.http_headers.insert("end", f"{k}: {v}\n")

        tls = r.get("tls") or {}
        self.tls_text.delete("1.0", "end")
        if tls:
            lines = []
            if tls.get("version"):
                lines.append(f"协议版本 : {tls['version']}")
            if tls.get("cipher"):
                lines.append(f"加密套件 : {tls['cipher']} ({tls.get('bits', 0)} bit)")
            if tls.get("subject"):
                lines.append(f"主体     : {tls['subject']}")
            if tls.get("issuer"):
                lines.append(f"颁发者   : {tls['issuer']}")
            if tls.get("notBefore"):
                lines.append(f"生效时间 : {tls['notBefore']}")
            if tls.get("notAfter"):
                lines.append(f"过期时间 : {tls['notAfter']}")
            if tls.get("serial"):
                lines.append(f"序列号   : {tls['serial']}")
            san = tls.get("san") or []
            if san:
                shown = ", ".join(san[:12]) + (" …" if len(san) > 12 else "")
                lines.append(f"SAN ({len(san)}) : {shown}")
            if tls.get("error"):
                lines.append(f"解析错误 : {tls['error']}")
            self.tls_text.insert("end", "\n".join(lines))
        else:
            self.tls_text.insert("end", "(非 HTTPS 或未取得证书)")

        self.http_body.delete("1.0", "end")
        self.http_body.insert("end", r.get("body_preview", ""))
        size = r.get("body_size", 0)
        self.body_size_label.config(text=fmt_size(size) if size else "")

        reds = r.get("redirects") or []
        if reds:
            chain = "  →  ".join(f"{c}" for c, _, _ in reds)
            self.redirect_label.config(
                text=f"重定向 {len(reds)} 次: {reds[0][1]} → {chain} → {r.get('final_url', '')}")
        else:
            self.redirect_label.config(text="")

    # ---- Tab4 端口探测 ----
    def _build_port_tab(self, parent):
        pad = 10

        bar = self._card(parent)
        bar.pack(fill="x", padx=pad, pady=(pad, 6))
        b = tk.Frame(bar, bg=CARD)
        b.pack(fill="x", padx=12, pady=10)

        r1 = tk.Frame(b, bg=CARD)
        r1.pack(fill="x")
        tk.Label(r1, text="主机", bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(0, 6))
        self.port_host = tk.StringVar(value="www.baidu.com")
        tk.Entry(r1, textvariable=self.port_host, width=26, relief="solid", bd=1,
                 bg="#ffffff", fg=FG, insertbackground=FG,
                 font=("Consolas", 9)).pack(side="left", ipady=5)

        tk.Label(r1, text=T("端口"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(12, 6))
        self.port_list = tk.StringVar(
            value="21,22,25,53,80,110,143,443,445,3306,3389,8080")
        tk.Entry(r1, textvariable=self.port_list, relief="solid", bd=1, bg="#ffffff",
                 fg=FG, insertbackground=FG, font=("Consolas", 9)).pack(
            side="left", fill="x", expand=True, ipady=5)

        tk.Label(r1, text=T("超时"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(10, 4))
        self.port_timeout = tk.StringVar(value="2")
        tk.Spinbox(r1, from_=1, to=30, width=3, textvariable=self.port_timeout,
                   relief="solid", bd=1, font=("Consolas", 9)).pack(side="left")
        ttk.Button(r1, text=T("扫描"), style="Accent.TButton",
                   command=self.on_port_scan).pack(side="left", padx=(8, 0))

        self.port_summary = tk.Label(
            b, text=T("支持 80,443,8000-8100 写法 · 并发 TCP 连接探测"),
            bg=CARD, fg=SUB, font=("Microsoft YaHei UI", 8), anchor="w")
        self.port_summary.pack(fill="x", pady=(8, 0))

        card = self._card(parent)
        card.pack(fill="both", expand=True, padx=pad, pady=(0, 6))
        wrap = tk.Frame(card, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=10, pady=8)
        cols = ("port", "service", "state", "ms")
        self.port_tree = ttk.Treeview(wrap, columns=cols, show="headings")
        ph = {"port": (T("端口"), 110), "service": (T("常见服务"), 200),
              "state": (T("状态"), 150), "ms": (T("耗时"), 140)}
        for key, (title, width) in ph.items():
            self.port_tree.heading(key, text=title)
            self.port_tree.column(key, width=width, stretch=True,
                                  anchor="w" if key == "service" else "center")
        self.port_tree.pack(side="left", fill="both", expand=True)
        psb = ttk.Scrollbar(wrap, orient="vertical", command=self.port_tree.yview)
        psb.pack(side="right", fill="y")
        self.port_tree.configure(yscrollcommand=psb.set)
        self.port_tree.tag_configure("open", background="#e8f5ec", foreground="#0f6b3c")
        self.port_tree.tag_configure("closed", foreground="#9aa3ae")
        self.port_tree.tag_configure("timeout", foreground="#b45309")

    def on_port_scan(self):
        host = self.port_host.get().strip()
        ports = parse_ports(self.port_list.get())
        if not host or not ports:
            messagebox.showwarning(APP_NAME, T("请填写主机和端口"))
            return
        if len(ports) > 2000:
            messagebox.showwarning(APP_NAME, T("端口太多, 建议不超过 2000 个"))
            return
        try:
            timeout = float(self.port_timeout.get())
        except ValueError:
            timeout = 2.0

        for iid in self.port_tree.get_children():
            self.port_tree.delete(iid)
        self.port_summary.config(text=f"扫描中 … {host} · {len(ports)} 个端口", fg=SUB)
        threading.Thread(target=self._port_worker,
                         args=(host, ports, timeout), daemon=True).start()

    def _port_worker(self, host, ports, timeout):
        try:
            results = probe_ports(host, ports, timeout=timeout)
        except Exception as exc:
            results = []
            self.ui_queue.put(("log", f"端口扫描失败: {exc}"))
        self.ui_queue.put(("port_rows", (host, results)))

    def _render_ports(self, payload):
        host, results = payload
        for port, state, ms in results:
            if state == "open":
                tag = ("open",)
            elif state == "timeout":
                tag = ("timeout",)
            else:
                tag = ("closed",)
            self.port_tree.insert("", "end", values=(
                port, PORT_SERVICES.get(port, ""), state, f"{ms:.0f} ms"), tags=tag)

        opens = sum(1 for _, s, _ in results if s == "open")
        closed = sum(1 for _, s, _ in results if s == "closed")
        to = sum(1 for _, s, _ in results if s == "timeout")
        self.port_summary.config(
            text=f"{host} · 共 {len(results)} 个端口 · 开放 {opens} / 关闭 {closed} / 超时 {to}",
            fg=OKC if opens else SUB)

    def _build_dns_tab(self, parent):
        pad = 10

        cur = self._card(parent)
        cur.pack(fill="x", padx=pad, pady=(pad, 6))
        h = tk.Frame(cur, bg=CARD)
        h.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(h, text="当前网卡 DNS", bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        ttk.Button(h, text="刷新", command=self.on_refresh_dns).pack(side="right")
        ttk.Button(h, text="恢复自动获取", command=self.on_reset_dns).pack(side="right", padx=(0, 6))

        self.iface_var = tk.StringVar()
        self.iface_box = ttk.Combobox(cur, textvariable=self.iface_var, state="readonly", width=30)
        self.iface_box.pack(anchor="w", padx=12, pady=(0, 4))
        self.iface_box.bind("<<ComboboxSelected>>", lambda e: self._show_iface_dns())

        self.cur_dns_label = tk.Label(cur, text="—", bg=CARD, fg=SUB,
                                      font=("Consolas", 9), anchor="w", justify="left")
        self.cur_dns_label.pack(fill="x", padx=12, pady=(0, 10))

        pub = self._card(parent)
        pub.pack(fill="both", expand=True, padx=pad, pady=(0, 6))
        ph = tk.Frame(pub, bg=CARD)
        ph.pack(fill="x", padx=12, pady=(10, 6))
        tk.Label(ph, text="公共 DNS 测速", bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        self.dns_domain = tk.StringVar(value="www.baidu.com")
        tk.Entry(ph, textvariable=self.dns_domain, width=26, relief="solid", bd=1,
                 bg="#ffffff", fg=FG, insertbackground=FG,
                 font=("Consolas", 9)).pack(side="right", ipady=3)
        tk.Label(ph, text=T("测试域名"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="right", padx=(0, 6))
        ttk.Button(ph, text=T("开始测试"), style="Accent.TButton",
                   command=self.on_test_dns).pack(side="right", padx=(0, 10))

        dwrap = tk.Frame(pub, bg=CARD)
        dwrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        dcols = ("name", "server", "rtt", "count", "ips", "status")
        self.dns_tree = ttk.Treeview(dwrap, columns=dcols, show="headings", selectmode="browse")
        dh = {"name": (T("DNS 服务"), 150), "server": (T("地址"), 130), "rtt": (T("解析耗时"), 90),
              "count": (T("结果数"), 70), "ips": (T("解析结果"), 320), "status": (T("状态"), 90)}
        for key, (title, width) in dh.items():
            self.dns_tree.heading(key, text=title)
            anchor = "w" if key in ("name", "server", "ips", "status") else "e"
            self.dns_tree.column(key, width=width, anchor=anchor, stretch=(key == "ips"))
        self.dns_tree.pack(side="left", fill="both", expand=True)
        dsb = ttk.Scrollbar(dwrap, orient="vertical", command=self.dns_tree.yview)
        dsb.pack(side="right", fill="y")
        self.dns_tree.configure(yscrollcommand=dsb.set)
        self.dns_tree.tag_configure("best", background="#e8f5ec", foreground="#0f6b3c")
        self.dns_tree.tag_configure("bad", foreground="#9aa3ae")

        dact = tk.Frame(parent, bg=BG)
        dact.pack(fill="x", padx=pad, pady=(0, 4))
        ttk.Button(dact, text=T("设为系统 DNS (选中项)"), style="Accent.TButton",
                   command=self.on_apply_dns).pack(side="left")
        ttk.Button(dact, text=T("设为系统 DNS (最优项)"), command=self.on_apply_best_dns).pack(side="left", padx=(8, 0))
        tk.Label(dact, text=T("修改 DNS 会立即改变本机解析结果, 可随时点『恢复自动获取』"),
                 bg=BG, fg=SUB, font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(12, 0))

    # ---- Tab4 绑定管理 ----
    def _build_bind_tab(self, parent):
        pad = 10

        cur = self._card(parent)
        cur.pack(fill="x", padx=pad, pady=(pad, 6))
        ch = tk.Frame(cur, bg=CARD)
        ch.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(ch, text=T("当前 hosts 托管条目"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        ttk.Button(ch, text=T("刷新"), command=self.refresh_bind_list).pack(side="right")
        self.bind_list = tk.Text(cur, height=5, relief="solid", bd=1, bg="#fbfcfd",
                                 fg="#333a44", font=("Consolas", 9), wrap="none",
                                 padx=8, pady=4)
        self.bind_list.pack(fill="x", padx=12, pady=(0, 10))
        self.bind_list.configure(state="disabled")

        ed = self._card(parent)
        ed.pack(fill="both", expand=True, padx=pad, pady=(0, 6))
        eh = tk.Frame(ed, bg=CARD)
        eh.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(eh, text=T("绑定规则"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        tk.Label(eh, text=T("每行一条:  域名  IP      # 支持注释"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(10, 0))
        self.rule_text = tk.Text(ed, height=9, relief="solid", bd=1, bg="#ffffff",
                                 fg=FG, insertbackground=FG, font=("Consolas", 9),
                                 wrap="none", padx=8, pady=6)
        self.rule_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        b = tk.Frame(ed, bg=CARD)
        b.pack(fill="x", padx=12, pady=(0, 10))
        ttk.Button(b, text=T("应用规则"), style="Accent.TButton",
                   command=self.on_apply_rules).pack(side="left")
        ttk.Button(b, text=T("从测速结果填入"), command=self.on_fill_from_best).pack(side="left", padx=(8, 0))
        ttk.Button(b, text=T("清空规则"), command=lambda: self.rule_text.delete("1.0", "end")).pack(side="left", padx=(8, 0))

        act = tk.Frame(parent, bg=BG)
        act.pack(fill="x", padx=pad, pady=(0, 4))
        ttk.Button(act, text=T("移除选中域名"), command=self.on_remove_selected_domain).pack(side="left")
        ttk.Button(act, text=T("恢复全部 hosts"), command=self.on_restore).pack(side="left", padx=(8, 0))
        tk.Label(act, text=T("写入前自动备份 hosts.bak_时间戳"),
                 bg=BG, fg=SUB, font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(12, 0))

    # ---- Tab7 设置 ----
    def _build_settings_tab(self, parent):
        pad = 10

        card = self._card(parent)
        card.pack(fill="x", padx=pad, pady=(pad, 6))
        b = tk.Frame(card, bg=CARD)
        b.pack(fill="x", padx=18, pady=16)

        tk.Label(b, text=T("语言 / Language"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        tk.Label(b, text=T("Language · 界面语言"), bg=CARD, fg=SUB,
                 font=("Microsoft YaHei UI", 8)).pack(anchor="w", pady=(2, 8))

        self.lang_var = tk.StringVar(value=self.cfg.get("lang", "auto"))
        options = [
            ("auto", T("跟随系统")),
            ("zh", T("简体中文")),
            ("en", "English"),
        ]
        for value, label in options:
            tk.Radiobutton(b, text=label, variable=self.lang_var, value=value,
                           bg=CARD, fg=FG, activebackground=CARD, activeforeground=FG,
                           selectcolor="#ffffff", bd=0, highlightthickness=0,
                           font=("Microsoft YaHei UI", 9),
                           cursor="hand2").pack(anchor="w", pady=(4, 0))

        ttk.Button(b, text="应用并重启界面 / Apply & Reload", style="Accent.TButton",
                   command=self.on_apply_language).pack(anchor="w", pady=(16, 0))

        info = self._card(parent)
        info.pack(fill="x", padx=pad, pady=(0, 6))
        i = tk.Frame(info, bg=CARD)
        i.pack(fill="x", padx=18, pady=16)
        tk.Label(i, text=T("关于"), bg=CARD, fg=FG,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        tk.Label(i, text=f"CDN Node Picker  v{APP_VER}  ·  MIT License",
                 bg=CARD, fg=SUB, font=("Consolas", 9)).pack(anchor="w", pady=(8, 2))
        tk.Label(i, text=T("Python 3.10+ / tkinter / 单文件零依赖"),
                 bg=CARD, fg=SUB, font=("Microsoft YaHei UI", 8)).pack(anchor="w")
        tk.Label(i, text="github.com/<your-name>/CDNNodePicker",
                 bg=CARD, fg=ACCENT, font=("Consolas", 9)).pack(anchor="w", pady=(6, 0))

    def on_apply_language(self):
        lang = self.lang_var.get()
        self.cfg["lang"] = lang
        save_config(self.cfg)
        self.log("语言已切换, 界面即将重载 …")
        self.root.after(350, self._reload_ui)

    def _reload_ui(self):
        try:
            geo = self.root.geometry()
            if geo and "x" in geo:
                self.cfg["geometry"] = geo
                save_config(self.cfg)
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass
        launch()

    # ---------------- 初始化 ----------------
    def _load_defaults(self):
        ips = self.cfg.get("ips") or DEFAULT_IPS
        self.ip_text.delete("1.0", "end")
        self.ip_text.insert("1.0", ips)
        if self.cfg.get("url"):
            self.url_var.set(self.cfg["url"])
        self._sync_domain()
        self._update_ip_count()
        self.refresh_bind_list()
        self.on_refresh_dns()

    def _check_estats(self):
        """管理员下自检: 能否读取每连接字节统计"""
        if not is_admin():
            self.log("进程监控: 非管理员, 只能看连接列表 (无速度) · 点『以管理员重启』解锁")
            return
        try:
            conns = [c for c in list_tcp_connections() if c["state"] == 1]
            if not conns:
                self.log("进程监控: 管理员已就绪 (当前无 ESTAB 连接可自检)")
                return
            ret = enable_conn_estats(conns[0]["row"])
            if ret == 0:
                self.log("进程监控: ESTATS 可用, 能读取每连接实时速度")
            else:
                self.log(f"进程监控: ESTATS 不可用 (code {ret}), 可能是系统策略禁用")
        except Exception as exc:
            self.log(f"进程监控: ESTATS 自检异常 {exc}")

    def _refresh_admin_badge(self):
        if is_admin():
            self.admin_badge.config(text="● 管理员", fg=OKC)
        else:
            self.admin_badge.config(text="● 普通权限", fg=WARNC)

    def _update_ip_count(self):
        n = len(parse_ip_lines(self.ip_text.get("1.0", "end")))
        self.ip_count.config(text=f"{n} " + T("个"))

    def _on_mode_toggle(self):
        if self.probe_only.get():
            self.log("模式: 仅连通性 · 每节点只拉 64 KB, 只判断能否访问, 不计算速度")
        else:
            self.log("模式: 测速 · 真实下载取样并计算速度")

    def _update_host_label(self):
        try:
            scheme, host, port, path = split_url(self.url_var.get())
            self.host_label.config(
                text=T("域名 {h}   端口 {p}   路径长度 {n}").format(h=host, p=port, n=len(path)))
        except Exception:
            self.host_label.config(text="地址格式无效")

    def _sync_domain(self):
        self._update_host_label()
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception:
            return
        current = self.domain_var.get().strip()
        if not current or len(re.split(r"[\s,;]+", current)) <= 1:
            if current != host:
                self.domain_var.set(host)

    # ---------------- 日志 / 队列 ----------------
    def log(self, msg):
        ts = time.strftime(")%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")

    def _drain_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log(payload)
                elif kind == "result":
                    self._add_result(payload)
                elif kind == "scan_progress":
                    done, total = payload
                    self.summary_label.config(text=f"{done}/{total} 完成")
                elif kind == "scan_done":
                    self._on_scan_done(payload)
                elif kind == "progress":
                    done, total, speed = payload
                    pct = (done / total * 100.0) if total else 0
                    self.progress["value"] = pct
                    self.progress_label.config(
                        text=f"{pct:5.1f}%  {fmt_size(done)}/{fmt_size(total)}  {fmt_speed(speed)}")
                elif kind == "dl_done":
                    self._on_download_done(payload)
                elif kind == "dns_row":
                    self._add_dns_row(payload)
                elif kind == "dns_done":
                    self.log(payload)
                elif kind == "ifaces":
                    self._fill_ifaces(payload)
                elif kind == "append_ips":
                    self._append_ips(payload)
                elif kind == "http_result":
                    self._render_http(payload)
                elif kind == "port_rows":
                    self._render_ports(payload)
                elif kind == "procs":
                    self._fill_procs(payload)
                elif kind == "mon_rows":
                    self._render_monitor(payload)
                elif kind == "replace_ips":
                    self.ip_text.delete("1.0", "end")
                    self.ip_text.insert("1.0", "\n".join(payload) + "\n")
                    self._update_ip_count()
        except queue.Empty:
            pass
        self.root.after(80, self._drain_queue)

    # ---------------- 节点: 解析 ----------------
    def on_resolve(self):
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        self.log(f"系统 DNS 解析 {host} …")
        threading.Thread(target=self._resolve_worker, args=(host,), daemon=True).start()

    def _resolve_worker(self, host):
        ips, err = resolve_ips(host)
        if err:
            self.ui_queue.put(("log", f"解析失败: {err}"))
            return
        self._last_dns = ips
        self.ui_queue.put(("log", f"系统 DNS 返回 {len(ips)} 个: {', '.join(ips)}"))

    def on_multi_resolve(self):
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        self.log(f"多源解析 {host} (8 个公共 DNS + 2 个 DoH) …")
        threading.Thread(target=self._multi_worker, args=(host,), daemon=True).start()

    def _multi_worker(self, host):
        all_ips, detail = multi_source_resolve(host)
        for src, ips, rtt, ok, err in detail:
            if ok:
                self.ui_queue.put(("log", f"  {src:<28} {len(ips):>2} 个  {rtt:6.0f} ms  {', '.join(ips)}"))
            else:
                self.ui_queue.put(("log", f"  {src:<28} 失败: {err}"))
        self._last_dns = all_ips
        self.ui_queue.put(("log", f"多源聚合 {len(all_ips)} 个节点: {', '.join(all_ips)}"))

        existing = set(parse_ip_lines(self.ip_text.get("1.0", "end")))
        added = [ip for ip in all_ips if ip not in existing]
        if added:
            self.ui_queue.put(("append_ips", added))
        self.ui_queue.put(("log", f"新增 {len(added)} 个节点到候选列表"))

    def on_append_dns(self):
        if not self._last_dns:
            self.log("还没有解析结果, 先点『解析域名』或『多源发现』")
            return
        existing = set(parse_ip_lines(self.ip_text.get("1.0", "end")))
        added = [ip for ip in self._last_dns if ip not in existing]
        if not added:
            self.log("解析结果已在列表中")
            return
        self._append_ips(added)

    def _append_ips(self, ips):
        content = self.ip_text.get("1.0", "end").rstrip("\n")
        if content:
            content += "\n"
        content += "\n".join(ips) + "\n"
        self.ip_text.delete("1.0", "end")
        self.ip_text.insert("1.0", content)
        self._update_ip_count()
        self.log(f"追加 {len(ips)} 个节点")

    def _clear_ips(self):
        self.ip_text.delete("1.0", "end")
        self._update_ip_count()

    def on_dedupe(self):
        ips = parse_ip_lines(self.ip_text.get("1.0", "end"))
        self.ip_text.delete("1.0", "end")
        self.ip_text.insert("1.0", "\n".join(ips) + ("\n" if ips else ""))
        self._update_ip_count()
        self.log(f"去重后 {len(ips)} 个节点")

    def on_import_ips(self):
        path = filedialog.askopenfilename(title="导入节点列表",
                                          filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                ips = parse_ip_lines(f.read())
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        if ips:
            self._append_ips(ips)

    def on_export_ips(self):
        path = filedialog.asksaveasfilename(title="导出节点列表", defaultextension=".txt",
                                            initialfile="nodes.txt",
                                            filetypes=[("文本文件", "*.txt")])
        if not path:
            return
        ips = parse_ip_lines(self.ip_text.get("1.0", "end"))
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(ips) + "\n")
            self.log(f"已导出 {len(ips)} 个节点到 {path}")
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))

    # ---------------- 节点: 测速 ----------------
    def on_scan(self):
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        self._start_scan(host, path, probe_only=bool(self.probe_only.get()))

    def on_probe_site(self):
        ")""用候选 IP 逐个访问用户指定的网站, 判断哪个 IP 能连通。"""
        url = self.url_var.get().strip()
        try:
            scheme, host, port, path = split_url(url)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"连通性目标地址无效: {exc}")
            return
        self._start_scan(host, path, probe_only=True)

    def on_resolve_probe_site(self):
        """解析连通性目标域名, 用它的真实 IP 替换候选列表。"""
        url = self.url_var.get().strip()
        try:
            scheme, host, port, path = split_url(url)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"连通性目标地址无效: {exc}")
            return
        self.log(f"解析 {host} 的 IP …")
        threading.Thread(target=self._resolve_probe_worker, args=(host,), daemon=True).start()

    def _resolve_probe_worker(self, host):
        ips, err = resolve_ips(host)
        if err or not ips:
            self.ui_queue.put(("log", f"解析 {host} 失败: {err or '无结果'}"))
            return
        self.ui_queue.put(("replace_ips", ips))
        self.ui_queue.put(("log", f"已用 {host} 的 {len(ips)} 个 IP 替换候选列表"))

    def _start_scan(self, host, path, probe_only=False):
        if self.scanning:
            self.log("已有任务进行中, 请稍候")
            return
        self._update_ip_count()
        ips = parse_ip_lines(self.ip_text.get("1.0", "end"))
        if not ips:
            messagebox.showwarning(APP_NAME, "节点列表为空")
            return
        try:
            limit_mb = float(self.mb_var.get())
            timeout = float(self.timeout_var.get())
            parallel = int(self.par_var.get())
        except ValueError:
            messagebox.showwarning(APP_NAME, "测速参数必须是数字")
            return

        if not probe_only:
            # 目标若是网页而非大文件, 自动降级为连通性测试, 避免速度虚高
            size = probe_size(host, path, ips[0], timeout=min(timeout, 8.0))
            if 0 < size < 512 * 1024:
                self.log(f"目标只有 {fmt_size(size)}, 太小无法测速 · 已自动切换为连通性测试")
                probe_only = True

        self.cfg.update({"url": self.url_var.get(),
                         "ips": self.ip_text.get("1.0", "end").strip(),
                         "mb": limit_mb, "timeout": timeout, "parallel": parallel,
                         "probe_only": bool(self.probe_only.get())})
        save_config(self.cfg)

        self.results.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.scanning = True
        self.scan_token += 1
        token = self.scan_token
        self.scan_btn.config(text="测试中…", state="disabled")
        self.summary_label.config(text=f"0/{len(ips)} 完成")
        mode = "连通性" if probe_only else "测速"
        self.target_label.config(text=f"· {mode} → {host}")

        if probe_only:
            self.log(f"连通性测试 {host} · {len(ips)} 个候选 IP 逐个访问 · 超时 {timeout:g}s · 并发 {parallel}")
        else:
            self.log(f"测速 {host} · {len(ips)} 个节点 · {limit_mb:g} MB · 超时 {timeout:g}s · 并发 {parallel}")

        threading.Thread(target=self._scan_worker,
                         args=(token, host, path, ips, limit_mb, timeout, parallel, probe_only),
                         daemon=True).start()

    def _scan_worker(self, token, host, path, ips, limit_mb, timeout, parallel, probe_only=False):
        finished = 0
        lock = threading.Lock()

        def task(ip):
            nonlocal finished
            if token != self.scan_token:
                return
            res = measure_node(host, path, ip,
                               limit_mb=(0.0625 if probe_only else limit_mb),
                               timeout=timeout, probe_only=probe_only)
            with lock:
                finished += 1
                done = finished
            self.ui_queue.put(("result", res))
            self.ui_queue.put(("scan_progress", (done, len(ips))))

        with ThreadPoolExecutor(max_workers=parallel) as pool:
            list(pool.map(task, ips))
        self.ui_queue.put(("scan_done", len(ips)))

    def _add_result(self, res):
        ip = res["ip"]
        self.results[ip] = res

        if res.get("redirect"):
            status, tag = f"{res['code']} 跳转", ()
        elif res["ok"]:
            status, tag = "可下载", ()
        elif res.get("reachable"):
            status, tag = (res["error"] or "有响应"), ("warn",)
        else:
            status, tag = (res["error"] or "不可达"), ("bad",)

        def ms(v):
            return f"{v:.0f}" if v else "-"

        self.tree.insert("", "end", iid=ip, values=(
            ip, guess_carrier(ip),
            ms(res.get("tcp_ms", 0)), ms(res.get("tls_ms", 0)), ms(res.get("ttfb_ms", 0)),
            str(res["code"]) if res.get("code") else "-",
            fmt_speed(res["speed"]) if res["speed"] else "-",
            status), tags=tag)
        self._refresh_best()

    def _refresh_best(self):
        ok = [r for r in self.results.values() if r["ok"]]
        for iid in self.tree.get_children():
            tags = [t for t in self.tree.item(iid, "tags") if t != "best"]
            self.tree.item(iid, tags=tags)
        if not ok:
            reachable = [r for r in self.results.values() if r.get("reachable")]
            if reachable:
                best = min(reachable, key=lambda r: r["latency"] or 1e9)
                self.summary_label.config(
                    text=f"最快响应 {best['ip']} · {best['latency']:.0f} ms · {len(reachable)}/{len(self.results)} 有响应")
            else:
                self.summary_label.config(text="暂无可用节点")
            self._best = None
            return
        best = max(ok, key=lambda r: (r["speed"], -(r["latency"] or 1e9)))
        self._best = best
        tags = list(self.tree.item(best["ip"], "tags"))
        if "best" not in tags:
            tags.append("best")
        self.tree.item(best["ip"], tags=tags)
        perf = fmt_speed(best["speed"]) if best["speed"] else f"{best['latency']:.0f} ms"
        self.summary_label.config(
            text=f"最优 {best['ip']} · {perf} · {len(ok)}/{len(self.results)} 可用")

    def _on_scan_done(self, total):
        self.scanning = False
        self.scan_btn.config(text="开始测速", state="normal")
        self._refresh_best()

        ok = [r for r in self.results.values() if r["ok"]]
        reachable = [r for r in self.results.values() if r.get("reachable")]
        if ok:
            best = max(ok, key=lambda r: (r["speed"], -(r["latency"] or 1e9)))
            if best["speed"]:
                self.log(f"完成 · 最优 {best['ip']} {fmt_speed(best['speed'])}")
            else:
                self.log(f"完成 · 可访问 {best['ip']} · {best['latency']:.0f} ms "
                         f"({len(ok)}/{total} 个 IP 能正常服务该网站)")
        elif reachable:
            best = min(reachable, key=lambda r: r["latency"] or 1e9)
            codes = {}
            for r in reachable:
                codes[r["code"]] = codes.get(r["code"], 0) + 1
            detail = ", ".join(f"{c}×{n}" for c, n in sorted(codes.items()))
            self.log(f"完成 · {len(reachable)}/{total} 个 IP 有响应 (最快 {best['ip']} "
                     f"{best['latency']:.0f} ms) · 状态码 {detail}")
            if codes and all(400 <= c < 500 for c in codes):
                self.log("提示: 4xx 表示这些 IP 不服务于该域名 · 点『解析此站 IP』换成目标网站自己的 IP 再测")
        else:
            self.log(f"完成 · {total} 个 IP 全部不可达")

    def _sort_by(self, key):
        if not self.results:
            return
        rows = list(self.tree.get_children())

        def sort_key(iid):
            r = self.results.get(iid)
            if not r:
                return -1
            if key == "ip":
                return tuple(int(x) for x in iid.split("."))
            if key == "carrier":
                return guess_carrier(iid)
            if key == "tcp":
                return r.get("tcp_ms") or 1e9
            if key == "tls":
                return r.get("tls_ms") or 1e9
            if key == "ttfb":
                return r.get("ttfb_ms") or 1e9
            if key == "code":
                return r.get("code") or 999
            if key == "speed":
                return r["speed"]
            return 1 if r["ok"] else 0

        rows.sort(key=sort_key, reverse=(key != "ip"))
        for idx, iid in enumerate(rows):
            self.tree.move(iid, "", idx)

    def _on_tree_double(self, _event):
        sel = self.tree.selection()
        if sel:
            self.root.clipboard_clear()
            self.root.clipboard_append(sel[0])
            self.log(f"已复制 {sel[0]}")

    # ---------------- 节点: 绑定 ----------------
    def _best_ip(self):
        if self._best and self._best.get("ok"):
            return self._best["ip"]
        ok = [r for r in self.results.values() if r["ok"]]
        return max(ok, key=lambda r: r["speed"])["ip"] if ok else None

    def _bind(self, ip):
        if not ip:
            messagebox.showinfo(APP_NAME, "请先测速, 或选中一行")
            return
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception:
            host = ""
        raw = self.domain_var.get().strip() or host
        domains = [d for d in re.split(r"[\s,;]+", raw) if d]
        if not domains:
            messagebox.showerror(APP_NAME, "请填写要绑定的域名")
            return
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "绑定 hosts 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = apply_hosts([(d, ip) for d in domains])
        self.log(msg.replace("\n", " | "))
        if ok:
            self.refresh_bind_list()
            messagebox.showinfo(APP_NAME, msg)
        else:
            messagebox.showerror(APP_NAME, msg)

    def on_bind_best(self):
        ip = self._best_ip()
        if not ip:
            messagebox.showinfo(APP_NAME, "还没有可用节点")
            return
        self._bind(ip)

    def on_bind_selected(self):
        sel = self.tree.selection()
        self._bind(sel[0] if sel else None)

    def on_copy(self):
        sel = self.tree.selection()
        ip = sel[0] if sel else self._best_ip()
        if not ip:
            messagebox.showinfo(APP_NAME, "没有可复制的 IP")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(ip)
        self.log(f"已复制 {ip}")

    def _restart_admin(self):
        if is_admin():
            messagebox.showinfo(APP_NAME, "当前已是管理员权限")
            return
        if elevate():
            self.root.destroy()
        else:
            messagebox.showerror(APP_NAME, "提权失败, 请右键以管理员身份运行")

    # ---------------- DNS ----------------
    def on_refresh_dns(self):
        threading.Thread(target=self._iface_worker, daemon=True).start()

    def _iface_worker(self):
        ifaces = list_interfaces()
        self.ui_queue.put(("ifaces", ifaces))

    def _fill_ifaces(self, ifaces):
        def usable(name):
            return not re.search(r"loopback|回环|内部|pseudo", name, re.I)

        names = [name for name, state in ifaces
                 if state.lower() in ("connected", "已连接") and usable(name)]
        if not names:
            names = [name for name, _ in ifaces if usable(name)]
        if not names:
            names = [name for name, _ in ifaces]
        self.iface_box["values"] = names
        if names and not self.iface_var.get():
            self.iface_var.set(names[0])
        self._show_iface_dns()

    def _show_iface_dns(self):
        iface = self.iface_var.get()
        if not iface:
            self.cur_dns_label.config(text="—")
            return
        dns_map = get_dns_servers()
        for name, servers in dns_map:
            if name == iface:
                self.cur_dns_label.config(
                    text=", ".join(servers) if servers else "自动获取 (DHCP) / 未配置")
                return
        self.cur_dns_label.config(text="未读取到 (需管理员)")

    def on_test_dns(self):
        domain = self.dns_domain.get().strip()
        if not domain:
            messagebox.showwarning(APP_NAME, "请填写测试域名")
            return
        for item in self.dns_tree.get_children():
            self.dns_tree.delete(item)
        self._dns_test_results.clear()
        self.log(f"测试 {len(PUBLIC_DNS)} 个公共 DNS 解析 {domain} …")
        threading.Thread(target=self._dns_test_worker, args=(domain,), daemon=True).start()

    def _dns_test_worker(self, domain):
        def task(item):
            label, server = item
            try:
                ips, rtt = dns_query_a(server, domain, timeout=3.0)
                return {"name": label, "server": server, "rtt": rtt,
                        "ips": ips, "ok": bool(ips), "error": "" if ips else "无结果"}
            except socket.timeout:
                return {"name": label, "server": server, "rtt": 0, "ips": [],
                        "ok": False, "error": "超时"}
            except Exception as exc:
                return {"name": label, "server": server, "rtt": 0, "ips": [],
                        "ok": False, "error": exc.__class__.__name__}

        with ThreadPoolExecutor(max_workers=8) as pool:
            for row in pool.map(task, PUBLIC_DNS):
                self.ui_queue.put(("dns_row", row))
        self.ui_queue.put(("dns_done", f"DNS 测试完成 · 域名 {domain}"))

    def _add_dns_row(self, row):
        key = f"{row['name']}|{row['server']}"
        self._dns_test_results[key] = row
        self.dns_tree.insert("", "end", iid=key, values=(
            row["name"], row["server"],
            f"{row['rtt']:.0f} ms" if row["ok"] else "-",
            len(row["ips"]),
            ", ".join(row["ips"][:4]) + (" …" if len(row["ips"]) > 4 else ""),
            "正常" if row["ok"] else row["error"]),
            tags=() if row["ok"] else ("bad",))
        ok_rows = [r for r in self._dns_test_results.values() if r["ok"]]
        for iid in self.dns_tree.get_children():
            tags = [t for t in self.dns_tree.item(iid, "tags") if t != "best"]
            self.dns_tree.item(iid, tags=tags)
        if ok_rows:
            best = min(ok_rows, key=lambda r: r["rtt"])
            iid = f"{best['name']}|{best['server']}"
            if self.dns_tree.exists(iid):
                self.dns_tree.item(iid, tags=["best"])

    def _apply_dns(self, servers):
        iface = self.iface_var.get()
        if not iface:
            messagebox.showwarning(APP_NAME, "请先选择网卡")
            return
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "修改 DNS 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = set_dns_servers(iface, servers)
        self.log(msg)
        if ok:
            self._show_iface_dns()
            messagebox.showinfo(APP_NAME, msg)
        else:
            messagebox.showerror(APP_NAME, msg)

    def on_apply_dns(self):
        sel = self.dns_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "请先选中一行 DNS")
            return
        row = self._dns_test_results.get(sel[0])
        if row:
            self._apply_dns([row["server"]])

    def on_apply_best_dns(self):
        ok_rows = [r for r in self._dns_test_results.values() if r["ok"]]
        if not ok_rows:
            messagebox.showinfo(APP_NAME, "请先测试 DNS")
            return
        best = min(ok_rows, key=lambda r: r["rtt"])
        self._apply_dns([best["server"]])

    def on_reset_dns(self):
        iface = self.iface_var.get()
        if not iface:
            return
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "恢复 DNS 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = reset_dns_servers(iface)
        self.log(msg)
        self._show_iface_dns()
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg)

    # ---------------- 绑定管理 ----------------
    def refresh_bind_list(self):
        entries = read_managed_entries()
        self.bind_list.configure(state="normal")
        self.bind_list.delete("1.0", "end")
        if entries:
            for ip, host in entries:
                self.bind_list.insert("end", f"{host:<40} -> {ip}\n")
        else:
            self.bind_list.insert("end", "(无)\n")
        self.bind_list.configure(state="disabled")

    def on_apply_rules(self):
        text = self.rule_text.get("1.0", "end")
        entries = []
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 2:
                domain, ip = parts[0], parts[1]
                if re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", ip):
                    entries.append((domain, ip))
        if not entries:
            messagebox.showwarning(APP_NAME, "规则为空或格式不对\n每行: 域名 IP")
            return
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "写入 hosts 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = apply_hosts(entries)
        self.log(msg.replace("\n", " | "))
        self.refresh_bind_list()
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg)

    def on_fill_from_best(self):
        ip = self._best_ip()
        if not ip:
            messagebox.showinfo(APP_NAME, "请先在『节点优选』页测速")
            return
        try:
            scheme, host, port, path = split_url(self.url_var.get())
        except Exception:
            host = ""
        raw = self.domain_var.get().strip() or host
        domains = [d for d in re.split(r"[\s,;]+", raw) if d]
        if not domains:
            return
        self.rule_text.delete("1.0", "end")
        self.rule_text.insert("1.0", "\n".join(f"{d}\t{ip}" for d in domains) + "\n")
        self.log(f"已填入 {len(domains)} 条规则 -> {ip}")

    def on_remove_selected_domain(self):
        text = ""
        if self.bind_list.tag_ranges("sel"):
            text = self.bind_list.get("sel.first", "sel.last").strip()
        if not text:
            messagebox.showinfo(APP_NAME, "请在列表中选中一行")
            return
        m = re.match(r"(\S+)\s*->", text)
        if not m:
            return
        domain = m.group(1)
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = remove_hosts_entries([domain])
        self.log(msg)
        self.refresh_bind_list()
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg)

    def on_restore(self):
        if not is_admin():
            if messagebox.askyesno(APP_NAME, "恢复 hosts 需要管理员权限。\n是否以管理员身份重启?"):
                self._restart_admin()
            return
        ok, msg = restore_hosts()
        self.log(msg)
        self.refresh_bind_list()
        (messagebox.showinfo if ok else messagebox.showerror)(APP_NAME, msg)

    # ---------------- 下载 ----------------
    def on_download(self):
        if self.downloader is not None:
            self.log(")已有下载任务进行中")
            return
        ip = self._best_ip()
        if not ip:
            messagebox.showinfo(APP_NAME, "请先测速选择节点")
            return
        url = self.url_var.get().strip()
        try:
            scheme, host, port, path = split_url(url)
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        default_name = urllib.parse.unquote(os.path.basename(path)) or "download.bin"
        out = filedialog.asksaveasfilename(
            title="保存到", initialfile=default_name,
            defaultextension=os.path.splitext(default_name)[1])
        if not out:
            return
        self.dl_btn.config(text="取消下载", command=self.on_cancel_download)
        self.log(f"开始下载 · 节点 {ip} · 16 线程")
        self.downloader = SegmentDownloader(url, ip, out, threads=16)
        threading.Thread(target=self._download_worker, args=(self.downloader, out), daemon=True).start()

    def _download_worker(self, dl, out):
        try:
            dl.run(progress=lambda d, t, s: self.ui_queue.put(("progress", (d, t, s))))
            self.ui_queue.put(("dl_done", (True, out, "")))
        except Exception as exc:
            self.ui_queue.put(("dl_done", (False, out, str(exc))))

    def on_cancel_download(self):
        if self.downloader is not None:
            self.downloader.cancel()
            self.log("正在取消下载…")

    def _on_download_done(self, payload):
        ok, out, err = payload
        self.downloader = None
        self.dl_btn.config(text="用最优节点下载…", command=self.on_download)
        if ok:
            self.log(f"下载完成: {out}")
            self.progress_label.config(text="完成")
            messagebox.showinfo(APP_NAME, f"下载完成\n{out}")
        else:
            self.log(f"下载失败: {err}")
            self.progress_label.config(text="失败")
            messagebox.showerror(APP_NAME, err)


# ============================================================================
# CLI 自检
# ============================================================================

def cli_selftest():
    url = DEFAULT_URL
    scheme, host, port, path = split_url(url)
    print(f"[*] {url}")
    print(f"[*] host={host}")

    ips, err = resolve_ips(host)
    print(f"[*] 系统 DNS: {ips} {err}")

    all_ips, detail = multi_source_resolve(host)
    print(f"[*] 多源聚合: {len(all_ips)} 个")
    for src, ips_, rtt, ok, e in detail:
        print(f"    {src:<30} {len(ips_):>2} 个  {rtt:6.0f} ms  {'' if ok else e}")

    print(f"[*] 测速 {min(6, len(all_ips))} 个节点 (4 MB)")
    rows = [measure_node(host, path, ip, limit_mb=4, timeout=8) for ip in all_ips[:6]]
    for r in rows:
        print(f"    {r['ip']:<16} {fmt_speed(r['speed']) if r['ok'] else r['error']}")
    ok = [r for r in rows if r["ok"]]
    if ok:
        best = max(ok, key=lambda r: r["speed"])
        print(f"[+] 最优 {best['ip']} {fmt_speed(best['speed'])}  {fmt_size(probe_size(host, path, best['ip']))}")

    print("[*] DNS 测速")
    for label, server in PUBLIC_DNS[:4]:
        try:
            ips_, rtt = dns_query_a(server, "www.baidu.com")
            print(f"    {label:<16} {rtt:6.0f} ms  {len(ips_)} 个")
        except Exception as exc:
            print(f"    {label:<16} 失败 {exc.__class__.__name__}")

    print("[*] 连通性")
    for label, u in [("YouTube", "https://www.youtube.com/"), ("百度", "https://www.baidu.com/")]:
        r = test_site(u)
        print(f"    {label:<10} {'可访问 ' + str(r['code']) if r['ok'] else r['error']}  {r['total_ms']:.0f} ms")

    print(f"[*] 管理员: {is_admin()}")
    print(f"[*] hosts 托管条目: {read_managed_entries()}")
    return 0


def launch():
    enable_dpi_awareness()
    root = tk.Tk()
    App(root)
    root.mainloop()


def main():
    if "--cli" in sys.argv:
        return cli_selftest()
    launch()
    return 0


if __name__ == "__main__":
    sys.exit(main())
