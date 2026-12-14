# 나이팅게일 한글 가이드북

[Nightingale](https://store.steampowered.com/app/1928980/Nightingale/)(Inflexion Games)의 비공식 한국어 가이드북입니다.
설치나 빌드 없이 `index.html` 한 파일로 동작합니다. 기준 버전은 **0.8.2a (2026-03-05 핫픽스)** 입니다.

## 내용

- 시작하기 — 생존 기본, 처음 30분, 보물(무료 해금), 리스핏·베이스
- 캠페인 진행 — 렐름 순서 체크리스트(브라우저에 저장), 스토리 선택지
- 렐름 공략 — 렐름별 NPC·퀘스트·사이트 오브 파워, 더 워치, 볼트·보스 러시
- 렐름 카드·포털 — 메이저·마이너 카드 효과표(분류 필터), 포털·초기화 절차
- 제작대·제작 — 제작대 단계별 재료·레시피, 상위 재료 대체, 증강, 자동화
- 장비·성장 — 기어스코어, 에센스, 인퓨전, 주문, 부적, 무기 수치
- **추천 재료** — 음식 38종과 무기·도구의 칸마다, 재료 티어(T1~T5)별로 가장 잘 맞는 재료
- 생존·건축, 적·보스, 자원

오른쪽 위 검색창(`/` 키)에서 한글·영문으로 찾을 수 있습니다.

## 추천 재료 다시 만들기

`index.html` 의 `<!--REC:START-->` ~ `<!--REC:END-->` 사이는 생성물입니다.

```bash
python tools/build_recommend.py           # index.html 갱신
python tools/build_recommend.py --print   # 결과만 출력
```

- `tools/data/recipes.json` — 레시피 칸 구성 (Nightingale Labs 에서 이름·티어·칸·기본 능력치만 추림)
- `tools/data/wiki_*.json` — 재료 능력치 표 (Nightingale Wiki)
- 고르는 방식: 칸에 들어갈 수 있는 재료 중 «재료 티어 ≤ 단계»인 것에서, 음식·무기 역할별 가중치 점수가 가장 높은 재료.
  능력치 단위가 달라 재료 계열 안의 최댓값으로 나눠 맞춘 뒤 더합니다. 가중치는 스크립트의 `ROLE`·`GOALS` 에 있습니다.
- 가정: «생식용 식물» 칸 = 베리·과일·채소·버섯·덩이줄기, 반제품(향신료·기름·향료·반죽)은 원재료 보너스를 이어받음.
  위키에 획득처가 없는 재료(`UNKNOWN_SRC`)는 추천에서 뺍니다.

## 출처

- [The Nightingale Wiki](https://nightingale.wiki.gg/) 기여자들 — CC BY-SA 4.0
- [Nightingale Labs](https://nightingale-labs.com/) — 레시피 칸 구성
- 이름은 공식 한국어판과 대조하지 못한 번역이라 게임 표기와 다를 수 있습니다.

Nightingale 및 관련 명칭·콘텐츠의 권리는 Inflexion Games에 있습니다. 이 프로젝트는 Inflexion Games와 관련이 없는 비상업 팬 제작물입니다.

## 라이선스

| 대상 | 라이선스 |
|---|---|
| 코드 (`index.html` 의 스크립트·스타일, `tools/*.py`) | [MIT](LICENSE) |
| 본문과 `tools/data/wiki_*.json` | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) — 위키 원문 라이선스를 따름 |
