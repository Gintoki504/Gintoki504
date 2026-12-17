from decimal import Decimal
import json
from pathlib import Path

root = Path(__file__).resolve().parent
tokens = json.loads((root / 'tokens.json').read_text())['lifetime_tokens']
if type(tokens) is not int or not 0 <= tokens <= 999_999_999_999:
    raise ValueError('lifetime_tokens must be a nonnegative integer of up to 12 digits')
liters = Decimal(tokens) / 1000 * Decimal('0.26') / 1000
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 268" width="720" height="268" role="img" aria-labelledby="title desc">
<title id="title">AI Water Telemetry</title><desc id="desc">Manual token baseline and illustrative water scenario, not measured personal usage.</desc>
<rect x="1" y="1" width="718" height="266" rx="23" fill="#111827" stroke="#34445d"/>
<g font-family="system-ui,Segoe UI,sans-serif">
<path fill="none" stroke="#8be6fb" stroke-width="2.5" d="M51 31c-5 8-10 12-10 18a10 10 0 0 0 20 0c0-6-5-10-10-18Z"/>
<text x="78" y="55" fill="#f2f6ff" font-weight="700" font-size="26">AI Water Telemetry</text>
<path d="M40 75h640M40 188h640" stroke="#34445d"/>
<g fill="#aabbd1" font-size="16"><text x="40" y="108">TOKEN BASELINE</text><text x="388" y="108">WATER SCENARIO</text><text x="40" y="174">Manual · unverified</text><text x="388" y="174">Illustrative · not measured</text><text x="40" y="218">Assumes 1,000 tokens per prompt and 0.26 mL per prompt.</text><text x="40" y="243">Benchmark: median Gemini Apps text prompt, May 2025.</text></g>
<text x="40" y="147" fill="#f2f6ff" font-weight="700" font-size="25">{tokens:,}</text><text x="388" y="147" fill="#8be6fb" font-weight="700" font-size="25">{liters:,.2f} L</text>
</g></svg>
'''
(root / 'water-stats.svg').write_text(svg, encoding='utf-8')
