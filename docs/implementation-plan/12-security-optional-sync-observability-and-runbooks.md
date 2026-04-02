# 12. Security Optional Sync Observability and Runbooks

## Mapping sang roadmap
- Block này là cross-phase, phục vụ Phase 0-3.

## Mục tiêu block
- Chốt execution profiles, optional sync policy, observability baseline và runbooks cho hệ local-first.

## Phụ thuộc
- Phụ thuộc `03-local-control-api-and-project-registry.md`.
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.
- Phụ thuộc `05-openhands-worker-and-local-workspace-runtime.md`.
- Nên có signal thực tế từ `09-11` để tinh chỉnh thresholds và runbooks.

## Phạm vi hiện thực
Phải làm:
- Chốt execution profiles và permission matrix theo project.
- Chốt `optional remote sync` policy.
- Chốt tracing, alerts, dashboard baseline.
- Chốt runbooks cho worker crash, stuck job, sync failure, checkpoint resume failure.

### Baseline policy required before 11
- Actor nào được approve hoặc change scope.
- Project nào được `sync-allowed`.
- Comment hoặc API decision authorization.
- Runtime profile nào được repo-write.

### Post-pilot tuning
- Dashboard tuning, alert thresholds, runbook refinement sau khi có signal thực tế.

## Interfaces và artifacts
- Security artifacts:
  - permission matrix
  - execution profile matrix
  - sync policy matrix
- Observability artifacts:
  - trace IDs linked với `correlation_id`
  - job duration metrics
  - state transition metrics
  - retry metrics
  - UI hydration lag metrics
- Runbook artifacts:
  - service restart guide
  - manual triage checklist
  - dead-letter handling guide
  - sync failure playbook

## Các bước hiện thực
1. Chốt permission và execution profiles theo project.
2. Chốt sync policy: disabled, manual-only, allowed.
3. Chốt baseline tracing fields và alert signals.
4. Chốt runbooks cho các lỗi local-first chính.
5. Chốt review cadence sau pilot.

## Acceptance criteria
- Có baseline policy đủ để block 11 không phải tự đoán governance path.
- Có observability đủ để tìm job bằng `correlation_id` và phân biệt UI issue với worker issue.
- Có runbook tối thiểu cho stuck job, worker crash, sync failure và checkpoint resume failure.

## Test plan
- `sync-allowed` và non-sync projects bị enforcement đúng.
- Tìm được job bằng `correlation_id` xuyên UI, API, LangGraph và worker.
- Alert bật khi job stuck ở `waiting_for_human` vượt SLA.

## Rủi ro và fallback
- Rủi ro: giữ sync policy quá mơ hồ làm local-first mất an toàn.
- Fallback: nếu chưa chắc, default mọi project là `sync disabled` và chỉ mở bằng explicit config.

## Tham chiếu kiến trúc
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [06-security-governance.md](C:/DATA/simple-coding-multi-agent/docs/06-security-governance.md)
