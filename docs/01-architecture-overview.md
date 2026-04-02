# 01. Architecture Overview

## Mục tiêu
- Thiết kế một hệ multi-agent tự động coding dài hạn theo mô hình `local-first`, trong đó `registered local projects` hoặc `workspace` đã đăng ký là đơn vị tương tác chính.
- Dùng `web app` làm giao diện chính để chat, giao việc, theo dõi job, checkpoint, approval và artifact theo từng project.
- Dùng `background local service` làm runtime bền vững để agent tiếp tục chạy khi người dùng đóng UI.
- Dùng `LangGraph` làm `control plane` để quản lý state dài hạn, `checkpoint`, `resume`, `HITL` và orchestration nhiều bước.
- Dùng `OpenHands` làm `worker execution plane` để thực thi coding task trong workspace cô lập.
- Giữ `Git remote` ở vai trò `optional sync target`, không còn là `source of truth` hay UI chính của hệ thống.

## Bối cảnh
Hệ này nhắm tới việc người dùng làm việc chủ yếu trên local project, giao task cho agent qua chat, theo dõi tiến độ qua UI, và quay lại bất cứ lúc nào để xem những gì đã xử lý hoặc đang tiếp tục chạy. Trục chính của hệ không còn là issue/PR trên remote repo, mà là một project local đã được đăng ký vào hệ thống.

Kiến trúc được khóa ở mô hình:
- `local workspace + local task DB` là `source of truth`
- `web app` là `primary surface`
- `VS Code extension` là `IDE integration` đầu tiên
- `background local service` là nơi giữ lifecycle của job
- `LangGraph outside + OpenHands inside` vẫn được giữ để tận dụng durable orchestration và coding runtime mạnh.

## Thiết kế
### Design principles
- `Project-first`: mọi chat, job, artifact, checkpoint đều gắn với `project_id`.
- `UI-independent runtime`: đóng web app hoặc đóng IDE không được làm dừng job đang chạy.
- `Durable state`: transcript, job state, checkpoint, approval state và danh sách việc đã hoàn tất phải phục hồi được khi mở lại UI.
- `Local-first`: code chạy và được thay đổi trong local workspace trước; remote sync chỉ là lựa chọn bổ sung.
- `Human-in-the-loop`: với task dài hạn hoặc nhạy cảm, hệ phải dừng ở `waiting_for_human` và tiếp tục từ checkpoint.

### Non-goals
- Không thiết kế kiến trúc `HA` hoặc multi-region trong v1.
- Không yêu cầu auto-recover sau reboot máy trong v1.
- Không dùng GitHub webhook hay remote repo làm trigger chính cho capability cốt lõi.
- Không khóa hệ vào một model provider duy nhất.

### Use cases chính
1. `ProjectRegistered` đăng ký một local project vào hệ thống.
2. `ChatTaskRequested` tạo job mới từ giao diện chat theo project.
3. `LocalCheckFailed` tạo flow tự chẩn đoán và sửa lỗi từ local test hoặc local lint runner.
4. `HumanDecisionSubmitted` cho phép resume một job dài hạn đang chờ phê duyệt.
5. `ManualSyncRequested` cho phép đồng bộ thủ công với remote Git khi người dùng muốn.

### Job lifecycle chuẩn
Các trạng thái dùng xuyên suốt toàn bộ tài liệu:
- `queued`
- `planning`
- `executing`
- `waiting_for_human`
- `retrying`
- `blocked`
- `completed`
- `failed`
- `cancelled`

### Normalized trigger events
- `ProjectRegistered`
- `ChatTaskRequested`
- `LocalCheckFailed`
- `HumanApprovalRequested`
- `HumanDecisionSubmitted`
- `ManualSyncRequested`
- `LocalCommitDetected`

### Project registry ở mức thiết kế
Một project đã đăng ký cần có ít nhất:
- `project_id`
- `project_name`
- `local_root_path`
- `git_remote_optional`
- `default_branch`
- `workspace_profile`
- `sync_policy`
- `quality_check_profile`

### Chat/session model ở mức thiết kế
- `session_id`
- `project_id`
- `session_type`
- `transcript`
- `active_job_id`
- `last_checkpoint_id`

### Worker contract ở mức thiết kế
Input contract:
- `project_id`
- `local_root_path`
- `git_ref_context`
- `trigger`
- `task_goal`
- `constraints`
- `time_budget`
- `approval_policy`
- `secrets_scope`
- `workspace_profile`
- `sync_policy`

Output contract:
- `patch_or_commit`
- `artifacts`
- `logs`
- `metrics`
- `next_action`
- `status`

### Approval gates
- Task nhạy cảm như thay đổi config hạ tầng, sync remote, thay đổi policy hoặc task confidence thấp phải chuyển sang `waiting_for_human`.
- `HumanDecisionSubmitted` chỉ được nhận qua `web app` hoặc `VS Code extension` và phải map được về `job_id` hoặc `checkpoint_id`.
- `ManualSyncRequested` là explicit action của người dùng; hệ không tự sync remote trong background nếu chưa được yêu cầu.

## Trade-off
- `Local-first` giúp vòng lặp phát triển cá nhân và nhóm nhỏ nhanh hơn, nhưng mất một số automation sẵn có từ GitHub workflow.
- Có `background local service` giúp durability tốt hơn, nhưng tăng thêm một thành phần phải vận hành và giám sát.
- `Web app first` cho trải nghiệm multi-project và long-running jobs tốt hơn, nhưng VS Code extension sẽ không phải là mặt tiền duy nhất ở v1.
- `Optional remote sync` giảm rủi ro thao tác ngoài ý muốn trên remote, nhưng buộc người dùng chủ động hơn khi muốn publish kết quả.

## Mermaid
```mermaid
flowchart LR
    subgraph UX[Developer Experience]
        WEB[Web App Chat]
        VSC[VS Code Extension]
    end

    subgraph CP[Control Plane]
        API[Local Control API]
        LG[LangGraph Runtime]
        DB[(Local Task DB / Postgres)]
        Q[(Redis Queue)]
    end

    subgraph EP[Execution Plane]
        OH[OpenHands Agent Server]
        ACP[OpenHands ACPAgent]
        BRIDGE[claude-agent-acp]
        BRAIN[Claude Code Runtime]
        WS[Isolated Workspace]
    end

    subgraph PROJ[Project Layer]
        REG[Project Registry]
        ROOT[Local Project Root]
        REMOTE[Optional Git Remote]
    end

    WEB --> API
    VSC --> API
    API --> LG
    API --> REG
    LG <--> DB
    LG <--> Q
    LG --> OH
    REG --> ROOT
    OH --> ACP
    ACP --> BRIDGE
    BRIDGE --> BRAIN
    OH --> WS
    WS --> ROOT
    API -. manual sync .-> REMOTE
```

## Khuyến nghị
- Bắt đầu với một `web app` local làm primary UI, sau đó thêm `VS Code extension` để mở file, gửi lệnh nhanh và xem job status trong IDE.
- Giữ `background local service` độc lập với UI để durability không phụ thuộc vào browser tab hay IDE window.
- Dùng `local task DB` làm nơi giữ transcript, job state, checkpoint, artifact metadata và lịch sử việc đã xử lý ngay từ đầu, không trì hoãn sang phase sau.
