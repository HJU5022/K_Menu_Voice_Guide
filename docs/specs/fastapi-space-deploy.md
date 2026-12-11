# Spec — API Space 배포 (무료 ZeroGPU Space)

> 2026-12-11 개정. 2026-08-23부터 쓴 Docker·T4 Space 방식의 기록은 맨 아래 "이전 방식" 절에 남긴다.
> 상태: 하정운이 2026-12-11 무료 ZeroGPU Space를 시험 배포처로 정했다. 최종 배포처는 아래 AC 결과를 보고 확정한다.
> 2026-12-11 `hajeongun/K_Menu`에 배포했다. AC-01·02·03·04·06·07·09는 배포한 Space에서 통과했다. AC-05는 로컬에서만 확인했고, AC-08(잠든 뒤 깨어나는 시간)은 아직 재지 않았다.

## Why

- **페르소나**: 배포를 맡은 하정운, 그리고 이 API를 부르는 두 클라이언트 — 웹(static Space의 React, `frontend/`)과 모바일 앱(`mobile/lib/api.dart`).
- **상황** (2026-12-11):
  - API Space가 없어서 포트폴리오 웹의 사진 분석이 꺼져 있다. 웹은 2026-12-08부터 "분석 꺼짐" 안내를 고정으로 띄운다.
  - HF는 Gradio·Docker Space를 계산 하드웨어(CPU Basic 포함)에 새로 만들려면 유료 플랜이 필요하다. 무료 개인 계정이 쓸 수 있는 것은 Static Space와 ZeroGPU Gradio Space(2개까지)뿐이다 (HF 문서 `spaces-overview`·`spaces-zerogpu`, 2026-12-11 확인).
  - 옛 Supabase 프로젝트는 2026-12-08·12-11 모두 응답하지 않았다. 하정운이 새 Supabase 프로젝트를 만들어 연결하기로 했다(2026-12-11).
- **문제**:
  1. ZeroGPU는 Gradio SDK만 지원한다. 지금 진입점(uvicorn으로 띄우는 FastAPI, Docker)은 그대로 올라가지 않는다.
  2. ZeroGPU의 `spaces` 패키지(0.53.0)는 torch가 있는 GPU 작업 프로세스에만 GPU를 연결한다. 그래서 Paddle(OCR)은 GPU를 쓰지 못하는 것으로 보고 CPU로 돌린다. ZeroGPU에서 Paddle이 GPU를 쓸 수 있는지는 확인하지 못했다.
  3. 실시간 TTS(Qwen3-TTS + LoRA)가 torch 2.9.1과 ZeroGPU에서 도는지는 확인하지 못했다.
- **측정 지표**: 포트폴리오 웹에서 예시 메뉴판 분석 → 상세 → 음성 재생이 되는지, 그리고 `/api/analyze` 응답 시간을 아래 AC로 검증한다.

## Goal

- **해결 목표**: 무료 ZeroGPU Gradio Space 한 곳에 `K_Menu_Talk.py`의 API 경로를 그대로 올리고, 새 Supabase 프로젝트에 연결한다. 호스팅 비용은 0원이다.
- **성공 기준**:
  1. `src/`의 파이썬 코드와 `K_Menu_Talk.py`를 고치지 않는다. 코드 쪽에서 새로 만들거나 고치는 파일은 `deploy/api-space/` 아래의 Space 전용 파일과 새 SQL 하나(`src/db/migrations/0004_…`)뿐이다. 함께 고칠 문서는 How에 적는다.
  2. 웹·앱이 부르는 경로(`/api/analyze`, `/api/foods`, `/api/foods/{id}`, `/api/cart`, `/api/cart/items`, `/audio/…`)가 지금과 같은 계약으로 응답한다.
  3. 깨어 있는 Space에서 예시 메뉴판(`frontend/client/public/demo/menu.jpg`) 분석이 웹의 요청 제한 시간 90초(`frontend/client/src/lib/api.ts`) 안에 끝난다.
  4. 음성은 미리 만든 캐시 100개만 쓴다. 음식 50개 전부 `tts_status: "ok"`다.
  5. 비밀값은 Space Secrets로만 넣는다.
