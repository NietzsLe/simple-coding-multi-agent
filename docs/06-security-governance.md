# 06. Security and Governance

## Mục tiêu
- Thiết kế security model và governance model đủ mạnh cho hệ local-first, trong đó local project và local task DB là `source of truth`.
- Làm rõ `trust boundary`, `execution profile`, `approval gate`, `optional remote sync` và chính sách cho project local.

## Bối cảnh
Hệ multi-agent local-first không còn phụ thuộc GitHub làm trục vận hành, nhưng vẫn có các rủi ro lớn:
- agent chỉnh sửa code trong local workspace,
- background service tiếp tục chạy khi UI bị đóng,
- secrets được inject vào worker runtime,
- optional remote sync có thể đẩy thay đổi ra ngoài khi người dùng yêu cầu.

## Thiết kế
### Trust boundary
- `Web App` và `VS Code Extension` là UI clients, không phải nơi giữ lifecycle của job.
- `Local Control API`, `LangGraph` và `local task DB` là trusted `control plane` nội bộ.
- `OpenHands Agent Server` và ACP backend phải được xem là `trusted runtime inside isolated sandbox`.
- `local project root` là dữ liệu người dùng và phải được bảo vệ khỏi truy cập chéo giữa các project.
- `optional remote sync` là external side effect, chỉ được phép khi có explicit user action hoặc policy cho phép rõ.

### Rủi ro trọng yếu của `OpenHands ACPAgent`
Theo cách hoạt động của `ACPAgent`, ACP server được spawn như subprocess và giao tiếp qua JSON-RPC trên `stdin/stdout`. Permission requests từ ACP server được auto-approved ở lớp agent integration. Vì vậy:
- ACP server phải được xem là fully trusted trong phạm vi sandbox được cấp.
- Không được chạy ACP backend với broad host access.
- Sandbox phải khóa rõ filesystem, network egress, credentials và execution profile.

### Execution profiles
Các profile tối thiểu:
- review-only: đọc project, phân tích diff, không được commit hoặc sync.
- repo-read: đọc local git state và project metadata, không commit.
- repo-write: được tạo patch hoặc local commit trong project cho phép.
- sync-allowed: được dùng optional remote sync khi có explicit request.

### Secret isolation
- Secrets cấp theo project và theo job profile, không mount toàn cục vào mọi worker.
- Project này không được nhìn thấy secret hoặc workspace của project khác.
- Runtime credential và sync credential phải tách riêng.
- `sync-allowed` không mặc định bật cho mọi project; phải là config rõ của project registry.

### Approval gates
- `ManualSyncRequested` luôn được xem là side effect ngoài local workspace, có thể yêu cầu `waiting_for_human` tùy policy.
- Task confidence thấp, task dài hạn, thay đổi nhạy cảm hoặc sync ra remote phải có gate rõ ràng.
- `HumanDecisionSubmitted` chỉ được nhận qua `web app` hoặc `VS Code extension` và phải được audit.

### Authorization
- Chỉ actor đã xác thực trong UI mới được gửi chat/task cho project.
- Chỉ maintainer hoặc actor nằm trong allowlist của project mới được approve, reject hoặc change scope cho job đang chờ.
- Decision phải mang `decision_source`, `actor`, `decision_time`, `idempotency_key`.

### Auditability
- Mỗi job cần log:
  - `project_id`
  - `session_id`
  - `job_id`
  - actor
  - trigger gốc
  - execution profile đã cấp
  - artifact đã tạo
  - lý do mọi state transition quan trọng
  - approval decision và nguồn quyết định
  - sync action nếu có
- Correlate log giữa UI action, `Local Control API`, LangGraph execution, OpenHands session và optional remote sync.

### Optional remote sync policy
- Remote sync không phải default path của v1.
- Nếu project không bật `sync-allowed`, mọi yêu cầu sync phải bị chặn.
- Nếu sync thất bại, local outcome phải được giữ nguyên và chỉ tạo sync error artifact thay vì rollback mù.

## Trade-off
- Governance chặt làm giảm mức tự động hóa tuyệt đối, nhưng giúp local project không bị side effect ngoài ý muốn.
- `Project-first` authorization rõ hơn cho multi-project, nhưng yêu cầu project registry và actor model chặt chẽ hơn.
- Giữ sync là optional làm v1 an toàn hơn, nhưng buộc người dùng chủ động publish kết quả.

## Mermaid
```mermaid
flowchart TD
    subgraph UserSide[User Side]
        WEB[Web App]
        VSC[VS Code Extension]
        ACTOR[Authenticated Actor]
    end

    subgraph TrustedControl[Trusted Control Plane]
        API[Local Control API]
        LG[LangGraph]
        DB[Local Task DB]
        AUDIT[Audit Log]
    end

    subgraph TrustedSandbox[Trusted Runtime in Isolated Sandbox]
        OH[OpenHands]
        ACP[ACPAgent]
        BR[claude-agent-acp]
        CCR[Claude Code Runtime]
    end

    subgraph ProjectLayer[Project Layer]
        PROJ[Local Project Root]
        SYNC[Optional Remote Sync]
    end

    ACTOR --> WEB
    ACTOR --> VSC
    WEB --> API
    VSC --> API
    API --> LG
    LG --> DB
    LG --> AUDIT
    LG --> OH
    OH --> ACP
    ACP --> BR
    BR --> CCR
    OH --> PROJ
    API -. explicit sync only .-> SYNC
```

## Khuyến nghị
- Dùng execution profile theo project và theo job, không theo kiểu global token.
- Mọi flow local-first phải an toàn ngay cả khi không có remote sync.
- Approval và sync là hai bề mặt side effect cần audit chặt nhất trong v1.
