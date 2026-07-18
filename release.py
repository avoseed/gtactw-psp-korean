# -*- coding: utf-8 -*-
"""버전 릴리스 관리 (2026-07-13~).

규약: 업데이트마다 버전 +0.1, 직전 버전 ROM은 backups/ 로 백업.
- 배포본(실기용, 149포함) = gtactw_test_149expand.nds 를 GTACTW_KR_v{버전}.nds 로 부여
- 최신본 = VERSION 파일이 가리키는 GTACTW_KR_v{VERSION}.nds (별칭 파일 없음)
- VERSION = 현재 버전 텍스트, CHANGELOG.md = 버전별 변경 이력

사용:
  py release.py --init "v1.0 내용 요약"     # 최초 1회 (백업 없음)
  py release.py "이번 업데이트 요약"          # +0.1 릴리스 + 직전본 백업
빌드 파이프라인(repack → fix_leadcolor → verify) 통과 후 마지막에 실행할 것.
"""
import sys, os, io, shutil, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BUILD      = 'gtactw_test_149expand.nds'   # 실기용(149포함) 최신 빌드 산출물
BACKUP_DIR = 'backups'
VER_FILE   = 'VERSION'
CHANGELOG  = 'CHANGELOG.md'
# ★2026-07-18 사용자 지시: 매 릴리스를 Google Drive 동기화 폴더에 복사(폰 테스트용 자동 동기화).
#   Google Drive for Desktop이 탐색기 폴더(예: G:\내 드라이브)를 클라우드로 올려 폰 Drive 앱에서 받음.
#   (초기 iCloud 방식에서 전환 2026-07-18.) 폴더 못 찾으면 경고만 하고 릴리스는 계속.
def _find_gdrive():
    """Google Drive for Desktop 동기화 폴더 탐색(드라이브 문자 무관)."""
    import string
    for d in string.ascii_uppercase:
        for sub in ('내 드라이브', 'My Drive'):
            p = os.path.join('%s:\\' % d, sub)
            if os.path.isdir(p):
                return p
    p = os.path.join(os.path.expanduser('~'), 'Google Drive')
    return p if os.path.isdir(p) else None

GDRIVE_DIR = _find_gdrive()

def verfile(v): return 'GTACTW_KR_v%s.nds' % v

def to_cloud(path):
    """릴리스 .nds를 Google Drive 동기화 폴더로 복사."""
    if not GDRIVE_DIR:
        print('  ⚠Google Drive 동기화 생략: 동기화 폴더 못 찾음(Drive for Desktop 미설치?)')
        return
    try:
        dst = os.path.join(GDRIVE_DIR, os.path.basename(path))
        shutil.copy(path, dst)
        print('  ☁ Google Drive 동기화: %s' % dst)
    except Exception as e:
        print('  ⚠Google Drive 복사 실패(무시): %s' % e)

def bump(cur):
    # 버전 정책(2026-07-14~): X.Y.Z 3자리. 매 릴리스 세번째 자리(patch) +1, 범위 1~999.
    # 999 넘으면 patch=1로 롤오버하며 Y(minor) +1. 구 2자리(예 "1.2")는 patch=0으로 승격 후 +1.
    parts = cur.split('.')
    if len(parts) < 3:
        parts = (parts + ['0', '0'])[:3]
    major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
    patch += 1
    if patch > 999:
        patch = 1
        minor += 1
    return '%d.%d.%d' % (major, minor, patch)

def main():
    init = '--init' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--init']
    msg  = args[0] if args else '(변경 요약 없음)'
    if not os.path.exists(BUILD):
        sys.exit('오류: 빌드 산출물 %s 없음 — 먼저 repack_expand_final.py 를 돌리세요.' % BUILD)
    os.makedirs(BACKUP_DIR, exist_ok=True)

    if init or not os.path.exists(VER_FILE):
        new = '1.0'
    else:
        cur = open(VER_FILE, encoding='utf-8').read().strip()
        new = bump(cur)
        curfile = verfile(cur)
        if os.path.exists(curfile):
            dst = os.path.join(BACKUP_DIR, curfile)
            shutil.move(curfile, dst)
            print('직전 v%s 백업 → %s' % (cur, dst))
        else:
            print('경고: 직전 배포본 %s 없음(백업 생략)' % curfile)

    shutil.copy(BUILD, verfile(new))          # 버전 배포본
    to_cloud(verfile(new))                      # ★Google Drive 동시 복사(폰 테스트 자동 동기화)
    open(VER_FILE, 'w', encoding='utf-8').write(new + '\n')

    today = datetime.date.today().isoformat()
    entry = '## v%s (%s)\n\n%s\n\n' % (new, today, msg)
    prev = open(CHANGELOG, encoding='utf-8').read() if os.path.exists(CHANGELOG) else '# GTACTW 한글패치 변경 이력\n\n'
    # 헤더 다음에 최신 엔트리 삽입
    if prev.startswith('# '):
        head, _, rest = prev.partition('\n\n')
        open(CHANGELOG, 'w', encoding='utf-8').write(head + '\n\n' + entry + rest)
    else:
        open(CHANGELOG, 'w', encoding='utf-8').write(entry + prev)

    print('릴리스 완료: v%s → %s (최신본)' % (new, verfile(new)))

if __name__ == '__main__':
    main()
