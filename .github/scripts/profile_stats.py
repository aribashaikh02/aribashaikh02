"""Draws stats.svg and languages.svg from the GitHub GraphQL API. Standard library only."""
import json, os, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

QUERY = '''query($login:String!){ user(login:$login){
  contributionsCollection{ totalCommitContributions restrictedContributionsCount }
  pullRequests{ totalCount } issues{ totalCount }
  repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){ totalCount }
  repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){
    nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name } } } } }
}}'''
SHADES = ['#e0324a', '#f27a88', '#a3152f', '#f4c2c2', '#7f1028', '#bd9a9d']


def fetch():
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': os.environ['GITHUB_USER']}}).encode(),
        headers={'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN']})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get('errors'):
        sys.exit(str(data['errors']))
    return data['data']['user']


def card(title, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="430" height="220" viewBox="0 0 430 220">'
            '<style>text{font-family:ui-monospace,Menlo,Consolas,monospace;fill:#f4e6e4;font-size:14px}</style>'
            '<rect x="1" y="1" width="428" height="218" rx="10" fill="#150a0d" stroke="#4a1320" stroke-width="1.5"/>'
            f'<text x="22" y="34" style="font-weight:700;fill:#f27a88;font-size:16px">{title}</text>{body}</svg>')


def draw(user, out):
    c = user['contributionsCollection']
    repos = user['repositories']['nodes']
    rows = [('Total stars', sum(r['stargazerCount'] for r in repos)),
            ('Commits (last year)', c['totalCommitContributions'] + c['restrictedContributionsCount']),
            ('Pull requests', user['pullRequests']['totalCount']),
            ('Issues', user['issues']['totalCount']),
            ('Contributed to', user['repositoriesContributedTo']['totalCount'])]
    body = ''.join(f'<text x="22" y="{70+i*30}">◆ {k}</text><text x="406" y="{70+i*30}" text-anchor="end" style="font-weight:700">{v}</text>'
                   for i, (k, v) in enumerate(rows))
    (out / 'stats.svg').write_text(card('PLAYER STATS', body), encoding='utf-8')

    sizes = {}
    for r in repos:
        for e in r['languages']['edges']:
            sizes[e['node']['name']] = sizes.get(e['node']['name'], 0) + e['size']
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    total = sum(v for _, v in top) or 1
    body, x = '', 22.0
    for i, (name, v) in enumerate(top):
        w = 386 * v / total
        body += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="14" fill="{SHADES[i]}"/>'
        x += w
        cx, cy = 22 + (i % 2) * 200, 100 + (i // 2) * 34
        body += f'<circle cx="{cx+5}" cy="{cy-5}" r="5" fill="{SHADES[i]}"/><text x="{cx+18}" y="{cy}">{escape(name[:13])} {100*v/total:.1f}%</text>'
    (out / 'languages.svg').write_text(card('MOST USED LANGUAGES', body), encoding='utf-8')


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    draw(fetch(), out)
