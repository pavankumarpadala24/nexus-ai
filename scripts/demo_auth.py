"""Local synthetic identity demo only. Keys outside repo; no HTTP token issuer."""
import argparse
import os
from pathlib import Path
import stat
import time

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ROOT = Path.home() / '.nexusai-demo-auth'
PRIVATE = ROOT / 'private.pem'
PUBLIC = ROOT / 'public.pem'
SUBJECTS = {'employee':'employee-001', 'manager':'manager-002', 'finance':'finance-006', 'admin':'admin-004', 'employee2':'employee-003', 'manager2':'manager-005'}


def init():
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid() or stat.S_IMODE(ROOT.stat().st_mode) & 0o077:
        raise SystemExit('Demo key directory must be private and owned by you')
    if PRIVATE.exists() or PUBLIC.exists():
        if PRIVATE.is_file() and PUBLIC.is_file() and not PRIVATE.is_symlink() and not PUBLIC.is_symlink():
            print('Existing demo keys retained.'); return
        raise SystemExit('Incomplete key pair; inspect demo key directory manually')
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for path, data in ((PRIVATE, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())), (PUBLIC, key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))):
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as handle:
            handle.write(data)
    print('Local demo keys generated outside the repository.')


def mint(role):
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid() or stat.S_IMODE(ROOT.stat().st_mode) & 0o077 or PRIVATE.is_symlink() or PRIVATE.stat().st_uid != os.getuid() or stat.S_IMODE(PRIVATE.stat().st_mode) & 0o077:
        raise SystemExit('Unsafe demo key permissions')
    now = int(time.time())
    return jwt.encode({'iss':'urn:nexusai:dev','aud':'nexusai-api','sub':SUBJECTS[role],'iat':now,'exp':now+900}, PRIVATE.read_bytes(), algorithm='RS256', headers={'typ':'at+jwt'})


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('init')
    issue=sub.add_parser('token'); issue.add_argument('role',choices=SUBJECTS)
    args=parser.parse_args()
    if args.action=='init': init()
    else: print(mint(args.role))
