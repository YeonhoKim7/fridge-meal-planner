# 냉장고 먹방 플래너

보유 재료와 인원, 장보기 예산, 조리 시간으로 한 끼를 추천하는 Streamlit 앱입니다. 추천 메뉴의 구매량과 비용, 조리 순서까지 확인할 수 있습니다.

## 내 컴퓨터에서 실행

이 폴더를 VS Code에서 열고 터미널에서 아래 명령을 실행합니다. 첫 줄은 Streamlit을 설치할 때만 필요합니다.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

컴퓨팅 탐색 수업용 `computing` 환경의 Streamlit을 쓰는 경우 두 번째 줄의 `python` 대신 `& "C:/anaconda3/envs/computing/python.exe"`를 사용해도 됩니다.

## 체험해 보기

1. **예시로 시작**을 누르면 2인분 메뉴와 장보기 목록이 나타납니다.
2. 조리 시간을 **12분**, 추가 장보기 예산을 **0원**으로 바꾸고 **메뉴 추천받기**를 누르면 대파 달걀볶음밥이 나옵니다.
3. 같은 재료로 인원을 **4인분**으로 바꾸면 부족한 재료를 살 예산이 필요합니다. **이 조건으로 다시 추천**으로 제안된 예산을 적용해 보세요.

예상 비용은 메뉴 데이터에 등록한 예시 가격과 포장 단위로 계산합니다. 선택한 재료에 수량을 입력하지 않으면 충분하다고 가정합니다. 예상 조리 시간은 메뉴별 등록 시간의 합입니다.

## 배포할 때

이 폴더의 내용과 하위 폴더를 GitHub 저장소 루트에 옮긴 뒤 Streamlit Community Cloud에서 `streamlit_app.py`를 실행 파일로 지정합니다. `requirements.txt`, `.streamlit/config.toml`, `planner.py`, `data`, `assets`를 같이 올려야 테마, 메뉴와 포키가 모두 표시됩니다.

캐릭터 포키는 ImageGen으로 제작했습니다. 프롬프트는 투명 배경에 손을 흔드는 민트색 레트로 냉장고를 중심으로, 크림색 장갑과 신발, 복숭아색 볼과 당근 자석을 단 무광 클레이 일러스트를 요청했습니다.
