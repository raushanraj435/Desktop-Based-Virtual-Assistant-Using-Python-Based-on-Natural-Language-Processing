"""
tools/app_launcher.py

Finds EVERY app installed on this Windows laptop (the same list as the Start
menu, including Microsoft Store apps) and opens / closes them by name.

    "open chrome"  "chrome kholo"  "whatsapp chalao"  "vs code kholo"
    "chrome band karo"  "refresh apps"  "how many apps do you know"

How it works
------------
1. At start-up a background thread asks Windows for the Start-menu app list
   (PowerShell `Get-StartApps`) and caches it in data/installed_apps.json,
   so later start-ups are instant. Say "refresh apps" after installing
   something new.
2. A spoken/typed name is matched against that list: exact name, then whole
   words ("chrome" -> "Google Chrome"), then spelling-tolerant matching
   ("whats app" -> "WhatsApp").
3. Apps are started with the same mechanism the Start menu uses
   (shell:AppsFolder\\<AppID>), which works for classic and Store apps.

handle(text) returns a reply string, or None when the sentence is not an
app command (so the normal NLP pipeline continues).
"""

import difflib
import json
import os
import re
import subprocess
import threading
import time
import webbrowser
from pathlib import Path

try:
    import psutil
except ImportError:          # closing apps needs psutil (already in your project)
    psutil = None

# Programs that are NOT in the Start menu (portable apps etc.):
#   CUSTOM_APPS = {"my tool": r"D:\Tools\mytool.exe"}
CUSTOM_APPS = {}

# Websites you can open by name when no installed app matches.
# Add your own:  "naukri": "https://www.naukri.com"
WEB_SHORTCUTS = {
    "chatgpt": "https://chatgpt.com", "claude": "https://claude.ai",
    "gemini": "https://gemini.google.com", "gmail": "https://mail.google.com",
    "google drive": "https://drive.google.com", "drive": "https://drive.google.com",
    "google maps": "https://maps.google.com", "maps": "https://maps.google.com",
    "linkedin": "https://www.linkedin.com", "twitter": "https://x.com",
    "amazon": "https://www.amazon.in", "flipkart": "https://www.flipkart.com",
    "netflix": "https://www.netflix.com", "wikipedia": "https://www.wikipedia.org",
}

_TLDS = ("com|in|org|net|io|ai|co|edu|gov|app|dev|me|tv|info|ly|xyz|"
         "co\\.in|ac\\.in")
_DOMAIN = re.compile(
    rf"^(?:https?://)?(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:{_TLDS})(?:/\S*)?$")

# Names already handled by the intent classifier / hard-coded tools - the
# launcher leaves these alone so existing behaviour does not change.
SKIP_NAMES = {"calculator", "notepad", "paint", "notes",
              "youtube", "google", "github"}

# What people say  ->  what the app is called in the Start menu
ALIASES = {
    "vs code": "visual studio code", "vscode": "visual studio code",
    "ms word": "word", "ms excel": "excel", "ppt": "powerpoint",
    "power point": "powerpoint", "file manager": "file explorer",
    "explorer": "file explorer", "files": "file explorer",
    "cmd": "command prompt", "whats app": "whatsapp",
}

# Process names that differ from the app name (used when closing apps)
EXE_HINTS = {"word": "winword", "powerpoint": "powerpnt", "edge": "msedge",
             "vs code": "code", "vscode": "code", "visual studio code": "code"}

# Never close these (the terminal running the assistant, Windows itself, ...)
PROTECTED = {"system", "registry", "smss", "csrss", "wininit", "winlogon",
             "services", "lsass", "svchost", "explorer", "dwm", "python",
             "pythonw", "cmd", "powershell", "pwsh", "windowsterminal",
             "conhost", "openconsole"}

