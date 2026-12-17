from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
USER = 'Gintoki504'
MANILA = timezone(timedelta(hours=8))
DAYS = 28


def public_api(path):
    request = Request('https://api.github.com/users/' + USER + path, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'gintoki504-public-profile-dashboard',
    })
    with urlopen(request, timeout=15) as response:
        return json.load(response), 'rel="next"' in response.headers.get('Link', '')


def refresh(now):
    profile, _ = public_api('')
    repos = profile['public_repos']
    if type(repos) is not int or repos < 0:
        raise ValueError('Invalid public repository count')
    first = now.date() - timedelta(days=DAYS - 1)
    buckets = [0] * DAYS
    seen = set()
    capped = False
    for page in range(1, 4):
        events, more = public_api(f'/events/public?per_page=100&page={page}')
        if not isinstance(events, list):
            raise ValueError('Invalid public events feed')
        older = False
        for event in events:
            date = datetime.fromisoformat(event['created_at'].replace('Z', '+00:00')).astimezone(MANILA).date()
            day = (date - first).days
            older = older or day < 0
            if (0 <= day < DAYS and event['type'] == 'PushEvent'
                and event['repo']['name'].lower() != f'{USER}/{USER}'.lower()
                and not event['actor']['login'].lower().endswith('[bot]')
                and event['id'] not in seen):
                buckets[day] += 1
                seen.add(event['id'])
        if older or not more:
            capped = not older and page == 3 and len(events) >= 100
            break
        if page == 3:
            capped = True
    return repos, buckets, capped


def render(tokens, repos, buckets, capped, now):
    liters = Decimal(tokens) / 1000 * Decimal('0.26') / 1000
    ceiling = max(1, max(buckets))
    points = [(60 + i * 676 / (DAYS - 1), 322 - count * 60 / ceiling) for i, count in enumerate(buckets)]
    spark = ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)
    area = f'60,322 {spark} 736,322'
    end_x, end_y = points[-1]
    count_label = f'{sum(buckets):,}' + ('+' if capped else '')
    note = 'Recent feed limit reached; some days may be incomplete.' if capped else 'Daily counts · Manila time · excludes profile repo and bot pushes'
    stamp = now.strftime('%d %b %Y')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 494" width="800" height="494" role="img" aria-labelledby="title desc">
<title id="title">AI Water Telemetry and GitHub Analytics</title>
<desc id="desc">{sum(buckets)} observed public pushes in the past 28 days and {repos} public repositories. Token baseline is manual; the water scenario is illustrative, not measured use.</desc>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#171134"/><stop offset="1" stop-color="#0c1022"/></linearGradient><linearGradient id="area" x2="0" y2="1"><stop stop-color="#6fe9fc" stop-opacity=".25"/><stop offset="1" stop-color="#6fe9fc" stop-opacity="0"/></linearGradient></defs>
<rect x="1" y="1" width="798" height="492" rx="25" fill="url(#bg)" stroke="#3b2e62"/>
<g font-family="system-ui,Segoe UI,sans-serif">
<circle cx="40" cy="46" r="5" fill="#8eebf9"/><text x="55" y="52" fill="#f8f6ff" font-size="26" font-weight="740">AI Water Telemetry</text>
<text x="760" y="49" text-anchor="end" fill="#b5a9d2" font-size="14">@GINTOKI504</text>
<g fill="#201942" stroke="#3c2f67"><rect x="30" y="75" width="236" height="110" rx="16"/><rect x="282" y="75" width="236" height="110" rx="16"/><rect x="534" y="75" width="236" height="110" rx="16"/><rect x="30" y="200" width="740" height="175" rx="16"/></g>
<g fill="#c8bddf" font-size="16"><text x="49" y="104">Token baseline</text><text x="301" y="104">Water scenario</text><text x="553" y="104">Public repositories</text></g>
<g font-size="30" fill="#f8f6ff" font-weight="740"><text x="49" y="141">{tokens:,}</text><text x="301" y="141">{liters:,.2f} L</text><text x="553" y="141">{repos:,}</text></g>
<g font-size="14"><text x="49" y="165" fill="#c8bddf">Manual · unverified</text><text x="301" y="165" fill="#ffcc80">Illustrative · not measured</text><text x="553" y="165" fill="#8eebf9">GitHub public API</text></g>
<text x="49" y="231" fill="#f8f6ff" font-size="18" font-weight="660">Public pushes · 28 days</text><text x="748" y="232" text-anchor="end" fill="#ffcc80" font-size="23" font-weight="740">{count_label}</text>
<path d="M60 264H736M60 293H736M60 322H736" stroke="#473961" stroke-width="1"/>
<polygon points="{area}" fill="url(#area)"/><polyline points="{spark}" fill="none" stroke="#83edf8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="4" fill="#ffcc80"/>
<text x="49" y="353" fill="#c8bddf" font-size="14">{note}</text>
<text x="35" y="411" fill="#c8bddf" font-size="15">GitHub data checked {stamp} · PHT</text>
<text x="35" y="440" fill="#c8bddf" font-size="15">Scenario: 1,000 tokens/prompt × 0.26 mL/prompt</text>
<text x="35" y="465" fill="#c8bddf" font-size="15">Google’s May 2025 median Gemini Apps text-prompt benchmark.</text>
</g></svg>
'''


def main():
    tokens = json.loads((ROOT / 'tokens.json').read_text(encoding='utf-8'))['lifetime_tokens']
    if type(tokens) is not int or not 0 <= tokens <= 999_999_999_999:
        raise ValueError('lifetime_tokens must be a nonnegative integer of up to 12 digits')
    now = datetime.now(MANILA)
    # A failed API request exits nonzero before any SVG write, retaining the published snapshot.
    repos, buckets, capped = refresh(now)
    svg = render(tokens, repos, buckets, capped, now)
    ElementTree.fromstring(svg)
    (ROOT / 'water-stats.svg').write_text(svg, encoding='utf-8')
    print(f'Rendered dashboard with {repos} public repositories and {sum(buckets)} observed public pushes')


if __name__ == '__main__':
    main()
