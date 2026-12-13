# projects.md

## 0. 파일 목록 (1단계-1)

### 업로드 파일 5개
| 파일명 | 종류 | 소속 프로젝트 | 쓸 수 있는 내용 |
|---|---|---|---|
| 제목을_입력하세요_2.pdf | PDF 14쪽 (이미지) | 템플릿 | 레이아웃, 그리드, 색상, 폰트 위계 → design_spec.md |
| B260005-Supply_Pivot.pdf | PDF 21쪽 (이미지) | P1 Supply-Pivot | 문제 정의, 서비스 구조, AI 엔진, 판정 로직, 데이터 구조, MVP 화면, 로드맵 |
| 카본팜 2차 발표 PPT.pdf | PDF 11쪽 (이미지) | P4 카본팜 | 문제 수치, 6개 공공데이터, PINN 비교, 시연 화면, 로드맵 |
| 전북금융사막_동적대응시스템_단독실행.html | HTML 261KB | P3 금융사막 | KPI, 비용 시나리오 4종, 승격 타임라인, 민감도 12회, 전북 14개 시군 SVG 지도 데이터 |
| 대외활동 경력.txt | 텍스트 | 공통 | 수상, 대외활동, 멘토링, 봉사 이력 |

### 작업 폴더 (/home/user/pivot, Supply-Pivot 저장소, 추적 파일 112개)
| 경로 | 종류 | 소속 | 쓸 수 있는 내용 |
|---|---|---|---|
| pipeline_v2/discover_collect.py (527줄) | 수집기 | P2 | 네이버 API, 구글뉴스 RSS 수집, 3단계 분류, SQLite 적재 |
| pipeline_v2/discover.db | SQLite | P2 | 누적 35,191건, RELEVANT 20,305, CANDIDATE 3,974 (2026.09.25~12.12) |
| pipeline_v2/fetch_support_policies.py, policies.db | 수집기, DB | P2 | K-Startup Open API 지원사업 6,511건, 품목 2단계 매칭 |
| .github/workflows/refresh_workflow.yml | CI | P2 | 하루 2회 자동 수집, 집계, 사이트 재배포 |
| scripts/build_static_data.py (1,091줄) | 전처리 | P1 | HHI, 1위국 비중, 사각지대, 위험등급 산출 → JSON |
| data/raw/pipeline_final.py (1,443줄) | 파이프라인 | P1 | ECOS, UN Comtrade API, KOTRA 매칭 E2E |
| data/raw/fetch_google_news.py | 크롤러 | P1 | 구글뉴스 RSS, HS4 키워드 256개 |
| data/raw/.../fetch_kotra.py | API 수집 | P1 | KOTRA 해외법인 |
| data/raw/.../nonferrous_daily_price.py | 수집 | P1 | 비철금속 일일가격 |
| data/raw/*.parquet, *.csv | 원자료 | P1 | 관세청 HS×국가, ECOS, KOTRA 뉴스·법인 |
| site/ (Next.js + Tailwind + recharts) | 웹 | P1, P2 | 정적 대시보드 9개 화면 |
| site/public/data/*.json | 산출물 | P1, P2 | meta.json 빌드 로그, workflow.json, news_validation.json |

---

## P1. Supply-Pivot : AI 기반 공급망 전환 설계 플랫폼
| 항목 | 내용 | 출처 |
|---|---|---|
| 문제 정의 | 중소기업은 특정국 의존 원자재의 위기를 사후에 인지. 데이터가 흩어져 있고 대체 실행 연결이 부재 | Supply_Pivot.pdf p3, p6 |
| 사용 데이터 | 관세청 HS6×국가 42개월, 한국은행 ECOS 수입물가지수 18개월(202501~202606, 14,850행), KOTRA 해외시장뉴스 884건(공급망 매칭 60건), KOTRA 해외법인 9,927사·84개국, UN Comtrade | README, meta.json |
| 수집 방법 | 공공 API (ECOS, UN Comtrade, KOTRA, 공공데이터포털), 구글뉴스 RSS 크롤링 | pipeline_final.py, fetch_google_news.py |
| 분석 방법 | 국가별 수입액 비중으로 HHI 계산, 1위국 비중, 단가 변동, 뉴스 신호. 3계층 임계값을 모두 넘을 때만 경보. 예측 없이 확정 통계 진단. 데이터 없으면 0 대신 "산출 불가" | build_static_data.py, README |
| 기술 스택 | Python (pandas, pyarrow, requests), SQLite, Next.js, Tailwind, recharts, GitHub Pages | site/package.json, README |
| 결과물 | 정적 대시보드 (사각지대 산점도, MVP10 신호등, 품목 상세 20개, 골든타임) | site/app |
| 정량 성과 | 모집단 355개 중 사각지대 272건, 위험등급 RED 112 · YELLOW 160, 1위국 중국 150건(55.1%), 골든타임 10일, 품목·뉴스 연결 22건 | meta.json |
| 수상 | [확인 필요] 제5회 AI 공공데이터 활용 및 창업 경진대회 대상(2026.06) 또는 2026 전북 공공데이터 AI 활용 창업경진대회 최우수상(2026.07) 중 어느 것과 연결되는지 원본에 없음 | 대외활동 경력.txt |
| 내 역할 | [확인 필요] 코드 주석에 팀원 "리나"가 언급됨. 본인 담당 범위 미기재 | fetch_support_policies.py |

## P2. 공급망 이슈 자동 수집 시스템 (Supply-Pivot 실시간 탐지 모듈)
| 항목 | 내용 | 출처 |
|---|---|---|
| 문제 정의 | 월 단위 통계는 늦다. 수출통제, 불가항력 같은 사건을 매일 잡아 사람이 검토할 후보로 올려야 함 | discover_collect.py docstring |
| 사용 데이터 | 네이버 뉴스 검색 API, 구글뉴스 RSS. 쿼리 = 사건어 8개 × 품목어 15개 + 광역 4개 = 124개 | discover_collect.py |
| 수집 방법 | API + RSS 크롤링, URL 기준 중복 제거(PRIMARY KEY), SQLite 적재, GitHub Actions cron 하루 2회(09:00, 17:00 KST) | discover_collect.py, refresh_workflow.yml |
| 전처리 | HTML 태그 제거, 엔티티 복원, 공백 정규화, 발췌 200자, 기간 필터, 429 재시도, 연속 5회 실패 시 중단 | discover_collect.py |
| 분석 방법 | 규칙 기반 3단계 분류 RELEVANT / CANDIDATE / NONE (사건어 또는 행위어근+무역어 공존, 품목어 사전 = 관세청 품목명 1,109개에서 형태소 분석으로 추출). 선택적으로 LLM 2차 검증 | discover_collect.py |
| 검증 | held-out 15개 사건 재현율 라운드별 기록: 47%(과적합 확인) → 87%(규칙 개선, 시뮬레이션) → 실API 53% → 실데이터 12개 사건 83% → 진짜 과녁 세트 OR 결합 53%. 정밀도 naver 58%(1,312/2,273), google 54%(60/111) | news_validation.json |
| 기술 스택 | Python 표준 라이브러리(urllib, sqlite3, xml), GitHub Actions, Next.js | |
| 결과물 | discover.db, 오늘의 이벤트 JSON, 대시보드 workflow 페이지, 지원사업 매칭(policies.db 6,511건) | |
| 정량 성과 | 누적 35,191건 수집 (RELEVANT 20,305 / CANDIDATE 3,974 / NONE 10,912), 실행 로그 322건(소스별), 2026.09.25~12.12 | discover.db |
| 개선 사례 | 오탐 1위 원인 '은'(조사와 충돌), '럼프'(트럼프 일부)를 사전에서 제거 | discover_collect.py 주석 |
| 내 역할 | [확인 필요] | |

### 크롤링 코드 요약 (1단계-4)
| 스크립트 | 사이트 | 무엇을 | 어떻게 | 전처리 |
|---|---|---|---|---|
| discover_collect.py src_naver | 네이버 뉴스 검색 API | 제목, 링크, 발행시각, 발췌 | 124개 쿼리 × 최신순 100건, 0.15초 간격, 429 시 5초 후 재시도 | 태그 제거, unescape, 기간 필터, 검색어별 total 일자별 기록 |
| discover_collect.py src_google | news.google.com RSS | 제목, 링크, 발행시각 | 같은 124개 쿼리 + after:/before: 날짜 연산자, 0.5초 간격 | XML 파싱, 날짜 파싱 실패 건 제외 |
| discover_collect.py main | SQLite | events_raw | INSERT OR IGNORE (url PK)로 중복 제거, 컬럼 마이그레이션 | classify()로 상태 부여 |
| fetch_google_news.py | 구글뉴스 RSS | 원자재 리스크 기사 | HS4 키워드 256개 × 국가, 재시도 | risk_score로 노이즈 필터, parquet 저장 |
| fetch_support_policies.py | 공공데이터포털 K-Startup API | 지원사업 공고 | 페이지 단위 수집, 키 환경변수 | 검증된 품목 키워드로 2단계 매칭, 동음이의어 제외 |
| pipeline_final.py | ECOS, UN Comtrade | 수입물가지수, 대체국 수입액 | REST API, 1,000건 단위 페이징 | 국가명 영문/국문 매핑 30개국, KSIC 중분류 매칭 |

## P3. 전북 금융사막 동적 대응 시스템 (우리은행 채널 최적화)
| 항목 | 내용 | 출처 |
|---|---|---|
| 문제 정의 | 영업점 폐점이 이어지는 전북 농산촌의 금융 접근성 공백. 65세 이상 모바일뱅킹 이용률 27.8% | 금융사막 HTML |
| 사용 데이터 | 6,485개 격자, 영업점 177개, 금융소외 고위험군 63,017명, 14개 시군 | 금융사막 HTML |
| 분석 방법 | OSRM 실도로 이동시간, MCLP 입지 최적화, 36개 시나리오, 민감도 분석 12회 | 금융사막 HTML |
| 기술 스택 | 단일 HTML 대시보드 (Pretendard, SVG 지도). 분석 코드 원본은 [확인 필요] | 금융사막 HTML |
| 결과물 | 동적 대응 대시보드: 비용 시나리오, 승격 타임라인, 시군 취약도 지도 | |
| 정량 성과 | 시나리오④(폐점+대리업 18+이동점포 1): 연 85.0억 절감, 15분 접근율 97.0%, 추가 보호 102,387명 (AS-IS 91.2%). 민감도 12회 중 11회 고창 1위. 무주 평균 20.1분 최장 | COST_CYCLE_DATA, VALIDATION_DATA |
| 데이터 불일치 | KPI 카드 89.0억(14개소 대체 기준)과 시나리오④ 85.0억이 공존. 포트폴리오는 시나리오④ 85.0억 사용 | |
| 수상 | 2026 제4회 전북 청년 AI·빅데이터 대회 우리은행장상(2026.11). HTML 부제 "2026 전북 AI 빅데이터 경진대회", 우리은행 주제로 매칭. 매칭 최종 확인 권장 | 대외활동 경력.txt |
| 내 역할 | [확인 필요] | |

## P4. 카본팜 (CarbonFarm) : 작물 탄소흡수량 실검증·자동인증 플랫폼
| 항목 | 내용 | 출처 |
|---|---|---|
| 문제 정의 | 저탄소 인증 농가 0.3% 미만, 인증 1건 약 200만원·3개월. 2023 산림 탄소흡수량 -41,033kt(2014년 대비 감소) | 카본팜 PDF p3 |
| 사용 데이터 | 공공데이터 6종: 팜맵기반 농업기상 API, 팜맵기반 토양검정 API, 팜맵공간정보(전북), 탄소공간지도(국토교통부), 배출권시세(금융위원회), 국가 온실가스 인벤토리 | p5 |
| 분석 방법 | IPCC 통계계수법 대신 PINN(물리정보신경망)으로 포장 단위 일별 흡수량 추정, 작물흡수(단기)와 토양고정(장기) 분리, YOLOv8+SAM 위성영상 작물 구분, RAG+LLM 신청서 자동 작성 | p6, p10 |
| 결과물 | 시연 화면: 필지 지도, 인벤토리 차트, 진단 팝업 (총 1.358 tCO₂ = 작물 1.006 + 토양 0.352) | p7 |
| 한계 명시 | 시연 데이터는 검증용 시뮬레이션, 공공데이터 API 연동 진행 중 | p7 |
| 정량 성과 | [확인 필요] 수상 연결 근거 없음 | |
| 내 역할 | [확인 필요] | |

## E1. 카페 매니저
| 항목 | 내용 | 출처 |
|---|---|---|
| 내용 | 매장 운영, 판매 데이터 기반 재고·발주, 인력 배치와 역할 분담 | 사용자 요청문 |
| 기간, 매장명, 수치 | [확인 필요] | 원본 파일 없음 |
