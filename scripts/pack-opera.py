"""Build the signed Opera package (.crx) and its update manifest.

Usage:  python3 scripts/pack-opera.py /path/to/tasktime-opera.pem

The private key (.pem) is NOT stored in this repository. Keep it safe: every future
version must be signed with the same key, otherwise Opera sees a different extension
and cannot update the installed one.
"""
from pathlib import Path
import base64, hashlib, json, shutil, subprocess, sys, glob, tempfile

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'extension'
DIST = ROOT / 'dist'
SITE = 'https://xmrshadyx.github.io/tasktime/'

def extension_id(pem: Path) -> str:
    # Chromium ID = first 32 hex chars of SHA-256 of the DER public key, mapped 0-f -> a-p.
    der = subprocess.run(['openssl', 'pkey', '-in', str(pem), '-pubout', '-outform', 'DER'], capture_output=True, check=True).stdout
    return ''.join(chr(ord('a') + int(c, 16)) for c in hashlib.sha256(der).hexdigest()[:32])

def main():
    pem = Path(sys.argv[1]).resolve()
    version = json.loads((EXT / 'manifest.json').read_text(encoding='utf-8'))['version']
    chrome = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') or [shutil.which('chromium') or 'chromium'])[0]
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'tasktime'
        shutil.copytree(EXT, src, ignore=shutil.ignore_patterns('*.pem'))
        m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
        m['update_url'] = SITE + 'opera-updates.xml'
        (src / 'manifest.json').write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding='utf-8')
        subprocess.run([chrome, '--no-sandbox', '--headless=new', f'--pack-extension={src}', f'--pack-extension-key={pem}'], check=True, capture_output=True, timeout=120)
        crx = Path(tmp) / 'tasktime.crx'
        target = DIST / 'downloads' / f'tasktime-opera-{version}.crx'
        shutil.copy(crx, target)
    ext_id = extension_id(pem)
    (DIST / 'opera-updates.xml').write_text(
        "<?xml version='1.0' encoding='UTF-8'?>\n"
        "<gupdate xmlns='http://www.google.com/update2/response' protocol='2.0'>\n"
        f"  <app appid='{ext_id}'>\n"
        f"    <updatecheck codebase='{SITE}downloads/tasktime-opera-{version}.crx' version='{version}' />\n"
        "  </app>\n</gupdate>\n", encoding='utf-8')
    print(json.dumps({'id': ext_id, 'version': version, 'crx': str(target), 'bytes': target.stat().st_size}))

if __name__ == '__main__':
    main()
