#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تست سرعت DNS — فهرست معتبر (Valid) از public-dns.info، ایرانی‌ها جدا در سمت راست."""
import concurrent.futures
import ipaddress
import json
import os
import random
import socket
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import messagebox, ttk

APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
LIST_PATH = os.path.join(APP_DIR, "dns_list.json")
PENDING_PATH = os.path.join(APP_DIR, "pending_apply.json")
VALID_URL = "https://public-dns.info/nameservers.json"  # Download valid nameservers: JSON

KNOWN_COUNTRY = {
    "8.8.8.8": "US", "9.9.9.9": "CH", "208.67.222.222": "US",
    "94.140.14.14": "CY", "77.88.8.8": "RU", "185.228.168.9": "US",
    "8.26.56.26": "US", "4.2.2.4": "US", "199.85.126.10": "US",
}


def flag(country):
    """پرچم ایموجی از کد دوحرفی کشور؛ نامعلوم/anycast = کره زمین."""
    country = (country or "").strip().upper()
    if len(country) != 2 or not country.isalpha():
        return "🌐"
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in country)


def entry(name, ip, country="", reliability=None):
    return {"name": (name or "").strip().rstrip(".") or ip, "ip": ip,
            "country": (country or "").strip().upper(), "reliability": reliability}


def normalize(rows, default_country=""):
    out = []
    for row in rows or []:
        if isinstance(row, dict):
            out.append(entry(row.get("name"), row.get("ip", ""), row.get("country", default_country),
                             row.get("reliability")))
        elif isinstance(row, (list, tuple)) and len(row) >= 2:
            country = row[2] if len(row) > 2 else default_country
            out.append(entry(row[0], row[1], country or KNOWN_COUNTRY.get(row[1], "")))
    return [e for e in out if e["ip"]]


def dedup(entries):
    seen, out = set(), []
    for e in entries:
        if e["ip"] not in seen:
            seen.add(e["ip"])
            out.append(e)
    return out


def parse_valid(payload):
    """فهرست Valid مرجع را به (ایرانی، غیرایرانی) تقسیم می‌کند؛ فقط IPv4 سالم."""
    iranian, foreign = [], []
    for row in payload or []:
        if row.get("error"):
            continue
        ip = row.get("ip", "")
        try:
            if ipaddress.ip_address(ip).version != 4:
                continue
        except ValueError:
            continue
        country = (row.get("country_id") or "").upper()
        e = entry(row.get("name") or row.get("as_org"), ip, country, row.get("reliability"))
        (iranian if country == "IR" else foreign).append(e)
    return dedup(iranian), dedup(foreign)


def load_data():
    try:
        with open(LIST_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"foreign": [], "iranian": [], "valid": [], "custom": []}


def save_data(data):
    tmp = LIST_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LIST_PATH)


def sides_from_data(data):
    """سمت راست: ایرانی‌ها (محلی + IR از فهرست معتبر). سمت چپ: معتبرهای غیرایرانی."""
    iranian = normalize(data.get("iranian"), "IR")
    custom = normalize(data.get("custom"))
    valid_ir, valid_foreign = parse_valid(data.get("valid")) if data.get("valid") else ([], [])
    # داده ذخیره‌شده valid از قبل پارس‌شده است؛ اگر dict آماده بود همان را بگیر
    if data.get("valid") and isinstance(data["valid"][0], dict) and "country" in data["valid"][0]:
        stored = normalize(data["valid"])
        valid_ir = [e for e in stored if e["country"] == "IR"]
        valid_foreign = [e for e in stored if e["country"] != "IR"]
    right = dedup(iranian + valid_ir + [e for e in custom if e["country"] == "IR"])
    left = dedup((valid_foreign if valid_foreign else normalize(data.get("foreign")))
                 + [e for e in custom if e["country"] != "IR"])
    return right, left


# ---------- پرس‌وجوی مستقیم از هر DNS (بدون کش سیستم) ----------
def build_query(host, txid):
    qname = b"".join(bytes([len(p)]) + p.encode("idna") for p in host.rstrip(".").split(".")) + b"\x00"
    return struct.pack(">HHHHHH", txid, 0x0100, 1, 0, 0, 0) + qname + struct.pack(">HH", 1, 1)