- **Out of Scope**:
  - TTS 개편(모델 교체 포함), 실시간 음성 생성, OCR의 GPU 사용.
  - 웹 변경: "분석 꺼짐" 안내 제거(`frontend/client/src/pages/Home.tsx` 327행, `i18n.ts`의 `analysisOff`)와 다시 빌드·배포(`frontend/space/deploy.sh`). 이 Spec의 AC를 통과한 뒤 진행한다.
  - 모바일 앱의 서버 주소 변경.
  - 루트 `Dockerfile`·`.dockerignore` 삭제. 이번 변경에서는 건드리지 않는다.

## What

**Happy Path**

1. `deploy/api-space/deploy.sh`가 히스토리 없는 배포용 스냅샷을 만들어 ZeroGPU Space에 푸시한다. 스냅샷에는 코드, `static/tts_cache`(LFS), Space 전용 `README.md`·`requirements.txt`·`packages.txt`·`app.py`가 들어간다.
2. Space가 설치를 마치고 `app.py`를 실행한다. `app.py`는 `K_Menu_Talk.py`의 경로를 Gradio 서버에 옮겨 붙이고 띄운다.
3. 첫 분석 요청 때 OCR 모델을 허브에서 받는다(PaddleX 기본 검출 모델과 `hajeongun/K_Bite_OCR`). 첫 DB 조회 때 4개 표를 한 번 읽어 메모리에 둔다(`src/db/cache.py`).
4. 웹·앱이 `/api/analyze` → `/api/foods/{id}`를 부른다. 음성 URL(`/audio/…`)은 캐시 파일의 복사본이다.

**Edge Cases**

| # | 상황 | 처리 방식 |
|---|---|---|
| EC-01 | Space Secrets에 Supabase 값이 없음 | `src/db/supabase_client.py`가 import 때 `KeyError`를 내서 서버가 아예 뜨지 않는다. Space를 만들 때 Secrets를 먼저 등록한다 |
| EC-02 | 잠든 Space에 첫 요청이 옴 | 깨어나는 시간은 확인하지 못했다. 90초를 넘으면 웹에는 실패로 보인다. AC-08로 잰다 |
| EC-03 | 새 Supabase 프로젝트가 7일 동안 활동이 없어 일시정지됨 | DB를 못 읽어 분석·상세가 실패한다. 서버는 프로세스마다 DB를 한 번만 읽으므로 방문이 있어도 DB 활동이 생기지 않을 수 있다. 하정운이 저장소 밖에서 운영하는 정기 점검이 DB를 주기적으로 불러 막는다(2026-12-11). 이 저장소에는 점검 코드를 두지 않는다 |
| EC-04 | 캐시에 없는 음성(새로 추가한 음식 등) | `TTS_VENV_PYTHON`을 설정하지 않으므로 워커 실행이 실패한다. `src/pipeline.py`가 ERROR 로그를 남기고 `tts_status: "not_ready"`와 텍스트만 돌려준다(코드 변경 없음). 음식을 늘릴 때는 `src/tts/pregenerate.py`로 음성을 미리 만들어 함께 올린다 |
| EC-05 | 저장소에 LFS 없는 바이너리(jpg·png·wav)가 있음 | Space 푸시가 `pre-receive hook declined`("Please use xet to store binary files")로 거절된다. 배포용 스냅샷을 만들고 `mobile/`·`eval/`을 빼서 푸시한다 |
| EC-06 | 방문자의 ZeroGPU 하루 한도 | 요청 경로에서 GPU 함수를 부르지 않으므로 한도를 쓰지 않는다. GPU 함수는 ZeroGPU 시작 검사를 통과시키는 용도로만 둔다 |

## How

- **대상 파일**
  - 새로: `deploy/api-space/app.py`, `deploy/api-space/requirements.txt`, `deploy/api-space/packages.txt`, `src/db/migrations/0004_…sql`.
  - 고침: `deploy/api-space/README.md`(Space 설정), `deploy/api-space/deploy.sh`(위 파일들을 스냅샷 루트에 복사).
