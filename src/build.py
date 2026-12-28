"""Build the installable site from data/data.json and src/briefing.json.

Usage: python3 -I src/build.py            (run from the repo root)
Writes index.html and version.json.
"""
import json, os, re, datetime

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = lambda *a: os.path.join(root, *a)
data = json.load(open(p("data", "data.json")))
data["briefing"] = json.load(open(p("src", "briefing.json")))
now = datetime.datetime.now(datetime.timezone.utc)
data["built"] = now.strftime("%Y-%m-%dT%H:%MZ")

frag = open(p("src", "app_template.html")).read()
marker = "/*__DATA__*/null"
assert marker in frag, "template is missing the data marker"
frag = frag.replace(marker, json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
m = re.search(r"<title>.*?</title>\n?", frag)
title = m.group(0); frag = frag.replace(title, "")
stamp = now.strftime("%Y%m%d%H%M%S")
head = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{title}<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="Leading, coincident and lagging recession indicators with a deep look at U.S. unemployment. Official BLS, BEA and Federal Reserve data.">
<meta name="theme-color" content="#EDF0F2" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0E1419" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="icon" href="icon-180.png">
<link rel="manifest" href="manifest.webmanifest">
<style>:root{{padding-top:env(safe-area-inset-top,0px)}}body{{margin:0}}[hidden]{{display:none!important}}</style>
</head>
<body>
"""
# Self-update: iOS home-screen apps keep stale copies, so the page compares its build stamp
# with version.json (fetched past the cache) and reloads when a newer build is out.
updater = """<script>
(function(){var me=%s;function check(){fetch('version.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.json()}).then(function(v){if(v&&v.build&&v.build!==me){location.replace(location.pathname+'?v='+v.build+location.hash)}}).catch(function(){})}
check();document.addEventListener('visibilitychange',function(){if(!document.hidden)check()});})();
</script>
""" % json.dumps(stamp)
open(p("index.html"), "w").write(head + frag + "\n" + updater + "</body>\n</html>\n")
json.dump({"build": stamp}, open(p("version.json"), "w"))
print(f"wrote index.html ({os.path.getsize(p('index.html')):,} bytes), build {stamp}")
