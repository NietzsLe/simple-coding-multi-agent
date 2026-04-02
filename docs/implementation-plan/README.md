# Implementation Plan Index

## Mục tiêu
- Đây là bộ kế hoạch hiện thực chi tiết cho hệ multi-agent `local-first`, lấy `registered local projects` hoặc `workspace` đã đăng ký làm đơn vị tương tác chính.
- `web app` là giao diện chính để chat, giao task, xem job đang chạy, job đã hoàn tất, checkpoint, approval và artifact theo từng project.
- `background local service` là nơi giữ lifecycle của job, nên đóng UI không làm mất tiến trình đang chạy hay lịch sử đã xử lý.

## Cách sử dụng bộ plan
- Đọc file này trước để hiểu dependency order và mapping sang roadmap local-first.
- Thực hiện các block theo thứ tự phụ thuộc; block sau không được tự phát minh lại data model hoặc ingress path của block trước.
- Mỗi block được xem là hoàn tất khi đạt `Acceptance criteria` và `Test plan`, không chỉ vì service chạy được.
- Mặc định xem `project_id` là khóa chính của trải nghiệm người dùng; mọi chat session, job history, checkpoint timeline và artifact view đều phải quay về project đó.

## Dependency order khuyến nghị
- Xương sống triển khai: `01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07 -> 08 -> 09 -> 10 -> 11 -> 12`
- `06` là capability UX đầu tiên vì `web app` là mặt tiền chính của hệ và là nơi người dùng sống cùng project theo thời gian dài.
- `07` phụ thuộc `03`, `04`, `06` vì extension chỉ là client của `local control API` và cùng hydrate state từ DB.
- `10` phụ thuộc `09` vì local review và local quality checks phải có trước khi tạo `LocalCheckFailed` remediation flow.
- `11` phụ thuộc `04`, `05`, `06`, `12-baseline policy`.

## Mapping block sang roadmap
- Phase 0:
  - `01-foundation-and-local-first-conventions.md`
  - `02-compose-base-infrastructure.md`
  - `03-local-control-api-and-project-registry.md`
  - `04-langgraph-state-machine-and-local-task-persistence.md`
  - `05-openhands-worker-and-local-workspace-runtime.md`
- Phase 1:
  - `06-web-app-and-project-chat-ux.md`
  - `07-vscode-integration.md`
  - `08-task-to-branch-or-patch-delivery.md`
- Phase 2:
  - `09-local-review-and-quality-checks.md`
  - `10-local-checkfailed-autofix.md`
- Phase 3:
  - `11-long-running-hitl-and-resume.md`
- Cross-phase:
  - `12-security-optional-sync-observability-and-runbooks.md`

## Ownership boundary bắt buộc
- Mọi thao tác đều đi theo đường `web app / VS Code -> local control API -> LangGraph job -> OpenHands`.
- `background local service` giữ lifecycle; UI chỉ là client và có thể đóng/mở lại bất kỳ lúc nào.
- `Git remote` chỉ là `optional sync target`, không tham gia control plane v1.
- Chat UX phải gần `Claude Code` ở tinh thần: một luồng hội thoại theo project, hiển thị plan/status/tool activity/artifact summary, và cho phép gửi follow-up trong cùng context.

## Mermaid
```mermaid
flowchart LR
    B01[01 Foundation]
    B02[02 Compose Base]
    B03[03 Local Control API and Registry]
    B04[04 LangGraph and Local Task DB]
    B05[05 OpenHands Local Workspace Runtime]
    B06[06 Web App Chat UX]
    B07[07 VS Code Integration]
    B08[08 Task to Branch or Patch]
    B09[09 Local Review and Quality Checks]
    B10[10 LocalCheckFailed Autofix]
    B11[11 HITL and Resume]
    B12[12 Security Sync Observability]

    B01 --> B02
    B01 --> B03
    B01 --> B04
    B02 --> B04
    B03 --> B04
    B04 --> B05
    B03 --> B06
    B04 --> B06
    B06 --> B07
    B05 --> B08
    B06 --> B08
    B08 --> B09
    B09 --> B10
    B04 --> B11
    B06 --> B11
    B12 --> B11
    B07 --> B12
    B09 --> B12
    B10 --> B12
```

## Tiêu chí hoàn thành cho bộ plan
- Có đủ `README + 12 block files` trong thư mục này.
- Mỗi block có đủ: `Mapping sang roadmap`, `Mục tiêu block`, `Phụ thuộc`, `Phạm vi hiện thực`, `Interfaces và artifacts`, `Các bước hiện thực`, `Acceptance criteria`, `Test plan`, `Rủi ro và fallback`, `Tham chiếu kiến trúc`.
- Không còn block nào mô tả GitHub webhook hay remote repo là `source of truth` của v1.
- Một kỹ sư khác có thể đọc bộ plan và hiện thực được trải nghiệm: đăng ký project local, chat giao task, đóng UI, mở lại và thấy đầy đủ transcript, job đang chạy, job đã hoàn tất, checkpoint và approval đang chờ.

## Tham chiếu kiến trúc
- [01-architecture-overview.md](C:/DATA/simple-coding-multi-agent/docs/01-architecture-overview.md)
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
- [04-error-handling-recovery.md](C:/DATA/simple-coding-multi-agent/docs/04-error-handling-recovery.md)
- [05-compose-deployment.md](C:/DATA/simple-coding-multi-agent/docs/05-compose-deployment.md)
- [06-security-governance.md](C:/DATA/simple-coding-multi-agent/docs/06-security-governance.md)
- [07-implementation-roadmap.md](C:/DATA/simple-coding-multi-agent/docs/07-implementation-roadmap.md)
