#!/usr/bin/env python3
"""Check SEO and notify IndexNow only after the deployed sitemap matches."""
import argparse
import json
import sys
import time
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import xml.etree.ElementTree as ET

NS={"s":"http://www.sitemaps.org/schemas/sitemap/0.9","x":"http://www.w3.org/1999/xhtml"}
BOTS=("Googlebot","bingbot","OAI-SearchBot","ChatGPT-User","Claude-SearchBot","Claude-User","PerplexityBot","Perplexity-User")
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canon=[]; self.alts={}; self.feeds=[]; self.h1=0; self.lang=""; self.ld=[]; self.buf=None; self.noindex=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="html": self.lang=a.get("lang","")
        if tag=="h1": self.h1+=1
        if tag=="link":
            if a.get("rel")=="canonical": self.canon.append(a.get("href"))
            if a.get("rel")=="alternate" and a.get("hreflang"): self.alts[a["hreflang"]]=a.get("href")
            if a.get("type")=="application/rss+xml": self.feeds.append(a.get("href"))
        if tag=="meta" and a.get("name","").lower()=="robots": self.noindex |= "noindex" in a.get("content","").lower()
        if tag=="script" and a.get("type")=="application/ld+json": self.buf=[]
    def handle_data(self,data):
        if self.buf is not None: self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.buf is not None:
            self.ld.append(json.loads("".join(self.buf))); self.buf=None

def sitemap(data,host):
    entries={}
    for x in ET.fromstring(data).findall("s:url",NS):
        u=x.findtext("s:loc",namespaces=NS)
        if not u or urlsplit(u).scheme!="https" or urlsplit(u).netloc!=host or u in entries:
            raise ValueError("Invalid or duplicate sitemap URL: "+str(u))
        entries[u]={"lastmod":x.findtext("s:lastmod",namespaces=NS),"alts":{a.attrib["hreflang"]:a.attrib["href"] for a in x.findall("x:link",NS)}}
    if not entries: raise ValueError("Empty sitemap")
    return entries

def local(root,u):
    p=urlsplit(u).path
    return root/(p.lstrip("/") + ("index.html" if p.endswith("/") else ""))

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Oaklane-SEO-Check/1.0","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=20) as r:
        if r.status!=200: raise ValueError(f"{url}: HTTP {r.status}")
        if urlsplit(r.geturl()).netloc!=urlsplit(url).netloc: raise ValueError(f"{url}: unexpected redirect")
        return r.read(),r.headers

def page(data,url,alts):
    p=Page(); p.feed(data.decode("utf-8"))
    if p.canon!=[url] or p.h1!=1 or p.noindex or p.alts!=alts or not p.ld:
        raise ValueError(f"{url}: check canonical, H1, robots, hreflang, JSON-LD")
    if alts and alts.get(p.lang)!=url: raise ValueError(url+": no self alternate")
    return p

def schema_types(value):
    """Return every schema.org type in a JSON-LD object, list or @graph."""
    found=set()
    if isinstance(value,dict):
        value_type=value.get("@type")
        if isinstance(value_type,list): found.update(value_type)
        elif isinstance(value_type,str): found.add(value_type)
        for child in value.values(): found.update(schema_types(child))
    elif isinstance(value,list):
        for child in value: found.update(schema_types(child))
    return found

def validate(root,entries):
    pages={}
    article_urls=set()
    for u,x in entries.items():
        p=page(local(root,u).read_bytes(),u,x["alts"])
        pages[u]=p
        for other in x["alts"].values():
            if entries.get(other,{}).get("alts")!=x["alts"]: raise ValueError(u+": nonreciprocal hreflang")
        for feed in p.feeds:
            feed=urljoin(u,feed)
            for item in ET.parse(local(root,feed)).getroot().findall("./channel/item/link"):
                if item.text not in entries: raise ValueError(u+": RSS item missing from sitemap")
                article_urls.add(item.text)
    for u in article_urls:
        types=set().union(*(schema_types(item) for item in pages[u].ld))
        if "BlogPosting" not in types or "BreadcrumbList" not in types:
            raise ValueError(u+": published RSS article needs BlogPosting and BreadcrumbList JSON-LD")
    print(f"Local SEO: {len(entries)} sitemap URLs validated.",flush=True)

def robots_check(body,entries):
    rp=urllib.robotparser.RobotFileParser()
    rp.parse(body.decode("utf-8").splitlines())
    blocked=[b for b in BOTS if any(not rp.can_fetch(b,u) for u in entries)]
    print("Robots.txt search agents:",", ".join(b+"="+("BLOCK" if b in blocked else "ALLOW") for b in BOTS),flush=True)
    if blocked: raise ValueError("robots.txt blocks search agents: "+", ".join(blocked))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path); p.add_argument("host"); p.add_argument("key")
    p.add_argument("--state",type=Path,default=Path(".seo-state/indexnow.json"))
    p.add_argument("--local-only",action="store_true"); p.add_argument("--all",action="store_true")
    a=p.parse_args()
    origin="https://"+a.host
    entries=sitemap((a.root/"sitemap.xml").read_bytes(),a.host)
    validate(a.root,entries)
    robots_check((a.root/"robots.txt").read_bytes(),entries)
    if a.local_only: return
    if (a.root/(a.key+".txt")).read_text(encoding="utf-8").strip()!=a.key: raise ValueError("Local key missing or invalid")
    state=json.loads(a.state.read_text(encoding="utf-8")) if a.state.exists() else {}
    changed=[u for u,x in entries.items() if a.all or state.get(u)!=x]
    removed=[u for u in state if u not in entries and urlsplit(u).netloc==a.host]
    for i in range(4):
        try:
            live=sitemap(fetch(origin+"/sitemap.xml")[0],a.host)
            if live!=entries: raise ValueError("Live sitemap differs from local build")
            if fetch(origin+"/"+a.key+".txt")[0].decode("utf-8").strip()!=a.key: raise ValueError("Live key mismatch")
            robots_check(fetch(origin+"/robots.txt")[0],entries)
            # Verify public status and indexability for new/updated pages. When nothing changed, check the homepage.
            for u in changed or [origin+"/"]:
                data,headers=fetch(u)
                if "noindex" in headers.get("X-Robots-Tag","").lower(): raise ValueError(u+": X-Robots-Tag noindex")
                page(data,u,entries[u]["alts"])
            break
        except Exception as e:
            print("Public verification:",e,flush=True)
            if i==3: raise SystemExit("Deployment not verified; IndexNow not sent.")
            time.sleep(20)
    print("Public sitemap, robots, key and changed pages verified.",flush=True)
    print("Note: robots.txt checks do not prove access for verified bots at the CDN/WAF.",flush=True)
    urls=changed+removed
    if not urls:
        print("No changes since last successful submission.")
        return
    for start in range(0,len(urls),10000):
        payload={"host":a.host,"key":a.key,"keyLocation":origin+"/"+a.key+".txt","urlList":urls[start:start+10000]}
        req=urllib.request.Request("https://api.indexnow.org/indexnow",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json; charset=utf-8"},method="POST")
        with urllib.request.urlopen(req,timeout=30) as r:
            print(f"IndexNow HTTP {r.status}; submitted {len(payload['urlList'])} URLs.",flush=True)
            if r.status not in (200,202): raise ValueError("IndexNow submission not accepted")
    a.state.parent.mkdir(parents=True,exist_ok=True)
    a.state.write_text(json.dumps(entries,sort_keys=True),encoding="utf-8")
    print("Submission is not proof of indexing.")
if __name__=="__main__":
    main()
