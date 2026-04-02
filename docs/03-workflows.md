# 03. Workflows

## Mục tiêu
- Mô tả tuần tự các flow chính của hệ local-first để đội triển khai có thể lần theo đường đi từ chat hoặc local event đến artifact cuối cùng.
- Giữ thống nhất `job lifecycle`, `project/session model`, `approval gates` và `worker contract` giữa các flow.

## Bối cảnh
Bốn flow cốt lõi của hệ local-first là:
1. `ProjectRegistered -> chat task -> coding -> patch/branch`.
2. `chat follow-up -> continue work with persistent session`.
3. `LocalCheckFailed -> diagnosis -> patch -> rerun local checks`.
4. `long-running job -> close UI -> background continue -> reopen UI -> observe/resume`.

## Thiết kế
### Flow 1: `project register -> chat task -> coding -> patch/branch`
- Người dùng đăng ký một local project vào hệ qua `web app` hoặc `VS Code extension`.
- `Local Control API` sinh `ProjectRegistered` và tạo metadata trong `Project Registry`.
- Người dùng gửi yêu cầu qua chat; `Local Control API` sinh `ChatTaskRequested`.
- `LangGraph` tạo job ở trạng thái `queued`, rồi chuyển sang `planning`.
- Nếu qua policy gate, `LangGraph` gọi `OpenHands Agent Server` với `worker contract` theo project local.
- Worker thực hiện phân tích và sửa code trong workspace cô lập.
- Kết quả có thể là patch, local commit, local branch hoặc yêu cầu phê duyệt nếu confidence thấp.

### Flow 2: `chat follow-up -> continue work with persistent session`
- Người dùng mở lại `web app` hoặc `VS Code extension` và chọn một project đã đăng ký.
- UI hydrate transcript, job history, checkpoint và artifact từ `local task DB`.
- Người dùng gửi follow-up trong cùng `session_id`.
- `LangGraph` tạo continuation job hoặc append vào job đang chờ tùy trạng thái hiện tại.
- Nếu job đang chạy, UI hiển thị progress; nếu job đã hoàn tất, UI vẫn giữ artifact summary và outcome; nếu job đang chờ phê duyệt, UI cho phép resume hoặc đổi scope.

### Flow 3: `local checks fail -> autofix -> rerun local checks`
- Local quality runner phát hiện lỗi lint, test hoặc build trong project local.
- `Local Control API` chuẩn hóa event thành `LocalCheckFailed`.
- `LangGraph` nạp local logs, xác định lỗi có nằm trong loại auto-remediable hay không.
- `OpenHands` sinh patch hoặc commit local, sau đó gọi rerun local checks.
- Nếu pass, trạng thái quay về review path hoặc completion; nếu fail lặp lại cùng dấu hiệu thì dừng theo policy `retry` hoặc chuyển `waiting_for_human`.

### Flow 4: `long-running job -> close UI -> background continue -> reopen UI -> observe/resume`
- Người dùng giao một task dài hạn qua chat trên project local.
- `LangGraph` chia flow thành các checkpoint: planning, scoping, implementation, validation, sync readiness.
- `background local service` tiếp tục giữ job chạy ngay cả khi người dùng đóng browser tab hoặc đóng VS Code.
- Khi UI được mở lại, hệ hydrate toàn bộ state từ DB: transcript, job đang chạy, job đã hoàn tất, checkpoint đã lưu, approval đang chờ.
- Nếu job đang ở `waiting_for_human`, người dùng submit decision từ UI; graph dùng checkpoint để `resume` thay vì chạy lại từ đầu.

## Trade-off
- `Web app first` cho multi-project view và long-running jobs tốt hơn, nhưng làm trải nghiệm chat không hoàn toàn nằm trong IDE.
- `Persistent session` giúp hội thoại liên tục theo project, nhưng cần schema transcript và hydration đủ mạnh.
- `LocalCheckFailed` giảm phụ thuộc remote CI, nhưng chất lượng signal phụ thuộc nhiều vào local runner profile.

## Mermaid
### Flow 1
```mermaid
sequenceDiagram
    participant USER as User
    participant UI as Web App / VS Code
    participant API as Local Control API
    participant LG as LangGraph
    participant OH as OpenHands

    USER->>UI: register project + send task
    UI->>API: ProjectRegistered / ChatTaskRequested
    API->>LG: normalized local event
    LG->>LG: queued -> planning
    LG->>OH: worker contract theo project local
    OH-->>LG: patch_or_commit, artifacts, logs, metrics
    LG-->>UI: job status + artifact summary
```

### Flow 2
```mermaid
sequenceDiagram
    participant USER as User
    participant UI as Web App / VS Code
    participant DB as Local Task DB
    participant API as Local Control API
    participant LG as LangGraph

    USER->>UI: reopen project session
    UI->>DB: hydrate transcript/job/checkpoint
    DB-->>UI: session state
    USER->>UI: send follow-up
    UI->>API: ChatTaskRequested(session_id)
    API->>LG: continuation event
    LG-->>UI: status update hoặc approval needed
```

### Flow 3
```mermaid
sequenceDiagram
    participant LQC as Local Quality Runner
    participant API as Local Control API
    participant LG as LangGraph
    participant OH as OpenHands
    participant UI as Web App

    LQC->>API: LocalCheckFailed + logs
    API->>LG: normalized local check event
    LG->>OH: diagnose + fix local failure
    OH-->>LG: patch_or_commit, artifacts, logs
    LG->>LQC: rerun local checks
    LG-->>UI: pass/fail + stop reason
```

### Flow 4
```mermaid
sequenceDiagram
    participant USER as User
    participant UI as Web App
    participant API as Local Control API
    participant LG as LangGraph
    participant BGS as Background Service
    participant DB as Local Task DB

    USER->>UI: start long-running task
    UI->>API: ChatTaskRequested
    API->>LG: create job
    LG->>DB: save checkpoint
    UI--xBGS: close UI
    BGS->>LG: continue execution in background
    USER->>UI: reopen later
    UI->>DB: hydrate running job + completed jobs + checkpoints
    alt waiting_for_human
        USER->>UI: approve/change scope/cancel
        UI->>API: HumanDecisionSubmitted
        API->>LG: resume from checkpoint
    else still executing
        LG-->>UI: stream latest status snapshot
    end
```

## Khuyến nghị
- Luôn gắn `correlation_id` từ `local control API` đến worker để trace chéo giữa UI, LangGraph và OpenHands.
- Với task dài hạn, luôn lưu checkpoint trước và sau các boundary có ý nghĩa như planning, implementation batch và validation batch.
- Với `LocalCheckFailed`, chỉ auto-fix những lỗi có tín hiệu local đủ rõ và tỉ lệ thành công cao.