- **Space 설정**(`deploy/api-space/README.md` 머리말): `sdk: gradio`, `sdk_version: 6.33.0`, `python_version: "3.12"`, `app_file: app.py`. 하드웨어는 Space 설정에서 ZeroGPU로 고른다. ZeroGPU는 파이썬 3.10·3.12와 PyTorch 2.8 이상만 지원한다.
- **진입 파일 `app.py`의 순서**
  1. `GRADIO_SSR_MODE=false`로 둔다.
  2. `import spaces`를 가장 먼저 한다. `K_Menu_Talk.py`가 17행에서 torch를 import하기 때문이다.
  3. `K_Menu_Talk`의 `app`을 import한다.
  4. `gradio.Server()`를 만들고 `K_Menu_Talk.py`와 같은 값(`allow_origins=["*"]` 등)으로 `CORSMiddleware`를 붙인다. 시험 Space는 이 설정 없이도 CORS 헤더를 돌려줬으므로, AC-06에서 헤더가 두 번 나오면 이 설정을 뺀다.
  5. `K_Menu_Talk` 앱의 `APIRoute`와 `Mount`(`/audio`)를 서버의 라우터에 그대로 붙인다.
  6. `@spaces.GPU`를 단 확인용 함수 하나를 Gradio API로 등록한다. 요청 경로에서는 부르지 않는다.
  7. `launch()`로 띄운다.
  - 2026-12-11 실측(로컬 macOS, 파이썬 3.11, gradio 6.33.0, `spaces` 없이 가짜 API로 시험)은 아래와 같다. 실제 경로와 Space에서는 확인하지 못했다(AC-02·AC-06).
    - 경로를 옮겨 붙이는 방식은 GET, 파일 업로드 POST, 정적 파일, Gradio API가 모두 응답했다.
    - `server.mount("/", 앱)` 방식은 시작 검사(`/gradio_api/startup-events`)가 404를 받아 실패했다.
    - 경로만 옮기면 CORS 헤더가 없었고, `CORSMiddleware`를 붙이자 GET과 `X-Cart-Id` 사전 확인 모두 헤더가 나왔다.
- **설치 목록**(`deploy/api-space/requirements.txt`)
  - 루트 `requirements.txt`는 쓰지 않는다. 리눅스에서 `paddlepaddle-gpu`(cu129)와 버전 없는 torch·qwen-tts를 깔기 때문이다.
  - 2026-12-11 시험 Space에서 설치·실행이 확인된 목록 전체에서 시작한다: `paddlepaddle==3.3.1`(CPU판), `paddleocr==3.7.0`, `opencv-python==4.6.0.66`, `opencv-contrib-python==4.10.0.84`, `numpy==1.26.4`, `shapely==2.1.2`, `pyclipper==1.4.0`, `rapidfuzz==3.14.5`, `pyyaml==6.0.2`, `tqdm`, `cython`, `Pillow`, `requests`, `packaging`, `huggingface_hub`, `torch==2.9.1`.
  - 서버가 더 쓰는 `supabase`·`python-dotenv`는 버전을 고정해 넣는다. qwen-tts·peft·torchaudio는 넣지 않는다.
  - torch는 ZeroGPU 조건과 `K_Menu_Talk.py`의 import 때문에만 넣는다.
  - `packages.txt`: `libgl1`, `libglib2.0-0`, `libgomp1`.
