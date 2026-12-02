"""Collect public service tender notices from the G2B API (KST)."""
import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote
import requests

KST = timezone(timedelta(hours=9))
STAGE = '입찰공고'
URL = 'https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoServc02'

def get_page(session, params):
    for attempt in range(3):
        try:
            response = session.get(URL, params=params, timeout=(10, 45))
            if response.status_code in (429, 500, 502, 503, 504):
                raise requests.RequestException('retryable HTTP')
            if response.status_code != 200:
                raise RuntimeError(f'HTTP {response.status_code}')
            payload = response.json()
            if not isinstance(payload, dict) or 'response' not in payload:
                raise RuntimeError('API 오류 응답: 이용 승인 및 키 확인 필요')
            data = payload['response']
            if str(data['header'].get('resultCode')) not in ('00', '0'):
                # Do not print response text, URLs or keys in public logs.
                raise RuntimeError('API 비정상 결과: 인증 또는 조회 조건 확인 필요')
            body = data['body']; items = body.get('items') or []
            if isinstance(items, dict): items = items.get('item') or []
            if isinstance(items, dict): items = [items]
            if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
                raise ValueError('invalid items')
            total = int(body['totalCount'])
            if total < 0: raise ValueError('invalid total')
            return items, total
        except (requests.RequestException, ValueError, KeyError, TypeError):
            if attempt == 2: raise RuntimeError('API 응답 처리 실패 (3회 시도)') from None
            time.sleep(2 ** attempt)

class PaginationChanged(RuntimeError):
    """A query cannot be safely completed with its current page results."""

def fetch(session, key, start, end, probe=False):
    rows = []; total = None; size = 10 if probe else 100; seen = set()
    for page in range(1, 1001):
        params = dict(serviceKey=unquote(key), type='json', pageNo=page, numOfRows=size,
                      inqryDiv='1', inqryBgnDt=start.strftime('%Y%m%d%H%M'),
                      inqryEndDt=end.strftime('%Y%m%d%H%M'))
        items, count = get_page(session, params)
        if probe: return items, count
        if total is not None and total != count:
            raise PaginationChanged('페이지 조회 중 전체 건수 변경: 재실행 필요')
        total = count
        for item in items:
            ident = (str(item.get('bidNtceNo') or ''), str(item.get('bidNtceOrd') or ''))
            if not ident[0] or ident in seen:
                raise PaginationChanged('공고번호 누락 또는 페이지 중복: 재실행 필요')
            seen.add(ident)
        rows.extend(items)
        if len(rows) == total: return rows, total
        if len(rows) > total or not items: break
    raise PaginationChanged('페이지 수집 미완료')

def fetch_stable(session, key, start, end, probe=False):
    """Retry the entire fixed query interval, never publish partial results."""
    for attempt in range(4):
        try:
            return fetch(session, key, start, end, probe)
        except PaginationChanged as exc:
            if probe or attempt == 3:
                raise
            delay = (5, 15, 30)[attempt]
            print(f'조회 구간 {start:%Y-%m-%d %H:%M}~{end:%Y-%m-%d %H:%M}: '
                  f'{exc} / {delay}초 후 처음부터 재시도 ({attempt+2}/4)', flush=True)
            time.sleep(delay)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--days',type=int,default=3); p.add_argument('--probe',action='store_true'); a=p.parse_args()
    key=os.environ.get('G2B_SERVICE_KEY','').strip()
    if not key: raise SystemExit('G2B_SERVICE_KEY 설정 필요')
    if not 1<=a.days<=30: raise SystemExit('--days는 1~30')
    now=datetime.now(KST).replace(second=0,microsecond=0)
    start=(now-timedelta(days=a.days-1)).replace(hour=0,minute=0)
    out=Path('output'); out.mkdir(exist_ok=True)
    # Do not leave a stale success marker after a failed run.
    (out/'run.json').unlink(missing_ok=True)
    raw=[]; checks=[]
    try:
        with requests.Session() as session:
            cursor=start
            while cursor<=now:
                end=min(now,cursor+timedelta(days=1)-timedelta(minutes=1))
                rows,total=fetch_stable(session,key,cursor,end,a.probe)
                raw.extend(rows); checks.append(dict(stage=STAGE,start=cursor.isoformat(),end=end.isoformat(),received=len(rows),total=total))
                print(f'{STAGE}: {len(rows)}건 수신 / {total}건 조회')
                if a.probe: break
                cursor=end+timedelta(minutes=1)
        (out/(STAGE+'.json')).write_text(json.dumps(raw,ensure_ascii=False),encoding='utf-8')
        (out/'run.json').write_text(json.dumps(dict(time=now.isoformat(),probe=a.probe,checks=checks,errors=[]),ensure_ascii=False),encoding='utf-8')
    except RuntimeError as e:
        raise SystemExit(str(e)) from None

if __name__=='__main__': main()
