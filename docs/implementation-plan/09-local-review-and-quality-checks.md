# 09. Local Review and Quality Checks

## Mapping sang roadmap
- Block này phục vụ trực tiếp Phase 2.
- Đây là capability block mở rộng từ task delivery sang local review và local quality gate.

## Mục tiêu block
- Hiện thực review flow local và `quality_check_profile` cho project hiện tại.
- Cung cấp quality findings và review artifacts trong UI mà không phụ thuộc remote PR.

## Phụ thuộc
- Phụ thuộc `05-openhands-worker-and-local-workspace-runtime.md`.
- Phụ thuộc `06-web-app-and-project-chat-ux.md`.
- Phụ thuộc `08-task-to-branch-or-patch-delivery.md`.

## Phạm vi hiện thực
Phải làm:
- Chốt local review mode trên patch, diff hoặc branch local.
- Chốt `quality_check_profile` cho lint, test, build hoặc custom checks.
- Chốt findings summary và severity taxonomy trong UI.

Chưa làm:
- Không publish status check lên remote PR trong v1.

## Interfaces và artifacts
- Input artifacts:
  - patch ref
  - local branch ref
  - modified files summary
  - quality runner output
- Output artifacts:
  - findings summary
  - severity tag
  - remediation candidate
  - review comment style summary cho UI

## Các bước hiện thực
1. Chốt local review trigger sau task delivery hoặc manual request.
2. Chốt `quality_check_profile` theo project.
3. Thiết kế findings schema dùng chung cho UI và LangGraph.
4. Chốt policy path từ review finding sang remediation candidate.
5. Chốt hiển thị review artifacts trong web app và IDE.

## Acceptance criteria
- Có local quality gate và review artifacts rõ cho patch hoặc branch local.
- Có đường đi rõ từ finding sang remediation candidate cho block autofix.

## Test plan
- Patch hoặc branch local sinh review findings đúng schema.
- Quality runner fail tách bạch với infra failure.
- UI hiển thị severity và remediation candidate rõ ràng.

## Rủi ro và fallback
- Rủi ro: findings quá nhiễu làm UX chat khó theo dõi.
- Fallback: nếu review AI còn nhiễu, ưu tiên quality checks deterministic là gate chính.

## Tham chiếu kiến trúc
- [02-components.md](C:/DATA/simple-coding-multi-agent/docs/02-components.md)
- [03-workflows.md](C:/DATA/simple-coding-multi-agent/docs/03-workflows.md)
