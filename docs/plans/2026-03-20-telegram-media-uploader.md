# Telegram Media Uploader Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a publishable standalone `telegram-media-uploader` project in a new directory without modifying the existing running scripts.

**Architecture:** Use a `src/` Python package with clear module boundaries for config, scanning, naming, ffmpeg operations, Telegram API access, upload orchestration, and daemon control. Keep Docker Compose for `telegram-bot-api`, keep the uploader on the host, and provide tests plus deployment documentation.

**Tech Stack:** Python 3.13, `requests`, `unittest`, Docker Compose, `systemd`

---

### Task 1: Create project skeleton and planning assets

**Files:**
- Create: `telegram-media-uploader/README.md`
- Create: `telegram-media-uploader/.gitignore`
- Create: `telegram-media-uploader/pyproject.toml`
- Create: `telegram-media-uploader/docs/plans/2026-03-20-telegram-media-uploader-design.md`
- Create: `telegram-media-uploader/docs/plans/2026-03-20-telegram-media-uploader.md`

**Step 1: Write the failing test**

There is no production code for this task.

**Step 2: Run test to verify it fails**

No test required for this task.

**Step 3: Write minimal implementation**

- Create the new project directory structure and package metadata.
- Save the approved design and this implementation plan.

**Step 4: Run verification**

Run: `find telegram-media-uploader -maxdepth 3 -type f | sort`
Expected: new project structure is visible and contains planning docs.

**Step 5: Commit**

```bash
git add telegram-media-uploader
git commit -m "docs: add telegram media uploader design and project skeleton"
```

### Task 2: Add failing tests for config, scanning, naming, and upload planning

**Files:**
- Create: `telegram-media-uploader/tests/test_config.py`
- Create: `telegram-media-uploader/tests/test_scanner.py`
- Create: `telegram-media-uploader/tests/test_naming.py`
- Create: `telegram-media-uploader/tests/test_uploader.py`

**Step 1: Write the failing test**

- Add tests for:
  - new env names and legacy env fallback
  - date extraction and file scope filtering
  - tag normalization and caption rendering
  - upload plan generation for plain, converted, and split jobs

**Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s telegram-media-uploader/tests -v`
Expected: failures or import errors because the package modules do not exist yet.

**Step 3: Write minimal implementation**

No production code in this task.

**Step 4: Run test to verify it still fails for the expected reason**

Run: `python3 -m unittest discover -s telegram-media-uploader/tests -v`
Expected: failures point to missing package modules or missing symbols.

**Step 5: Commit**

```bash
git add telegram-media-uploader/tests
git commit -m "test: define uploader package behavior"
```

### Task 3: Implement config, models, scanner, and naming modules

**Files:**
- Create: `telegram-media-uploader/src/tg_media_uploader/__init__.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/models.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/compat.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/config.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/scanner.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/naming.py`

**Step 1: Write the failing test**

Use the tests from Task 2.

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest telegram-media-uploader/tests/test_config.py telegram-media-uploader/tests/test_scanner.py telegram-media-uploader/tests/test_naming.py -v`
Expected: failures show missing modules or missing behavior.

**Step 3: Write minimal implementation**

- Add typed config objects and parsing helpers.
- Support `.env` loading and compatibility lookup.
- Add date parsing, scope filtering, extension filtering, tag normalization, and caption building.

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest telegram-media-uploader/tests/test_config.py telegram-media-uploader/tests/test_scanner.py telegram-media-uploader/tests/test_naming.py -v`
Expected: pass.

**Step 5: Commit**

```bash
git add telegram-media-uploader/src/tg_media_uploader telegram-media-uploader/tests
git commit -m "feat: implement core config and naming logic"
```

### Task 4: Implement upload planning and orchestration modules

**Files:**
- Create: `telegram-media-uploader/src/tg_media_uploader/logging_utils.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/uploader.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/telegram_api.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/ffmpeg_ops.py`

**Step 1: Write the failing test**

Use the upload planning tests from Task 2.

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest telegram-media-uploader/tests/test_uploader.py -v`
Expected: failures show missing plan-generation or orchestration behavior.

**Step 3: Write minimal implementation**

- Add upload job planning from config and file metadata.
- Add ffmpeg helpers migrated from the current script.
- Add Telegram API helpers migrated from the current script.
- Keep job planning separately testable from the network side effects.

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest telegram-media-uploader/tests/test_uploader.py -v`
Expected: pass.

**Step 5: Commit**

```bash
git add telegram-media-uploader/src/tg_media_uploader telegram-media-uploader/tests
git commit -m "feat: implement upload planning and runtime helpers"
```

### Task 5: Implement CLI and daemon entry points

**Files:**
- Create: `telegram-media-uploader/src/tg_media_uploader/cli.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/daemon.py`
- Create: `telegram-media-uploader/src/tg_media_uploader/__main__.py`

**Step 1: Write the failing test**

Add or extend tests if the CLI shape is not already covered.

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest discover -s telegram-media-uploader/tests -v`
Expected: failures show missing CLI behavior if tests exist.

**Step 3: Write minimal implementation**

- Add `check`, `run-once`, and `daemon` commands.
- Wire config loading, connectivity checks, and batch execution.
- Add lock file handling and backoff loop for daemon mode.

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest discover -s telegram-media-uploader/tests -v`
Expected: pass.

**Step 5: Commit**

```bash
git add telegram-media-uploader/src/tg_media_uploader telegram-media-uploader/tests
git commit -m "feat: add uploader CLI and daemon mode"
```

### Task 6: Add deployment assets, examples, and documentation

**Files:**
- Create: `telegram-media-uploader/config/uploader.env.example`
- Create: `telegram-media-uploader/config/telegram-bot-api.env.example`
- Create: `telegram-media-uploader/deploy/docker/docker-compose.yml`
- Create: `telegram-media-uploader/deploy/systemd/tg-media-uploader.service`
- Create: `telegram-media-uploader/scripts/install_venv.sh`
- Create: `telegram-media-uploader/scripts/install_systemd_service.sh`
- Create: `telegram-media-uploader/docs/wechat-article.md`
- Create: `telegram-media-uploader/README.md`

**Step 1: Write the failing test**

There is no automated test for these files.

**Step 2: Run test to verify it fails**

No test required for this task.

**Step 3: Write minimal implementation**

- Add safe example configs only.
- Add Docker and `systemd` deployment assets.
- Write the Chinese README and WeChat article.

**Step 4: Run verification**

Run: `find telegram-media-uploader/config telegram-media-uploader/deploy telegram-media-uploader/scripts telegram-media-uploader/docs -maxdepth 3 -type f | sort`
Expected: all publishable assets exist.

**Step 5: Commit**

```bash
git add telegram-media-uploader
git commit -m "docs: add deployment assets and publishing docs"
```

### Task 7: Run final verification

**Files:**
- Verify: `telegram-media-uploader/**`

**Step 1: Write the failing test**

Use the existing automated tests.

**Step 2: Run test to verify it fails**

Not applicable once implementation is complete.

**Step 3: Write minimal implementation**

No code change unless verification exposes defects.

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m unittest discover -s telegram-media-uploader/tests -v`
Expected: all tests pass.

Run: `PYTHONPATH=telegram-media-uploader/src python3 -m tg_media_uploader --help`
Expected: CLI help displays `check`, `run-once`, and `daemon`.

**Step 5: Commit**

```bash
git add telegram-media-uploader
git commit -m "chore: finalize telegram media uploader project"
```
