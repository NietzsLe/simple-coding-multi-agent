# 04. LangGraph State Machine and Local Task Persistence

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 0 và là nền cho Phase 1-3.

## Mục tiêu block
- Hiện thực `job lifecycle`, durable transcript/session persistence, checkpointing, idempotency và recovery cho hệ local-first.

## Phụ thuộc
- Phụ thuộc `01-foundation-and-local-first-conventions.md`.
- Phụ thuộc `02-compose-base-infrastructure.md`.
- Phụ thuộc `03-local-control-api-and-project-registry.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt graph nodes, state transitions, checkpoint timing và `resume` semantics.
- Chốt persistence contract cho project, session, job, checkpoint, approval, artifact metadata.
- Chốt hydration path để UI mở lại và thấy đúng trạng thái hiện tại.

Chưa làm:
- Không chốt prompt kỹ thuật chi tiết cho worker.

## Interfaces và artifacts
- Persistent records:
  - project header
  - session transcript
  - job header
  - state timeline
  - checkpoint snapshot
  - approval decision
  - artifact index
- Idempotency fields:
  - `event_id`, `job_key`, `attempt_number`

## Các bước hiện thực
1. Chốt graph topology local-first.
2. Chốt khi nào tạo session mới, khi nào reuse session cũ.
3. Thiết kế persistence contract trong `Postgres`.
4. Chốt retry policy và duplicate-event handling.
5. Chốt hydration model cho web app và VS Code.

## Acceptance criteria
- Có persistence contract đủ để đóng UI rồi mở lại vẫn thấy transcript, job, checkpoint, approval state.
- Có state machine đủ rõ để các block execution và HITL dùng lại.

## Test plan
- `queued -> planning -> executing -> completed`.
- `executing -> waiting_for_human -> executing`.
- restart worker không mất checkpoint.
- mở lại UI hydrate đúng session và job đang chạy.

## Rủi ro và fallback
- Rủi ro: transcript và job state bị tách rời, dẫn đến UI hồi lại không đúng context.
- Fallback: ưu tiên lưu bền `session transcript`, `job state timeline`, `checkpoint summary`, `artifact refs` trước mọi tối ưu khác.

## Tham chiếu kiến trúc
- [04-error-handling-recovery.md](C:/DATA/simple-coding-multi-agent/docs/04-error-handling-recovery.md)
- [07-implementation-roadmap.md](C:/DATA/simple-coding-multi-agent/docs/07-implementation-roadmap.md)
