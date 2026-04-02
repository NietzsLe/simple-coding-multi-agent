# 02. Compose Base Infrastructure

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 0.
- Đây là nền runtime tối thiểu cho stack local-first.

## Mục tiêu block
- Hiện thực base stack Compose cho `web-app`, `local-control-api`, `background-service`, `LangGraph`, `OpenHands`, `Postgres`, `Redis`, `OTel`.

## Phụ thuộc
- Phụ thuộc `01-foundation-and-local-first-conventions.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt service topology, network, volume, env groups, health checks.
- Chốt persistent storage cho transcript, job, checkpoint, workspaces.
- Chốt startup order để UI không phụ thuộc worker readiness trực tiếp.

Chưa làm:
- Không chạy business workflow end-to-end.

## Interfaces và artifacts
- Service names:
  - `web-app`, `local-control-api`, `background-service`, `langgraph-api`, `langgraph-worker`, `postgres`, `redis`, `openhands-agent-server`, `otel-collector`, `jaeger`
- Volumes:
  - `postgres-data`, `openhands-workspaces`, `redis-data`

## Các bước hiện thực
1. Chốt topology local-first theo 3 mạng: `ui-net`, `control-net`, `execution-net`.
2. Chốt startup dependency giữa DB, background service, LangGraph và worker.
3. Chốt volume cho durable state và workspace.
4. Chốt env groups cho app, runtime, tracing, optional sync.
5. Chốt smoke test tối thiểu cho stack.

## Acceptance criteria
- Stack Compose đủ rõ để chạy web app và background runtime tách rời.
- Có durable state cho project, transcript, job, checkpoint.

## Test plan
- Boot stack thành công và mọi service đạt healthy.
- Restart `web-app` không làm rơi job đang chạy.
- Restart `langgraph-worker` không làm mất checkpoint.

## Rủi ro và fallback
- Rủi ro: trộn UI process với background service làm mất durability.
- Fallback: ưu tiên giữ `background-service`, `postgres`, `langgraph-worker`, `openhands-agent-server`; UI có thể restart độc lập.

## Tham chiếu kiến trúc
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [05-compose-deployment.md](C:/DATA/simple-coding-multi-agent/docs/05-compose-deployment.md)