_OPEN_PREFIX = re.compile(r"^(?:please\s+)?(?:open|launch|start|run)\s+(.+)$")
_OPEN_SUFFIX = re.compile(
    r"^(.+?)\s+(?:kholo|kolo|khol\s+do|kholdo|khol|chalao|chala\s+do|chalo|"
    r"shuru\s+kar(?:o)?|shuru\s+kro|(?:open|launch|start)\s+(?:karo|kro|kar\s+do))$")
_CLOSE_PREFIX = re.compile(r"^(?:please\s+)?(?:close|quit)\s+(.+)$")
_CLOSE_SUFFIX = re.compile(
    r"^(.+?)\s+(?:band\s+(?:karo|kro|kar\s+do|kardo)|bandh\s+(?:karo|kro)|"
    r"close\s+(?:karo|kro|kar\s+do)|hatao)$")
_REFRESH = re.compile(r"\b(?:refresh|update|scan|reload)\b.*\bapps?\b|"
                      r"\bapps?\b.*\b(?:refresh|update|scan|reload)\b")
_COUNT = re.compile(r"\bhow many apps\b|\bkitne apps\b")

_CACHE_MAX_AGE = 7 * 24 * 3600     # re-scan automatically after a week
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _norm(text):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


def _scan_start_menu():
    """Ask Windows for all Start-menu apps -> [{'name':..., 'appid':...}]"""
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress")
    out = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8",
        timeout=60, creationflags=_NO_WINDOW)
    raw = out.stdout.strip()
    if not raw:
        return []
    data = json.loads(raw)
    if isinstance(data, dict):
        data = [data]
    return [{"name": d["Name"], "appid": d["AppID"]}
            for d in data if d.get("Name") and d.get("AppID")]


