# 11. Long Running HITL and Resume

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 3.

## Mục tiêu block
- Hiện thực long-running jobs nhiều checkpoint, `waiting_for_human`, background continuation và `resume` từ UI.
- Bảo đảm runtime thực sự tách khỏi giao diện: đóng `web app` hoặc đóng panel trong IDE không làm job dừng, và khi truy cập lại người dùng thấy đúng trạng thái mới nhất.

## Phụ thuộc
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.
- Phụ thuộc `05-openhands-worker-and-local-workspace-runtime.md`.
- Phụ thuộc `06-web-app-and-project-chat-ux.md`.
- Phụ thuộc phần baseline policy của `12-security-optional-sync-observability-and-runbooks.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt decision ingress qua web app hoặc VS Code.
- Chốt checkpoint cadence, approval payload, SLA và blocked path.
- Chốt hydration khi mở lại UI và thấy job vẫn đang chạy, đã hoàn tất hoặc đang chờ approval.
- Chốt snapshot model để người dùng luôn nhìn thấy `last known progress` kể cả khi stream real-time chưa sẵn sàng.

Chưa làm:
- Không thiết kế operator console enterprise đầy đủ.
- Không yêu cầu auto-recover qua reboot máy trong v1.

## Interfaces và artifacts
- Trigger hỗ trợ:
  - `ChatTaskRequested`
  - `HumanDecisionSubmitted`
- Human decision fields:
  - `job_id`
  - `checkpoint_id`
  - `decision_type`
  - `actor`
  - `decision_source`
  - `decision_time`
  - `idempotency_key`
- Checkpoint artifacts:
  - state summary
  - artifact refs
  - pending questions
  - next planned action
  - last known progress snapshot

## Các bước hiện thực
1. Chốt criteria thế nào là long-running task.
2. Chốt checkpoint cadence theo semantic boundary.
3. Chốt decision ingress qua web app và IDE.
4. Chốt SLA cho `waiting_for_human` và blocked path.
5. Chốt resume semantics cùng scope hoặc changed scope.
6. Chốt hydration model cho reopened UI.
7. Chốt background snapshot publishing để job history luôn có trạng thái mới nhất.

## Acceptance criteria
- Đóng UI không làm dừng long-running job.
- Mở lại UI thấy được job đang chạy, job đã hoàn tất hoặc checkpoint đang chờ approval.
- Submit decision từ UI resume đúng job và đúng checkpoint.
- Người dùng nhìn thấy được `last known progress` ngay cả khi stream real-time bị gián đoạn.

## Test plan
- Task dài hạn tiếp tục chạy khi đóng UI.
- UI mở lại hydrate đúng transcript, job, checkpoint, completed job state và approval state.
- Cùng decision gửi lặp không tạo nhiều transition ngoài ý muốn.
- Job đang chạy nền cập nhật được snapshot đủ để người dùng không tưởng nhầm là job bị mất.

## Rủi ro và fallback
- Rủi ro: background service còn sống nhưng UI không hydrate đúng khiến người dùng nghĩ job đã mất.
- Rủi ro: chỉ có transcript mà thiếu `last known progress` làm trải nghiệm không đáng tin với task dài hạn.
- Fallback: nếu stream real-time chưa hoàn chỉnh, ít nhất phải có snapshot polling đáng tin cậy từ DB.

## Tham chiếu kiến trúc
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
- [04-error-handling-recovery.md](C:/DATA/simple-coding-multi-agent/docs/04-error-handling-recovery.md)
