"""Rebuild site/ (artifact layout, base64 .txt) from the website copy. usage: restore_site.py repo/public site"""
import sys,os,json,base64,shutil
pub,site=sys.argv[1:3]
c=json.load(open(pub+"/catalog.json"))
def b(rel):
    dst=os.path.join(site,rel+".txt");os.makedirs(os.path.dirname(dst),exist_ok=True)
    open(dst,"w").write(base64.b64encode(open(os.path.join(pub,rel),"rb").read()).decode());return rel+".txt"
for p in c["products"]:
    for w in p["web"]:
        if w.get("file"): w["file"]=b(w["file"])
    if p.get("preview"): p["preview"]=b(p["preview"])
    if p["download"]: p["download"]=b(p["download"])
    d=f"products/{p['slug']}/";os.makedirs(os.path.join(site,d),exist_ok=True)
    shutil.copy2(os.path.join(pub,p["cover"]),os.path.join(site,p["cover"]))
    if os.path.exists(f"{pub}/{d}game.bin"): b(d+"game.bin")
    if os.path.exists(f"{pub}/{d}icon.png"): shutil.copy2(f"{pub}/{d}icon.png",f"{site}/{d}icon.png")
json.dump(c,open(site+"/catalog.json","w"),indent=1)
for f in("journal.json","toys.json"): shutil.copy2(f"{pub}/{f}",f"{site}/{f}")
