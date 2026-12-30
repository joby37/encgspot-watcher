# Poll ENCG Spot student page every 30s; WhatsApp (GREEN-API) on change.
# Secrets: ENCG_USER, ENCG_PASS, GREEN_ID, GREEN_TOKEN, GREEN_PHONE (never hard-code).
# GREEN_PHONE: your own WhatsApp number in international format, e.g. 2126XXXXXXXX.
import hashlib, http.cookiejar, json, os, re, time
import urllib.parse, urllib.request
from html.parser import HTMLParser

TARGET = "https://encgspot.uh1.ac.ma/etudiant/ip"
POLL_SECONDS = 30
USER = os.environ.get("ENCG_USER", "")
PASS = os.environ.get("ENCG_PASS", "")
GREEN_ID = os.environ.get("GREEN_ID", "")
GREEN_TOKEN = os.environ.get("GREEN_TOKEN", "")
GREEN_PHONE = re.sub(r"\D", "", os.environ.get("GREEN_PHONE", ""))
# Console shows apiUrl like https://7107.api.greenapi.com (first 4 digits of idInstance)
GREEN_API_URL = os.environ.get("GREEN_API_URL", f"https://{GREEN_ID[:4]}.api.greenapi.com" if GREEN_ID else "").rstrip("/")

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
    if not (GREEN_ID and GREEN_TOKEN and GREEN_PHONE):
        print("GREEN_ID/GREEN_TOKEN/GREEN_PHONE not set; would notify:", msg); return
    url = f"{GREEN_API_URL}/waInstance{GREEN_ID}/sendMessage/{GREEN_TOKEN}"
    payload = json.dumps({"chatId": f"{GREEN_PHONE}@c.us", "message": msg}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        print("GREEN-API:", r.status, r.read().decode("utf-8", "replace")[:200])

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
