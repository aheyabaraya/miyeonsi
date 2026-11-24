"""Stream SHA-256 and PNG/JPEG dimensions from file bytes."""
import hashlib, struct
from .errors import CliError

PNG_SIG = b'\x89PNG\r\n\x1a\n'
JPEG_SOI = b'\xff\xd8'
SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def sha256_and_size(path):
    h = hashlib.sha256()
    n = 0
    with open(path, 'rb') as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def png_size(path):
    with open(path, 'rb') as fh:
        head = fh.read(24)
    if len(head) < 24 or head[:8] != PNG_SIG:
        raise CliError('A002', f'malformed PNG: {path}')
    if head[12:16] != b'IHDR':
        raise CliError('A002', f'malformed PNG IHDR: {path}')
    width, height = struct.unpack('>II', head[16:24])
    if width == 0 or height == 0:
        raise CliError('A002', f'zero PNG dimension: {path}')
    return width, height


def jpeg_size(path):
    with open(path, 'rb') as fh:
        data = fh.read()
    if len(data) < 4 or data[:2] != JPEG_SOI:
        raise CliError('A002', f'malformed JPEG: {path}')
    i = 2
    n = len(data)
    while i + 3 < n:
        if data[i] != 0xFF:
            # skip entropy / pad
            i += 1
            continue
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
            continue
        if marker == 0xDA:
            break
        if i + 2 > n:
            raise CliError('A002', f'truncated JPEG: {path}')
        seglen = struct.unpack('>H', data[i:i + 2])[0]
        if seglen < 2 or i + seglen > n:
            raise CliError('A002', f'truncated JPEG segment: {path}')
        if marker in SOF and seglen >= 7:
            height, width = struct.unpack('>HH', data[i + 3:i + 7])
            if width == 0 or height == 0:
                raise CliError('A002', f'zero JPEG dimension: {path}')
            return width, height
        i += seglen
    raise CliError('A002', f'no JPEG SOF: {path}')


def image_size(path):
    p = str(path).lower()
    if p.endswith('.png'):
        return png_size(path)
    if p.endswith('.jpg') or p.endswith('.jpeg'):
        return jpeg_size(path)
    return None, None
