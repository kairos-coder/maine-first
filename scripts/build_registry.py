#!/usr/bin/env python3
"""Maine First entity registry + links graph.
Entities: politician, committee, bill, district, town, county.
Renders bill pages (top/recent per committee), town seed pages, and injects
crosslink blocks into politician pages. Idempotent."""
import json, re, html, os, collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def esc(s): return html.escape(str(s or ''))
roster=json.load(open(f'{ROOT}/data/roster.json'))
comms=json.load(open(f'{ROOT}/data/committees.json'))
cbills=json.load(open(f'{ROOT}/data/committee-bills.json'))
entities={}; edges=[]
def ent(eid,kind,name,url=None,**kw):
    e=entities.setdefault(eid,{'id':eid,'kind':kind,'name':name,'url':url}); e.update({k:v for k,v in kw.items() if v not in (None,'')}); return e
def edge(a,rel,b): edges.append({'from':a,'rel':rel,'to':b})
members=[]
for chamber in ('house','senate'):
    for m in roster[chamber]:
        pid=f"politician:{chamber}-{slug(m['name'])}"; page=f"politicians/{chamber}-{slug(m['name'])}.html"
        ent(pid,'politician',m['name'],page,chamber=chamber,party=m.get('party'),district=m.get('district'),town=m.get('town'),county=m.get('county'),photo=m.get('photo'),official=m.get('profile_url'))
        members.append((pid,m))
        if m.get('district'):
            did=f"district:{chamber}-{m['district']}"; ent(did,'district',f"{chamber.title()} District {m['district']}",page+'#district',chamber=chamber,number=m['district'],map=m.get('map_url'))
            edge(pid,'represents',did)
        if m.get('town'):
            tid=f"town:{slug(m['town'])}"; ent(tid,'town',m['town'],f"towns/{slug(m['town'])}.html"); edge(pid,'hometown',tid)
        if m.get('county'):
            cid=f"county:{slug(m['county'])}"; ent(cid,'county',m['county']+' County','local.html'); edge(pid,'county',cid)
        # senate district towns
        dt=m.get('district_towns') or ''
        for part in re.split(r'In [^:]+ County:|;',dt):
            t=re.sub(r'^(and\s+)','',part.strip().rstrip('.'))
            if t and len(t)<45 and ':' not in t:
                tid=f"town:{slug(t)}"; ent(tid,'town',t,f"towns/{slug(t)}.html")
                if m.get('district'): edge(f"district:{chamber}-{m['district']}",'contains_town',tid)
# committees + members
name2pid={}
for pid,m in members:
    parts=m['name'].lower().replace('.','').split()
    name2pid[m['name'].lower()]=pid; name2pid[parts[-1]]=pid
    if len(parts)>1: name2pid[parts[0]+' '+parts[-1]]=pid
for c in comms['committees']:
    cid=f"committee:{slug(c['name'])}"; ent(cid,'committee',c['name'],f"warroom.html#committee-{slug(c['name'])}")
    for mem in c.get('members',[]):
        pid=name2pid.get(mem['name'].lower()) or name2pid.get(mem['name'].lower().replace('.','').split()[-1])
        if pid: edge(pid,'serves_on',cid)
# bills (unique LD, top = recent per committee list already)
bills={}
for cname,data in cbills['committees'].items():
    cid=f"committee:{slug(cname)}"; ent(cid,'committee',cname,f"warroom.html#committee-{slug(cname)}")
    for b in data.get('bills',[]):
        bid=f"bill:ld-{b['ld']}"; page=f"bills/ld-{b['ld']}.html"
        ent(bid,'bill',f"LD {b['ld']}",page,title=b['title'].strip(),status=b.get('status'),action_date=b.get('action_date'),sponsor=b.get('sponsor'),official=b.get('url'),legislature=cbills.get('legislature'))
        edge(cid,'worked_on',bid); bills[b['ld']]=b
        sp=(b.get('sponsor') or '')
        mm=re.match(r'(?:Sen|Rep)\s+(.+?)\s+of\s+',sp)
        if mm:
            key=mm.group(1).lower(); pid=name2pid.get(key) or name2pid.get(key.split()[-1])
            if pid: edge(pid,'sponsored',bid)
