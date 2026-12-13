# OfficeLook AI

**학부연구생, 연구실 출근룩에서 면접룩까지.**
상황에 맞는 코디인지 점수로 확인하고, 고칠 점과 쇼핑 체크리스트를 받아보는 패션 AI 데모입니다.

> English summary: OfficeLook AI scores an outfit for five situations — lab day,
> daily, meeting, first internship day, and interview — using a local rule
> engine for formality fit, colour harmony, weather fit, and completeness.
> It runs with no API key. If an xAI Grok API key is provided, Grok adds
> natural-language styling advice on top of the local score. Built by an AI
> undergraduate researcher who creates office-look content for early-career
> workers, internship preparers, and job seekers.

## 문제

연구실에서는 편하게 입어도 되지만, 면접이나 인턴 첫 출근에서는 같은 옷이
너무 캐주얼해 보일 수 있습니다. 반대로 매일 정장처럼 입으면 연구실
분위기와 어긋납니다. OfficeLook AI는 "이 코디가 이 상황에 맞는가"를
숫자와 구체적인 제안으로 바꿔줍니다.

## 무엇을 하나요

- 입력: 상황(연구실 출근 / 데일리 / 회의 / 인턴 첫 출근 / 면접),
  기온, 예산 성향(가성비 / 균형 / 퀄리티), 상의·하의·신발·아우터의 종류와 색
- 출력: 종합 점수, 세부 점수(격식 · 색 조합 · 날씨 · 완성도),
  주의할 점, 개선 제안 3개 이상, 쇼핑 체크리스트
- 가격과 브랜드는 지어내지 않습니다. 체크리스트는 "무엇을 사야 하는지"까지만 말합니다.

## 빠른 시작 (API 키 불필요)

Python 3.10 이상이면 됩니다. 외부 패키지는 없습니다.

```bash
# 웹 데모
python3 app.py --port 8000
# 브라우저에서 http://127.0.0.1:8000 열기

# CLI 예제
python3 -m officelook.cli --example interview
python3 -m officelook.cli --example lab
python3 -m officelook.cli --input examples/sample_input.json

# 직접 입력
python3 -m officelook.cli --situation interview --temperature 8 \
  --top shirt:white --bottom slacks:navy \
  --shoes loafers:black --outer coat:charcoal

# 테스트
python3 -m unittest discover -s tests -v
```

## Grok 연동 (선택)

키가 없어도 로컬 규칙 엔진으로 전부 동작하고, 화면과 CLI에
"로컬 데모 모드"라고 표시됩니다. Grok 조언을 켜려면:

1. xAI 콘솔에서 API 키를 발급받습니다.
2. `.env.example`을 참고해 환경 변수를 설정합니다. 키를 코드에 넣지 마세요.

```bash
export XAI_API_KEY="your-key-here"   # 또는 GROK_API_KEY
export GROK_MODEL="grok-4"           # 선택, 기본값 grok-4
python3 -m officelook.cli --example interview --use-grok
python3 app.py --port 8000           # 웹 UI에서 "Grok 조언도 받기" 체크
```

Grok 호출이 실패하면 앱은 로컬 결과만 보여주고, Grok을 썼다고 표시하지 않습니다.

## 구조

```text
app.py                  웹 데모 진입점
officelook/
  engine.py             규칙 기반 점수 엔진 (격식·색·날씨·완성도)
  grok.py               선택적 Grok(xAI) 연동, 키 없으면 비활성
  cli.py                명령행 인터페이스와 내장 예제
  server.py             표준 라이브러리 웹 서버와 /api/recommend
static/                 한국어 웹 UI (HTML/CSS/JS)
tests/test_engine.py    단위 테스트
examples/               샘플 입력과 출력 JSON
```

점수 가중치는 격식 적합도 45%, 색 조합 20%, 완성도 20%, 날씨 적합도 15%입니다.
상황별 목표 격식은 연구실 2.5, 데일리 3.0, 회의 4.0, 인턴 첫 출근 4.0, 면접 4.5입니다.

## 스크린샷 넣는 법

1. `python3 app.py --port 8000` 실행 후 브라우저에서 데모를 엽니다.
2. 면접 예제로 점수를 확인한 화면을 캡처합니다.
3. `docs/screenshot.png`로 저장하고, 아래 줄의 주석을 풀어 README에 넣습니다.

<!-- ![OfficeLook AI demo](docs/screenshot.png) -->

데모 화면에는 로컬 모드 표시가 보이게 캡처하세요. Grok을 실제로 호출한
화면이 아니면 Grok 결과처럼 보이게 만들지 않는 것이 원칙입니다.

## 로드맵

- [ ] 옷 사진 업로드 후 아이템·색 자동 인식
- [ ] Grok 비전으로 핏 피드백 받기
- [ ] 일주일 코디 캘린더와 옷장 인벤토리
- [ ] 실제 착용 사진 기반 저장·공유 데이터로 점수 가중치 보정
- [ ] 한국어 외 영어 UI

## 만든 사람

AI 전공 학부연구생이자 취준생입니다. 인스타그램과 스레드에서
연구실 출근룩부터 면접룩까지, 돈 아깝지 않은 출근룩을 기록합니다.
직장인이나 인턴인 척하지 않고, 첫 출근을 준비하는 과정 그대로를 보여줍니다.

## 라이선스

MIT License. 자세한 내용은 `LICENSE` 파일을 보세요.
