# Poll ENCG Spot student page every 30s; WhatsApp (CallMeBot) on change.
# Secrets: ENCG_USER, ENCG_PASS, CALLMEBOT_PHONE, CALLMEBOT_KEY (never hard-code).
import hashlib, http.cookiejar, os, re, time
import urllib.parse, urllib.request
from html.parser import HTMLParser

TARGET = "https://encgspot.uh1.ac.ma/etudiant/ip"
POLL_SECONDS = 30
USER = os.environ.get("ENCG_USER", "")
PASS = os.environ.get("ENCG_PASS", "")
PHONE = os.environ.get("CALLMEBOT_PHONE", "")
KEY = os.environ.get("CALLMEBOT_KEY", "")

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
    name = inp["name"]; typ = (inp.get("type") or "text").lower()
    if typ == "password":
      fields[name] = PASS
    elif typ in ("text", "email"):
      fields[name] = USER
    elif inp.get("value"):
      fields[name] = inp["value"]
  action = urllib.parse.urljoin(page_url, p.action or page_url)
  print("login form found, submitting to", action, flush=True)
  fetch(action, urllib.parse.urlencode(fields).encode())
  return True

def get_page():
  url, html = fetch(TARGET)
  if try_login(html, url):
    url, html = fetch(TARGET)
  return html

def normalize(html):
  html = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S | re.I)
  text = re.sub(r"<[^>]+>", " ", html)
  return re.sub(r"\s+", " ", text).strip()

def notify(msg):
  if not (PHONE and KEY):
    print("CALLMEBOT_PHONE/CALLMEBOT_KEY not set; skipping WhatsApp:", msg, flush=True); return
    q = urllib.parse.urlencode({"phone": PHONE, "text": msg, "apikey": KEY})
  try:
    with urllib.request.urlopen("https://api.callmebot.com/whatsapp.php?" + q, timeout=25) as r:
      print("CallMeBot:", r.status, r.read()[:200], flush=True)
  except Exception as e:
    print("CallMeBot failed:", e, flush=True)

def main():
  if not (USER and PASS):
    print("WARNING: ENCG_USER/ENCG_PASS secrets are empty", flush=True)
    previous = None
  while True:
    try:
      digest = hashlib.sha256(normalize(get_page()).encode()).hexdigest()
      print(time.strftime("%H:%M:%S"), digest[:12], flush=True)
      if previous is not None and digest != previous:
        notify("ENCG Spot: page changed! Check your notes: " + TARGET)
      previous = digest
    except Exception as e:
      print("fetch error:", e, flush=True)
    time.sleep(POLL_SECONDS)

if __name__ == "__main__":
  main()
  
  
