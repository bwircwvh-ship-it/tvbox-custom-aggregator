import json, os, urllib.request, urllib.error, hashlib, re
from urllib.parse import urlparse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'output'); os.makedirs(OUT,exist_ok=True)
BASE='https://9280.kstore.vip/newwex.json'

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; TVBoxConfigAggregator/1.0)','Accept':'application/json,text/plain,*/*'})
    with urllib.request.urlopen(req,timeout=18) as r: raw=r.read(8*1024*1024).decode('utf-8-sig','replace')
    # tolerate a BOM and basic // comments only outside quoted strings
    raw=raw.strip()
    try: return json.loads(raw)
    except Exception:
        out=[]; in_str=False; esc=False; i=0
        while i<len(raw):
            c=raw[i]
            if in_str:
                out.append(c)
                if esc: esc=False
                elif c=='\\': esc=True
                elif c=='"': in_str=False
                i+=1; continue
            if c=='"': in_str=True; out.append(c); i+=1; continue
            if raw.startswith('//',i):
                j=raw.find('\n',i); i=len(raw) if j<0 else j; continue
            if raw.startswith('/*',i):
                j=raw.find('*/',i+2); i=len(raw) if j<0 else j+2; continue
            out.append(c); i+=1
        return json.loads(''.join(out))

def fingerprint(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def main():
    urls=[]
    with open(os.path.join(ROOT,'sources.txt'),encoding='utf-8') as f:
        for line in f:
            u=line.strip()
            if u and not u.startswith('#') and u not in urls: urls.append(u)
    if BASE not in urls: urls.insert(0,BASE)
    configs=[]; status=[]
    for u in urls:
        try:
            d=fetch(u)
            if not isinstance(d,dict): raise ValueError('根节点不是 JSON 对象')
            # Multi-repo subscription manifests are not a site config; report rather than silently treat as a source.
            if not isinstance(d.get('sites'),list): raise ValueError('未找到 sites 数组（可能是网页或多仓订阅格式）')
            configs.append((u,d)); status.append({'url':u,'ok':True,'sites':len(d.get('sites',[]))})
        except Exception as e:
            status.append({'url':u,'ok':False,'error':str(e)[:240]})
    if not configs: raise RuntimeError('没有任何可解析的配置源')
    # Preserve the first successful config as the base, preferring the user's selected primary.
    base_pair=next((x for x in configs if x[0]==BASE),configs[0]); base_url, merged=base_pair
    merged=dict(merged); merged['sites']=[]
    site_seen=set(); key_seen=set(); source_prefix={}
    # Base sites first, then other sources. Keep each site object intact; conflicting keys get source prefix.
    ordered=[base_pair]+[x for x in configs if x[0]!=base_url]
    for u,d in ordered:
        host=urlparse(u).netloc or 'source'
        prefix=re.sub(r'[^a-zA-Z0-9]+','_',host).strip('_')[:24] or 'source'
        for s in d.get('sites',[]):
            if not isinstance(s,dict): continue
            sig=fingerprint(s)
            if sig in site_seen: continue
            site_seen.add(sig); s=dict(s)
            key=str(s.get('key','')).strip()
            if key and key in key_seen:
                s['key']=prefix+'_'+key
                n=2
                while s['key'] in key_seen:
                    s['key']=prefix+'_'+key+'_'+str(n); n+=1
            if s.get('key'): key_seen.add(str(s['key']))
            merged['sites'].append(s)
    # Merge common list fields. Keep base scalar fields, because a single global spider/ext cannot
    # safely be overwritten by every upstream source; site-level spider references remain intact.
    for field in ('parses','lives','rules'):
        vals=[]; seen=set()
        for u,d in ordered:
            arr=d.get(field,[])
            if not isinstance(arr,list): continue
            for item in arr:
                sig=fingerprint(item)
                if sig not in seen: seen.add(sig); vals.append(item)
        if vals or field in merged: merged[field]=vals
    # Output diagnostics to make limitations visible instead of claiming all sources were merged.
    with open(os.path.join(OUT,'config.json'),'w',encoding='utf-8') as f: json.dump(merged,f,ensure_ascii=False,separators=(',',':'))
    with open(os.path.join(OUT,'status.json'),'w',encoding='utf-8') as f: json.dump({'sources_total':len(urls),'sources_parsed':len(configs),'sites_merged':len(merged['sites']),'sources':status},f,ensure_ascii=False,indent=2)
    print(f"Parsed {len(configs)}/{len(urls)} sources; merged {len(merged['sites'])} sites.")
    print('Important: global spider/ext conflicts are not automatically combined; inspect status.json and test the output in your app.')
if __name__=='__main__': main()
