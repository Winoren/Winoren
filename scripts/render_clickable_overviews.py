#!/usr/bin/env python3
"""Link project icons and names to repositories, and PR counts to details."""
from pathlib import Path
from html import escape
import json,re
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
STATS=json.loads((ROOT/'assets/stats.json').read_text())
AVATARS=json.loads((ROOT/'assets/repo-avatars.json').read_text())
PROFILE_HIDDEN_REPOS = {'labring/FastGPT', 'microsoft/semantic-kernel', 'BerriAI/litellm'}
FONT="-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif"
MONO="ui-monospace,'SF Mono',Menlo,Consolas,monospace"

def anchor(name):
    return 'pr-'+re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')

def picture(stem,alt,width='100%'):
    def asset(theme):
        if stem.endswith('-header'):
            content = (ROOT/f'assets/{stem}-{theme}.svg').read_bytes()
            return f'{stem}-{theme}-{sha256(content).hexdigest()[:12]}.svg'
        return f'{stem}-{theme}.svg'
    return f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{asset("dark")}"><img src="./assets/{asset("light")}" width="{width}" alt="{escape(alt,quote=True)}"></picture>'

for theme in ['light','dark']:
    fg,secondary,line=('#1F2328','#59636E','#EAEEF2') if theme=='light' else ('#F0F6FC','#B1BAC4','#30363D')
    for source in ['merged-prs','contributions-overview']:
        base=(ROOT/f'assets/{source}-{theme}.svg').read_text()
        prefix=base.split('<defs>',1)[0]
        prefix=re.sub(r'height="\d+"', 'height="309"',prefix,count=1)
        prefix=re.sub(r'viewBox="0 0 962 \d+"','viewBox="0 0 962 309"',prefix,count=1)
        content = (prefix+'</svg>\n').encode('utf-8')
        (ROOT/f'assets/{source}-header-{theme}.svg').write_bytes(content)
        # GitHub raw redirects drop query strings; use a new path for new content.
        digest = sha256(content).hexdigest()[:12]
        (ROOT/f'assets/{source}-header-{theme}-{digest}.svg').write_bytes(content)
    for i,repo in enumerate(STATS['repos']):
        count=repo['count'] or repo['adopted']
        name=escape(repo['name'])
        pieces={
            'name':(0,650,f'<defs><clipPath id="avatar"><rect x="40" y="3" width="30" height="30" rx="7"/></clipPath></defs><image x="40" y="3" width="30" height="30" href="{AVATARS[repo["name"]]}" clip-path="url(#avatar)"/><text x="88" y="26" font-family="{escape(MONO,quote=True)}" font-size="16" font-weight="600" fill="{fg}">{name}</text><line x1="88" y1="48" x2="650" y2="48" stroke="{line}"/>'),
            'count':(650,140,f'<text x="770" y="26" text-anchor="end" font-family="{escape(FONT,quote=True)}" font-size="14" font-weight="600" fill="{fg}">{count} 个 PR</text><line x1="650" y1="48" x2="790" y2="48" stroke="{line}"/>'),
            'stars':(790,172,f'<text x="922" y="26" text-anchor="end" font-family="{escape(MONO,quote=True)}" font-size="14" font-weight="600" fill="{secondary}">☆ {repo["stars"]/1000:.1f}k</text><line x1="790" y1="48" x2="922" y2="48" stroke="{line}"/>'),
        }
        for kind,(x,width,body) in pieces.items():
            (ROOT/f'assets/overview-row-{i+1:02}-{kind}-{theme}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="52" viewBox="{x} 0 {width} 52"><title>{name} · {kind}</title>{body}</svg>\n')

def overview(source,count,exclude=()):
    rows=[picture(source+'-header','开源贡献统计')]
    projects = ((i, repo) for i, repo in enumerate(STATS['repos']) if repo['name'] not in exclude)
    ranked = sorted(projects, key=lambda item: item[1]['stars'], reverse=True)
    for i, repo in ranked[:count]:
        stem=f'overview-row-{i+1:02}'
        url='https://github.com/Winoren/Winoren/blob/main/CONTRIBUTIONS.md#'+anchor(repo['name'])
        row=f'<a href="https://github.com/{repo["name"]}" title="打开 {escape(repo["name"],quote=True)} 项目仓库">'+picture(stem+'-name',repo['name'],'67.5%')+'</a>'
        row+=f'<a href="{url}" title="查看 {escape(repo["name"],quote=True)} 的 PR 明细">'+picture(stem+'-count',f"查看 {repo['count'] or repo['adopted']} 个 PR",'14.5%')+'</a>'
        row+=picture(stem+'-stars','Star 数','17.9%')
        rows.append('<div>'+row+'</div>')
    return '\n'.join(rows)

p=ROOT/'README.md'
s=p.read_text()
a=s.index('<picture>',s.index('</picture>')+len('</picture>'))
b=s.index('[查看 PR 明细]')
p.write_text(s[:a]+overview('merged-prs',7,PROFILE_HIDDEN_REPOS)+'\n\n'+s[b:])
p=ROOT/'CONTRIBUTIONS.md'
s=p.read_text()
b=re.search(r'<picture>\s*<source[^>]+contributions-detail-dark.svg',s).start()
s=overview('contributions-overview',len(STATS['repos']))+'\n\n'+s[b:]
# Explicit anchors keep deep links stable even though project headings are images.
for i,group in enumerate(json.loads((ROOT/'assets/contributions.json').read_text())):
    marker=f'  <img src="./assets/contribution-project-{i+1:02}-light.svg"'
    if f'<a name="{anchor(group["name"])}"></a>' in s:
        continue
    end=s.index(marker)
    start=s.rfind('<picture>',0,end)
    s=s[:start]+f'<a name="{anchor(group["name"])}"></a>\n\n'+s[start:]
p.write_text(s)
print('Linked profile and contribution counts to project anchors.')
