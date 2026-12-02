"""Merge successful G2B collection into a public dashboard JSON file."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl

from scoring import normalize, evaluate, SCORE_VERSION

STAGES = ('입찰공고',)
FIELDS = ('ID', '단계', '번호', '차수', '사업명', '기관', '등록일', '마감일',
          '금액', '링크', '키워드', '분류', '점수', '공고상태', '첨부',
          '변경일', '계약방식', '업종제한', '기술평가비중',
          '사업유형', '전문분야', '교육대상', '평가근거', '평가기준', '평가데이터')
DERIVED = frozenset(('키워드', '분류', '점수', '사업유형', '전문분야', '교육대상', '평가근거', '평가기준', '평가데이터'))
META = ('최초수집', '최근수집', '내용변경')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def public_url(value):
    try:
        url = urlsplit(value.strip())
        host = url.hostname or ''
        if (url.scheme != 'https' or not (host == 'g2b.go.kr' or host.endswith('.g2b.go.kr'))
                or url.username or url.password or url.port not in (None, 443)):
            return ''
        blocked = {'servicekey', 'apikey', 'key', 'token', 'accesstoken', 'password',
                   'authorization', 'signature', 'credential', 'secret'}
        allowed = {'bidpbancno', 'bidpbancord', 'bidntceno', 'bidntceord', 'filetype', 'fileseq', 'prcmbsnesecd'}
        for key, _ in parse_qsl(url.query, keep_blank_values=True):
            normalized = ''.join(c for c in key.lower() if c.isalnum())
            if normalized in blocked or normalized not in allowed:
                return ''
        return url.geturl().split('#', 1)[0]
    except (ValueError, AttributeError):
        return ''


def public_fields(row):
    result = {key: str(row.get(key) if row.get(key) is not None else '') for key in FIELDS}
    result['링크'] = public_url(result['링크'])
    result['첨부'] = ' | '.join(dict.fromkeys(url for value in result['첨부'].split(' | ')
                                           if (url := public_url(value))))
    return result


def digest(row):
    return hashlib.sha256(json.dumps({k:v for k,v in public_fields(row).items() if k not in DERIVED}, ensure_ascii=False,
                                     sort_keys=True).encode('utf-8')).hexdigest()


def merge(source, target):
    run = read_json(source / 'run.json')
    checks = run.get('checks', [])
    if (run.get('probe') is not False or run.get('errors') != []
            or {c['stage'] for c in checks} != set(STAGES)
            or any(c['total'] != c['received'] for c in checks)):
        raise ValueError('검증 모드, 실패 또는 불완전한 수집 결과는 게시하지 않습니다.')
    now = run['time']
    previous = read_json(target) if target.exists() else {'data': []}
    if not isinstance(previous['data'], list):
        raise ValueError('기존 JSON 형식 오류')
    if previous.get('updated_at', '') > now:
        raise ValueError('이전 실행 결과로 최신 데이터를 덮어쓸 수 없습니다.')
    data = {}
    for row in previous['data']:
        item = public_fields(row)
        if item['단계'] != '입찰공고' or not item['ID'] or item['ID'] in data:
            raise ValueError('기존 JSON ID 누락 또는 중복')
        # Re-score all accumulated rows on the same title-only basis; preserve notice history.
        item.update({k:v for k,v in evaluate(item['사업명']).items() if k in DERIVED})
        data[item['ID']] = dict(item, **{key: row.get(key, '') for key in META})
    known_numbers = {r['번호'] for r in data.values()}
    for stage in STAGES:
        records = read_json(source / (stage + '.json'))
        if not isinstance(records, list) or len(records) != sum(c['received'] for c in checks if c['stage'] == stage):
            raise ValueError(f'{stage}: 파일 건수와 수집 기록 불일치')
        # Keep earlier relevant notices even when a later amendment changes its title.
        records.sort(key=lambda r: (str(r.get('bidNtceNo','')), str(r.get('bidNtceOrd','')).zfill(10), str(r.get('chgDt',''))))
        for raw in records:
            row = public_fields(normalize(stage, raw))
            ident = row['ID']
            old = data.get(ident)
            if int(row['점수']) < 40 and old is None and row['번호'] not in known_numbers:
                continue
            row['최초수집'] = old['최초수집'] if old else now
            row['최근수집'] = now
            row['내용변경'] = now if old is None or digest(old) != digest(row) else old['내용변경']
            data[ident] = row
            known_numbers.add(row['번호'])
    payload = {'schema_version': 1, 'scoring_version': SCORE_VERSION, 'updated_at': now,
               'received': sum(c['received'] for c in checks), 'data': sorted(data.values(), key=lambda r: (-int(r['점수']), r['사업명'], r['ID']))}
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + '.tmp')
    temp.write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temp.replace(target)
    print(f'JSON 저장 완료: {len(data)}건 ({target})')
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('output'))
    parser.add_argument('--target', type=Path, default=Path('docs/data/businesses.json'))
    args = parser.parse_args()
    merge(args.source, args.target)


if __name__ == '__main__':
    main()
