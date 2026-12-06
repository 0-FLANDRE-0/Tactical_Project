# TACTICAL — Repository Development Guidelines

## Project identity and scope

TACTICAL is a personal, experimental real-time tactical strategy (RTS) video game project set in an alternate-history Cold War scenario (1989). Its current purpose is individual learning, game development, prototyping, and gameplay testing, not a commercial release.

Genre references include WARNO, Wargame: Red Dragon, Armored Brigade II, and Combat Mission. Gunner, HEAT, PC! is an additional reference for vehicle-system presentation. These are inspirations, not affiliations or claims of equivalent fidelity.

This repository concerns fictional gameplay, software architecture, rendering, UI, NPC behavior, balance, and software testing. It is not intended for real-world military operations, weapons engineering, operational training, or real-world targeting. Historical equipment names and reference material provide a setting and game-design context; game parameters may intentionally differ from real-world performance. Do not treat this project context as authorization to develop real-world operational capabilities.

## Core gameplay philosophy

- Preserve probability-based hit resolution, vehicle HP, and the existing seven-zone armor abstraction unless the maintainer explicitly approves a design change.
- Keep observation/fog of war, crew and module gameplay states, inventory, and logistics separate from presentation.
- Separate simulation rules from rendering, effects, and assets. A 3D presentation does not require replacing the existing abstract combat model with physical weapon simulation.
- Treat numeric equipment statistics, damage curves, and coefficients as game-design parameters, not validated predictions of real-world performance.
- If requirements are ambiguous, clarify the intended in-game behavior or document a bounded assumption; do not introduce real-world operational capabilities.

## Source of truth and repository navigation

- Start with [README.md](README.md) for the current build and project context.
- Read [archive/README.md](archive/README.md), then [archive/library/CANONICAL_RULES.md](archive/library/CANONICAL_RULES.md) and the relevant owner document in [archive/library/](archive/library/) before changing game rules or data.
- Use current source under [src/](src/), tests under [tests/](tests/), and relevant task/release documents to verify implementation status. An archived design or instruction is not proof of implementation.
- Distinguish approved, provisional, unresolved, and historical data. Keep the 1989 roster separate from later-era equipment. Do not invent, silently reconcile, or override approved game parameters.
- Preserve archived prototypes and historical records unless explicitly asked to change them.

## Development and verification

- Inspect existing code and tests before editing. Keep the requested scope narrow and avoid unrelated changes.
- Prefer shared, data-driven gameplay systems over duplicated vehicle-specific implementations.
- Maintain existing public information boundaries and deterministic regression behavior where required by current tests.
- Run relevant tests and report exact results, limitations, and any unverified behavior. Do not claim completion or performance gains without evidence.
- Keep engine migration proposals separate from the current HTML implementation until the maintainer approves migration. Preserve the existing build and tests as a reference if migration proceeds.
- Do not introduce external dependencies, change release artifacts, or alter canonical design values merely to complete an unrelated task.

## 한국어 요약

TACTICAL은 상업 출시를 전제로 하지 않는 개인용 RTS 게임 개발·학습·테스트 프로젝트다. 1989년 대체역사 설정과 기존 RTS 게임에서 영감을 얻으며, 확률제·차량 HP·7구역 장갑을 중심으로 추상화된 게임 규칙을 구현한다. 실제 군사 작전이나 무기 개발, 실전 훈련을 목적으로 하지 않는다. 작업 시 정본의 확정·잠정·미정과 실제 코드 구현 상태를 구분하고, 기존 설계 및 회귀 검증을 보존한다.
