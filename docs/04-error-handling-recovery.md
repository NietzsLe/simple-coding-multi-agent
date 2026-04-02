# 04. Error Handling and Recovery

## Mục tiêu
- Định nghĩa chiến lược phát hiện lỗi, phân loại mức độ, phục hồi và fallback cho hệ multi-agent local-first.
- Giữ cho mọi job có thể `retry`, `resume` hoặc chuyển `manual triage` mà không phụ thuộc việc UI có đang mở hay không.

## Bối cảnh
Hệ thống kết hợp UI local, background service, orchestration dài hạn, worker runtime và optional remote sync, nên lỗi có thể xuất hiện ở nhiều lớp:
- lớp UI hoặc local control API,
- lớp state và scheduling,
- lớp execution runtime,
- lớp local quality checks,
- lớp con người phê duyệt,
- lớp optional remote sync.

## Thiết kế
### Phân loại lỗi chính
#### `ACP server crash`
- Triệu chứng: subprocess ACP chết, JSON-RPC stream bị ngắt, worker không còn phản hồi.
- Xử lý: đánh dấu execution attempt lỗi kỹ thuật, restart worker session mới, nạp lại context từ checkpoint thay vì giữ session cũ.

#### `background service interruption`
- Triệu chứng: UI bị đóng hoặc local background service restart giữa chừng.
- Xử lý: state phải được phục hồi từ `local task DB`; in-flight job chưa hoàn tất chuyển sang recovery path hoặc resume từ checkpoint gần nhất.

#### `OpenHands worker timeout`
- Triệu chứng: job vượt `time_budget`, không có event heartbeat hoặc command treo.
- Xử lý: chuyển sang `retrying` nếu chưa vượt budget; nếu đã vượt thì chuyển `waiting_for_human` hoặc `blocked`.

#### `local quality runner failure`
- Triệu chứng: local lint/test/build runner không khởi động được hoặc trả log không usable.
- Xử lý: phân biệt lỗi hạ tầng runner với lỗi code; chỉ remediation code khi tín hiệu đủ rõ.

#### `workspace conflict`
- Triệu chứng: branch drift, worktree xung đột, local filesystem lock hoặc thay đổi ngoài dự kiến trong project root.
- Xử lý: worker trả conflict artifact; graph quyết định retry, re-materialize workspace hoặc `waiting_for_human`.

#### `human approval timeout`
- Triệu chứng: job chờ quyết định quá SLA.
- Xử lý: chuyển `blocked`, gửi nhắc lại, sau đó giữ ở manual triage cho đến khi có quyết định mới.

#### `optional remote sync failure`
- Triệu chứng: pull/push/sync thất bại do auth, branch drift hoặc network.
- Xử lý: không làm hỏng local job outcome; giữ kết quả local và tạo sync error artifact riêng.

### Chính sách retry
- Chỉ `retry` tự động cho lỗi kỹ thuật hoặc transient failure.
- Không `retry` vô hạn với cùng một `workspace conflict`, cùng một `LocalCheckFailed` signature hoặc cùng một sync failure.
- Áp dụng `exponential backoff` với jitter cho worker startup error, ACP handshake error, temporary file lock và optional remote sync network error.

### Checkpoint và resume
- Sau mỗi bước có semantic boundary như kết thúc planning, hoàn tất code change batch, hoàn tất validation batch hoặc trước khi chờ người quyết định, hệ thống phải lưu `checkpoint`.
- `checkpoint` tối thiểu gồm:
  - `project_id`
  - `session_id`
  - `job_id`
  - current graph node
  - artifact references
  - approval decisions
  - retry counters
  - context summary để worker mới có thể tiếp tục
- `resume` phải đọc từ durable state trong `Postgres`, không phụ thuộc session memory trong `OpenHands`, ACP server hay UI state.

### Circuit breaker và dead-letter
- Nếu cùng một loại lỗi hạ tầng xảy ra liên tiếp vượt ngưỡng theo project hoặc service, mở `circuit breaker` để ngăn tạo thêm execution job mới cho project đó.
- Job không phục hồi được sẽ chuyển vào `dead-letter/manual triage` với đầy đủ logs, metrics, last checkpoint và gợi ý nguyên nhân.

### Mapping lỗi sang hành động
- `ACP server crash` -> retry với session mới.
- `background service interruption` -> resume từ durable state.
- `worker timeout` -> retry hoặc `waiting_for_human`.
- `local quality runner failure` -> infra triage hoặc downgrade automation.
- `workspace conflict` -> re-materialize workspace hoặc human intervention.
- `approval timeout` -> `blocked` rồi manual triage.
- `remote sync failure` -> giữ local outcome, tách sync artifact.

## Trade-off
- Lưu checkpoint dày giúp `resume` tốt hơn nhưng tăng chi phí I/O.
- `background local service` giúp durability tốt hơn, nhưng cần xử lý kỹ các trạng thái mồ côi khi process bị restart.
- Giữ kết quả local ngay cả khi sync remote lỗi giúp ít mất việc hơn, nhưng có thể tạo chênh lệch giữa local truth và remote truth optional.

## Mermaid
### Job lifecycle
```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> planning
    planning --> executing
    executing --> waiting_for_human
    executing --> retrying
    executing --> blocked
    executing --> completed
    waiting_for_human --> executing: approved/resume
    waiting_for_human --> cancelled: rejected
    retrying --> executing: retry succeeds
    retrying --> waiting_for_human: retry budget exhausted
    blocked --> waiting_for_human: operator triage
    blocked --> failed: unrecoverable
    completed --> [*]
    failed --> [*]
    cancelled --> [*]
```

### Recovery path
```mermaid
stateDiagram-v2
    [*] --> DetectError
    DetectError --> Transient: worker boot/file lock/temporary sync error
    DetectError --> SessionLoss: ACP crash/service interruption
    DetectError --> PolicyRisk: approval needed/unsafe action
    DetectError --> LogicFailure: workspace conflict/check fail

    Transient --> BackoffRetry
    BackoffRetry --> ResumeFromCheckpoint

    SessionLoss --> RecreateWorker
    RecreateWorker --> ResumeFromCheckpoint

    PolicyRisk --> WaitForHuman
    WaitForHuman --> ResumeFromCheckpoint
    WaitForHuman --> CancelJob

    LogicFailure --> ReplanOrTriage
    ReplanOrTriage --> ResumeFromCheckpoint
    ReplanOrTriage --> DeadLetter

    ResumeFromCheckpoint --> [*]
    CancelJob --> [*]
    DeadLetter --> [*]
```

## Khuyến nghị
- Xem UI là disposable; nguồn thật để hydrate lại mọi thứ phải nằm ở `local task DB`.
- Xem session ACP và session OpenHands là disposable; nguồn thật để `resume` phải nằm ở checkpoint.
- Với `LocalCheckFailed` remediation, nếu hai vòng sửa liên tiếp vẫn fail cùng dấu hiệu thì dừng auto-fix và chuyển `manual triage`.
