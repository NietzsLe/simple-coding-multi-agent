# 10. LocalCheckFailed Autofix

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 2.

## Mục tiêu block
- Hiện thực flow `LocalCheckFailed -> diagnosis -> patch -> rerun local checks` với retry budget, stop condition và anti-loop guard.

## Phụ thuộc
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.
- Phụ thuộc `05-openhands-worker-and-local-workspace-runtime.md`.
- Phụ thuộc `09-local-review-and-quality-checks.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt contract v1 cho local check source.
- Chốt taxonomy lỗi v1 được auto-remediate.
- Chốt rerun actor, anti-loop logic và escalation path.

Chưa làm:
- Không auto-fix lỗi infra runner lớn hoặc lỗi không phân loại.

## Interfaces và artifacts
- Trigger hỗ trợ:
  - `LocalCheckFailed`
- Input artifacts:
  - failed check summary
  - relevant log excerpt
  - local branch or patch context
- Control fields:
  - `autofix_attempt_count`
  - `last_failed_signature`
  - `stop_reason`

## Các bước hiện thực
1. Chốt gating policy cho `LocalCheckFailed`.
2. Thiết kế log intake và error signature extraction.
3. Chốt nhóm lỗi auto-remediate ở v1.
4. Chốt rerun local checks actor và stop conditions.
5. Chốt escalation path sang `waiting_for_human` hoặc manual triage.

## Acceptance criteria
- `LocalCheckFailed` chỉ kích hoạt autofix khi điều kiện policy hợp lệ.
- Không tạo infinite local commit loop.
- Có source contract rõ, stop reason rõ và escalation path rõ.

## Test plan
- Lỗi lint hoặc format local đơn giản được sửa và rerun pass.
- Cùng error signature lặp lại vượt ngưỡng thì flow dừng.
- Lỗi runner infra không bị ngụy trang thành code remediation success.

## Rủi ro và fallback
- Rủi ro: local runner output không đủ chuẩn để tạo error signature ổn định.
- Fallback: nếu tín hiệu log yếu, downgrade về `manual triage` thay vì tự sửa.

## Tham chiếu kiến trúc
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
- [04-error-handling-recovery.md](C:/DATA/simple-coding-multi-agent/docs/04-error-handling-recovery.md)
