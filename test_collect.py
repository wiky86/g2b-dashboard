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

class ScoringV4Tests(unittest.TestCase):
    def test_priorities(self):
        from scoring import evaluate
        cases = {
            '재직자 금융 AI 데이터분석 교육 운영 용역': 100,
            '청년 AI 인재양성 프로그램 운영': 96,
            '대학생 반도체 실무교육 운영': 88,
            'AI 전공 공통 교육과정 개발': 84,
            '교원 AI 교육 연수 운영': 92,
            '대학생 취업지원 프로그램 운영': 70,
            '일반 교육 운영 용역': 58,
            '대학 LMS 구축 및 운영': 40,
            '초등학생 AI 교육프로그램 운영': 59,
        }
        for title,score in cases.items():
            with self.subTest(title=title):
                r=evaluate(title)
                self.assertEqual(int(r['점수']),score)
                self.assertEqual(r['평가기준'],'4.0')
                self.assertIn('사업 유형',r['평가근거'])
    def test_exclusions_and_context(self):
        from scoring import evaluate
        for title in ['AI 학습용 합성데이터 생성','교육청 통학버스 운행 용역',
                      'AI 디지털 교육시설 장비구매','2027학년도 초등학교 방과후학교 프로그램 운영 용역',
                      '2027년도 KAC항공훈련센터 훈련항공기 항공보험 가입',
                      '국민건강보험 인재개발원 제2교육동 환경미화·조경관리 용역',
                      '국민건강보험 인재개발원 제2교육동 보안(경비·안내)관리 용역',
                      '대학 교육센터 공간 조성 컨설팅','전자도서관 전자책 구독사업',
                      '반려동물 푸드 실무 동영상 콘텐츠(AI 제작) 개발 용역']:
            with self.subTest(title=title):
                self.assertLess(int(evaluate(title)['점수']),40)
        self.assertLessEqual(int(evaluate('AI 교육과정 개발 시스템 구축')['점수']),59)
        self.assertLessEqual(int(evaluate('교과용 도서 자동 점검 시스템 프로토타입 개발')['점수']),59)
        self.assertGreaterEqual(int(evaluate('재직자 합성데이터 생성 교육 운영')['점수']),80)
        self.assertLessEqual(int(evaluate('AI 온라인 학습지원 서비스 체계 확장·고도화 구축 및 운영업체 선정')['점수']),59)
        self.assertEqual(evaluate('IBK기업은행 국외연수 운영')['전문분야'],'분야 미확인·일반')
        self.assertEqual(evaluate('초등학교 교원 AI 교육 연수 운영')['교육대상'],'교원·공공·직무 종사자')
        self.assertGreaterEqual(int(evaluate('재직자 개인정보보호 교육 운영')['점수']),60)
        self.assertGreaterEqual(int(evaluate('재직자 청소용역 안전 교육 운영')['점수']),60)
    def test_historical_rescore(self):
        from sync_json import merge, public_fields
        from scoring import normalize
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); target=p/'data.json'
            oldtime='2026-11-01T06:00:00+09:00'; now='2026-12-02T06:00:00+09:00'
            a=raw('1',title='초등학생 AI 교육프로그램 운영')
            b=raw('2',title='재직자 금융 AI 데이터분석 교육 운영 용역')
            records=[]
            for r in (a,b):
                row=public_fields(normalize('입찰공고',r));row.update({'점수':'80','분류':'최우선 검토','평가기준':'','평가근거':'','최초수집':oldtime,'최근수집':oldtime,'내용변경':oldtime})
                records.append(row)
            target.write_text(json.dumps({'schema_version':1,'updated_at':oldtime,'received':2,'data':records}),encoding='utf-8')
            (p/'입찰공고.json').write_text(json.dumps([b]),encoding='utf-8')
            (p/'run.json').write_text(json.dumps({'time':now,'probe':False,'errors':[],'checks':[{'stage':'입찰공고','total':1,'received':1}]}),encoding='utf-8')
            result=merge(p,target)
            self.assertEqual(result['scoring_version'],'4.0')
            byid={r['번호']:r for r in result['data']}
            self.assertEqual(len(byid),2)
            self.assertEqual(byid['1']['점수'],'59')
            self.assertEqual(byid['2']['점수'],'100')
            self.assertEqual(byid['1']['최근수집'],oldtime)
            self.assertEqual(byid['2']['최근수집'],now)
            for r in byid.values():
                self.assertEqual(r['최초수집'],oldtime)
                self.assertEqual(r['내용변경'],oldtime)

class CustomizeDataTests(unittest.TestCase):
    def test_custom_inputs(self):
        from scoring import evaluate
        from sync_json import public_fields, digest
        row=evaluate('재직자 금융 AI 데이터분석 교육 운영 용역')
        d=json.loads(row['평가데이터'])
        self.assertEqual(d,dict(scope='direct',domains=['finance','ai'],audience='adult',task='10',caps=[]))
        child=evaluate('초등학생 AI 교육프로그램 운영')
        self.assertIn('child',json.loads(child['평가데이터'])['caps'])
        self.assertEqual(public_fields(row)['평가데이터'],row['평가데이터'])
        self.assertEqual(digest(row),digest(dict(row,평가데이터='')))
