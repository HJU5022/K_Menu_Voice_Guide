---
title: K-Menu API
emoji: 🍲
colorFrom: red
colorTo: yellow
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
---

# K-Menu API

한국 음식 메뉴판 사진을 분석해 음식 후보·상세 설명·음성 안내를 돌려주는 API 서버.

- 무료 ZeroGPU Gradio Space에서 돈다. 하드웨어는 Space 설정에서 ZeroGPU로 고른다.
- 진입 파일 `app.py`가 `K_Menu_Talk.py`(FastAPI)의 경로(`/api/analyze`, `/api/foods`, `/api/foods/{id}`, `/api/cart`, `/api/cart/items`, `/audio/…`)를 `gradio.Server`에 옮겨 붙여 띄운다. 웹(React static Space)과 모바일 앱이 이 경로를 부른다.
- OCR(Paddle)은 CPU로 돈다. GPU 함수는 ZeroGPU 시작 검사용 하나뿐이고, 요청 경로에서는 부르지 않는다.
- 음성은 미리 만든 캐시(`static/tts_cache`, 100개)만 쓴다. 실시간 음성 생성은 하지 않는다.
- Space Secrets: `SUPABASE_URL`, `SUPABASE_ANON_KEY`. 없으면 서버가 뜨지 않는다.

## 이 폴더의 파일

| 파일 | 역할 |
|---|---|
| `README.md` | 이 문서. 머리말이 Space 설정이다 |
| `app.py` | Space 진입 파일 |
| `requirements.txt` | Space 설치 목록 (루트 `requirements.txt`는 쓰지 않는다) |
| `packages.txt` | apt 패키지 (OpenCV·Paddle이 쓰는 시스템 라이브러리) |
| `deploy.sh` | 히스토리 없는 스냅샷을 만들어 Space에 올린다. 위 네 파일을 스냅샷 루트에 복사한다 |

배포 구조와 계약: `docs/specs/fastapi-space-deploy.md`, `docs/specs/api-layer.md`
