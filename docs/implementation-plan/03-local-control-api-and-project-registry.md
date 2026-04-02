# 03. Local Control API and Project Registry

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 0.
- Đây là ingress và metadata layer của hệ local-first.

## Mục tiêu block
- Hiện thực `project registry` và `local control API` để nhận lệnh từ web app hoặc VS Code extension.

## Phụ thuộc
- Phụ thuộc `01-foundation-and-local-first-conventions.md`.
- Phụ thuộc `02-compose-base-infrastructure.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt contract cho `register_project`, `list_projects`, `send_chat_message`, `start_job`, `get_job_status`, `list_job_history`, `submit_decision`, `request_local_checks`, `request_sync`.
- Chuẩn hóa event thành `ProjectRegistered`, `ChatTaskRequested`, `HumanDecisionSubmitted`, `LocalCheckFailed`, `ManualSyncRequested`.
- Chốt metadata của project đã đăng ký.

Chưa làm:
- Không định nghĩa UI cụ thể.

## Interfaces và artifacts
- Project registry fields:
  - `project_id`, `project_name`, `local_root_path`, `git_remote_optional`, `default_branch`, `workspace_profile`, `sync_policy`, `quality_check_profile`
- API artifacts:
  - normalized event record
  - rejected request audit record
  - project registration record

## Các bước hiện thực
1. Thiết kế project registry schema ở mức contract.
2. Chốt authn/authz local cho web app và VS Code clients.
3. Thiết kế input validation cho local project path.
4. Chuẩn hóa event model local-first.
5. Chốt error handling cho invalid path, duplicate project, unsupported command.

## Acceptance criteria
- Có API contract đủ cho UI và IDE làm client.
- Project registry đủ giàu metadata để worker và LangGraph không phải tự đoán project state.

## Test plan
- Đăng ký project local hợp lệ và thấy metadata tồn tại bền vững.
- Gửi `ChatTaskRequested` tạo normalized event đúng contract.
- Duplicate project path bị handle đúng policy.

## Rủi ro và fallback
- Rủi ro: project registry nghèo metadata làm các block sau phải enrich nhiều lần.
- Fallback: nếu chưa đủ metadata nâng cao, vẫn phải có `project_id`, `local_root_path`, `workspace_profile`, `sync_policy`, `quality_check_profile`.

## Tham chiếu kiến trúc
- [01-architecture-overview.md](C:/DATA/simple-coding-multi-agent/docs/01-architecture-overview.md)
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
