# 01. Foundation and Local-First Conventions

## Mapping sang roadmap
- Block này phục vụ toàn bộ Phase 0-3.
- Đây là block khóa vocabulary và `Definition of Done` cho kiến trúc local-first.

## Mục tiêu block
- Chốt glossary, naming conventions, `project registry` conventions, `session` và `job` IDs, `correlation_id`, branch policy local và `Definition of Done`.

## Phụ thuộc
- Không phụ thuộc block kỹ thuật nào.

## Phạm vi hiện thực
Phải làm:
- Chốt `project_id`, `session_id`, `job_id`, `checkpoint_id`, `correlation_id`.
- Chốt branch naming cho local branch agent-owned.
- Chốt `Definition of Ready` và `Definition of Done` cho block local-first.
- Chốt các trigger names local-first và `job lifecycle` chuẩn.

Chưa làm:
- Không định nghĩa schema DB chi tiết.
- Không chốt UI wireframe chi tiết.

## Interfaces và artifacts
- Trigger names:
  - `ProjectRegistered`
  - `ChatTaskRequested`
  - `LocalCheckFailed`
  - `HumanApprovalRequested`
  - `HumanDecisionSubmitted`
  - `ManualSyncRequested`
  - `LocalCommitDetected`
- `job lifecycle`:
  - `queued`, `planning`, `executing`, `waiting_for_human`, `retrying`, `blocked`, `completed`, `failed`, `cancelled`
- Artifact naming:
  - `project_id`, `session_id`, `job_id`, `checkpoint_id`, `correlation_id`

## Các bước hiện thực
1. Chốt glossary local-first dùng xuyên docs.
2. Chốt naming cho project, session, job, checkpoint.
3. Chốt branch và commit convention cho local workflow.
4. Chốt `Definition of Ready` và `Definition of Done`.
5. Chốt assumption toàn cục: `web app first`, `background service required`, `optional remote sync`.

## Acceptance criteria
- Thuật ngữ thống nhất và không còn nhắc GitHub-first trong vocabulary cốt lõi.
- Các block sau có thể dùng chung ID và naming conventions mà không phải tự đặt lại.

## Test plan
- Review chéo các docs để bảo đảm trigger, state, artifact IDs giống nhau.
- Mô phỏng 1 project flow, 1 local check flow, 1 HITL flow để chắc naming đủ dùng.

## Rủi ro và fallback
- Rủi ro: drift naming giữa web app, LangGraph và worker.
- Fallback: nếu chưa chốt hết, ưu tiên chốt `project_id`, `session_id`, `job_id`, `checkpoint_id`, `correlation_id`, trigger names và state names trước.

## Tham chiếu kiến trúc
- [01-architecture-overview.md](C:/DATA/simple-coding-multi-agent/docs/01-architecture-overview.md)
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
