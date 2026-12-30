# Poll ENCG Spot student page every 30s; ntfy push on change.
# Secrets: ENCG_USER, ENCG_PASS, NTFY_TOPIC (never hard-code).
# Subscribe to NTFY_TOPIC in the ntfy app (https://ntfy.sh) to get alerts.
import hashlib, http.cookiejar, os, re, time
import urllib.parse, urllib.request
from html.parser import HTMLParser

TARGET = "https://encgspot.uh1.ac.ma/etudiant/ip"
POLL_SECONDS = 30
USER = os.environ.get("ENCG_USER", "")
PASS = os.environ.get("ENCG_PASS", "")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip().strip("/")
NTFY_SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-Agent", "Mozilla/5.0 encgspot-watcher")]

class FormParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.action = ""; self.method = "get"; self.inputs = []; self.seen = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form" and not self.seen:
            self.seen = True; self.action = a.get("action", ""); self.method = (a.get("method") or "get").lower()
        elif tag == "input" and self.seen and a.get("name"):
            self.inputs.append(a)

def fetch(url, data=None):
    with opener.open(urllib.request.Request(url, data=data), timeout=25) as r:
        return r.geturl(), r.read().decode("utf-8", "replace")

def try_login(html, page_url):
    if not (USER and PASS) or "password" not in html.lower():
        return False
    p = FormParser(); p.feed(html); fields = {}
    for inp in p.inputs:
        n = inp.get("name", ""); t = (inp.get("type") or "text").lower()
        if t == "password": fields[n] = PASS
        elif t in ("text", "email", "number", "") and any(k in n.lower() for k in ("user", "login", "email", "cne", "code", "ident")):
            fields[n] = USER
        else: fields[n] = inp.get("value", "")
    action = urllib.parse.urljoin(page_url, p.action or page_url)
    data = urllib.parse.urlencode(fields).encode()
    if p.method == "post": fetch(action, data=data)
    else: fetch(action + "?" + data.decode())
    return True

def notes_text(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text).strip()

def notify(msg):
    if not NTFY_TOPIC:
        print("NTFY_TOPIC not set; would notify:", msg); return
    url = f"{NTFY_SERVER}/{urllib.parse.quote(NTFY_TOPIC)}"
    req = urllib.request.Request(url, data=msg.encode(), headers={
        "Title": "ENCG Spot changed", "Priority": "high", "Tags": "school", "Click": TARGET})
    with urllib.request.urlopen(req, timeout=25) as r:
        print("ntfy:", r.status, r.read().decode("utf-8", "replace")[:200])

def main():
    previous = None
    while True:
        try:
            url, html = fetch(TARGET)
            if "password" in html.lower() and try_login(html, url):
                url, html = fetch(TARGET)
            text = notes_text(html)
            digest = hashlib.sha256(text.encode()).hexdigest()
            print(time.strftime("%H:%M:%S"), url, len(text), digest[:12], flush=True)
            if previous is not None and digest != previous:
                notify(f"ENCG Spot page changed! Check your notes: {TARGET}")
            previous = digest
        except Exception as e:
            print("error:", e, flush=True)
        time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()
