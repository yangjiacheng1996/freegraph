# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · 의존성 없는 그래프 런타임** — 중단되고 승인이 필요하며 재생해야 하는 다단계 흐름을 신뢰할 수 있는 그래프 프로그램으로 바꿉니다.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · **한국어** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **상태**: 모든 v1.0 기능이 제공되었습니다. 릴리스 라인은 아직 `0.0.x`
> 자리표시자이며 v1.0 패키징 시 해당 라인을 벗어날 예정입니다.

> **독립 구현**: freegraph는 독립 구현이며 **LangChain Inc.의 제품이
> 아닙니다** — LangChain / LangGraph / LangSmith와 제휴, 승인, 협력 관계가 없습니다.
> 해당 이름은 **API 호환성 목표**를 설명하기 위해서만 등장하며
> (동일한 이름의 API로 마이그레이션을 용이하게 함) 어떤 소속 관계도 암시하지 않습니다.
> 기호별 동등성 매트릭스는 저장소 루트의 **`COMPAT.md`**에 있습니다(단일 진실 공급원).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

세 가지 공개 약속:

| 약속 | 의미 |
|---|---|
| **계정 불필요** | 계정, API 키, 라이선스 키가 필요 없습니다 |
| **외부 연결 제로** | freegraph **자체**는 아웃바운드 연결을 시작하지 않으며, 사용자 코드의 온라인 연결도 차단하지 않습니다 |
| **서드파티 런타임 의존성 제로** | 기본 설치에는 서드파티 패키지가 포함되지 않습니다 — `pip install freegraph` 후 site-packages에는 freegraph만 포함됩니다 |

## freegraph를 선택하는 이유

- **가치의 80%는 런타임에 있습니다**: 상태 리듀서, 조건부 라우팅, 병렬 팬아웃,
  서브그래프, 인터럽트 / 재개, 체크포인트 영속화, 시간 여행, 노드 수준 재시도 / 캐시 /
  타임아웃, 장기 메모리 Store, 그리고 완전한 비동기 인터페이스 — 단순한 그리기 도구가 아니라
  중단 가능하고 재개 가능하며 관측 가능한 다단계 흐름용 실행 커널입니다.
- **데이터는 내보내고 호출할 수 있습니다**: 그래프 구조는 mermaid 텍스트 / 실제 로컬 PNG /
  JSON 교환 형식으로 내보낼 수 있고, 런타임 이벤트 스트림과 트레이스는 서드파티 플랫폼
  (OTLP → Langfuse / Phoenix / OpenLIT)으로 내보낼 수 있습니다. 상태 기록과 트레이스 쿼리 API는
  서드파티가 자체 IDE / RPA 도구를 구축할 수 있도록 열려 있습니다.
- **부담 없음**: 서드파티 런타임 의존성 제로, 외부 연결 제로, 계정 불필요;
  Python ≥ 3.11, 표준 라이브러리만 사용합니다.

| 구축하는 대상… | freegraph가 제공하는 것 |
|---|---|
| Agent Loop | 메시지 상태, 도구 루프, 사람의 승인, 세션 메모리, 스트리밍 출력 |
| RPA / 자동화 도구 | 재시도 / 타임아웃 / 승인 / 중단점부터 재개 / 재생 감사를 갖춘 안정적인 오케스트레이션 커널 |
| 시각적 워크플로 IDE | 그래프 구조, 실시간 이벤트 스트림, 상태 기록, 트레이스 쿼리 훅, JSON 교환 형식 |

## 한눈에 보는 아키텍처

```
freegraph.graph         ← the only public facade: StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store
freegraph.contracts     ← contracts layer: data carriers / Checkpointer / Store / Graph data
                          classes / stream projections / error families
freegraph.runtime       ← execution kernel: superstep loop · channels · routing · retry ·
                          interrupt · scheduling
freegraph.persistence   ← persistence: MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← observability: trace storage & query · OTLP export · model / tool
                          child spans
freegraph.rendering     ← rendering kernel: local SVG / PNG rendering (zero dependency · zero egress)
```

개발자는 `freegraph.graph`에서 퍼사드 심볼만 가져오며, 데이터 클래스 / 영속화 / 관측성 /
렌더링이 필요할 때는 해당 하위 패키지에서 가져옵니다.

## 19가지 핵심 기능 (하나씩 그림으로 설명)