- **OCR은 CPU로 돈다.** 2026-12-11 시험 Space 실측(예시 메뉴판, 글자 상자 29개): 첫 호출 21.56초(모델 받기·로딩 포함), 다음 두 번 11.80초·11.55초. 상자가 더 많은 메뉴판의 시간은 확인하지 못했다.
- **음성은 캐시만 쓴다.** `TTS_VENV_PYTHON`은 설정하지 않는다. 캐시 100개(나레이션 `food_{id}_{STYLE}.wav` 50개, 이름 `name_{id}.wav` 50개)를 스냅샷에 넣는다. 저장소는 `.gitignore`가 `static/`을 막으므로 `git add -f static/tts_cache`로 넣고, `.gitattributes`에 `*.wav filter=lfs …`를 둔다(EC-05). 캐시 파일을 찾는 곳은 `src/pipeline.py`의 `_load_cached_audio`다.
- **새 Supabase 프로젝트 준비**
  1. 하정운이 기존 계정에 새 프로젝트를 만든다. 무료 플랜은 활성 프로젝트를 2개까지 둘 수 있고, 일시정지된 프로젝트는 세지 않는다.
  2. SQL 편집기에서 `0001` → `0002`를 실행한다. `0003`은 옛 프로젝트 주소로 바꾸는 파일이라 실행하지 않는다.
  3. `0004`(새로 만듦)로 사진 주소를 정리한다. `0002`의 사진 주소 50개는 모두 옛 프로젝트를 가리켜 그대로 두면 깨진 주소가 나간다.
     - AI Hub 사진 37행은 `thumbnail_url`과 `thumbnail_attribution`을 NULL로 바꾼다. 하정운이 2026-12-08에 정한 기준을 따른 것이다. AI Hub 데이터는 이용정책상 AI 학습용으로만 쓸 수 있고, 국외 반출에는 별도 합의가 필요하다(README "학습 데이터·이미지" 절).
     - 웹은 값이 비어 있을 때만 이름 첫 글자를 보여 주므로(`Home.tsx`의 `candidate.thumbnail_url ?` 분기) 빈 문자열이 아니라 NULL이어야 한다.
     - Wikimedia 13행도 NULL로 둔다(하정운 결정, 2026-12-11). 13개만 사진이 나오면 나머지 37개와 화면이 들쭉날쭉해지기 때문이다. 웹의 예시 메뉴판 체험도 2026-12-08부터 사진 없이 이름 첫 글자를 보여 준다. 나중에 보여 주기로 하면 2026-10-20 백업본을 새 프로젝트 저장소(`food-thumbnails/selected_photos/`)에 올리고 그 13행의 주소만 채운다.
  4. 공개 키로 4개 표를 직접 읽어 행 수를 확인한다(AC-03). 그다음 Space Secrets에 등록한다.
- **Space Secrets**: `SUPABASE_URL`, `SUPABASE_ANON_KEY`(새 프로젝트의 공개 키). 새 형식 `sb_publishable_…` 키도 `supabase` 2.34.1의 `create_client`가 받는다(2026-12-11 로컬 macOS에서 확인). 그 키로 실제 읽기가 되는지는 AC-03에서 확인한다.
- **구현과 같은 변경에서 함께 고칠 문서**: 지금 코드(Docker·T4)를 설명하고 있어 이번에는 고치지 않는다.
  - `AGENTS.md` 19행(배포 구조), `README.md`(9·18·130~164·241~243행 근처), `deploy/api-space/README.md` 본문, `frontend/docs/deployment.md` 14행.
  - `docs/specs/ocr-finetuning.md` 48행(ZeroGPU 폐기 메모), `src/db/README.md` 마이그레이션 표(0004 추가), `.env.example`의 `TTS_VENV_PYTHON` 설명.
  - 새 Space 이름이 `hajeongun/K_Menu`가 아니면 `frontend/space/deploy.sh`의 기본 API 주소.
- **미정** (하정운이 정한다): 최종 배포처. 무료 ZeroGPU는 시험 단계이고, AC 결과를 보고 확정한다.

## AC

**AC-01 · Space 기동**
- GIVEN: Secrets를 등록하고 스냅샷을 푸시했다.
- WHEN: Space 빌드가 끝난다.
- THEN: Space 상태가 RUNNING이고, 시작 로그에 예외가 없다.

**AC-02 · 분석 API**
- GIVEN: Space가 깨어 있다.
- WHEN: 예시 메뉴판(`frontend/client/public/demo/menu.jpg`)을 `POST /api/analyze`로 보낸다.
- THEN: 90초 안에 200, `status: candidates_found`, 후보 목록을 받는다.

**AC-03 · 새 DB 공개 읽기**
- GIVEN: 새 프로젝트에 `0001`·`0002`·`0004`를 실행했다.
- WHEN: 서버를 연결하기 전에 공개 키로 4개 표를 직접 읽는다.
- THEN: `foods` 50행, `food_details` 350행, `food_narration` 50행, `menu_modifiers` 492행이 나온다.

**AC-04 · 음성 캐시**
- GIVEN: Space가 깨어 있다.
- WHEN: 음식 50개 각각에 `GET /api/foods/{food_id}`를 부른다.
- THEN: 모두 `tts_status: "ok"`이고, `narration_audio_path`의 `/audio/…` URL이 200으로 wav를 돌려준다.

