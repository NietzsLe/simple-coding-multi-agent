# 07. VS Code Integration

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 1.
- Đây là block tích hợp IDE đầu tiên cho hệ local-first.

## Mục tiêu block
- Cung cấp `VS Code extension` để mở chat panel, gửi lệnh nhanh, mở file/diff từ artifact và xem trạng thái job theo project.

## Phụ thuộc
- Phụ thuộc `03-local-control-api-and-project-registry.md`.
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.
- Phụ thuộc `06-web-app-and-project-chat-ux.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt command palette actions.
- Chốt chat panel hoặc webview strategy.
- Chốt deeplink từ artifact vào file hoặc diff local.
- Chốt cách map workspace folder hiện tại sang `project_id` đã đăng ký.

Chưa làm:
- Không hỗ trợ JetBrains trong v1.

## Interfaces và artifacts
- Extension commands:
  - open chat
  - send task for current project
  - show job status
  - open artifact file or diff
  - submit decision
- Client data:
  - `project_id`, `active_job_id`, `artifact_refs`, `approval_state`

## Các bước hiện thực
1. Chốt model xác định project hiện tại từ VS Code workspace.
2. Chốt contract giữa extension và `local control API`.
3. Thiết kế chat panel tối thiểu hoặc deeplink sang web app.
4. Chốt file/diff navigation từ artifact refs.
5. Chốt status badge hoặc notifications cho job đang chạy và approval wait.

## Acceptance criteria
- Từ VS Code có thể gửi task cho project hiện tại và theo dõi job cơ bản.
- Có thể mở file hoặc diff liên quan từ artifact trong IDE.

## Test plan
- Workspace đã đăng ký được map đúng sang `project_id`.
- Gửi task từ IDE tạo đúng session hoặc đúng job follow-up.
- Mở artifact dẫn đúng tới file local tương ứng.

## Rủi ro và fallback
- Rủi ro: extension giữ quá nhiều state riêng, lệch với web app.
- Fallback: extension chỉ là thin client; mọi truth phải lấy từ `local control API` và DB.

## Tham chiếu kiến trúc
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
