# 05. OpenHands Worker and Local Workspace Runtime

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 0 và là dependency cứng cho các phase sau.

## Mục tiêu block
- Hiện thực `worker contract`, OpenHands session lifecycle, ACP delegation, local workspace materialization, artifact collection và cleanup policy cho local-first.

## Phụ thuộc
- Phụ thuộc `02-compose-base-infrastructure.md`.
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt `worker input/output` dùng `project_id`, `local_root_path`, `git_ref_context`, `sync_policy`.
- Thiết kế workspace riêng theo job.
- Chốt local git contract, local branch policy, local commit policy, optional sync handoff.
- Chốt timeout, heartbeat, cleanup và artifact packaging.

Chưa làm:
- Không chốt UX của web app hay VS Code.

## Interfaces và artifacts
- Worker input:
  - `project_id`, `local_root_path`, `git_ref_context`, `trigger`, `task_goal`, `constraints`, `time_budget`, `approval_policy`, `secrets_scope`, `workspace_profile`, `sync_policy`
- Worker output:
  - `patch_or_commit`, `artifacts`, `logs`, `metrics`, `next_action`, `status`
- Runtime artifacts:
  - workspace snapshot ref
  - diff summary
  - command log
  - execution transcript ref
  - modified files summary

## Các bước hiện thực
1. Chốt boundary giữa `LangGraph`, `OpenHands`, ACP backend.
2. Thiết kế session lifecycle: create workspace, spawn ACP, run task, collect artifacts, close session.
3. Chốt local workspace materialization từ `local_root_path`.
4. Chốt local git strategy cho branch, commit, branch drift.
5. Chốt optional sync handoff artifact thay vì sync trực tiếp trong worker nếu policy không cho phép.
6. Chốt cleanup policy để không rò workspace hay orphan process.

## Acceptance criteria
- Worker contract đủ rõ cho local project workflows.
- Mỗi job có workspace riêng hoặc isolated worktree riêng.
- Có local git contract rõ và không phụ thuộc GitHub-first refs.

## Test plan
- Tạo workspace mới từ project local.
- Sinh patch hoặc local commit theo policy đúng.
- Rơi worker giữa chừng vẫn resume được từ checkpoint.
- PR review-like path không có push/sync credential nếu profile không cho phép.

## Rủi ro và fallback
- Rủi ro: trộn local project root với workspace runtime làm phá source tree thật của người dùng.
- Fallback: nếu chưa đủ chắc, ưu tiên isolated worktree hoặc snapshot workspace thay vì sửa trực tiếp project root.

## Tham chiếu kiến trúc
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [04-error-handling-recovery.md](C:/DATA/simple-coding-multi-agent/docs/04-error-handling-recovery.md)
