# 02. Components

## Mục tiêu
- Mô tả rõ trách nhiệm, ranh giới tin cậy, hướng phụ thuộc và loại state của từng thành phần trong hệ multi-agent local-first.
- Chỉ ra thành phần nào là persistent, thành phần nào là ephemeral, và state nào phải tồn tại bền vững ngay cả khi UI bị đóng.

## Bối cảnh
Kiến trúc local-first có bốn lớp chính:
- `experience layer`: nơi người dùng chat, xem jobs và thao tác với project.
- `control plane`: nhận lệnh từ UI hoặc IDE, quản lý state và orchestration dài hạn.
- `execution plane`: chạy coding agent trong workspace cô lập.
- `project layer`: quản lý local projects, local git state và optional remote sync.

## Thiết kế
### 1. Web App
Vai trò:
- `primary UI` cho chat theo project.
- Hiển thị transcript, job history, checkpoint timeline, approvals, artifacts và trạng thái đang chạy.
- Cho phép đăng ký project local, gửi task mới, resume job, submit decision và yêu cầu sync.

Persistent state:
- Không giữ state nghiệp vụ chính; chỉ render từ `local task DB` qua `local control API`.

### 2. VS Code Extension
Vai trò:
- `IDE integration` đầu tiên cho v1.
- Mở chat panel, gửi task từ project hiện tại, mở file hoặc diff từ artifact, xem job status và approval đang chờ.

Ephemeral state:
- UI state trong IDE, selection context, current file context.

### 3. Local Control API
Vai trò:
- Nhận command từ web app và VS Code extension.
- Chuẩn hóa chúng thành `normalized trigger events` như `ProjectRegistered`, `ChatTaskRequested`, `HumanDecisionSubmitted`.
- Là ingress chính của hệ local-first.

Persistent state:
- Không giữ durable business state; chỉ ghi event và gọi `LangGraph`.

### 4. Project Registry
Vai trò:
- Quản lý danh sách `registered local projects`.
- Lưu metadata như `project_id`, `local_root_path`, `default_branch`, `workspace_profile`, `sync_policy`, `quality_check_profile`.

Persistent state:
- Metadata project, local path, sync settings, project-level preferences.

### 5. LangGraph Runtime
Vai trò:
- `control plane` trung tâm.
- Quyết định state transition của `job lifecycle`.
- Lưu `checkpoint`, điều khiển `retry`, `resume`, timeout, pause và `HITL`.
- Điều phối planning, execution, review, approval wait, recovery và completion.

Persistent state:
- Job state, checkpoint, approval snapshot, event timeline, artifact references.

### 6. Local Task DB / State Store
Vai trò:
- `Postgres` hoặc DB tương đương giữ durable state cho project, session, job, checkpoint, approval, artifact metadata.

Persistent state:
- project registry, session transcript, job timeline, checkpoint snapshot, attempt history, decision history.

### 7. Queue
Vai trò:
- `Redis` hoặc hàng đợi tương đương để đệm task, retry scheduling, delayed execution và worker handoff.

Persistent/ephemeral:
- Semi-durable; chỉ phục vụ scheduling và coordination, không phải nguồn truth của nghiệp vụ.

### 8. Background Local Service
Vai trò:
- Host cho `LangGraph worker`, local control loop và các background jobs.
- Tiếp tục chạy kể cả khi web app hoặc VS Code panel bị đóng.

Ephemeral state:
- Process memory, active subscriptions, in-flight task execution.

### 9. OpenHands Agent Server
Vai trò:
- `worker execution plane`.
- Cấp môi trường thực thi coding task, quản lý workspace, tools, event stream và vòng đời session.
- Nhận yêu cầu thực thi từ `LangGraph`.

Ephemeral state:
- Session runtime, subprocess, terminal state, isolated workspace state.

### 10. OpenHands ACPAgent
Vai trò:
- Adapter trong OpenHands để delegate sang ACP-compatible server.
- Spawn ACP server subprocess và nói chuyện qua JSON-RPC trên `stdin/stdout`.

Ràng buộc quan trọng:
- Context, tools, approval request và model interaction nằm phía ACP server.

### 11. `claude-agent-acp`
Vai trò:
- ACP bridge mặc định đầu tiên.
- Chuyển OpenHands ACP conversation thành session của `Claude Agent SDK` hoặc `Claude Code` runtime.