def parse_response(data, txid):
    if len(data) < 12:
        return []
    rid, _flags, qd, an, _ns, _ar = struct.unpack(">HHHHHH", data[:12])
    if rid != txid:
        return []
    pos = 12

    def skip_name(p):
        while p < len(data):
            length = data[p]
            if length == 0:
                return p + 1
            if length & 0xC0 == 0xC0:
                return p + 2
            p += length + 1
        return p

    for _ in range(qd):
        pos = skip_name(pos) + 4
    ips = []
    for _ in range(an):
        pos = skip_name(pos)
        if pos + 10 > len(data):
            break
        rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[pos:pos + 10])
        pos += 10
        rdata = data[pos:pos + rdlen]
        if rtype == 1 and rdlen == 4:
            ips.append(socket.inet_ntoa(rdata))
        pos += rdlen
    return ips


def query_dns(server, host, timeout=2.0):
    txid = random.randint(0, 65535)
    start = time.time()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(build_query(host, txid), (server, 53))
            while True:
                data, _addr = sock.recvfrom(2048)
                ips = parse_response(data, txid)
                if ips:
                    return round((time.time() - start) * 1000), ips[0]
                if time.time() - start > timeout:
                    return None, None
    except Exception:
        return None, None


# ---------- اعمال DNS روی ویندوز ----------
def is_admin():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_ps(script):
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "PowerShell error").strip())
    return proc.stdout.strip()


def current_interface():
    script = (
        "$c=Get-NetIPConfiguration | Where-Object {$_.IPv4DefaultGateway -ne $null} | Select-Object -First 1;"
        "if(-not $c){exit 2};"
        "$dns=@((Get-DnsClientServerAddress -InterfaceIndex $c.InterfaceIndex -AddressFamily IPv4).ServerAddresses);"
        "$guid=(Get-NetAdapter -InterfaceIndex $c.InterfaceIndex).InterfaceGuid;"
        "$ns=(Get-ItemProperty -Path \"HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\$guid\" "
        "-Name NameServer -ErrorAction SilentlyContinue).NameServer;"
        "[pscustomobject]@{Alias=$c.InterfaceAlias;Index=$c.InterfaceIndex;Dns=$dns;Dhcp=[string]::IsNullOrEmpty($ns)}"
        " | ConvertTo-Json -Compress")
    return json.loads(run_ps(script))


def set_dns(index, servers):
    if servers:
        joined = ",".join(f"'{s}'" for s in servers)
        run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {int(index)} -ServerAddresses {joined};"
               "Clear-DnsClientCache")
    else:
        run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {int(index)} -ResetServerAddresses;"
               "Clear-DnsClientCache")


