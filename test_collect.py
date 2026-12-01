import unittest, tempfile, json
from pathlib import Path
from unittest.mock import patch, Mock
from datetime import datetime, timezone
from scoring import normalize
from sync_json import merge, public_url
from collect import fetch

def raw(no='1',ord='000',title='AI 재직자 역량강화 교육',**kw):
    return dict(bidNtceNo=no,bidNtceOrd=ord,bidNtceNm=title,**kw)

class Tests(unittest.TestCase):
    def test_scoring(self):
        self.assertGreaterEqual(int(normalize('입찰공고',raw())['점수']),80)
        for title in ['AICT 셔틀버스 운행 용역','디지털고 수학여행 체험학습','AI 학습용 합성데이터 생성']:
            self.assertLess(int(normalize('입찰공고',raw(title=title))['점수']),40)
        self.assertEqual(normalize('입찰공고',raw())['ID'],'입찰공고:1:000')
        with self.assertRaises(ValueError): normalize('발주계획',raw())
    def test_urls(self):
        self.assertTrue(public_url('https://www.g2b.go.kr/link/?bidPbancNo=123&bidPbancOrd=000'))
        for u in ['https://evil.g2b.go.kr.evil.com/a','https://www.g2b.go.kr/a?serviceKey=secret','https://www.g2b.go.kr/a?unexpected=secret','javascript:alert(1)']:
            self.assertEqual(public_url(u),'')
    def test_pages(self):
        with patch('collect.get_page',side_effect=[([raw('1')],2),([raw('2')],2)]):
            t=datetime.now(timezone.utc); self.assertEqual(len(fetch(Mock(),'dummy',t,t)[0]),2)
        with patch('collect.get_page',side_effect=[([raw('1')],2),([raw('1')],2)]):
            with self.assertRaises(RuntimeError): fetch(Mock(),'dummy',t,t)
    def test_merge(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); target=p/'data.json'
            def run(records,t,err=None):
                (p/'입찰공고.json').write_text(json.dumps(records),encoding='utf-8')
                (p/'run.json').write_text(json.dumps(dict(time=t,probe=False,errors=err or [],checks=[dict(stage='입찰공고',total=len(records),received=len(records))])),encoding='utf-8')
                return merge(p,target)
            r=raw(ntceInsttOfclEmailAdrs='private@example.com',bidNtceDtlUrl='https://www.g2b.go.kr/link/?serviceKey=secret')
            a=run([r,raw('2',title='청소')],'2026-11-01T06:00:00+09:00');self.assertEqual(len(a['data']),1)
            self.assertNotIn('private@example.com',target.read_text());self.assertNotIn('secret',target.read_text())
            b=run([r,raw(ord='001',title='취소 공고',ntceKindNm='취소공고')],'2026-11-02T06:00:00+09:00');self.assertEqual(len(b['data']),2)
            first=next(x for x in b['data'] if x['차수']=='000');self.assertEqual(first['최초수집'],a['updated_at']);self.assertEqual(first['내용변경'],a['updated_at'])
            before=target.read_bytes()
            with self.assertRaises(ValueError): run([],'2026-11-03T06:00:00+09:00',['failed'])
            self.assertEqual(before,target.read_bytes())