### 12. Claude Code Runtime
Vai trò:
- `coding brain` và coding runtime phía sau bridge ACP.
- Tạo plan cục bộ, dùng tools, chỉnh sửa code, chạy lệnh và tự quản lý context window nội bộ.

### 13. Local Quality Checks
Vai trò:
- Chạy lint, test, build hoặc check theo `quality_check_profile` của project.
- Phát sinh `LocalCheckFailed` cho flow remediation local.

### 14. Optional Remote Sync
Vai trò:
- Chỉ dùng khi người dùng explicit yêu cầu `ManualSyncRequested`.
- Có thể pull, push hoặc sync branch theo `sync_policy`, nhưng không điều phối core workflow.

### 15. Observability
Vai trò:
- Thu log, metrics, traces từ `local-control-api`, `LangGraph`, `OpenHands`, worker runtime và UI server.
- Dùng `OTel collector` làm điểm gom tín hiệu và đẩy tới backend như `Jaeger` hoặc OTLP-compatible store.

### Hướng phụ thuộc
- `Web App -> Local Control API -> LangGraph -> OpenHands Agent Server`.
- `VS Code Extension -> Local Control API -> LangGraph -> OpenHands Agent Server`.
- `Project Registry -> Local Project Root`.
- `OpenHands Agent Server -> ACPAgent -> claude-agent-acp -> Claude Code runtime`.
- `LangGraph -> Postgres` và `LangGraph -> Redis`.
- `Local Quality Checks -> Local Control API -> LangGraph`.
- `Optional Remote Sync` chỉ được gọi từ `Local Control API` theo explicit user action.

### Worker contract áp dụng cho execution plane
Input:
- `project_id`, `local_root_path`, `git_ref_context`, `trigger`, `task_goal`, `constraints`, `time_budget`, `approval_policy`, `secrets_scope`, `workspace_profile`, `sync_policy`

Output:
- `patch_or_commit`, `artifacts`, `logs`, `metrics`, `next_action`, `status`

## Trade-off
- Thêm `web app` và `background local service` làm kiến trúc đầy đủ hơn cho long-running jobs, nhưng tăng số lượng service cần chạy local.
- Giữ `VS Code extension` là lớp phụ giúp giảm coupling với IDE, nhưng một phần trải nghiệm sẽ phân tách giữa browser và IDE.
- `Project registry` giúp quản lý multi-project tốt hơn, nhưng yêu cầu người dùng đăng ký project thay vì chỉ mở folder ad-hoc.

## Mermaid
```mermaid
graph TD
    subgraph UX[Experience Layer]
        WEB[Web App]
        VSC[VS Code Extension]
    end

    subgraph CP[Control Plane]
        API[Local Control API]
        LGA[LangGraph API]
        LGW[LangGraph Worker]
        DB[(Postgres / Local Task DB)]
        RQ[(Redis)]
        BGS[Background Local Service]
        OBS[OTel Collector]
    end

    subgraph PL[Project Layer]
        REG[Project Registry]
        ROOT[Local Project Root]
        LQC[Local Quality Checks]
        SYNC[Optional Remote Sync]
    end

    subgraph EP[Execution Plane]
        OHS[OpenHands Agent Server]
        ACP[ACPAgent]
        CACP[claude-agent-acp]
        CCR[Claude Code Runtime]
        WS[Isolated Workspace]
    end

    WEB --> API
    VSC --> API
    API --> LGA
    LGA --> LGW
    LGA <--> DB
    LGW <--> DB
    LGA <--> RQ
    LGW <--> RQ
    BGS --> LGW
    API --> REG
    REG --> ROOT
    LQC --> API
    API -. explicit sync .-> SYNC
    LGW --> OHS
    OHS --> ACP
    ACP --> CACP
    CACP --> CCR
    OHS --> WS
    WS --> ROOT
    API --> OBS
    LGW --> OBS
    OHS --> OBS
```

## Khuyến nghị
- Lưu transcript, job lifecycle và checkpoint trong `Postgres`, không lưu ở queue hoặc UI memory.
- Xem `background local service` là thành phần bắt buộc của v1 nếu muốn durability khi đóng giao diện.
- Cô lập `OpenHands` runtime bằng workspace riêng cho từng job hoặc từng project execution context.
- Đặt `Optional Remote Sync` ngoài core workflow để tránh remote side effects không mong muốn.