class AppLauncher:
    def __init__(self, cache_file, scanner=None, starter=None):
        self.cache_file = Path(cache_file)
        self._scanner = scanner or (_scan_start_menu if os.name == "nt" else (lambda: []))
        self._starter = starter or self._default_start
        self.apps = []
        self._ready = threading.Event()
        threading.Thread(target=self._load, daemon=True).start()

    # ---------------------------------------------------------------- index
    @staticmethod
    def _default_start(appid):
        os.startfile("shell:AppsFolder\\" + appid)

    def _load(self, force=False):
        apps = None
        try:
            if (not force and self.cache_file.exists()
                    and time.time() - self.cache_file.stat().st_mtime < _CACHE_MAX_AGE):
                apps = json.loads(self.cache_file.read_text(encoding="utf-8"))
            if not apps:
                apps = self._scanner()
                if apps:
                    self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                    self.cache_file.write_text(json.dumps(apps, ensure_ascii=False),
                                               encoding="utf-8")
        except Exception:
            apps = apps or []
        for name, path in CUSTOM_APPS.items():
            apps.append({"name": name, "appid": path})
        self.apps = [{**a, "n": _norm(a["name"])} for a in apps]
        self._ready.set()

    def refresh(self):
        self._ready.clear()
        self._load(force=True)
        return f"Done. I now know {len(self.apps)} apps."

    # -------------------------------------------------------------- matching
    def find(self, query):
        """-> (app or None, [ambiguous app names])"""
        q = _norm(query)
        q = ALIASES.get(q, q)
        if not q:
            return None, []
        exact = [a for a in self.apps if a["n"] == q]
        if exact:
            return exact[0], []
        qt = set(q.split())
        subset = [a for a in self.apps if qt <= set(a["n"].split())]
        if subset:
            key = lambda a: (len(a["n"].split()) - len(qt), len(a["n"]))
            subset.sort(key=key)
            ties = [a for a in subset if key(a)[0] == key(subset[0])[0]]
            if len(ties) > 1 and len({a["n"] for a in ties}) > 1:
                return None, [a["name"] for a in ties[:3]]
            return subset[0], []
        flat = {a["n"].replace(" ", ""): a for a in self.apps}
        close = difflib.get_close_matches(q.replace(" ", ""), list(flat), n=1, cutoff=0.8)
        if close:
            return flat[close[0]], []
        return None, []

    # --------------------------------------------------------------- actions
    def _open(self, query):
        app, options = self.find(query)
        if app:
            try:
                self._starter(app["appid"])
                return f"Opening {app['name']}."
            except Exception as exc:
                return f"I could not open {app['name']}: {exc}"
        if options:
            return "I found several apps: " + ", ".join(options) + ". Please say which one."
        try:                                    # maybe it is a website (instagram, ...)
            from tools import browser
            reply = browser.open_site(query)
            if not reply.startswith("I don't know"):
                return reply
        except Exception:
            pass
        url = WEB_SHORTCUTS.get(_norm(query))
        if url:
            webbrowser.open(url)
            return f"Opening {query} in your browser."
        return f"I couldn't find an app called {query} on this laptop."

    def _close(self, query):
        if psutil is None:
            return "Closing apps needs the psutil package."
        app, _ = self.find(query)
        q = _norm(query)
        names = {q, q.replace(" ", ""), ALIASES.get(q, q)}
        if app:
            names |= set(app["n"].split()) | {app["n"].replace(" ", "")}
        names |= {EXE_HINTS[n] for n in list(names) if n in EXE_HINTS}
        names = {n for n in names if len(n) >= 3}

        me = psutil.Process()
        skip_pids = {me.pid} | {p.pid for p in me.parents()}
        exes = set()
        for proc in psutil.process_iter(["pid", "name"]):
            exe = proc.info["name"] or ""
            stem = _norm(exe.rsplit(".", 1)[0]).replace(" ", "")
            if proc.info["pid"] in skip_pids or stem in PROTECTED:
                continue
            if stem in {n.replace(" ", "") for n in names}:
                exes.add(exe)
        if not exes:
            return f"I couldn't find a running app called {query}."
        closed = False
        for exe in sorted(exes):
            polite = subprocess.run(["taskkill", "/im", exe], capture_output=True,
                                    text=True, creationflags=_NO_WINDOW)
            if polite.returncode == 0:
                closed = True
            elif polite.returncode != 128:       # running but refused -> force
                closed |= subprocess.run(["taskkill", "/im", exe, "/f"],
                                         capture_output=True, text=True,
                                         creationflags=_NO_WINDOW).returncode == 0
        return f"Closed {query}." if closed else f"I could not close {query}."

    # --------------------------------------------------------------- public
    def handle(self, text):
        t = _norm(text)
        if not t:
            return None
        if _REFRESH.search(t):
            return self.refresh()
        if _COUNT.search(t):
            self._ready.wait(60)
            return f"I know {len(self.apps)} apps installed on this laptop."

        action = query = None
        for act, patterns in (("open", (_OPEN_PREFIX, _OPEN_SUFFIX)),
                              ("close", (_CLOSE_PREFIX, _CLOSE_SUFFIX))):
            for pat in patterns:
                m = pat.match(t)
                if m:
                    action, query = act, m.group(1)
                    break
            if action:
                break
        if not action:
            return None
        if action == "open":          # "open chatgpt.com" -> open the website
            spoken = re.sub(r"\s+dot\s+", ".", text.lower())      # "chatgpt dot com"
            for token in spoken.split():
                token = token.strip(".,?!;:")
                if _DOMAIN.match(token):
                    url = token if token.startswith("http") else "https://" + token
                    webbrowser.open(url)
                    return f"Opening {token} in your browser."
        self._ready.wait(60)          # make sure the app list has been loaded

        query = re.sub(r"^(?:the|my)\s+|\s+please$", "", query).strip()
        # "whats app" must stay intact, but "spotify app" should become "spotify"
        stripped = re.sub(r"^(?:app|application)\s+|\s+(?:app|application|software)$",
                          "", query).strip()
        if stripped != query:
            found, options = self.find(query)
            if not found and not options:
                query = stripped
        if not query or query in SKIP_NAMES or len(query.split()) > 4:
            return None

        return self._open(query) if action == "open" else self._close(query)
