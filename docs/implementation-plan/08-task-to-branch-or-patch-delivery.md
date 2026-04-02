# 08. Task to Branch or Patch Delivery

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 1.
- Đây là capability block đầu tiên tạo ra giá trị end-to-end từ chat task đến patch hoặc local branch.

## Mục tiêu block
- Hiện thực flow `ChatTaskRequested -> planning -> coding -> patch/local branch/local commit` cho project trusted.

## Phụ thuộc
- Phụ thuộc `03-local-control-api-and-project-registry.md`.
- Phụ thuộc `04-langgraph-state-machine-and-local-task-persistence.md`.
- Phụ thuộc `05-openhands-worker-and-local-workspace-runtime.md`.
- Phụ thuộc `06-web-app-and-project-chat-ux.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt task intake policy theo project.
- Chốt planning output, workspace dispatch, artifact review, local branch hoặc patch output.
- Chốt validation loop tối thiểu trước completion.

Chưa làm:
- Không xử lý local quality gate toàn phần hay autofix loop.

## Interfaces và artifacts
- Trigger hỗ trợ:
  - `ChatTaskRequested`
- Output artifacts:
  - patch summary
  - local branch ref hoặc local commit ref
  - execution summary
  - validation result

## Các bước hiện thực
1. Chốt intake policy cho chat task theo project.
2. Chốt planning output: scope, constraints, success condition.
3. Dispatch worker cho coding task.
4. Chốt minimal validation loop.
5. Chốt completion modes: patch-only, local commit, local branch, request human.

## Acceptance criteria
- Từ chat task có thể đi tới patch hoặc local branch trên project trusted.
- Kết quả có summary rõ trong UI và artifact refs đầy đủ.

## Test plan
- Chat task hợp lệ sinh được patch hoặc local branch.
- Task confidence thấp chuyển `waiting_for_human` đúng policy.
- Validation fail được surfaced rõ trong UI.

## Rủi ro và fallback
- Rủi ro: tự commit quá sớm khi người dùng chỉ muốn patch review.
- Fallback: nếu profile chưa rõ, ưu tiên `patch-only` là default output mode.

## Tham chiếu kiến trúc
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
- [06-security-governance.md](C:/DATA/simple-coding-multi-agent/docs/06-security-governance.md)
