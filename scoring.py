"""Explainable title-based education-business relevance score (v4.0)."""
import re
import json
import unicodedata

SCORE_VERSION = '4.0'

def pick(r,*keys):
    return next((str(r[k]) for k in keys if r.get(k) not in (None,'')), '')

def match(text, words):
    compact = re.sub(r'[\s·ㆍ\-_/]+', '', text).lower()
    return [w for w in words if (re.search(r'(?<![A-Za-z])'+re.escape(w)+r'(?![A-Za-z])', text, re.I) if w.isascii() else re.sub(r'[\s·ㆍ\-_/]+','',w).lower() in compact)]

DIRECT = ['교육과정','교육프로그램','교육콘텐츠','교육운영','교육기획','직무교육','실무교육','직업훈련','교육훈련','기초역량교육','인재양성','인재육성','인력양성','역량강화','역량교육','취업지원','취업교육','채용연계','일경험','부트캠프','강사양성','강의','특강','멘토링','직무연수','교원연수','온라인교육','이러닝','교재개발','문항개발','문항출제','직업기초능력','교육영상','교육교재','학습콘텐츠','교육동영상','이러닝콘텐츠','학습영상']
GENERAL = ['교육','훈련','연수','직무','학습','교재','워크숍','캠프','강사','진로','취업','연수프로그램']
PLATFORM = ['LMS','LCMS','에듀테크','학습관리','교육플랫폼','학습플랫폼','교과용도서','온라인콘텐츠','학습시스템','교육시스템','학습관리시스템','전자도서관','교육포털','디지털교과서']
FINANCE = ['금융','핀테크','금융데이터','금융AI','금융인공지능','자산운용','투자분석','금융리스크','신용평가','금융투자','증권투자','은행업무','은행실무','은행직무','보험상품','보험실무','보험업무','보험교육','회계','재무','퀀트','자금세탁방지']
AI_DATA = ['AI','AX','LLM','인공지능','생성형','머신러닝','딥러닝','빅데이터','데이터분석','데이터사이언스','데이터엔지니어링','파이썬','프롬프트','RAG','데이터활용','데이터리터러시','챗봇','합성데이터','데이터라벨링','데이터교육','데이터기초','데이터시각화','데이터처리','데이터역량','데이터실무']
DIGITAL = ['DX','디지털','자동화','코딩','프로그래밍','정보활용','소프트웨어','클라우드','정보보안','사이버보안','SQL','데이터베이스','정보화','IT']
NEW_TECH = ['반도체','로봇','디지털트윈','스마트팩토리','스마트제조','모빌리티','IoT','자율주행','드론','VR','AR','XR','메타버스','첨단제조']
ADULT = ['재직자','근로자','직장인','구직자','취업준비생','청년','대학생','대학원생','졸업예정자','성인','신입사원','기업실무자','실무자','직업훈련생','경력단절','중장년','직무전환','예비창업자','소상공인','청년인턴','임직원','신임관리자','신임책임자']
PROF = ['교원','교사','교직원','공무원','공공기관직원','강사양성','교수역량','교수법','청소년지도사','학교관리자']
CHILD = ['유아','영유아','어린이','아동','초등학생','중학생','고등학생','청소년','초중고','초·중·고','초등학교','중학교','고등학교','유치원','초등저학년','초등고학년']
DELIVERY = ['운영','위탁','강의','교육실시','교육제공','교육진행','강사파견','실습','멘토링','특강','과정개발','콘텐츠개발','콘텐츠제작','교재개발','교재제작','문항개발','문항출제','프로그램개발','영상제작','연수운영','교육기획','교육설계']
# Hard exclusions target service objects, not every incidental use of words such as 청소.
HARD = ['수학여행','체험학습','수련활동','셔틀버스','통학버스','운행용역','청소용역','경비용역','경비관리','환경미화','조경관리','보안경비','보험가입','단체보험','항공보험','통근버스','차량임차','버스임차','전지훈련','해외봉사활동','진로체험','전자책구독','공간조성','행사장설치','시설물관리','시설관리용역','폐기물처리','급식운영','식자재납품','교복구매','스키캠프','시설설비유지관리','학습용데이터','학습용합성데이터','학습데이터구축','학습데이터생성','학습데이터가공','학습데이터수집','합성데이터','모델학습','학습인프라','데이터라벨링']
SCHOOL_OP = ['방과후','늘봄','돌봄교실','돌봄서비스']
BUILD = ['구축','유지관리','유지보수','개발','고도화','통합','도입','구매','설치','납품','시스템운영','플랫폼운영','시스템개선','ISP','ISMP']
INFRA = ['건립','건설','리모델링','시설공사','기자재','장비구매','장비납품','장비구축','설비구축','네트워크구축','서버구축','정보시스템','시스템','플랫폼','솔루션','인프라','전산장비','도서관','서비스체계','지원서비스','누리집','홈페이지']
RESEARCH = ['실태조사','정책연구','성과분석','연구용역','타당성조사','컨설팅','기본계획','만족도조사','정보화전략계획','ISP','ISMP','현장점검']
CONTENT = ['교육콘텐츠','학습콘텐츠','온라인콘텐츠','교육영상','교재개발','교재제작','문항개발','문항출제','교과용도서','교육교재','교육자료','강의영상','교육동영상','이러닝콘텐츠','학습영상','동영상콘텐츠']


