# Agent Instructions

## Repository overview

- This repository is a multi-component ESP32 voice-assistant backend:
  - `main/xiaozhi-server`: Python 3.10 real-time voice/WebSocket core.
  - `main/manager-api`: Java 21 and Spring Boot 3.4 REST management API.
  - `main/manager-web`: Vue 2 management console.
  - `main/manager-mobile`: uni-app v3, Vue 3, Vite, and TypeScript mobile console.
  - `main/digital-human`: independent Python and browser wake-word/test module.
- Keep changes scoped to the owning component unless the task explicitly crosses API, database, and UI boundaries.
- Read the component README and the relevant technical section in `main/README_en.md` before making architectural changes.

## Working conventions

- Start with existing patterns and nearby tests; do not introduce a new framework or abstraction for a small change.
- Preserve backward compatibility for protocols, REST DTOs, database migrations, and deployment configuration.
- Keep API keys and credentials out of source control. Use `data/.config.yaml`, `env/.env.*`, or environment variables for local values.
- Use ASCII in source files unless the existing product text or a test already requires Unicode.
- Do not edit generated build output or installed dependencies. Examples include `dist/`, `node_modules/`, `target/`, `__pycache__/`, and downloaded model files.
- Use the repository's package managers and existing scripts: Maven, npm, and pnpm. The `main/manager-mobile` project declares pnpm; do not substitute npm for it.

## Cross-component changes

- If a REST contract changes, update the Java controller/DTO/service, web/mobile API usage, and relevant tests together.
- If a database column or seed row changes, update the entity/DTO/DAO and every frontend or Python consumer that reads or writes it.
- Keep web and mobile behavior aligned for shared management features, but respect their existing Vue 2 versus Vue 3 implementations.
- Update localized UI text in the relevant i18n files. Do not leave an English-only label in an existing localized flow.
- For MQTT, OTA, WebSocket, MCP, ASR/TTS, and device protocol changes, preserve the wire field names and audio-format assumptions documented in `config.yaml` and the protocol handlers.

## Python: `main/xiaozhi-server`

- Follow the existing provider pattern: implementations belong in `core/providers/<type>/`, with shared interfaces and factories in `core/providers/` or `core/utils/modules_initialize.py`.
- Keep WebSocket connection state isolated in `ConnectionHandler`; do not place one device session's mutable state in a global singleton.
- Use existing async patterns for concurrent audio, HTTP, MCP, and WebSocket work.
- Configuration precedence is `data/.config.yaml` over `config.yaml` for local overrides. Do not add runtime API secrets to `config.yaml`.
- The pytest suite must remain offline by default. `tests/conftest.py` patches configuration and provider traffic; do not bypass this or require live provider keys in normal tests.
- Live provider tests require explicit opt-in through `RUN_LIVE_API_TESTS=1`.
- Place tests beside the subsystem they cover under `tests/`; mirror existing pytest style and fixture setup.

Run focused checks:

```bash
cd main/xiaozhi-server
python -m pytest -q tests/path/to/test_file.py
```

Run the component suite:

```bash
make test-python
```

## Java: `main/manager-api`

- Use the established module layering: `controller -> service -> dao/mapper -> entity/dto`.
- Keep controller request and response types consistent with existing DTO/VO conventions and validate user input at the boundary.
- Preserve Apache Shiro authorization and Redis/MyBatis-Plus behavior; do not bypass existing security filters.
- Use Spring/JUnit patterns already present in `src/test/java`.
- Database changes require both a new timestamped Liquibase SQL file under `src/main/resources/db/changelog/` and a matching `changeSet` entry in `db.changelog-master.yaml`.
- Make schema migrations safe and repeatable on MySQL 8 where possible. Prefer checking `INFORMATION_SCHEMA` before `ALTER TABLE` for migrations that may encounter existing databases.
- Do not place real credentials in `application-dev.yml`, changelog seed data, logs, or test fixtures.

Run focused or full Java checks:

```bash
cd main/manager-api
mvn -B test -DfailIfNoTests=false
mvn -B package -DskipTests=true
```

MySQL and Redis-backed integration tests require local services. Consult `main/manager-api/README.md` before debugging or changing those tests.

## Web: `main/manager-web`

- This is Vue 2 with Vuex, Vue Router, Element UI, SCSS, and Vue CLI.
- Keep reusable UI in `src/components/`, API modules in `src/apis/module/`, and route definitions in `src/router/index.js`.
- Follow existing HTTP and i18n helpers rather than calling backend URLs directly in components.
- Extend contract/source checks or Vitest tests when changing behavior covered by the test suite.

```bash
cd main/manager-web
npm run test
npm run build
```

## Mobile: `main/manager-mobile`

- This is TypeScript-oriented uni-app code. Use Pinia for shared state and `src/http/request/alova.ts` for network behavior.
- Keep page compatibility in mind across H5, Android, iOS, and WeChat Mini Program targets.
- Configure local environment values in `env/.env.development`; never commit real application IDs or server credentials.
- Use pnpm and run platform-neutral checks before platform builds.

```bash
cd main/manager-mobile
pnpm type-check
pnpm lint
pnpm test:snapshot
```

## Testing and verification

- Prefer the smallest test that covers the changed behavior, then run the component suite.
- Use `make test-fast` for the aggregate Python, Java, and web unit-test set.
- Do not enable live external APIs for a routine test run.
- Add or update tests for behavior changes, protocol regressions, migration/contract changes, and UI state bugs.
- Before finishing, review the diff for accidental secrets, generated files, unrelated formatting changes, and changes that invalidate a neighboring component.
