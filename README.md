# Morning Economy Briefing

아침에 국내 경제 뉴스와 해외 경제 이슈를 한 번에 확인하기 위한 개인 프로젝트입니다.  
RSS로 기사를 수집하고 해외 기사 제목은 Gemini API로 번역합니다. 카카오톡 나에게 보내기 API로 전달할 수 있도록 구성했습니다.

이 프로젝트는 생성형 AI(ChatGPT)를 활용한 바이브 코딩(Vibe Coding) 방식으로 개발했습니다.

## 주요 기능

- 국내 경제: 물가, 금리, 증권, 환율, 산업 등 경제 뉴스
- 해외 경제: 주요 시장 및 글로벌 금융·통화정책 이슈
- 발행 시각 기준 최근 기사 선별, 동일 URL·제목 중복 제거
- 국내/해외 각 최대 4건, 여러 출처가 고르게 포함되도록 선별
- Gemini 번역 실패 또는 숫자 불일치 시 영어 원제 사용
- 출처, 발행 시각(KST), 기사 링크 표시
- 카카오톡 200자 제한을 고려한 메시지 분리와 원문 링크 처리

## 실행 예시

아래는 형식 확인용 가상 데이터이며 실제 뉴스가 아닙니다.

```text
☀️ 모닝 경제 브리핑 | 2026-12-08
(가상 데이터 · 실제 보도가 아닙니다)

🇰🇷 국내 경제
1. 가상 예시: 국내 물가 지표 발표
   국내 예시 | 12/08 07:00
   https://example.com/domestic/inflation

🌍 해외 경제 이슈
1. 가상 예시: 해외 중앙은행 기준금리 동결
   원제: Example: Global central bank holds rates
   Global example | 12/08 05:00
   https://example.com/global/rates
```

전체 예시는 [sample.txt](examples/sample.txt)에 있습니다.

## 구성

```
경제 분야 RSS
     │
     ▼
수집 → 최신 기사 필터 → 중복 제거 → 국내/해외 분류
                                        │
                              해외 제목 Gemini 번역
                                        │
                          ┌─────────────┴────────────┐
                          ▼                          ▼
                    미리보기 (기본)           카카오톡 나에게 보내기
```

| 파일 | 역할 |
| --- | --- |
| briefing.py | RSS/Atom 파싱, 기사 선별, 번역, 메시지 생성 및 발송 |
| config/feeds.json | 국내·해외 경제 RSS 목록 |
| tests/test_briefing.py | 오프라인 단위 테스트 |
| .github/workflows/checks.yml | 자동 테스트와 선택적 RSS 연결 확인 |

## 실행 방법

Python 3.10 이상이 필요합니다. 외부 Python 패키지는 필요하지 않습니다.

```bash
# 가상 데이터로 확인 (네트워크, API 키 불필요)
python briefing.py --sample

# 실제 RSS 수집 및 미리보기 (키가 없으면 영문 원제 사용)
python briefing.py

# 기사 개수와 조회 기간 조정
python briefing.py --limit 3 --hours 48

# 수집 가능 여부 확인 (기사 제목이나 토큰을 출력하지 않고 건수만 표시)
python briefing.py --check-sources

# 단위 테스트
python -m unittest discover -s tests -v
```

### Gemini 번역

환경변수 `GEMINI_API_KEY`를 설정하면 해외 기사에만 Gemini 번역을 적용합니다.
기본 모델은 `gemini-3.5-flash-lite`이며 `GEMINI_MODEL`로 변경할 수 있습니다.
모델 가용성 및 이용 한도는 사용자의 API 계정에 따라 달라질 수 있습니다. 키를 설정하지 않아도 수집과 미리보기를 사용할 수 있습니다.

### 카카오톡 발송

실제 발송은 기본적으로 꺼져 있습니다. 카카오 개발자 설정, 나에게 보내기 권한(`talk_message`), 유효한 액세스 토큰이 필요합니다.

다음 환경변수를 셸이나 비공개 운영 환경에 설정합니다. 예시 변수 목록은 `.env.example`을 참고하세요. 프로그램이 .env 파일을 직접 불러오지는 않습니다.

| 변수 | 설명 |
| --- | --- |
| KAKAO_ACCESS_TOKEN | 유효한 개인 액세스 토큰 |
| KAKAO_FALLBACK_URL | 카카오에 등록한 HTTPS 안내 페이지 |
| KAKAO_REGISTERED_HOSTS | 카카오에 등록한 도메인의 호스트 목록(쉼표 구분) |

발송 전 미리보기로 기사를 확인한 뒤 명시적으로 실행합니다.

```bash
python briefing.py --send
```

등록된 기사 주소는 원문 버튼으로 전달하고, 미등록 도메인 주소는 메시지 본문에 포함합니다. 주소를 자르지 않으며, 전달할 수 없는 긴 URL이 있으면 전체 발송을 시작하기 전에 중단합니다. 한쪽 분류에 기사가 없으면 역시 발송하지 않습니다. 일부 발송 후 실패한 경우 중복 발송 방지를 위해 자동 재시도하지 않습니다.

## GitHub Actions 및 운영

코드 변경 시 오프라인 테스트와 가상 데이터 미리보기를 실행합니다. 필요하면 Actions 화면의 `Run workflow`에서 live_sources를 켜 실제 RSS 연결 상태만 확인할 수 있습니다.

이 공개 저장소에는 실제 계정 토큰, 운영 중인 발송 기록, 암호화된 상태 파일이 없습니다. 공개 Actions는 메시지를 전송하지 않습니다. 실제 정기 발송을 운영하려면 토큰 갱신·중복 발송 방지를 포함한 별도 비공개 실행 환경을 구성해야 합니다. 현재 구현의 `--send`는 유효한 토큰을 사용하는 명시적 단발 발송입니다.

## 기술

Python · RSS/Atom · Gemini API · KakaoTalk REST API · GitHub Actions

## 참고

기사 본문을 저장하지 않고 RSS의 제목, 출처, 발행 시각, 원문 링크만 개인적인 브리핑에 사용합니다. 각 제공자의 이용 조건을 확인하고 상업적 재배포에 사용하지 않습니다.

- [연합뉴스 RSS](https://www.yna.co.kr/rss/index)
- [한국경제 RSS](https://www.hankyung.com/feed)
- [Federal Reserve RSS](https://www.federalreserve.gov/feeds/feeds.htm)
- [ECB RSS](https://www.ecb.europa.eu/home/html/rss.en.html)
- [Kakao 메시지 REST API](https://developers.kakao.com/docs/latest/ko/message/rest-api)
