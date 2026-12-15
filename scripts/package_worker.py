"""Pack only public site files and Worker source for a Cloudflare version upload."""
import base64
import hashlib
import json
import sys
import zlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
payload = {}
for f in sorted((root / 'public').rglob('*')):
    if f.is_file() and f.suffix in {'.html', '.css', '.svg', '.js', '.txt', '.woff', '.webp'}:
        payload['/' + f.relative_to(root / 'public').as_posix()] = (dict(base64=base64.b64encode(f.read_bytes()).decode('ascii')) if f.suffix in {'.woff','.webp'} else f.read_text(encoding='utf-8'))
for f in sorted((root / 'src').glob('*.mjs')):
    payload[f.name] = f.read_text(encoding='utf-8')
packed = base64.b64encode(zlib.compress(json.dumps(payload, ensure_ascii=False).encode(), 9))
for i in range(0, len(packed), 7000):
    (out / f'{i//7000:03}').write_bytes(packed[i:i+7000])
print(json.dumps({'length': len(packed), 'count': (len(packed)+6999)//7000, 'digest': hashlib.sha256(packed).hexdigest()}))
