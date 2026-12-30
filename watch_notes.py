#!/usr/bin/env python3
import os,time,json,hashlib,requests,re
BASE="https://encgspot.uh1.ac.ma";LOGIN=BASE+"/login";NOTES=BASE+"/etudiant/ip"
USER=os.environ["ENCG_USER"];PASS=os.environ["ENCG_PASS"];TOPIC=os.environ["NTFY_TOPIC"]
def notify(m):
 print(m,flush=True);requests.post(f"https://ntfy.sh/{TOPIC}",data=m.encode(),timeout=20)
def fetch(s):
 r=s.get(NOTES,timeout=20)
 if "Mes notes" not in r.text:
  p=s.get(LOGIN,timeout=20);tok=re.search(r'name="_csrf_token" value="([^"]+)"',p.text).group(1)
  s.post(BASE+"/login_check",data={"_username":USER,"_password":PASS,"_csrf_token":tok},timeout=20)
  r=s.get(NOTES,timeout=20)
 print(time.strftime("%H:%M:%S"),r.url,len(r.text),"Mes notes" in r.text,flush=True)
 return hashlib.sha256(re.sub(r'\s+',' ',r.text).encode()).hexdigest()[:10],r.text
s=requests.Session();s.headers["User-Agent"]="Mozilla/5.0";old=None
while True:
 try:
  h,t=fetch(s)
  if old and h!=old: notify("ENCG Spot Mes notes CHANGED!")
  old=h
 except Exception as e: print("error",e,flush=True)
 time.sleep(30)