def evaluate(title):
    title = unicodedata.normalize('NFKC', str(title or ''))
    # 기관 명칭만으로 교육 사업으로 판정되는 경우 감소.
    text = re.sub(r'교육지원청|교육청|교육부|교육연구원|교육대학교|교육대학|인재개발원|교육동|훈련센터', ' ', title)
    hits = {k:match(text, words) for k,words in [('direct',DIRECT),('general',GENERAL),('platform',PLATFORM),('finance',FINANCE),('ai',AI_DATA),('digital',DIGITAL),('new',NEW_TECH),('adult',ADULT),('prof',PROF),('child',CHILD),('delivery',DELIVERY),('hard',HARD),('school',SCHOOL_OP),('build',BUILD),('infra',INFRA),('research',RESEARCH),('content',CONTENT)]}
    h=hits
    if not (h['direct'] or h['general']):
        h['platform']=[w for w in h['platform'] if w!='온라인콘텐츠']
    compact=re.sub(r'[\s·ㆍ\-_/]+','',text)
    # Match explicit education delivery rather than generic system operation.
    explicit = bool(re.search(r'(?:교육(?:과정|프로그램)?|훈련|연수|특강|강의|부트캠프|멘토링|인재양성|인력양성|역량강화|취업지원|일경험)(?:의|을|를|및|위탁|사업|프로그램|과정|사업의){0,3}(?:운영|실시|진행|제공|개발|설계|위탁|지원|교육)',compact))
    content=bool(set(h['content'])-{'온라인콘텐츠','동영상콘텐츠'} or (h['content'] and (h['direct'] or h['general'])))
    content_action=content and bool(re.search(r'(?:콘텐츠|영상|교과용도서|교육교재|교육자료|교재|문항).{0,6}?(?:개발|제작|출제|설계|집필|편찬)',compact))
    # '교육과정 개발 시스템' refers to the tool rather than the delivery itself.
    tool_for_delivery=bool(re.search(r'(?:교육과정|교육프로그램|교육콘텐츠|교재|학습콘텐츠)(?:개발|운영|제작|관리)(?:시스템|플랫폼|솔루션|도구)',compact))
    if tool_for_delivery:
        explicit=False
        content_action=False
    system=bool(h['build'] and (h['infra'] or h['platform']))
    core=bool(h['direct'] or h['general'] or h['school'])
    # A platform purchase/development is distinct from direct education delivery.
    if system and not (explicit or content_action):
        scope,kind=(27,'교육 시스템·플랫폼') if core or h['platform'] else (0,'기타 시스템·시설')
    elif h['research'] and not (explicit or content_action):
        scope,kind=(20,'교육 연구·컨설팅') if core or h['platform'] else (0,'기타 연구·컨설팅')
    elif content_action:
        scope,kind=40,'교육콘텐츠·교재 개발'
    elif content and not (explicit or h['direct'] and h['delivery']):
        scope,kind=32,'교육콘텐츠·교재 개발'
    elif h['direct'] or explicit:
        scope,kind=40,'교육 운영·인재양성'
    elif h['general'] or h['school']:
        scope,kind=32,'일반 교육·연수'
    elif h['platform']:
        scope,kind=27,'교육 시스템·플랫폼'
    else:
        scope,kind=0,'기타 사업'
    if h['finance']: tech,domain=30,'금융'
    elif h['ai']: tech,domain=26,'AI·데이터'
    elif h['digital']: tech,domain=22,'디지털·IT'
    elif h['new']: tech,domain=18,'신기술'
    else: tech,domain=0,'분야 미확인·일반'
    if h['adult']: audience,target=20,'성인·청년·대학생'
    elif h['prof']: audience,target=16,'교원·공공·직무 종사자'
    elif h['child'] or h['school']: audience,target=3,'아동·청소년'
    else: audience,target=(8,'대상 미확인') if scope else (0,'대상 미확인')
    task=10 if scope and (explicit or content and h['delivery'] or h['delivery'] and not system and not h['research']) else 5 if scope else 0
    limits=[]
    if not scope: limits.append((25,'직접 교육사업 근거 없음'))
    if kind=='교육 시스템·플랫폼': limits.append((59,'교육 시스템·플랫폼 중심'))
    if kind=='교육 연구·컨설팅': limits.append((59,'연구·컨설팅 중심'))
    if target=='아동·청소년': limits.append((59,'아동·청소년 중심'))
    if h['school'] and not (h['adult'] or h['prof']): limits.append((25,'방과후·늘봄·돌봄 중심'))
    # Direct staff-training on an otherwise excluded topic is not a transport/data/etc contract.
    if h['hard'] and not (explicit and (h['adult'] or h['prof'])):
        limits.append((25,'제외 과업: '+', '.join(h['hard'])))
    if re.search(r'건립|건설|시설공사|리모델링|장비(?:구매|납품|구축)|기자재(?:구매|납품)',compact) and not (explicit or content_action):
        limits.append((25,'시설·장비 중심'))
    total=scope+tech+audience+task
    score=min([100,total]+[n for n,_ in limits])
    category='최우선 검토' if score>=80 else '적극 검토' if score>=60 else '선택 검토' if score>=40 else '낮은 우선순위'
    keys=list(dict.fromkeys(w for k in ('direct','general','finance','ai','digital','new','adult','prof','child','platform','content','school') for w in h[k]))
    reason=f'사업 유형 {scope}/40 ({kind}) · 전문 분야 {tech}/30 ({domain}) · 대상 {audience}/20 ({target}) · 과업 {task}/10'
    if limits: reason+=' · 상한: '+ '; '.join(f'{n}점 ({why})' for n,why in limits)
    # Machine-readable inputs for temporary browser scoring. Keep v4.0 score unchanged.
    cap_keys=[]
    for _,why in limits:
        if why.startswith('제외 과업:'): key='excluded'
        else: key={'직접 교육사업 근거 없음':'no_scope','교육 시스템·플랫폼 중심':'platform','연구·컨설팅 중심':'research','아동·청소년 중심':'child','방과후·늘봄·돌봄 중심':'school','시설·장비 중심':'facility'}[why]
        cap_keys.append(key)
    scope_key = ('content32' if scope==32 and kind=='교육콘텐츠·교재 개발' else
                 'content40' if kind=='교육콘텐츠·교재 개발' else
                 {40:'direct',32:'general',27:'platform',20:'research',0:'none'}[scope])
    audience_key={20:'adult',16:'prof',3:'child',8:'unknown',0:'none'}[audience]
    score_data={'scope':scope_key,'domains':[k for k in ('finance','ai','digital','new') if h[k]] or ['none'],
                'audience':audience_key,'task':str(task),'caps':cap_keys}
    return {'평가데이터':json.dumps(score_data,ensure_ascii=False,separators=(',',':')),'사업유형':kind,'전문분야':domain,'교육대상':target,'키워드':', '.join(keys),'분류':category,'점수':str(score),'평가근거':reason,'평가기준':SCORE_VERSION,'제외신호':', '.join(h['hard']+h['school'])}

