import re

def pick(r,*keys):
    return next((str(r[k]) for k in keys if r.get(k) not in (None,'')), '')

def match(text,words):
    compact=re.sub(r'\s+','',text)
    return [w for w in words if (re.search(r'(?<![A-Za-z])'+re.escape(w)+r'(?![A-Za-z])',text,re.I) if w.isascii() else w.replace(' ','') in compact)]
CORE=['교육','훈련','인재양성','인재육성','인력양성','역량강화','역량교육','연수','취업지원','일경험','이러닝','교재','부트캠프','멘토링','직무','학습','교육과정','강사','특강','워크숍','캠프']
TECH=['AI','AX','DX','LLM','인공지능','생성형','디지털','빅데이터','데이터분석','파이썬','반도체','로봇','금융','자동화','코딩','정보활용','소프트웨어']
STRONG=['재직자','직무교육','인재양성','인재육성','인력양성','역량강화','실무교육','취업지원','일경험','교육프로그램','교육콘텐츠','교육과정','직업훈련','부트캠프']
ADJ=['LMS','에듀테크','학습관리','교육플랫폼','교과용도서','온라인콘텐츠','이러닝','교재','교육콘텐츠']
NEG=['수학여행','체험학습','수련활동','셔틀버스','통학버스','운행용역','청소','경비용역','시설물관리','시설관리','폐기물','급식','식자재','학습용데이터','학습용합성데이터','모델학습','학습인프라','합성데이터','방과후','늘봄','스키','교복','시설설비유지관리']
def normalize(stage,r):
    if stage != '입찰공고': raise ValueError('입찰공고만 지원합니다.')
    title=pick(r,'bidNtceNm')
    ident=pick(r,'bidNtceNo')
    if not title or not ident: raise ValueError('공고 제목/식별번호 누락')
    h,t,s,a,n=[match(title,x) for x in (CORE,TECH,STRONG,ADJ,NEG)]
    score=(45 if h else 0)+(30 if t and h else 15 if t else 0)+(20 if s else 0)+(10 if a else 0)
    if a: score=max(score,45)
    if '교육서비스' in pick(r,'pubPrcrmntMidClsfcNm','pubPrcrmntClsfcNm'): score+=10
    if n: score=min(score,25)
    score=min(100,score)
    category='최우선 검토' if score>=80 else '적극 검토' if score>=60 else '선택 검토' if score>=40 else '낮은 우선순위'
    ord=pick(r,'bidNtceOrd')
    links=[str(v) for k,v in r.items() if ('url' in k.lower() and ('file' in k.lower() or 'spec' in k.lower() or k == 'stdNtceDocUrl')) and v]
    return {'ID':f'{stage}:{ident}:{ord}','단계':stage,'번호':ident,'차수':ord,'사업명':title,'기관':pick(r,'dminsttNm','rlDminsttNm','orderInsttNm','ntceInsttNm'),'등록일':pick(r,'bidNtceDt','rgstDt','nticeDt'),'마감일':pick(r,'bidClseDt','opninRgstClseDt'),'금액':pick(r,'asignBdgtAmt','presmptPrce','sumOrderAmt'),'링크':pick(r,'bidNtceDtlUrl','bidNtceUrl','orderPlanDtlUrl'),'키워드':', '.join(dict.fromkeys(h+t+s+a)),'분류':category,'점수':str(score),'제외신호':', '.join(n),'공고상태':pick(r,'ntceKindNm','bidNtceSttusNm'),'첨부':' | '.join(links),'변경일':pick(r,'chgDt'),'계약방식':pick(r,'cntrctCnclsMthdNm','cntrctMthdNm'),'업종제한':pick(r,'indstrytyLmtYn'),'기술평가비중':pick(r,'techAbltEvlRt')}