class App:
    def __init__(self, root):
        self.root = root
        self.data = load_data()
        self.right, self.left = sides_from_data(self.data)
        self.results = {}          # ip -> (ms, resolved_ip)
        self.selected = None       # entry انتخاب‌شده
        self.applied = None        # {index, alias, previous, dhcp, entry}
        self.sort_mode = None      # None | 'asc' | 'desc'
        self.busy = False

        root.title("تست سرعت DNS")
        root.geometry("1080x680")
        root.minsize(760, 480)

        self.status = tk.Label(root, text="● متصل نیست", anchor="e", relief="sunken", fg="red")
        self.status.pack(side="bottom", fill="x")

        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True)
        test_tab, register_tab = tk.Frame(notebook), tk.Frame(notebook)
        notebook.add(test_tab, text="تست")
        notebook.add(register_tab, text="ثبت")

        top = tk.Frame(test_tab)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text="URL:").pack(side="left")
        self.url = tk.Entry(top)
        self.url.pack(side="left", fill="x", expand=True, padx=6)
        self.url.bind("<Return>", lambda _e: self.start_test())
        self.test_btn = tk.Button(top, text="تست", command=self.start_test)
        self.test_btn.pack(side="left")
        tk.Button(top, text="سریع‌ترین ↑", command=lambda: self.set_sort("asc")).pack(side="left", padx=4)
        tk.Button(top, text="کندترین ↓", command=lambda: self.set_sort("desc")).pack(side="left")
        self.connect_btn = tk.Button(top, text="اتصال", command=self.connect_selected)
        self.connect_btn.pack(side="left", padx=4)
        tk.Button(top, text="قطع اتصال", command=self.disconnect).pack(side="left")

        self.result = tk.Label(test_tab, text="", anchor="e")
        self.result.pack(fill="x", padx=8)

        paned = ttk.PanedWindow(test_tab, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=8, pady=6)
        left_frame, right_frame = tk.Frame(paned), tk.Frame(paned)
        paned.add(left_frame, weight=3)    # چپ: معتبرهای جهان
        paned.add(right_frame, weight=2)   # راست: ایرانی‌ها

        tk.Label(left_frame, text="DNSهای معتبر جهان (Valid)", anchor="e").pack(fill="x")
        filter_row = tk.Frame(left_frame)
        filter_row.pack(fill="x", pady=2)
        tk.Label(filter_row, text="کشور:").pack(side="right")
        self.country_filter = ttk.Combobox(filter_row, state="readonly", width=18)
        self.country_filter.pack(side="right", padx=4)
        self.country_filter.bind("<<ComboboxSelected>>", lambda _e: self.populate_left())
        self.left_count = tk.Label(filter_row, text="")
        self.left_count.pack(side="left")
        self.left_tree = self.make_tree(left_frame, "left")

        tk.Label(right_frame, text="🇮🇷 DNSهای ایرانی", anchor="e").pack(fill="x")
        self.right_count = tk.Label(right_frame, text="", anchor="e")
        self.right_count.pack(fill="x", pady=2)
        self.right_tree = self.make_tree(right_frame, "right")

        # تب ثبت
        tk.Label(register_tab, text="نام DNS:", anchor="e").pack(fill="x", padx=8, pady=(12, 2))
        self.name_entry = tk.Entry(register_tab, width=40, justify="right")
        self.name_entry.pack(anchor="e", padx=8)
        tk.Label(register_tab, text="IP DNS:", anchor="e").pack(fill="x", padx=8, pady=(10, 2))
        self.ip_entry = tk.Entry(register_tab, width=40)
        self.ip_entry.pack(anchor="e", padx=8)
        tk.Label(register_tab, text="کد کشور (اختیاری، مثل IR یا US):", anchor="e").pack(fill="x", padx=8, pady=(10, 2))
        self.country_entry = tk.Entry(register_tab, width=40)
        self.country_entry.pack(anchor="e", padx=8)
        for widget in (self.name_entry, self.ip_entry, self.country_entry):
            widget.bind("<Return>", lambda _e: self.add_dns())
            widget.bind("<FocusIn>", lambda _e: self.clear_tick())
        tk.Button(register_tab, text="ثبت", command=self.add_dns).pack(anchor="e", padx=8, pady=10)
        self.update_btn = tk.Button(register_tab, text="به‌روزرسانی فهرست DNS", command=self.start_update)
        self.update_btn.pack(anchor="e", padx=8)
        tk.Label(register_tab, anchor="e", justify="right",
                 text="مرجع: فهرست Valid سایت public-dns.info — ایرانی‌ها جدا در سمت راست، بقیه در سمت چپ."
                 ).pack(fill="x", padx=8, pady=8)

        self.refresh_country_filter()
        self.populate_all()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(300, self.apply_pending)

    # ---------- نمایش ----------
    def make_tree(self, parent, side):
        frame = tk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=("flag", "name", "ip", "ms"), show="headings", selectmode="browse")
        for col, title, width in (("flag", "پرچم", 52), ("name", "نام", 210), ("ip", "IP", 130), ("ms", "زمان", 110)):
            tree.heading(col, text=title)
            tree.column(col, width=width, anchor="center" if col != "name" else "w", stretch=(col == "name"))
        tree.tag_configure("good", foreground="green")
        tree.tag_configure("bad", foreground="red")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tree.bind("<<TreeviewSelect>>", lambda _e, s=side: self.on_select(s))
        tree.bind("<Double-1>", lambda _e: self.connect_selected())
        return tree

    def sorted_entries(self, entries):
        if not self.sort_mode:
            return list(entries)
        def key(e):
            ms = self.results.get(e["ip"], (None, None))[0]
            return (ms is None, ms if ms is not None else 0)
        return sorted(entries, key=key, reverse=(self.sort_mode == "desc"))

    def fill_tree(self, tree, side, entries):
        tree.delete(*tree.get_children())
        for e in self.sorted_entries(entries):
            ms = self.results.get(e["ip"], (None, None))[0] if e["ip"] in self.results else "—"
            tag = ""
            if ms != "—":
                tag = "good" if ms is not None and ms < 300 else "bad"
            tree.insert("", "end", iid=f"{side}:{e['ip']}",
                        values=(flag(e["country"]), e["name"], e["ip"],
                                f"{ms} ms" if isinstance(ms, int) else ("خارج از دسترس" if ms is None else ms)),
                        tags=(tag,) if tag else ())

    def visible_left(self):
        chosen = self.country_filter.get()
        if not chosen or chosen == "همه کشورها":
            return self.left
        code = chosen.split()[-1]
        return [e for e in self.left if e["country"] == code]

    def populate_left(self):
        visible = self.visible_left()
        self.fill_tree(self.left_tree, "left", visible)
        self.left_count.config(text=f"{len(visible)} از {len(self.left)} DNS")

    def populate_all(self):
        self.populate_left()
        self.fill_tree(self.right_tree, "right", self.right)
        self.right_count.config(text=f"{len(self.right)} DNS ایرانی")

    def refresh_country_filter(self):
        codes = sorted({e["country"] for e in self.left if e["country"]})
        self.country_filter["values"] = ["همه کشورها"] + [f"{flag(c)} {c}" for c in codes]
        self.country_filter.set("همه کشورها")

    def set_sort(self, mode):
        self.sort_mode = mode
        self.populate_all()

    def set_status(self, text, color="red"):
        self.status.config(text=text, fg=color)

    def clear_tick(self):
        if self.status.cget("text").startswith("✓"):
            self.set_status("● متصل نیست" if not self.applied else self.status.cget("text"),
                            "red" if not self.applied else "green")

    # ---------- انتخاب و اتصال ----------
    def on_select(self, side):
        tree = self.right_tree if side == "right" else self.left_tree
        other = self.left_tree if side == "right" else self.right_tree
        chosen = tree.selection()
        if not chosen:
            return
        if other.selection():
            other.selection_remove(other.selection())
        ip = chosen[0].split(":", 1)[1]
        pool = self.right if side == "right" else self.left
        self.selected = next((e for e in pool if e["ip"] == ip), None)
        if self.selected and not self.applied:
            e = self.selected
            self.set_status(f"● انتخاب شد: {flag(e['country'])} {e['name']} {e['ip']} — برای اتصال دکمه «اتصال» را بزن",
                            "darkorange")

    def connect_selected(self):
        if not self.selected:
            messagebox.showwarning("DNS", "اول یک DNS را از فهرست انتخاب کن.")
            return
        self.connect(self.selected)

    def connect(self, chosen):
        if os.name != "nt":
            self.set_status("● اتصال فقط روی ویندوز کار می‌کند", "red")
            return
        if not is_admin():
            if messagebox.askyesno("دسترسی ادمین",
                                   "برای ست کردن DNS دسترسی ادمین لازم است.\n"
                                   "برنامه با دسترسی ادمین دوباره اجرا شود و به همین DNS وصل شود؟"):
                with open(PENDING_PATH, "w", encoding="utf-8") as f:
                    json.dump(chosen, f, ensure_ascii=False)
                import ctypes
                args = "" if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
                ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, APP_DIR, 1)
                self.root.destroy()
            return
        try:
            if self.applied:  # اول حالت قبلِ اتصال قبلی را نگه دار، فقط سرور عوض شود
                info = self.applied
            else:
                iface = current_interface()
                info = {"index": iface["Index"], "alias": iface["Alias"],
                        "previous": iface.get("Dns") or [], "dhcp": bool(iface.get("Dhcp"))}
            set_dns(info["index"], [chosen["ip"]])
            info["entry"] = chosen
            self.applied = info
            self.set_status(f"● وصل به {flag(chosen['country'])} {chosen['name']} {chosen['ip']}", "green")
        except Exception as exc:
            self.set_status(f"● اتصال انجام نشد: {exc}", "red")

    def disconnect(self):
        if not self.applied:
            self.set_status("● متصل نیست", "red")
            return
        try:
            set_dns(self.applied["index"], [] if self.applied["dhcp"] else self.applied["previous"])
            self.applied = None
            self.set_status("● قطع شد و DNS به حالت قبل برگشت", "red")
        except Exception as exc:
            self.set_status(f"● برگشت به حالت قبل انجام نشد: {exc}", "red")

    def apply_pending(self):
        if os.path.exists(PENDING_PATH) and is_admin():
            try:
                with open(PENDING_PATH, encoding="utf-8") as f:
                    chosen = json.load(f)
                os.remove(PENDING_PATH)
                self.selected = chosen
                self.connect(chosen)
            except Exception:
                pass

    def on_close(self):
        if self.applied:
            try:
                set_dns(self.applied["index"], [] if self.applied["dhcp"] else self.applied["previous"])
            except Exception as exc:
                if not messagebox.askyesno("برگشت DNS",
                                           f"DNS به حالت قبل برنگشت:\n{exc}\nباز هم برنامه بسته شود؟"):
                    return
        self.root.destroy()

    # ---------- تست ----------
    def start_test(self):
        if self.busy:
            return
        host = self.url.get().strip().replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
        if not host:
            messagebox.showwarning("تست DNS", "آدرس سایت (URL) را وارد کن.")
            return
        entries = dedup(self.right + self.visible_left())
        self.busy = True
        self.test_btn.config(state="disabled")
        self.results = {}
        self.populate_all()
        self.set_status(f"● در حال تست {len(entries)} DNS برای {host} …", "darkorange")
        threading.Thread(target=self._test_worker, args=(host, entries), daemon=True).start()

    def _test_worker(self, host, entries):
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=128) as pool:
            futures = {pool.submit(query_dns, e["ip"], host): e for e in entries}
            for future in concurrent.futures.as_completed(futures):
                e = futures[future]
                ms, resolved = future.result()
                self.results[e["ip"]] = (ms, resolved)
                done += 1
                if done % 100 == 0 or done == len(entries):
                    self.root.after(0, self._test_progress, done, len(entries))
        self.root.after(0, self._test_done, host)

    def _test_progress(self, done, total):
        self.set_status(f"● تست: {done} از {total}", "darkorange")

    def _test_done(self, host):
        self.busy = False
        self.test_btn.config(state="normal")
        good = [(ms, ip) for ms, ip in self.results.values() if ms is not None]
        if good:
            _ms, resolved = min(good)
            self.result.config(text=f"IP سایت {host}: {resolved}")
        else:
            self.result.config(text=f"IP سایت {host}: هیچ DNSای جواب نداد")
        self.populate_all()
        if not self.applied:
            self.set_status(f"● تست تمام شد: {len(good)} از {len(self.results)} DNS جواب دادند", "green")

    # ---------- ثبت و به‌روزرسانی ----------
    def add_dns(self):
        name, ip = self.name_entry.get().strip(), self.ip_entry.get().strip()
        country = self.country_entry.get().strip().upper()
        if not name or not ip:
            self.set_status("⚠ هر دو فیلد نام و IP الزامی است", "red")
            return
        try:
            if ipaddress.ip_address(ip).version != 4:
                raise ValueError
        except ValueError:
            self.set_status("⚠ IP واردشده معتبر نیست", "red")
            return
        custom = normalize(self.data.get("custom"))
        if ip not in {e["ip"] for e in custom}:
            custom.append(entry(name, ip, country))
            self.data["custom"] = custom
            save_data(self.data)
        self.right, self.left = sides_from_data(self.data)
        self.refresh_country_filter()
        self.populate_all()
        self.name_entry.delete(0, "end")
        self.ip_entry.delete(0, "end")
        self.country_entry.delete(0, "end")
        self.set_status(f"✓ {flag(country)} {name} {ip} اضافه و ذخیره شد", "green")

    def start_update(self):
        if self.busy:
            return
        self.busy = True
        self.update_btn.config(state="disabled")
        self.set_status("● در حال گرفتن فهرست Valid از public-dns.info …", "darkorange")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self):
        try:
            request = urllib.request.Request(VALID_URL, headers={"User-Agent": "dns-tester"})
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
            iranian, foreign = parse_valid(payload)
            self.root.after(0, self._update_done, iranian, foreign, None)
        except Exception as exc:
            self.root.after(0, self._update_done, [], [], exc)

    def _update_done(self, iranian, foreign, error):
        self.busy = False
        self.update_btn.config(state="normal")
        if error is not None:
            self.set_status(f"● دسترسی به مرجع نیست: {error}", "red")
            return
        old_ips = {e["ip"] for e in normalize(self.data.get("valid"))}
        fetched = iranian + foreign
        new_ips = {e["ip"] for e in fetched}
        added = len(new_ips - old_ips)
        self.data["valid"] = fetched
        self.data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save_data(self.data)
        self.right, self.left = sides_from_data(self.data)
        self.refresh_country_filter()
        self.populate_all()
        if old_ips and added == 0:
            text = f"● فهرست به‌روز است: {len(fetched)} DNS معتبر ({len(iranian)} ایرانی جدا شد)"
        elif old_ips:
            text = f"● {added} DNS تازه اضافه شد؛ مجموع {len(fetched)} معتبر ({len(iranian)} ایرانی جدا شد)"
        else:
            text = f"● {len(fetched)} DNS معتبر گرفته شد؛ {len(iranian)} ایرانی در سمت راست جدا شد"
        self.set_status(text, "green")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
