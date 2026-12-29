"""Build both copies of the shop page from site_src/shop.html.
site/index.html          -> the claude.ai artifact (tools open as artifacts, files are base64 .txt)
repo/public/index.html   -> the public website on Cloudflare (real files, installable as an app)
usage: python3 site_src/build_shop.py  (run from /home/claude)"""
import os
src = open("site_src/shop.html").read()
ART = '<script>window.HOST = "artifact"; window.TOOLS = { hatch: "https://claude.ai/artifact/MzPMRm7moX97DWevYxvYxa", ride: "https://claude.ai/artifact/UPpZCvhQnwyb9LaiY7iUPe", balance: "https://claude.ai/artifact/X7PajEfY1DjrJKj3WSau16", hop: "https://claude.ai/artifact/VQnn5zQGpz55XkSa4gRW2y", wiggle: "https://claude.ai/artifact/RywLMBMoaaPd4nS6radYeq", pond: "https://claude.ai/artifact/85h5FfNZkkNUCAmJXd5pX5", doors: "https://claude.ai/artifact/CxJt6n8jnXGqZmvhFtzQix", caterpillar: "https://claude.ai/artifact/VQS52Jk7Ayvmenk5R3pVyF", hugs: "https://claude.ai/artifact/7S14tzbUvrRudRAmM8BuY5", charm: "https://claude.ai/artifact/Lgkfwjd8Xfeyi39TP4uUko", market: "https://claude.ai/artifact/6Em5c3Vb6ZDkLpE6YbchGh", treasure: "https://claude.ai/artifact/BNmVhkYv1P5UTFrtLY2tzi", blossom: "https://claude.ai/artifact/LL1GgiV5zyy5w6nGvCdj5o", post: "https://claude.ai/artifact/11gjMyoFYReuQ8nfFaLpco", heart: "https://claude.ai/artifact/Q9y5QAQTP9rsPLw6TCbdW3", envelope: "https://claude.ai/artifact/4W7kP2x4jCU6nurVr5oLcK", lantern: "https://claude.ai/artifact/CAzFqmYamxfwDHBtmfcVDM", ice: "https://claude.ai/artifact/CSvxdtb874bc6obRVCVqBg", sled: "https://claude.ai/artifact/4AbeCNeYSGjkcnFRiXjtag", snow: "https://claude.ai/artifact/9bWQ7RzQGqQi44id5P8Y22", gift: "https://claude.ai/artifact/WLQZQM6fBRqzUJwunqzW5g", torch: "https://claude.ai/artifact/GjkvWzARE5WamvCWnAWbCX", echo: "https://claude.ai/artifact/CkmqBqYt3c1u8pPfp8WPZ1", hats: "https://claude.ai/artifact/K17dRF3ktjvHQtzQq76N1J", doodle: "https://claude.ai/artifact/KE3s6dFJQW2m9saZy9Gam3", sculpt: "https://claude.ai/artifact/AuyWaB1MFswxLQc6Uzyces", stack: "https://claude.ai/artifact/5ELRqRw3UhEdrhw7jZgH1z", spot: "https://claude.ai/artifact/JbcssAnpkXChMTvtktXmkv", shelf: "https://claude.ai/artifact/HBKDhzdkkK5bUefDzYffwf", hide: "https://claude.ai/artifact/Q3idBaN6tiht1SzcC2wrVK", bowl: "https://claude.ai/artifact/8wVbSSvujjEp4qp44eUKoa", shadow: "https://claude.ai/artifact/A2WdpL6ztBRyJCbU2moABm", layers: "https://claude.ai/artifact/K7SEug6s3i7K8mHbqgXyoF", town: "https://claude.ai/artifact/VfmKNiTG5QdamoUqijBprW", memory: "https://claude.ai/artifact/NjiQ1yupYs4tUvQXJ44b9h", count: "https://claude.ai/artifact/MepqwqjycBAc2YFqhD6sQC", sort: "https://claude.ai/artifact/ReimNPbNqBXz5xab4xSAMQ", parade: "https://claude.ai/artifact/MPDjxcjsEkhrPrvpkmNGtT", jigsaw: "https://claude.ai/artifact/5t9dCduZ5Zr5dGCKNbmXPP", spin: "https://claude.ai/artifact/FKQ5znniZ4fnTJ21DwZNLx", train: "https://claude.ai/artifact/62Jzc1tx5A1r9HqxdmMJYr", bakery: "https://claude.ai/artifact/M4GZ7zupp3r9ZsyPmi1ynX", bubbles: "https://claude.ai/artifact/Vx4MFHg2ikDgi783RwYz1T", peek: "https://claude.ai/artifact/4Uew8RK7y4UKG6eRuKidPf" };</script>\n'
art = src.replace("<!--HEAD-->\n", "").replace("<!--TAIL-->\n", "").replace("<script>\n/* ---------- words ---------- */", ART + "<script>\n/* ---------- words ---------- */", 1)
open("site/index.html", "w").write(art)

WEB_HEAD = """<meta name="description" content="A playground where kids draw and sculpt their own toys, and grown-ups print them at home on a 3D printer. A new printable toy every morning.">
<meta name="theme-color" content="#FFC93C">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/icons/icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Daily Layer">
"""
WEB_TAIL = """<script>
if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
</script>
"""
title, rest = src.split("\n", 1)
rest = rest.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
rest = rest.replace("<!--HEAD-->\n", WEB_HEAD).replace("<!--TAIL-->\n", WEB_TAIL)
rest = rest.replace("<script>\n/* ---------- words ---------- */", '<script>window.HOST = "web";</script>\n<script>\n/* ---------- words ---------- */', 1)
rest = rest.replace("*{box-sizing:border-box}", "html{color-scheme:light dark}body{margin:0}img{max-width:100%}[hidden]{display:none!important}\n:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}\n*{box-sizing:border-box}", 1)
rest = rest.replace('<svg width="0" height="0" style="position:absolute" aria-hidden="true">', '</head>\n<body>\n<svg width="0" height="0" style="position:absolute" aria-hidden="true">', 1)
web = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n' + title + "\n" + rest.rstrip() + "\n</body>\n</html>\n"
open("repo/public/index.html", "w").write(web)
print("built", len(art), len(web))