# dedupe edges
seen=set(); edges=[e for e in edges if not ((e['from'],e['rel'],e['to']) in seen or seen.add((e['from'],e['rel'],e['to'])))]
out={'generated_from':['data/roster.json','data/committees.json','data/committee-bills.json'],'counts':dict(collections.Counter(e['kind'] for e in entities.values())),'edges':len(edges),'entities':sorted(entities.values(),key=lambda e:(e['kind'],e['name'])),'links':edges}
json.dump(out,open(f'{ROOT}/data/registry.json','w'),indent=1)
# adjacency
adj=collections.defaultdict(list)
for e in edges: adj[e['from']].append(e); adj[e['to']].append({'from':e['to'],'rel':e['rel']+'_of','to':e['from']})
def page(title,body,root='../'):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} — Maine First</title><link rel="stylesheet" href="{root}style.css?v=ed1"><link rel="stylesheet" href="{root}warroom.css?v=war2"><link rel="stylesheet" href="{root}nav.css?v=nav2"></head><body><div data-mf-nav data-root="{root}"></div><nav class="doors sub-doors"><a href="{root}index.html">Maine First</a><a href="{root}warroom.html">Legislative War Room</a><a href="{root}politicians/index.html">Politicians</a><a href="{root}bills/index.html">Bills</a><a href="{root}towns/index.html">Towns</a><a href="{root}local.html">Local</a></nav>{body}<footer class="foot"><p>Maine First, Augusta last.</p></footer><script src="{root}nav.js?v=nav3" defer></script></body></html>"""
def links_html(eid,root='../'):
    items=[]
    for e in adj.get(eid,[]):
        t=entities.get(e['to'])
        if t and t.get('url'): items.append(f'<li>{esc(e["rel"].replace("_"," "))}: <a href="{root}{esc(t["url"])}">{esc(t["name"])}</a> <span class="note">({esc(t["kind"])})</span></li>')
    return '<ul>'+''.join(items)+'</ul>' if items else '<p class="note">No links yet.</p>'
os.makedirs(f'{ROOT}/bills',exist_ok=True); os.makedirs(f'{ROOT}/towns',exist_ok=True)
for ld,b in sorted(bills.items()):
    e=entities[f'bill:ld-{ld}']
    body=f'<header class="war-head"><p class="ed-kicker">Bill · {esc(e.get("status"))} · {esc(e.get("action_date"))}</p><h1>LD {ld}</h1><p>{esc(e.get("title"))}</p></header><main class="war"><p>Sponsor: {esc(e.get("sponsor"))}</p><p><a href="{esc(e.get("official"))}">Official text/status at legislature.maine.gov →</a></p><h2>Linked</h2>{links_html(e["id"])}</main>'
    open(f'{ROOT}/bills/ld-{ld}.html','w').write(page(f'LD {ld}',body))
bl=''.join(f'<li><a href="ld-{ld}.html">LD {ld}</a> — {esc(bills[ld]["title"].strip()[:140])} <span class="note">{esc(bills[ld].get("status"))}</span></li>' for ld in sorted(bills,reverse=True))
open(f'{ROOT}/bills/index.html','w').write(page('Bills',f'<header class="war-head"><h1>BILLS</h1><p>Top/recent bills worked on by each committee, from the Legislature.</p></header><main class="war"><ul>{bl}</ul></main>'))
towns=[e for e in entities.values() if e['kind']=='town']
for t in towns:
    body=f'<header class="war-head"><p class="ed-kicker">Town</p><h1>{esc(t["name"].upper())}</h1></header><main class="war"><h2>Linked</h2>{links_html(t["id"])}<p><a href="../local.html">Town councils, counties &amp; local resources →</a></p></main>'
    open(f'{ROOT}/towns/{slug(t["name"])}.html','w').write(page(t['name'],body))
tl=''.join(f'<li><a href="{slug(t["name"])}.html">{esc(t["name"])}</a></li>' for t in sorted(towns,key=lambda x:x['name']))
open(f'{ROOT}/towns/index.html','w').write(page('Towns',f'<header class="war-head"><h1>TOWNS</h1><p>Seed layer: every town tied to a district or member, cross-linked.</p></header><main class="war"><ul>{tl}</ul></main>'))
# inject crosslinks into politician pages
for pid,m in members:
    path=f"{ROOT}/politicians/{m['chamber']}-{slug(m['name'])}.html"
    if not os.path.exists(path): continue
    s=open(path).read()
    block=f'<!--registry--><section id="registry"><h2>Cross-links</h2>{links_html(pid)}</section><!--/registry-->'
    s=re.sub(r'<!--registry-->.*?<!--/registry-->',block,s,flags=re.S) if '<!--registry-->' in s else s.replace('</main>',block+'</main>')
    open(path,'w').write(s)
print(out['counts'],'edges',len(edges),'bills',len(bills),'towns',len(towns))
