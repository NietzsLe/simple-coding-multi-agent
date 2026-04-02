# 07. Implementation Roadmap

## Mục tiêu
- Chia rollout của hệ local-first thành các phase nhỏ, mỗi phase có giá trị độc lập nhưng vẫn dẫn tới đích cuối là hệ multi-agent coding dài hạn có durability, chat UX tốt và governance rõ ràng.
- Giảm rủi ro bằng cách bật dần từng capability thay vì triển khai đồng loạt.

## Bối cảnh
Kiến trúc local-first đã có đủ thành phần để xây hệ lớn, nhưng giá trị thực tế sẽ đến nhanh hơn nếu rollout theo năng lực:
- bắt đầu từ project registry và local control loop,
- sau đó có web app chat, durable session và background service,
- rồi mới mở rộng sang local quality checks và autofix,
- cuối cùng bật workflow dài hạn có `HITL`, `resume` và optional remote sync.

## Thiết kế
### Phase 0: project registry + local control API + background runtime
Mục tiêu:
- Dựng `project registry`, `local control API`, `LangGraph`, `OpenHands` và `background local service` cơ bản.
- Cho phép nhận `ProjectRegistered` và `ChatTaskRequested`.
- Sinh patch, local branch hoặc local commit trên project trusted.

Entry criteria:
- Có local project thử nghiệm, stack Compose, sandbox runtime và logging cơ bản.

Acceptance criteria:
- Đăng ký được local project.
- Tạo được job từ chat và sinh artifact local.
- Lưu được checkpoint cơ bản và trace được `correlation_id`.

Success metrics:
- Lead time từ chat task đến artifact đầu tiên.
- Tỉ lệ job hoàn tất không cần can thiệp tay.

### Phase 1: web app chat + project history + VS Code integration
Mục tiêu:
- Có `web app` làm primary UI cho multi-project chat theo phong cách gần `Claude Code`.
- Có `VS Code extension` để gửi lệnh nhanh, mở file hoặc diff và xem job status.
- Bật transcript bền vững theo `project_id + session_id`.
- Hiển thị được job `running`, `completed`, `failed`, `waiting_for_human` theo từng project.

Entry criteria:
- Phase 0 ổn định, local control API và background runtime tin cậy.

Acceptance criteria:
- Đóng web app hoặc đóng VS Code không làm rơi job đang chạy.
- Mở lại UI thấy được transcript, job history, checkpoint và approval đang chờ.
- Chat follow-up không lẫn giữa project A và project B.

Success metrics:
- Tỉ lệ session được hydrate lại thành công.
- Tỉ lệ người dùng có thể tiếp tục task sau khi đóng UI mà không mất context.
- Tỉ lệ project có ít nhất một session được dùng lại thay vì tạo mới từ đầu.

### Phase 2: local quality checks + autofix có approval gate
Mục tiêu:
- Thêm trigger `LocalCheckFailed`.
- Chỉ auto-fix trong phạm vi lỗi local an toàn và có policy rõ.
- Bật remediation loop có retry budget và stop condition.

Entry criteria:
- Có local quality runner ổn định.
- Có policy rõ cho `repo-write` và `sync-allowed`.

Acceptance criteria:
- Sửa được ít nhất một nhóm lỗi local an toàn như lint, format hoặc test/config đơn giản.
- Không tạo vòng lặp commit local vô hạn.
- Có stop reason và escalation path rõ khi không sửa được.

Success metrics:
- Mean time to remediation.
- Tỉ lệ `LocalCheckFailed` được auto-resolve thành công.

### Phase 3: durable long-running jobs + HITL/resume + optional sync
Mục tiêu:
- Bật workflow dài hạn nhiều checkpoint.
- Hỗ trợ `waiting_for_human`, `resume`, `blocked`, `dead-letter`.
- Thêm optional remote sync theo explicit user action.
- Nâng cấp observability và dashboard metrics cho toàn bộ pipeline.

Entry criteria:
- Phase 0-2 đã ổn định trên một số project pilot.

Acceptance criteria:
- Job có thể tiếp tục chạy khi người dùng đóng UI rồi quay lại sau đó.
- Job có thể dừng giữa chừng rồi `resume` từ checkpoint.
- Người dùng có thể approve, change scope hoặc cancel từ UI.
- Optional remote sync không làm mất local outcome nếu sync lỗi.
- Có trace và metrics đủ để phân tích bottleneck theo project và workflow type.

Success metrics:
- Tỉ lệ job resume thành công.
- Tỉ lệ job dài hạn hoàn tất trong SLA.
- Tỉ lệ escalation sang human theo từng loại workflow.

### Rollout guardrails xuyên suốt
- Bắt đầu trên project local nội bộ ít rủi ro.
- Giới hạn execution profiles và sync policy theo project allowlist.
- Theo dõi chặt `retry storm`, `workspace conflict`, false positive review và quality drift.
- Chỉ mở rộng optional remote sync sau khi local-first flow đã ổn định.

## Trade-off
- Rollout nhiều phase làm chậm thời gian “đầy đủ tính năng”, nhưng giảm mạnh rủi ro đánh đổi durability hoặc UX chat quá sớm.
- Đợi đến Phase 3 mới bật optional remote sync giúp local-first ổn định hơn, nhưng làm chậm các use case publish kết quả ra remote.

## Mermaid
```mermaid
gantt
    title Lộ trình triển khai hệ multi-agent local-first
    dateFormat  YYYY-MM-DD
    axisFormat  %m/%d

    section Local Core
    Phase 0 Project registry + control API      :p0, 2026-04-01, 21d
    Phase 1 Web app + VS Code integration       :p1, after p0, 21d

    section Automation
    Phase 2 Local checks + autofix              :p2, after p1, 21d

    section Durability
    Phase 3 HITL + resume + optional sync       :p3, after p2, 28d
```

## Khuyến nghị
- Chỉ xem một phase là “xong” khi đã có acceptance criteria và metrics tối thiểu, không dựa vào cảm giác stack đã chạy.
- Ưu tiên project pilot có local workflow rõ, test runner ổn định và ít side effect remote trước khi mở rộng ra multi-project phức tạp hơn.
