"""Load the ten pinned Web CLI wheels without touching Core's installed packages."""
from hashlib import sha256
from pathlib import Path
import io
import os
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent

def activate(host):
    host = Path(host).resolve(strict=True)
    manifest = (HERE / 'requirements.txt').read_bytes()
    digest = sha256(manifest).hexdigest()
    dest = host / ('.web-libs-' + digest[:16])
    if dest.resolve() != dest:
        raise ValueError('Redirected Web CLI dependencies.')
    marker = dest / '.verified'
    if not dest.exists():
        expected = {row.split(' --hash=sha256:')[1] for row in manifest.decode().splitlines() if row}
        if len(expected) != 10:
            raise ValueError('Unexpected Gemini Web CLI dependency count.')
        stage = Path(tempfile.mkdtemp(dir=host, prefix='.web-build-'))
        for wheel in sorted((HERE / 'offline').glob('*.whl')):
            content = wheel.read_bytes()
            fingerprint = sha256(content).hexdigest()
            if fingerprint not in expected:
                raise ValueError('Gemini Web CLI wheel verification failed: ' + wheel.name)
            expected.remove(fingerprint)
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                for item in archive.infolist():
                    if item.is_dir():
                        continue
                    name = item.filename
                    target = stage / name
                    if (not target.resolve().is_relative_to(stage) or '\\' in name or
                            '.data/' in name or name.endswith('.pth') or target.exists()):
                        raise ValueError('Unsupported Web CLI wheel layout.')
                    target.parent.mkdir(exist_ok=True, parents=True)
                    with target.open('xb') as out:
                        out.write(archive.read(item))
        if expected:
            raise ValueError('Missing Gemini Web CLI wheels.')
        (stage / '.verified').write_text(digest)
        try:
            stage.rename(dest)
        except OSError:
            if not dest.is_dir():
                raise
    if marker.resolve() != marker or marker.read_text() != digest:
        raise ValueError('Unverified Gemini Web CLI runtime.')
    if str(dest) not in sys.path:
        sys.path.insert(0, str(dest))
    return dest