> 권장 순서로 소개합니다 — **대표 기능인 Agent 도구 루프를 먼저**, 그다음 나머지
> 런타임 기능을 다룹니다. 모든 그림은 freegraph 자체 로컬 렌더러로 그렸습니다(동일한
> SVG / PNG 커널 · 외부 연결 제로 · 서드파티 의존성 제로). 각 기능에는 HTML 보고서를 생성하는
> 실행 가능한 검증 스크립트가 함께 제공됩니다. 모두 실행하려면:
> `python harness/demo/features/run_all.py` → `harness/demo/features/out/INDEX.html`을 엽니다.
> `docs/` 아래의 개발자 문서는 현재 중국어로 작성되어 있으며, 실행 가능한 검증과
> 문서화된 스키마는 언어 중립적입니다.

| 그림 | 기능 (소개 + 문서 + 검증 스크립트) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent 도구 루프**<br>대표 시나리오: 모델 노드가 필요할 때 `tool_calls`를 내보내면, 조건부 엣지가 도구 노드로 라우팅하고 도구 노드가 실행 후 ToolMessage를 반환하면 다시 모델로 돌아가 최종 답변에 도달합니다. 스트리밍과 체크포인트가 지원되며 사람의 승인을 삽입할 수 있습니다.<br>[문서](docs/features/19_agent_loop.md) · [검증](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **그래프 구축 및 검증**<br>업스트림과 동일한 `StateGraph`로 노드, 정적 엣지, 조건부 엣지, 다중 소스 조인 엣지, 한 줄 문법을 선언합니다. 빌드 시 검증은 잘못된 입력에 대해 명시적으로 실패하며, `compile()` 전에는 아무것도 실행되지 않습니다.<br>[문서](docs/features/01_graph_building.md) · [검증](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **상태 및 리듀서**<br>TypedDict / dataclass / 덕 타이핑 스키마; `Annotated` 리듀서 대 일반 필드 덮어쓰기; 내장 `MessagesState` + `add_messages`의 메시지 id 기준 추가 / 교체 / 삭제.<br>[문서](docs/features/02_state_reducers.md) · [검증](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **조건부 라우팅**<br>런타임 상태에서 다음 단계를 선택합니다. 라우터는 소스 노드의 최신 쓰기를 확인하며, `path_map`은 세 가지 형태를 지원합니다. `END`를 반환하면 중지하고, 시퀀스를 반환하면 같은 라운드의 병렬 대상으로 지정됩니다.<br>[문서](docs/features/03_conditional_routing.md) · [검증](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **스트리밍**<br>일곱 가지 `stream_mode`(values / updates / checkpoints / tasks / debug / messages / custom), v2 엔벨로프, 노드 내부의 사용자 지정 이벤트용 `get_stream_writer()`, 그리고 `stream_events()` 프로젝션.<br>[문서](docs/features/04_streaming.md) · [검증](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **체크포인트 및 세션**<br>`MemorySaver` / `SqliteSaver`는 `thread_id`별로 스냅샷을 영속화하고 격리합니다. `get_state` / `get_state_history`, 스레드 복사 / 삭제를 지원하며, Sqlite는 프로세스 재시작 후에도 유지됩니다; **범용 duck-typed 직렬화**(`TypeCodec` + `with_registered_types`)로 등록된 타입(예: Pydantic 메시지 객체)을 디스크에 왕복——**pydantic 의존성 없음 · 제어된 역직렬화(레지스트리 조회만 · 경로 기반 import 하지 않음)**.<br>[문서](docs/features/05_checkpointing.md) · [검증](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **시간 여행**<br>임의의 과거 스냅샷을 재생합니다. `update_state`는 상태를 다시 쓰고 원본을 오염시키지 않으면서 새 타임라인을 분기합니다. `bulk_update_state`는 순서가 있는 슈퍼스텝 체인을 처리합니다.<br>[문서](docs/features/06_time_travel.md) · [검증](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **휴먼 인 더 루프(Human-in-the-loop)**<br>`interrupt(payload)`는 노드를 일시 중단하고 영속화합니다. 외부에서 `Command(resume=value)`로 재개할 수 있으며, 정적 중단점과 병렬 인터럽트용 id별 재개 맵을 지원합니다.<br>[문서](docs/features/07_hitl.md) · [검증](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command 프리미티브**<br>노드가 `Command(update=..., goto=...)`를 반환하면 한 단계로 상태를 갱신하고 라우팅합니다. 명령 목록으로 병렬 대상을 지정할 수 있으며, `Command(resume=...)`로 재개합니다.<br>[문서](docs/features/08_command.md) · [검증](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send 팬아웃**<br>런타임에 병렬성을 결정합니다. `Send` / `list[Send]`를 반환해 map-reduce를 수행하고 결과를 리듀스합니다. 팬아웃 작업의 5키 디스크립터는 trace + tasks 스트림에서 재구성할 수 있습니다.<br>[문서](docs/features/09_fanout.md) · [검증](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **서브그래프 및 계층 교차**<br>컴파일된 서브그래프를 상태를 공유하는 부모 노드로 재사용합니다. `get_graph(xray=True)`는 이를 확장해 보여 주고, 자식 인터럽트는 부모로 전파됩니다. `Command.PARENT`는 제어를 상위로 반환합니다.<br>[문서](docs/features/10_subgraphs.md) · [검증](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer 전역 파이널라이저**<br>`add_node(..., defer=True)`는 전체 그래프가 조용해진 뒤 한 번 실행됩니다 — 요약 / 정리 / 알림 마무리에 적합하며, 팬아웃 및 병렬 분기와 함께 동작합니다.<br>[문서](docs/features/11_defer.md) · [검증](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **노드 정책**<br>여섯 가지 `add_node` 키워드: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[문서](docs/features/12_node_policies.md) · [검증](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **런타임 주입 및 컨텍스트**<br>`runtime: Runtime`을 선언하면 주입을 받습니다. `context`(`context_schema`에 따라 덕 타이핑 방식으로 변환), `execution_info`, `store`, `stream_writer`가 제공되며, `get_store()` / `get_stream_writer()`도 사용할 수 있습니다.<br>[문서](docs/features/13_runtime_context.md) · [검증](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store 장기 메모리**<br>네임스페이스 기반 키-값 메모리: 검색, 배치 작업, TTL을 지원하는 `InMemoryStore` / `SqliteStore`; `compile(store=...)`로 주입하고 `runtime.store` / `get_store()`를 사용합니다.<br>[문서](docs/features/14_store.md) · [검증](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **전면 비동기**<br>네이티브 asyncio 커널: `ainvoke` / `astream` / `astream_events`, 비동기 상태 메서드, 비동기 팬아웃, 하트비트가 포함된 강제 타임아웃, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[문서](docs/features/15_async.md) · [검증](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **관측성**<br>`TraceQuery`를 포함한 로컬 트레이스 / span 저장소; `invoke_model` / `invoke_tool`은 OTel GenAI semconv 자식 span을 생성합니다; `OtlpExporter`는 Langfuse / Phoenix / OpenLIT로 내보냅니다.<br>[문서](docs/features/16_observability.md) · [검증](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **그래프 시각화**<br>`get_graph().draw_mermaid()` 순수 텍스트, 외부 연결 제로; `draw_mermaid_png()` 실제 로컬 렌더링(의존성 제로); `xray`는 서브그래프를 확장합니다; 메타데이터 / defer / 중단점 마커가 렌더링됩니다.<br>[문서](docs/features/17_visualization.md) · [검증](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON 그래프 교환**<br>그래프를 편집기 친화적인 편집 가능 JSON(노드 / 엣지 / 조건부 레이블 / 메타데이터)으로 내보내고, 그로부터 `StateGraph`를 다시 구축합니다 — IDE / RPA 도구를 위한 교환 프로토콜입니다.<br>[문서](docs/features/18_json_exchange.md) · [검증](harness/demo/features/18_json_exchange.py) |

## 빠른 시작

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

최소 그래프:

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    value: int

def add_one(state: State) -> dict:
    return {"value": state.get("value", 0) + 1}

graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
print(graph.compile().invoke({"value": 0}))   # {'value': 1}
```

전체 온보딩(상태 / 조건부 라우팅 / 인터럽트-재개 / 시간 여행 / 스트리밍 /
시각화 / 트레이스 / 비동기)은 **[`docs/QuickStart.md`](docs/QuickStart.md)**에 있습니다.

## 개발자 문서

| 문서 | 내용 |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | 프로젝트 개요: 포지셔닝 / 세 가지 약속 / 계층형 아키텍처 / 기능 맵 / 세 가지 시나리오 / 경계 |
| [`docs/QuickStart.md`](docs/QuickStart.md) | 빠른 시작: 설치 → 최소 그래프 → 상태 / 라우팅 / 영속화 / 시간 여행 / 스트리밍 / 비동기 |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop 개발 가이드 |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | 시각적 RPA 도구 개발 가이드 |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | 시각적 워크플로 IDE 개발 가이드 |
| [`docs/features/`](docs/README.md) | 19개 기능 문서(검증 스크립트 및 `COMPAT.md` 기능 표와 일대일 대응) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | 문서화된 JSON 스키마: 그래프 교환 / 이벤트 스트림 / 상태 기록 / 트레이스 쿼리 |

문서는 사람과 AI 코딩 어시스턴트(Claude Code / Codex / OpenCode / Cline …)가 직접 읽도록
작성된 순수 Markdown입니다. 진입점 색인은 [`docs/README.md`](docs/README.md)에 있습니다.

**설계와 원칙은 전면 공개됩니다**: 저장소에는 프로젝트 헌장, 연구
보고서, 프로젝트 헌법, 모든 명세(`specs/`), 그리고 `harness/demo/`의 인수 스크립트와
`harness/demo/features/`의 19개 기능 검증 스크립트가 포함되어 있습니다.
**배포 패키지는 깨끗합니다**: PyPI의 freegraph에는 `src/freegraph/` 코드와 필요한
메타데이터(README / LICENSE / pyproject.toml)만 포함됩니다 — 보고서, 프롬프트, 문서, 인수
스크립트는 절대 `import`되지 않으며, 릴리스 파이프라인의 순수성 게이트가 이를 검증합니다.

## 관측성 속성

> 속성 이름은 OpenTelemetry GenAI 의미 규약(Apache-2.0)을 따릅니다. 기본적으로
> 아래 **최소 집합**만 기록되며, 콘텐츠 속성(`gen_ai.input.messages` …)은
> 수집하지 않습니다.

| Span 수준 | 기록되는 속성 | 비고 |
|---|---|---|
| 노드 | **빈 매핑** | 노드 식별 정보는 `name` / `node` 필드에 있습니다 |
| 모델 | `gen_ai.operation.name`(항상 `chat`) · `gen_ai.request.model`(읽을 수 있을 때) | 모델 이름 출처: 객체 `model_name` → `model`; 읽을 수 없으면 생략 |
| 도구 | `gen_ai.operation.name`(`execute_tool`) · `gen_ai.tool.name`(비어 있어도 기록) · `gen_ai.tool.call.id`(호출자가 비어 있지 않은 값을 제공할 때) | 이름 형식: `execute_tool <tool.name>` |
| 공통 | `error.type`(모델 / 도구 실패 시에만 기록; 값은 `type(exc).__name__` / `_OTHER`) | 노드 span은 실패하더라도 `error.type`을 절대 기록하지 않음 |

> 모델 span 이름: `chat <model>`(읽을 수 있는 모델 이름이 있을 때) 또는 `chat`; 노드
> span 이름 = 노드의 내부 이름. 더 이상 사용되지 않는 `gen_ai.system`은 기록하지 않으며,
> 향후 공급자 식별자는 `gen_ai.provider.name`만 사용할 것입니다.

## OTLP 내보내기(선택 사항 `[otlp]`)

설치: `pip install "freegraph[otlp]"`. freegraph 자체 `Span`을 **표준 OTLP** 형식으로
**사용자가 명시적으로 제공한** 엔드포인트 / 익스포터로 내보냅니다. 기본적으로 비활성화되어
있으며 기본 엔드포인트가 없고 환경 변수도 읽지 않으며, 내보내기 실패가 그래프 실행을
차단하는 일은 없습니다.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=`는 `host:port` 형식만 허용합니다(URL 스킴 없음). `insecure=False`가 기본이며 TLS를 사용합니다.
- `headers` / `timeout`은 엔드포인트 모드에서만 사용됩니다. 익스포터 모드는 TLS / 인증을 사용자 객체에 맡깁니다.
- `[otlp]`에는 공식 gRPC 프로토콜 구현 + OTel SDK만 포함됩니다. `certifi` /
  HTTP 익스포터 메타 패키지는 **포함되지 않습니다**.
- 세 가지 백엔드 예제: [`harness/examples/`](harness/examples/)(OpenLIT / Langfuse / Phoenix).

**역할 분담 / 중첩**: freegraph는 **로컬 런타임 진단**(그래프 뷰,
상태 스냅샷, 체크포인트 / 시간 여행, 대화형 디버깅)을 담당하고, OpenLIT / Langfuse / Phoenix는
**외부 트레이스 탐색 / 분석 / 평가 / 프롬프트 관리**를 담당합니다 — 겹치는 부분은
대체가 아니라 **계층적 상호 보완**입니다. **세 예제는 나란히 제공되며
기본 권장 사항은 없습니다.**

**알려진 최신성 위험**: OpenLIT의 이전 경로 `openlit.io/docs`는 404를 반환하며, 현재 문서는
`https://docs.openlit.io/latest/overview`에 있습니다(2026-11-24 기준). OTel 백엔드 API / 버전 변경으로
예제가 무효화될 수 있습니다. HTTP 익스포터는 **사용자 측 의존성**이며(의존성 클로저에
`certifi`(MPL-2.0)가 포함되지만 freegraph의 `[otlp]`에는 포함되지 않음), Phoenix는 Elastic-2.0 ⇒
**연결만 가능하며, 절대 포함하면 안 됩니다.**

## 런타임 의미론 및 알려진 경계

- **`invoke()` 반환값**: 키 집합은 값이 있는 키의 집합과 같으며(값이 없는 키는
  업스트림 LangGraph와 동일하게 생략됨), 다음 `invoke()` 입력으로 **안전하게 다시 전달할 수 있습니다**.
  리듀서 키의 타입상 빈 값(`[]` / `0`)은 그대로 보존됩니다.
- **영속화**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver`는 `thread_id`별로 영속화 / 격리 / 복원합니다.
  `get_state` / `get_state_history` / `update_state`가 시간 여행과 분기를 뒷받침합니다.
- **`SqliteSaver` 직렬화 경계**: 기본은 순수 JSON(서드파티 의존성 없음 · 직렬화 불가 객체는 `TypeError` + 쓰기 없음);
  **범용 duck-typed 직렬화**(`TypeCodec` + `with_registered_types` · 2026-12-20 인크리먼트)로 **명시적으로 등록된**
  타입(예: Pydantic v2 메시지 객체)을 디스크에 왕복——등록된 타입은 `{"__type_codec__": …}` 판별자 래퍼로 인코딩되고
  읽을 때 등록된 `type_id`로 복원됩니다; **읽는 쪽도 동일한 `type_id`를 등록해야 합니다**(그렇지 않으면 명시적
  `ValueError`), **등록되지 않은 객체는 여전히 `TypeError` + 쓰기 없음**, 역직렬화는 **인스턴스 레지스트리만
  참조합니다(JSON 경로 기반 import / eval 하지 않음)**; `with_allowlist`와 병렬로 직교하며 `MemorySaver`(deepcopy)는
  영향이 없습니다. 상세는 `COMPAT.md`의 `SqliteSaver` 기계 판독 행과 `specs/b15f1-*` 인크리먼트 절을 참조하세요.
- **장기 메모리**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; 노드는 `Runtime.store` 또는 `get_store()`를 통해 이를 사용합니다.
- **스트리밍**: `stream()`은 7가지 모드를 지원합니다. `version="v2"`는 통합 엔벨로프
  `{type, ns, data, ...}`를 사용하며(values 모드는 `interrupts`도 포함), 모든 모드는
  `run_id` / `thread_id`를 포함합니다. `subgraphs=True`는 `(ns, event)`를 산출하고, `stream_events()`는
  `GraphRunStream`(v3 프로젝션)을 반환합니다. **체크포인트 쓰기는 `stream_mode`에
  `"checkpoints"`가 포함될 때만 발생합니다**(권위 있는 영속화에는 `invoke` / `ainvoke`를 사용하세요).
- **전면 비동기**: `ainvoke` / `astream` / `astream_events` / 비동기 상태 메서드 / 비동기
  saver 및 store; 강제 타임아웃(`NodeTimeoutError`)과 하트비트는 비동기 경로에서만 동작합니다
  (동기 그래프는 명시적으로 실패).
- **시각화**: `draw_mermaid()` 텍스트와 `draw_mermaid_png()` 실제 로컬 렌더링은 모두
  외부 연결 제로입니다. `get_graph(xray=True)`는 서브그래프를 확장하고, 대화형 IDE 프런트엔드는
  범위 밖입니다(데이터 플레인과 훅만 제공).

## 기능 → freegraph 대응

> **freegraph는 영원히 무료이며 오픈 소스 프로젝트입니다(MIT) · 서드파티 런타임 의존성 없음 · 유료 등급 일체 없음, 상업화나 수익화 계획 없음.**
> 아래 표에서 'LangGraph Platform' 열은 **서드파티 상업 제품**의 능력을 가리키며(해당 서비스는 보통 계정/클라우드 필요), 능력 비교 참고용으로만 포함된 것이고 **freegraph와 무관**합니다; 가장 오른쪽 열이 freegraph의 로컬 처리입니다(모두 무료). 표는 프로젝트 헌장 §3.2 확정판을 재현하며(기준 **2026-11-01**), 범위가 변경될 때마다 갱신됩니다.

| 기능 | LangGraph Platform | freegraph v1 |
|---|---|---|
| 트레이싱 / 모니터링 / 평가 / 데이터셋 / 주석 큐 / 프롬프트 허브 / Studio | ✅ | ❌ 범위 밖(평가 플랫폼 영역) |
| 로컬 그래프 구조 시각화(mermaid) | ✅ | ✅ 완료(외부 연결 제로; 내장 SVG/PNG 커널, 실제 로컬 `draw_mermaid_png`) |
| 로컬 트레이스 기록 / 스레드 / 트래젝토리 | ✅ | ✅ 완료(로컬 저장) |
| 상태 스냅샷 + 체크포인트 기록 + 시간 여행 | ✅ | ✅ 완료 |
| 대화형 그래프 런타임 IDE(대화형 노드/엣지 뷰 + 실시간 이벤트 스트림) | ✅ | ❌ 범위 밖: 대화형 IDE 프런트엔드 없음(호출 가능한 API / 이벤트 스트림 / 문서화된 스키마만 제공) |
| 로컬 그래프 런타임 진단 **기능 계층**(mermaid 뷰 + 트레이스 쿼리 + 재생 API, 프런트엔드 UI 코드 없음) | ✅ | ✅ 완료(v1 3종 세트, 기능 계층 우선) |
| 배포 호스팅 및 확장 / Engine / Insights / Tuned Evaluators / 대량 내보내기 | ✅ | ❌ 절대 없음 |
| Fleet / Sandboxes / LLM Gateway(무료지만 외부 연결 발생) | ✅ | ❌ 절대 없음 |

## 의존성

**기본 설치의 의존성 제로** — `pip install freegraph`의 `dependencies`는 비어 있으며,
최소 Python 버전은 **3.11**입니다. 배포 메타데이터의 **유일한** 선택적 의존성은
`[otlp]`(OTLP gRPC 내보내기, 기본으로 설치되지 않음)입니다:

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> 추가 선택적 확장 네 가지(구조화된 상태 스키마 / 체크포인트 직렬화 /
> 관측성 커널 / PNG 렌더링)는 저장소 내에서 라이선스 사전 검증을 마쳤으며 v2.0에서
> 배포 메타데이터 반영 여부를 평가할 예정입니다. **커널에는 그중 어느 것도 필요하지 않습니다**.

## 개발 및 인수

> **병합 전 CI가 모두 통과해야 합니다** — 멀티 플랫폼 매트릭스가 전체 테스트 스위트와 10개
> 품질 게이트(`harness/scripts/gates/` 아래 스크립트)를 실행합니다.

```bash
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
uv run --no-project --python .venv python -m pytest tests/ -ra
uv run --no-project --python .venv python harness/scripts/gates/gate_G21_dependencies.py

# feature proof scripts (19 features · each emits an HTML report)
python harness/demo/features/run_all.py
# root acceptance scripts (graph kernel / agent loop / visualization / diagnostics)
python harness/demo/acceptance.py
```

- 기능 검증 스크립트 목록 및 HTML 보고서 안내: [`harness/demo/README.md`](harness/demo/README.md);
- 수동 인수 기록 및 증거: `harness/verification/`.

## API 호환성 매트릭스

> 기호별 / 항목별 호환성 매트릭스의 **단일 진실 공급원**은 저장소 루트의
> [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md)에 있습니다.
> 이 README는 해당 포인터와 「기능 → freegraph 대응」 표만 유지하며,
> 별도의 전체 매트릭스를 중복 작성하지 않습니다.
>
> **호환성의 목적은 상호 운용이며 소속이 아닙니다** — freegraph는 LangChain / LangGraph / LangSmith와
> 제휴, 승인, 협력 관계가 없으며, 해당 상표, 로고, 브랜드 색상,
> 공식 문구를 사용하지 않습니다.
>
> `COMPAT.md`에는 **기능 표**(개발자 기능 ↔ 검증 스크립트 ↔ 개발자
> 문서 · 일대일 대응 19개 행), v1 완료 상태 및 납품 기록, Q3 커버리지 표,
> 다운스트림 행, 증거 및 출처, 유지보수 규칙도 포함되어 있습니다.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
