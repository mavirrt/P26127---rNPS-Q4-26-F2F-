"""Mã hóa data.json bằng mật khẩu (AES-256-GCM, khóa từ PBKDF2-SHA256) -> data.enc.json.
Trang web giải mã bằng WebCrypto khi người xem nhập đúng mật khẩu."""
import os, sys, json, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
src, dst = sys.argv[1], sys.argv[2]
pw = os.environ.get('DASH_PASS', '')
if not pw.strip():
    sys.exit('LỖI: thiếu secret DASH_PASS (mật khẩu xem dashboard).')
ITER = 250000
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.strip().encode())
ct = AESGCM(key).encrypt(iv, open(src, 'rb').read(), None)
b = lambda x: base64.b64encode(x).decode()
json.dump({'v': 1, 'iter': ITER, 'salt': b(salt), 'iv': b(iv), 'ct': b(ct)}, open(dst, 'w'))
print('Đã mã hóa', os.path.getsize(dst), 'bytes')