def normalize(stage,r):
    if stage != '입찰공고': raise ValueError('입찰공고만 지원합니다.')
    title=pick(r,'bidNtceNm')
    ident=pick(r,'bidNtceNo')
    if not title or not ident: raise ValueError('공고 제목/식별번호 누락')
    evaluation=evaluate(title)
    ord=pick(r,'bidNtceOrd')
    links=[str(v) for k,v in r.items() if ('url' in k.lower() and ('file' in k.lower() or 'spec' in k.lower() or k == 'stdNtceDocUrl')) and v]
    return {'ID':f'{stage}:{ident}:{ord}','단계':stage,'번호':ident,'차수':ord,'사업명':title,'기관':pick(r,'dminsttNm','rlDminsttNm','orderInsttNm','ntceInsttNm'),'등록일':pick(r,'bidNtceDt','rgstDt','nticeDt'),'마감일':pick(r,'bidClseDt','opninRgstClseDt'),'금액':pick(r,'asignBdgtAmt','presmptPrce','sumOrderAmt'),'링크':pick(r,'bidNtceDtlUrl','bidNtceUrl','orderPlanDtlUrl'),**evaluation,'공고상태':pick(r,'ntceKindNm','bidNtceSttusNm'),'첨부':' | '.join(links),'변경일':pick(r,'chgDt'),'계약방식':pick(r,'cntrctCnclsMthdNm','cntrctMthdNm'),'업종제한':pick(r,'indstrytyLmtYn'),'기술평가비중':pick(r,'techAbltEvlRt')}
