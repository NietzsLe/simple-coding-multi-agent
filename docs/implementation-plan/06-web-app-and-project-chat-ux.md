# 06. Web App and Project Chat UX

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 1.
- Đây là block đưa hệ thống đến trải nghiệm `Claude Code-like chat`, nhưng theo mô hình `web app first` và `project-first`.

## Mục tiêu block
- Thiết kế `web app` làm giao diện chính cho multi-project chat, job history, checkpoint timeline, approval panel và artifact view.
- Bảo đảm mỗi project hoặc workspace đã đăng ký có một bề mặt làm việc bền vững: người dùng có thể rời UI rồi quay lại để thấy những gì đã xử lý và những gì đang chạy tiếp.

## Phụ thuộc
- Phụ thuộc `03-local-control-api-and-project-registry.md`.
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.

## Phạm vi hiện thực
Phải làm:
- UI cho project list và chọn project.
- Chat transcript bền vững theo `project_id + session_id`.
- Job list gồm `running`, `waiting_for_human`, `completed`, `failed`, `cancelled`.
- Main chat pane theo phong cách gần `Claude Code`: message stream, status blocks, plan summary, tool activity, artifact summary.
- Job detail drawer hoặc side panel cho `current_step`, checkpoint timeline, approval state, artifact refs.
- Hydration khi mở lại UI sau khi đã đóng.

Chưa làm:
- Không cần operator console full observability ở v1.
- Không cần multi-user collaboration UI phức tạp trong v1.

## Interfaces và artifacts
- UI data cần có:
  - `project_id`
  - `session_id`
  - `active_job_id`
  - `last_checkpoint_id`
  - `approval_state`
  - `artifact_refs`
  - `job_history_summary`
- Chat surface:
  - message stream
  - status blocks
  - plan summary
  - tool or artifact summary
  - follow-up input
- Navigation surface:
  - project list
  - session list theo project
  - running jobs view
  - completed jobs view

## Các bước hiện thực
1. Chốt information architecture: sidebar project list, main chat pane, right-side artifacts hoặc jobs.
2. Chốt transcript model và hydration flow từ DB.
3. Chốt presentation model gần `Claude Code`: message + progress + tool activity + artifact summary.
4. Chốt job list theo project và cách phân nhóm `running`, `waiting`, `completed`, `failed`.
5. Chốt approval UX: approve, reject, change scope, cancel.
6. Chốt background refresh, polling hoặc streaming model khi job đang chạy.
7. Chốt deep link từ artifact sang file hoặc diff trong web app và VS Code.

## Acceptance criteria
- Người dùng có thể chọn project, chat, xem lịch sử, xem job đang chạy và quay lại sau khi đóng UI.
- UI hiển thị được approval đang chờ, checkpoint timeline, artifact summary và job history theo project.
- Cùng một project có thể tiếp tục follow-up trong cùng context mà không mất transcript hoặc trạng thái công việc trước đó.

## Test plan
- Tạo 2 project và bảo đảm transcript, job history, artifacts không lẫn nhau.
- Đóng browser rồi mở lại vẫn thấy session cũ, job đang chạy, job đã hoàn tất và approval đang chờ.
- Job chuyển `waiting_for_human` thì web app hiển thị action phù hợp.
- Follow-up mới trên cùng project nối đúng context thay vì tạo nhầm session rời rạc.

## Rủi ro và fallback
- Rủi ro: UI chỉ là chat mà không hiện được state machine, khiến long-running jobs khó hiểu.
- Rủi ro: transcript có nhưng thiếu job history và checkpoint timeline, làm cảm giác durability không đáng tin.
- Fallback: nếu chưa đủ polish, ưu tiên hiện đúng `current_step`, `job status`, `checkpoint`, `artifact summary`, `completed jobs` trước micro-interactions.

## Tham chiếu kiến trúc
- [01-architecture-overview.md](C:/DATA/simple-coding-multi-agent/docs/01-architecture-overview.md)
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
