# 05. Docker Compose Deployment

## Mục tiêu
- Đưa ra topology `Docker Compose` cho hệ local-first, đủ cụ thể để chạy trên một máy local hoặc lab nội bộ nhỏ.
- Chốt service names, networks, volumes, secret injection và health checks cho `web app`, `local control API`, `background service`, `LangGraph`, `OpenHands` và local state.

## Bối cảnh
Stack này không nhắm tới `HA`, nhưng vẫn cần durability cho workflow dài hạn. Vì vậy:
- `Postgres` giữ durable state cho project, session, job và checkpoint.
- `Redis` làm queue và coordination cache nếu cần.
- `background local service` là process bắt buộc nếu muốn job chạy tiếp khi UI bị đóng.

## Thiết kế
### Service tối thiểu
- `web-app`
- `local-control-api`
- `background-service`
- `langgraph-api`
- `langgraph-worker`
- `postgres`
- `redis`
- `openhands-agent-server`
- `otel-collector`
- `jaeger` hoặc một OTLP backend tương đương

### Topology đề xuất
- `web-app` exposed local cho browser.
- `local-control-api` chỉ cần exposed local loopback hoặc internal network.
- `background-service` không cần public port.
- `langgraph-worker` không cần public port.
- `openhands-agent-server` chỉ nhận traffic nội bộ từ `langgraph-worker`.
- `claude-agent-acp` và `Claude Code runtime` chạy bên trong worker/runtime container, không đặt ở ingress.

### Networks
- `ui-net`: cho `web-app`, `local-control-api`.
- `control-net`: cho `local-control-api`, `background-service`, `langgraph-api`, `langgraph-worker`, `postgres`, `redis`, `otel-collector`.
- `execution-net`: cho `langgraph-worker`, `openhands-agent-server`, `otel-collector`.

### Volumes
- `postgres-data`: durable state cho project, transcript, job, checkpoint, audit.
- `redis-data`: optional nếu muốn warm restart tốt hơn.
- `openhands-workspaces`: lưu workspace cô lập hoặc artifact trung gian.
- `web-app-cache`: optional cho UI assets hoặc local cache.
- `otel-buffer`: optional nếu backend trace tạm unavailable.

### Secrets injection
- Runtime credential, app secret và optional remote sync credential phải inject qua `env_file`, Docker secrets hoặc secret manager local.
- Không hardcode secrets vào image hoặc docs.
- `secrets_scope` phải được ánh xạ theo execution profile, ví dụ:
  - review-only
  - repo-read
  - repo-write
  - sync-allowed

### Dependency order
- `postgres` và `redis` khởi động trước `langgraph-api`, `langgraph-worker` và `background-service`.
- `background-service` nên sẵn sàng trước khi UI gửi task đầu tiên.
- `langgraph-worker` chỉ bắt đầu execution khi `langgraph-api`, `postgres`, `redis`, `openhands-agent-server` đều healthy.

### Health checks
- `postgres`: readiness query đơn giản.
- `redis`: ping.
- `web-app`: `/healthz` hoặc route internal tương đương.
- `local-control-api`: `/healthz`.
- `langgraph-api`: `/healthz`.
- `openhands-agent-server`: health endpoint hoặc lightweight probe.
- `otel-collector`: collector self-metrics hoặc health extension.

### Operational profile
- `web-app` có thể restart mà không ảnh hưởng job đang chạy.
- `background-service` và `langgraph-worker` phải giữ được progress sau khi UI bị đóng.
- Giới hạn CPU và memory theo `workspace_profile` để tránh một job chiếm toàn bộ host.

## Trade-off
- `Docker Compose` phù hợp cho local-first v1, nhưng service supervision sau reboot máy vẫn là bài toán riêng nếu muốn durability qua reboot.
- Tách `web-app` khỏi `background-service` giúp job không phụ thuộc UI, nhưng tăng số process cần chạy.
- Giữ worker runtime và local project root gần nhau giúp hiệu năng tốt hơn, nhưng phải cẩn thận với permission boundary giữa project và workspace cô lập.

## Mermaid
```mermaid
graph TD
    subgraph UI[ui-net]
        WEB[web-app]
        API[local-control-api]
    end

    subgraph CONTROL[control-net]
        BGS[background-service]
        LGA[langgraph-api]
        LGW[langgraph-worker]
        PG[(postgres)]
        RD[(redis)]
        OTL[otel-collector]
        JG[jaeger]
    end

    subgraph EXEC[execution-net]
        OHS[openhands-agent-server]
        RT[worker runtime container]
    end

    WEB --> API
    API --> BGS
    API --> LGA
    LGA <--> PG
    LGA <--> RD
    LGW <--> PG
    LGW <--> RD
    BGS --> LGW
    LGW --> OHS
    OHS --> RT
    WEB --> OTL
    API --> OTL
    BGS --> OTL
    LGW --> OTL
    OHS --> OTL
    OTL --> JG
```

## Khuyến nghị
- Chạy `web-app`, `local-control-api` và `background-service` tách rời để UI đóng không làm rơi job.
- Tách volume rõ cho `postgres` và `openhands-workspaces` ngay từ đầu.
- Chỉ thêm remote sync credential khi người dùng thật sự bật `optional remote sync` cho project.