**AC-05 · 캐시에 없는 음성**
- GIVEN: 로컬에서 캐시 파일 하나를 빼고 서버를 띄웠다(`TTS_VENV_PYTHON` 없음).
- WHEN: 그 음식의 상세를 요청한다.
- THEN: 200, 텍스트 정상, `tts_status: "not_ready"`다.

**AC-06 · CORS**
- GIVEN: Space가 깨어 있다.
- WHEN: 웹 주소(`https://hajeongun-k-menu-react.static.hf.space`)를 Origin으로 GET을 보내고, `X-Cart-Id` 헤더를 묻는 사전 확인(OPTIONS)을 보낸다.
- THEN: 두 응답 모두 `access-control-allow-origin`이 정확히 한 번 있다. 2026-12-11 시험 Space는 CORS 설정 없이도 이 헤더를 돌려줬으므로, `app.py`의 `CORSMiddleware`와 겹쳐 두 번 나오지 않는지 확인한다.

**AC-07 · 사진 주소**
- GIVEN: `0004`를 실행했다.
- WHEN: 음식 50개의 상세를 요청한다.
- THEN: 50개 모두 `thumbnail_url`과 `thumbnail_attribution`이 null이다.

**AC-08 · 잠든 Space 깨우기**
- GIVEN: Space가 잠든 상태다.
- WHEN: 웹에서 예시 메뉴판 분석을 요청한다.
- THEN: 90초 안에 응답을 받는다. 넘으면 걸린 시간을 기록하고 하정운이 대응을 정한다.

**AC-09 · 비밀값 없음**
- GIVEN: 배포용 스냅샷을 만들었다.
- WHEN: 스냅샷에서 `.env`를 찾는다.
- THEN: 존재하지 않는다.

## 이전 방식 — Docker·T4 Space (2026-08-23부터)

이 Spec은 2026-12-11부터 ZeroGPU 시험을 대상으로 한다. 아래는 그 전 방식의 기록이다. 이 방식을 대체할지는 최종 배포처를 확정할 때 적는다. 루트 `Dockerfile`·`.dockerignore`는 이 방식의 파일이고, 저장소에 남아 있다.

- **구조**: 유료 Docker Space(T4 small)에서 uvicorn으로 `K_Menu_Talk:app`을 7860 포트에 띄웠다. 컨테이너는 uid 1000 비루트로 돌았다. 그때 계산에 GPU가 필수라고 본 근거는 RTX 3080 Ti 실측이었다. OCR 92상자 기준 CPU 22.8초가 GPU 0.8초로 줄었다.
- **TTS는 별도 가상환경(`/home/user/venv-tts`)에 뒀다.** `ENV TTS_VENV_PYTHON`이 그 파이썬을 가리키게 했다. 아래 함정은 2026-08-24~26 T4 Space에서 실측으로 확인했다.
  - `paddlepaddle-gpu`가 `nvidia-*-cu12` 패키지를 정확한 버전으로 고정하고(cublas 12.9.0.13 등), 최신 torch도 같은 패키지를 다른 버전으로 고정한다. 한 환경에 함께 깔면 pip이 torch를 2.0.1까지 내린다. 그 torch는 numpy 2.x와 맞지 않아 TTS가 로딩 단계에서 죽었다.
  - torch와 torchaudio는 버전을 못 박아야 했다(`torch==2.6.0`, `torchaudio==2.6.0`). 2026-08-26 빌드는 torch 2.13.0과 torchaudio 2.11.0을 설치해 짝이 깨졌다. 캐시가 있으면 증상이 안 보이고 실시간 생성만 죽는다.
  - torch가 GPU 커널 일부를 실행 시점에 Triton으로 컴파일하므로 C 컴파일러(`build-essential`)가 필요했다.
  - 워커의 stderr는 컨테이너 안 `logs/tts_worker.log`에만 남았다. 원인은 `TTS_VENV_PYTHON`으로 `src.tts.infer.synthesize`를 직접 실행해 봤다.
- **TTS 캐시**: 캐시가 없으면 T4에서 음식 하나에 60초 이상 걸렸고, 캐시가 있으면 0.8초였다(2026-08-24).
- **ZeroGPU 시험에서 쓰지 않는 기준**: "paddle이 GPU를 잡는다(`gpu:0`)", "TTS 워커가 실시간으로 음성을 생성한다", "TTS LoRA 저장소가 비공개면 `HF_TOKEN` 추가".
