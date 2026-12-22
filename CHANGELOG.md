# Changelog

## [1.1.0](https://github.com/SteveOberst/Overwolf-Hook/compare/v1.0.1...v1.1.0) (2026-12-22)


### Features

* check new Overwolf versions automatically ([9e294b4](https://github.com/SteveOberst/Overwolf-Hook/commit/9e294b4da738f94ae886ed8cb6db356e5011b11c))


### Bug Fixes

* place overlays at the requested position ([8fc27d9](https://github.com/SteveOberst/Overwolf-Hook/commit/8fc27d99c68d7ca4302676ef1886061297785370))
* report overlay creation before agent load as not ready ([1ae946f](https://github.com/SteveOberst/Overwolf-Hook/commit/1ae946f4f8705db54fc8780e7edb3739c83a6e8f))
* retry module lookup when discovering game state ([a3dc17b](https://github.com/SteveOberst/Overwolf-Hook/commit/a3dc17bbe65a0365ae95441e9fb18e6406cc786a))
* retry module lookup while Overwolf is starting ([097ddab](https://github.com/SteveOberst/Overwolf-Hook/commit/097ddab47f72855133d1cc715271c6ab7e3601b6))
* support the Overwolf 0.318 agent lifecycle ([374f311](https://github.com/SteveOberst/Overwolf-Hook/commit/374f3115fd9ce81cd078ede6d7f00d80b1e65eb1))

## [1.0.1](https://github.com/SteveOberst/Overwolf-Hook/compare/v1.0.0...v1.0.1) (2026-11-28)


### Bug Fixes

* separate library loading from SDK context creation ([#9](https://github.com/SteveOberst/Overwolf-Hook/issues/9)) ([70c47e5](https://github.com/SteveOberst/Overwolf-Hook/commit/70c47e564c610e8a14a78eec54af6a9f53799fae))

## [1.0.0](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.5.0-beta.1...v1.0.0) (2026-11-27)


### ⚠ BREAKING CHANGES

* replace the beta API with the controller-based native and JVM contract and redesigned Client/Agent transport.

### Features

* prepare Overwolf Hook 1.0.0 ([ef4dd75](https://github.com/SteveOberst/Overwolf-Hook/commit/ef4dd756de196255c678ea4585541b81bd8dd643))

## [0.5.0-beta.1](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.4.0-beta.1...v0.5.0-beta.1) (2026-10-22)


### Features

* add signalled event reception and coroutine SDK ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.4.0-beta.1...v0.5.0-beta.1))


### Bug Fixes

* wake capture startup when its controller exits ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.4.0-beta.1...v0.5.0-beta.1))

## [0.4.0-beta.1](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.3.0-beta.1...v0.4.0-beta.1) (2026-10-21)


### Features

* add bundled JVM SDK and signature-based consumer discovery ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.3.0-beta.1...v0.4.0-beta.1))

## [0.3.0-beta.1](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.2.0-beta.1...v0.3.0-beta.1) (2026-10-21)


### Features

* complete channel discovery and stoppable state and event recording ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.2.0-beta.1...v0.3.0-beta.1))


### Bug Fixes

* record explicit channel inventories including confirmed empty discovery ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.2.0-beta.1...v0.3.0-beta.1))

## [0.2.0-beta.1](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.1.0-beta.1...v0.2.0-beta.1) (2026-10-21)


### ⚠ BREAKING CHANGES

* add passive state access and broaden project to Overwolf Hook

### Features

* add passive state access and broaden project to Overwolf Hook ([changes](https://github.com/SteveOberst/Overwolf-Hook/compare/v0.1.0-beta.1...v0.2.0-beta.1))

## 0.1.0-beta.1 (2026-10-21)


### ⚠ BREAKING CHANGES

* rename project and API to Overwolf Event Hook

### Features

* add native Overwolf event capture and C ABI ([changes](https://github.com/SteveOberst/Overwolf-Event-Hook/tree/v0.1.0-beta.1))
* capture Overwolf event channels without a fixed game ([changes](https://github.com/SteveOberst/Overwolf-Event-Hook/tree/v0.1.0-beta.1))


### Code Refactoring

* rename project and API to Overwolf Event Hook ([changes](https://github.com/SteveOberst/Overwolf-Event-Hook/tree/v0.1.0-beta.1))
