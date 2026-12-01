# 나라장터 사업 발굴 대시보드 v3.0

용역 입찰공고 중 교육·AI·디지털 관련 후보를 조회하는 로그인 없는 공개 웹사이트. Python / JSON / HTML·CSS·JS / GitHub Actions / GitHub Pages만 사용합니다. 사전규격·발주계획·Google 연동은 포함하지 않습니다.

## 설치 순서

1. `g2b-dashboard` 공개 저장소의 Settings → Secrets and variables → Actions → repository secret `G2B_SERVICE_KEY` (일반 인증키 Decoding)를 등록합니다. 소스코드·JSON에 키를 붙여 넣지 마세요.
2. 압축을 풀어 저장소 루트에 파일을 배치합니다. `.github/workflows/collect.yml` 및 `.gitignore` 같은 숨김 파일도 반드시 포함합니다. GitHub Desktop 또는 git으로 커밋·푸시하면 폴더 구조를 쉽게 유지할 수 있습니다. 기본 브랜치에서 실행합니다.
3. Settings → Actions → General에서 Actions 사용 및 저장소 쓰기 권한을 허용합니다. 조직 정책에 따라 차단될 수 있습니다. 워크플로는 수집 작업에 `contents: write`를 명시합니다.
4. Actions → G2B collect and publish → Run workflow: `mode=collect`, `days=3`. 성공하면 `docs/data/businesses.json`에 결과가 커밋됩니다. 키·권한만 확인하려면 `probe`를 사용합니다(저장/배포 없음).
5. Settings → Pages → Build and deployment → Source **GitHub Actions** 선택. `Deploy from a branch`를 선택하지 않습니다.
6. Settings → Secrets and variables → Actions → Variables → New repository variable: `PAGES_ENABLED` = `true`를 설정합니다. 이후 예약/수동 수집 성공 시 JSON 저장 및 Pages 재배포가 이어집니다.
7. Actions → G2B collect and publish → Run workflow: `mode=deploy`로 이미 저장된 JSON을 배포합니다. 주소는 배포 결과 또는 Settings → Pages에서 확인합니다. 비로그인 창에서 확인합니다.

## 운영

- 매일 UTC 21:00 (= 다음날 KST 06:00), 기본 오늘 포함 최근 3개 날짜의 공고 등록일 조회. GitHub 예약은 지연될 수 있습니다. 수집 실패 시 기존 JSON은 유지되고 사이트는 재배포되지 않습니다.
- 최초 수집은 데이터가 비어 있는 상태에서 시작합니다. 오래된 공고까지 보고 싶으면 수동 수집 days를 최대 30일까지 설정할 수 있습니다(6일 단위 분할; API 할당량 확인).
- 공식 API: `https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoServc02` (용역). 공사·물품·외자·발주계획·사전규격은 조회하지 않습니다. 공고 등록일 기준 조회이므로 기간 외 변경·취소가 누락될 수 있습니다. 입찰 상태·참가자격은 공고 원문 재확인이 필요합니다.
- 제목 기반 점수 40점 이상 후보를 저장하고 기존 후보의 후속 차수도 저장합니다. 공고번호+차수 ID로 중복 제거. 화면은 기본 최신 차수만 표시하며 이전 차수도 선택 조회할 수 있습니다. JSON의 과거 데이터는 누적되므로 크기와 저장소 이용량을 점검하세요.
- 공개 JSON에는 허용 필드만 저장하고 공식 G2B HTTPS 링크의 쿼리 키를 제한합니다. 첨부 원문 파일은 저장하지 않습니다. 원본 API 응답 `output/`은 커밋/배포/아티팩트 대상이 아닙니다. 공개 자료의 텍스트에 개인정보가 포함될 가능성은 있으므로 운영자는 게시 적정성을 확인해야 합니다.
- 데이터와 사이트는 공개되며 외부인도 읽을 수 있습니다. 내부 의견/사용자 관리 기능은 없습니다.
- GitHub Pages의 브랜치 빌드는 GITHUB_TOKEN 푸시만으로 시작되지 않을 수 있으므로 `upload-pages-artifact` 및 `deploy-pages`를 사용합니다.

## 로컬 확인

Python 3.12 권장: `pip install -r requirements.txt`, `python -m unittest discover -v`. 정적 사이트는 저장소 루트에서 `python -m http.server 8000 --directory docs` 실행 후 `http://localhost:8000` 접속. 파일을 더블클릭하면 브라우저의 fetch 제한으로 JSON 로딩이 실패할 수 있습니다.

실제 키를 사용한 API 연동 및 GitHub 배포는 사용자 저장소에서 최초 실행 후 검증합니다. ZIP에는 API 키·과거 공고·가상 공고가 없습니다.
