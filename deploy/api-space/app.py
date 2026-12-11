"""ZeroGPU Gradio Space 진입 파일 — K_Menu_Talk.py의 API 경로를 Gradio 서버에 옮겨 붙여 띄운다.

ZeroGPU는 Gradio SDK만 지원해서 uvicorn으로 FastAPI 앱을 직접 띄울 수 없다. 그래서 API는
K_Menu_Talk.py 그대로 두고, 이 파일이 그 경로를 `gradio.Server`에 붙인다. 배포할 때
deploy/api-space/deploy.sh가 이 파일을 스냅샷 루트(K_Menu_Talk.py 옆)에 복사한다.
구조와 근거: docs/specs/fastapi-space-deploy.md
"""

import os

# 화면이 없는 API 서버라 Gradio의 서버 측 렌더링(Node 프로세스)을 쓰지 않는다.
os.environ["GRADIO_SSR_MODE"] = "false"

# torch보다 먼저 import해야 한다. K_Menu_Talk.py가 맨 위에서 torch를 import한다.
import spaces

from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute
from gradio import Server
from starlette.routing import Mount

from K_Menu_Talk import app as api

server = Server()

# 경로만 옮기면 원래 앱에 붙은 미들웨어는 따라오지 않는다. K_Menu_Talk.py와 같은 값으로 붙인다.
server.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 경로(APIRoute)와 음성 정적 폴더(Mount /audio)만 옮긴다. FastAPI가 자동으로 만드는
# /docs·/openapi.json은 Gradio 서버에도 있어 겹치므로 옮기지 않는다.
# server.mount("/", api)는 Gradio 시작 검사(/gradio_api/startup-events)가 404를 받아 실패한다.
for route in api.router.routes:
    if isinstance(route, (APIRoute, Mount)):
        server.router.routes.append(route)


@server.api(name="gpu_stub")
@spaces.GPU(duration=20)
def gpu_stub() -> str:
    """ZeroGPU 시작 검사를 통과시키기 위한 GPU 함수. 요청 경로에서는 부르지 않는다."""
    return "ok"


server.launch()
