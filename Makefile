.PHONY: help sync sync-codex-plugins check-codex-plugins validate validate-strict validate-yaml validate-json validate-structure validate-mcp validate-mcp-strict clean test test-codex-skills test-codex-installer lint-codex-skills lint-codex-installer typecheck-codex-skills typecheck-codex-installer format-codex-skills format-codex-installer format-codex-skills-check format-codex-installer-check manage-codex-skills test-tmux-build test-tmux test-tmux-local test-tmux-shell test-session-registry test-session-registry-local test-registry test-create-session test-list-sessions test-cleanup-sessions test-session-integration test-playwright-build test-playwright test-playwright-local test-playwright-shell lint lint-python lint-python-fix lint-shellcheck lint-shellcheck-strict lint-fix type-check format format-check format-playwright format-playwright-check lint-playwright setup-linear lint-typescript typecheck-typescript format-typescript format-check-typescript test-linear test-chrome-cdp lint-chrome-cdp format-chrome-cdp format-chrome-cdp-check typecheck-chrome-cdp build-react-bp validate-react-bp test-react-bp lint-react-bp format-react-bp format-react-bp-check typecheck-react-bp test-sequential-thinking test-file-search test-fuzzy-search test-sqlite

# Default target
.DEFAULT_GOAL := help

# Colors for output
CYAN := \033[0;36m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

UV ?= uv
# An empty --config-file replaces every discovered uv config (system, user and
# project), so a machine-wide /etc/uv/uv.toml index cannot rewrite uv.lock.
# Unlike --no-config, it keeps uv's discovery of .python-version, so the project
# env uses the pinned Python, not the first interpreter on the machine.
UV_RUN ?= $(UV) run --config-file /dev/null --locked
UV_SYNC ?= $(UV) sync --config-file /dev/null --locked

help: ## Show this help message
	@echo "$(CYAN)Claude Marketplace - Makefile Commands$(NC)"
	@echo ""
	@echo "$(GREEN)Setup:$(NC)"
	@grep -E '^(sync|sync-codex-plugins|check-codex-plugins|init|manage-codex-skills|install-antigravity-skills|manage-antigravity-skills):.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-30s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(GREEN)Validation:$(NC)"
	@grep -E '^validate.*:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-30s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(GREEN)Testing:$(NC)"
	@grep -E '^test.*:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-30s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(GREEN)Development:$(NC)"
	@grep -E '^(lint|format|typecheck|type-check|clean)(-[a-z]+)*:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-30s$(NC) %s\n", $$1, $$2}'
	@echo ""

sync: ## Sync dependencies with uv (manual - uv run does this automatically)
	@echo "$(CYAN)Syncing dependencies with uv...$(NC)"
	$(UV_SYNC)
	@echo "$(GREEN)✓ Dependencies synced$(NC)"

sync-codex-plugins: ## Generate Codex plugin manifests and marketplace from Claude metadata
	@./scripts/sync_codex_plugins.py

check-codex-plugins: ## Check generated Codex plugin manifests and marketplace are current
	@./scripts/sync_codex_plugins.py --check

validate: ## Run all validation checks
	@echo "$(CYAN)Running all validation checks...$(NC)"
	@$(UV_RUN) scripts/validators/validate_all.py

validate-strict: ## Run all validation checks in strict mode (fail on warnings)
	@echo "$(CYAN)Running all validation checks (strict mode)...$(NC)"
	@$(UV_RUN) scripts/validators/validate_all.py --strict

validate-yaml: ## Validate YAML frontmatter in SKILL.md files
	@echo "$(CYAN)Validating YAML frontmatter...$(NC)"
	@$(UV_RUN) scripts/validators/validate_yaml.py

validate-yaml-strict: ## Validate YAML frontmatter (strict mode)
	@echo "$(CYAN)Validating YAML frontmatter (strict mode)...$(NC)"
	@$(UV_RUN) scripts/validators/validate_yaml.py --strict

validate-json: ## Validate JSON manifests (plugin.json, marketplace.json)
	@echo "$(CYAN)Validating JSON manifests...$(NC)"
	@$(UV_RUN) scripts/validators/validate_json.py --all

validate-json-strict: ## Validate JSON manifests (strict mode)
	@echo "$(CYAN)Validating JSON manifests (strict mode)...$(NC)"
	@$(UV_RUN) scripts/validators/validate_json.py --all --strict

validate-structure: ## Validate file structure and naming conventions
	@echo "$(CYAN)Validating file structure...$(NC)"
	@$(UV_RUN) scripts/validators/validate_structure.py

validate-structure-strict: ## Validate file structure (strict mode)
	@echo "$(CYAN)Validating file structure (strict mode)...$(NC)"
	@$(UV_RUN) scripts/validators/validate_structure.py --strict

validate-mcp: ## Validate MCP namespaced tool ids fit the 64-char limit
	@echo "$(CYAN)Validating MCP tool-name lengths...$(NC)"
	@$(UV_RUN) scripts/validators/validate_mcp_tool_names.py

validate-mcp-strict: ## Validate MCP tool-name lengths (strict mode)
	@echo "$(CYAN)Validating MCP tool-name lengths (strict mode)...$(NC)"
	@$(UV_RUN) scripts/validators/validate_mcp_tool_names.py --strict

test: ## Run all tests (pytest + vitest)
	@echo "$(CYAN)Running tests...$(NC)"
	@if find tests -name 'test_*.py' -type f | grep -q .; then \
		$(UV_RUN) pytest tests/ -v; \
	else \
		echo "$(YELLOW)No Python tests found - skipping pytest$(NC)"; \
		echo "$(YELLOW)Bash tests are located in tests/bash/ (run with make test-tmux)$(NC)"; \
	fi
	@$(MAKE) test-linear

test-cov: ## Run tests with coverage report
	@echo "$(CYAN)Running tests with coverage...$(NC)"
	@if find tests -name 'test_*.py' -type f | grep -q .; then \
		$(UV_RUN) pytest tests/ -v --cov=scripts --cov-report=html --cov-report=term; \
	else \
		echo "$(YELLOW)No Python tests found - skipping pytest with coverage$(NC)"; \
		echo "$(YELLOW)Bash tests are located in tests/bash/ (run with make test-tmux)$(NC)"; \
	fi

CODEX_SKILLS_FILES := scripts/install_codex_skills.py scripts/manage_codex_skills.py scripts/sync_codex_plugins.py tests/test_install_codex_skills.py tests/test_manage_codex_skills.py tests/test_sync_codex_plugins.py

ANTIGRAVITY_SKILLS_FILES := scripts/install_antigravity_skills.py tests/test_install_antigravity_skills.py

JEV_FILES := plugins/jev/skills/jev/scripts/jev.py tests/test_jev.py

TEST_SLOC_CUT_FILES := plugins/test-sloc-cut/skills/test-sloc-cut/scripts/coverage_map.py plugins/test-sloc-cut/skills/test-sloc-cut/scripts/fact_matrix.py tests/test_test_sloc_cut.py

TEST_AUDIT_FILES := plugins/test-audit/skills/test-audit/scripts/scan_smells.py plugins/test-audit/skills/test-audit/scripts/find_seams.py tests/test_test_audit.py

DELETE_COMMENT_FILES := plugins/delete-comment/skills/delete-comment/scripts/comments.py tests/test_delete_comment.py

DOC_QUALITY_FILES := plugins/doc-quality/skills/doc-quality/scripts/doc_links.py plugins/doc-quality/skills/doc-quality/scripts/doc_metrics.py plugins/doc-quality/skills/doc-quality/scripts/doc_quality.py tests/test_doc_links.py tests/test_doc_metrics.py tests/test_doc_quality.py

STATECHART_SCRIPTS := plugins/statechart/skills/statechart/scripts

STATECHART_FILES := $(STATECHART_SCRIPTS) tests/test_statechart.py

.PHONY: test-statechart lint-statechart typecheck-statechart format-statechart format-statechart-check

test-statechart: lint-statechart typecheck-statechart format-statechart-check ## Check the statechart command against its recorded TLC corpus offline
	@$(UV_RUN) pytest tests/test_statechart.py --no-cov

lint-statechart: ## Run Ruff on the statechart command and its tests
	@$(UV_RUN) ruff check $(STATECHART_FILES)

typecheck-statechart: ## Run ty on the statechart command and its tests
	@$(UV_RUN) ty check --extra-search-path $(STATECHART_SCRIPTS) $(STATECHART_FILES)

format-statechart: ## Format the statechart command and its tests with Ruff
	@$(UV_RUN) ruff format $(STATECHART_FILES)

format-statechart-check: ## Check statechart formatting with Ruff
	@$(UV_RUN) ruff format --check $(STATECHART_FILES)

SPOCK_SCRIPTS := plugins/spock/skills/spock/scripts

SPOCK_FILES := $(SPOCK_SCRIPTS) tests/test_spock_trace_to_mermaid.py

.PHONY: test-spock lint-spock typecheck-spock format-spock format-spock-check

test-spock: lint-spock typecheck-spock format-spock-check ## Check the spock trace-to-Mermaid helper and its tests offline
	@$(UV_RUN) pytest tests/test_spock_trace_to_mermaid.py --no-cov

lint-spock: ## Run Ruff on the spock helper script and its tests
	@$(UV_RUN) ruff check $(SPOCK_FILES)

typecheck-spock: ## Run ty on the spock helper script and its tests
	@$(UV_RUN) ty check --extra-search-path $(SPOCK_SCRIPTS) $(SPOCK_FILES)

format-spock: ## Format the spock helper script and its tests with Ruff
	@$(UV_RUN) ruff format $(SPOCK_FILES)

format-spock-check: ## Check spock formatting with Ruff
	@$(UV_RUN) ruff format --check $(SPOCK_FILES)

.PHONY: test-doc-quality lint-doc-quality typecheck-doc-quality format-doc-quality format-doc-quality-check

test-doc-quality: lint-doc-quality typecheck-doc-quality format-doc-quality-check ## Verify Markdown review and preservation checks offline
	@$(UV_RUN) pytest tests/test_doc_metrics.py tests/test_doc_quality.py tests/test_doc_links.py --no-cov

lint-doc-quality: ## Run Ruff on the Markdown review helper and tests
	@$(UV_RUN) ruff check $(DOC_QUALITY_FILES)

typecheck-doc-quality: ## Run ty on the Markdown review helper and tests
	@$(UV_RUN) ty check $(DOC_QUALITY_FILES)

format-doc-quality: ## Format Markdown review Python
	@$(UV_RUN) ruff format $(DOC_QUALITY_FILES)

format-doc-quality-check: ## Check Markdown review formatting
	@$(UV_RUN) ruff format --check $(DOC_QUALITY_FILES)

.PHONY: test-jev lint-jev typecheck-jev format-jev format-jev-check

test-jev: lint-jev typecheck-jev format-jev-check ## Check the general Jev helper and run offline contract tests
	@$(UV_RUN) pytest tests/test_jev.py --no-cov

lint-jev: ## Run Ruff on the general Jev helper and tests
	@$(UV_RUN) ruff check $(JEV_FILES)

typecheck-jev: ## Run ty on the general Jev helper and tests
	@$(UV_RUN) ty check $(JEV_FILES)

format-jev: ## Format the general Jev helper and tests with Ruff
	@$(UV_RUN) ruff format $(JEV_FILES)

format-jev-check: ## Check general Jev helper formatting with Ruff
	@$(UV_RUN) ruff format --check $(JEV_FILES)

.PHONY: test-test-sloc-cut lint-test-sloc-cut typecheck-test-sloc-cut format-test-sloc-cut format-test-sloc-cut-check

test-test-sloc-cut: lint-test-sloc-cut typecheck-test-sloc-cut format-test-sloc-cut-check ## Check the coverage map against real per-test pytest-cov runs
	@$(UV_RUN) pytest tests/test_test_sloc_cut.py --no-cov

lint-test-sloc-cut: ## Run Ruff on the coverage map and its tests
	@$(UV_RUN) ruff check $(TEST_SLOC_CUT_FILES)

typecheck-test-sloc-cut: ## Run ty on the coverage map and its tests
	@$(UV_RUN) ty check $(TEST_SLOC_CUT_FILES)

format-test-sloc-cut: ## Format the coverage map and its tests with Ruff
	@$(UV_RUN) ruff format $(TEST_SLOC_CUT_FILES)

format-test-sloc-cut-check: ## Check coverage map formatting with Ruff
	@$(UV_RUN) ruff format --check $(TEST_SLOC_CUT_FILES)

.PHONY: test-test-audit lint-test-audit typecheck-test-audit format-test-audit format-test-audit-check

test-test-audit: lint-test-audit typecheck-test-audit format-test-audit-check ## Check the smell scanner, seam finder and pattern examples
	@$(UV_RUN) pytest tests/test_test_audit.py --no-cov

lint-test-audit: ## Run Ruff on the test-audit scripts and their tests
	@$(UV_RUN) ruff check $(TEST_AUDIT_FILES)

typecheck-test-audit: ## Run ty on the test-audit scripts and their tests
	@$(UV_RUN) ty check $(TEST_AUDIT_FILES)

format-test-audit: ## Format the test-audit scripts and their tests with Ruff
	@$(UV_RUN) ruff format $(TEST_AUDIT_FILES)

format-test-audit-check: ## Check test-audit formatting with Ruff
	@$(UV_RUN) ruff format --check $(TEST_AUDIT_FILES)

.PHONY: test-delete-comment lint-delete-comment typecheck-delete-comment format-delete-comment format-delete-comment-check

test-delete-comment: lint-delete-comment typecheck-delete-comment format-delete-comment-check ## Check the comment scanner and safe delete
	@$(UV_RUN) pytest tests/test_delete_comment.py --no-cov

lint-delete-comment: ## Run Ruff on the delete-comment scanner and its tests
	@$(UV_RUN) ruff check $(DELETE_COMMENT_FILES)

typecheck-delete-comment: ## Run ty on the delete-comment scanner and its tests
	@$(UV_RUN) ty check $(DELETE_COMMENT_FILES)

format-delete-comment: ## Format the delete-comment scanner and its tests with Ruff
	@$(UV_RUN) ruff format $(DELETE_COMMENT_FILES)

format-delete-comment-check: ## Check delete-comment formatting with Ruff
	@$(UV_RUN) ruff format --check $(DELETE_COMMENT_FILES)

test-codex-skills: lint-codex-skills typecheck-codex-skills format-codex-skills-check check-codex-plugins ## Run Codex skill/plugin checks and unit tests
	@echo "$(CYAN)Running Codex skills tests...$(NC)"
	@$(UV_RUN) pytest tests/test_install_codex_skills.py tests/test_manage_codex_skills.py tests/test_sync_codex_plugins.py -v

test-codex-installer: test-codex-skills ## Alias for Codex skills checks and tests

lint-codex-skills: ## Run Ruff on Codex skills scripts
	@echo "$(CYAN)Linting Codex skills scripts with Ruff...$(NC)"
	@$(UV_RUN) ruff check $(CODEX_SKILLS_FILES)

lint-codex-installer: lint-codex-skills ## Alias for Codex skills Ruff checks

typecheck-codex-skills: ## Run ty on Codex skills scripts
	@echo "$(CYAN)Type checking Codex skills scripts with ty...$(NC)"
	@$(UV_RUN) ty check $(CODEX_SKILLS_FILES)

typecheck-codex-installer: typecheck-codex-skills ## Alias for Codex skills ty checks

format-codex-skills: ## Format Codex skills scripts with Ruff
	@echo "$(CYAN)Formatting Codex skills scripts with Ruff...$(NC)"
	@$(UV_RUN) ruff format $(CODEX_SKILLS_FILES)

format-codex-installer: format-codex-skills ## Alias for Codex skills formatting

format-codex-skills-check: ## Check Codex skills script formatting with Ruff
	@echo "$(CYAN)Checking Codex skills script formatting with Ruff...$(NC)"
	@$(UV_RUN) ruff format --check $(CODEX_SKILLS_FILES)

format-codex-installer-check: format-codex-skills-check ## Alias for Codex skills format checks

manage-codex-skills: ## Open the interactive Codex skills manager
	@./scripts/manage_codex_skills.py

.PHONY: install-antigravity-skills manage-antigravity-skills test-antigravity-skills lint-antigravity-skills typecheck-antigravity-skills format-antigravity-skills format-antigravity-skills-check

install-antigravity-skills: ## Install marketplace skills globally into Antigravity (~/.gemini/config/skills)
	@./scripts/install_antigravity_skills.py $(SKILLS)

manage-antigravity-skills: ## Open the interactive Antigravity skills manager
	@./scripts/install_antigravity_skills.py --interactive

test-antigravity-skills: lint-antigravity-skills typecheck-antigravity-skills format-antigravity-skills-check ## Run Antigravity skills checks and unit tests
	@echo "$(CYAN)Running Antigravity skills tests...$(NC)"
	@$(UV_RUN) pytest tests/test_install_antigravity_skills.py --no-cov -v

lint-antigravity-skills: ## Run Ruff on Antigravity skills script and tests
	@echo "$(CYAN)Linting Antigravity skills script with Ruff...$(NC)"
	@$(UV_RUN) ruff check $(ANTIGRAVITY_SKILLS_FILES)

typecheck-antigravity-skills: ## Run ty on Antigravity skills script and tests
	@echo "$(CYAN)Type checking Antigravity skills script with ty...$(NC)"
	@$(UV_RUN) ty check $(ANTIGRAVITY_SKILLS_FILES)

format-antigravity-skills: ## Format Antigravity skills script and tests with Ruff
	@echo "$(CYAN)Formatting Antigravity skills script with Ruff...$(NC)"
	@$(UV_RUN) ruff format $(ANTIGRAVITY_SKILLS_FILES)

format-antigravity-skills-check: ## Check Antigravity skills script formatting with Ruff
	@echo "$(CYAN)Checking Antigravity skills script formatting with Ruff...$(NC)"
	@$(UV_RUN) ruff format --check $(ANTIGRAVITY_SKILLS_FILES)

# Docker configuration for tmux tests
DOCKER_IMAGE := tmux-tests
DOCKER_RUN_OPTS ?= --rm -t
DOCKER_RUN := docker run $(DOCKER_RUN_OPTS) -v $(PWD):/workspace:ro -w /workspace $(DOCKER_IMAGE)

# Tmux test groups
TMUX_BASE_TESTS := pane-health wait-for-text find-sessions safe-send
TMUX_SESSION_REGISTRY_TESTS := registry create-session list-sessions cleanup-sessions kill-session session-integration
TMUX_TESTS := $(TMUX_BASE_TESTS) $(TMUX_SESSION_REGISTRY_TESTS)

# Helper macros for running tests
define run_test_docker
	@echo ""
	@echo "$(YELLOW)Running $1.sh tests...$(NC)"
	$(DOCKER_RUN) tests/bash/test-$1.sh
endef

define run_test_local
	@echo ""
	@echo "$(YELLOW)Running $1.sh tests...$(NC)"
	tests/bash/test-$1.sh
endef

test-tmux-build: ## Build Docker image for tmux tests
	@echo "$(CYAN)Building Docker image for tmux tests...$(NC)"
	docker build -f tests/Dockerfile.tests -t $(DOCKER_IMAGE) .
	@echo "$(GREEN)✓ Docker image built: $(DOCKER_IMAGE)$(NC)"

test-tmux: test-tmux-build ## Run all tmux tool tests in Docker
	@echo "$(CYAN)Running all tmux tests in Docker...$(NC)"
	$(foreach t,$(TMUX_TESTS),$(call run_test_docker,$(t)))
	@echo ""
	@echo "$(GREEN)✓ All tmux tests passed ($(words $(TMUX_TESTS)) test suites)$(NC)"

test-session-registry: test-tmux-build ## Run tmux session registry tests in Docker
	@echo "$(CYAN)Running tmux session registry tests in Docker...$(NC)"
	$(foreach t,$(TMUX_SESSION_REGISTRY_TESTS),$(call run_test_docker,$(t)))
	@echo ""
	@echo "$(GREEN)✓ Session registry tests passed ($(words $(TMUX_SESSION_REGISTRY_TESTS)) test suites)$(NC)"

test-tmux/%: test-tmux-build ## Run specific tmux test (e.g., make test-tmux/pane-health)
	@echo "$(CYAN)Running tmux test: $*$(NC)"
	$(DOCKER_RUN) tests/bash/test-$*.sh

test-tmux-local: ## Run tmux tests locally (without Docker)
	@echo "$(CYAN)Running tmux tests locally...$(NC)"
	$(foreach t,$(TMUX_TESTS),$(call run_test_local,$(t)))
	@echo ""
	@echo "$(GREEN)✓ All tmux tests passed ($(words $(TMUX_TESTS)) test suites)$(NC)"

test-session-registry-local: ## Run session registry tests locally (without Docker)
	@echo "$(CYAN)Running session registry tests locally...$(NC)"
	$(foreach t,$(TMUX_SESSION_REGISTRY_TESTS),$(call run_test_local,$(t)))
	@echo ""
	@echo "$(GREEN)✓ Session registry tests passed ($(words $(TMUX_SESSION_REGISTRY_TESTS)) test suites)$(NC)"

# Individual test targets (Docker)
test-registry: test-tmux-build ## Run registry library tests in Docker
	$(call run_test_docker,registry)

test-create-session: test-tmux-build ## Run create-session.sh tests in Docker
	$(call run_test_docker,create-session)

test-list-sessions: test-tmux-build ## Run list-sessions.sh tests in Docker
	$(call run_test_docker,list-sessions)

test-cleanup-sessions: test-tmux-build ## Run cleanup-sessions.sh tests in Docker
	$(call run_test_docker,cleanup-sessions)

test-kill-session: test-tmux-build ## Run kill-session.sh tests in Docker
	$(call run_test_docker,kill-session)

test-session-integration: test-tmux-build ## Run session integration tests in Docker
	$(call run_test_docker,session-integration)

test-tmux-shell: test-tmux-build ## Open interactive shell in tmux test container
	@echo "$(CYAN)Opening shell in tmux test container...$(NC)"
	@echo "$(YELLOW)Run tests with: ./tests/bash/test-*.sh$(NC)"
	@docker run --rm -it -v $(PWD):/workspace:ro -w /workspace $(DOCKER_IMAGE) /bin/bash

# Playwright test configuration
PLAYWRIGHT_DOCKER_IMAGE := playwright-tests
PLAYWRIGHT_DOCKER_RUN := docker run --rm -t -v $(PWD):/workspace:ro -w /workspace $(PLAYWRIGHT_DOCKER_IMAGE)

test-playwright-build: ## Build Docker image for playwright tests
	@echo "$(CYAN)Building Docker image for playwright tests...$(NC)"
	docker build -f tests/Dockerfile.playwright -t $(PLAYWRIGHT_DOCKER_IMAGE) .
	@echo "$(GREEN)✓ Docker image built: $(PLAYWRIGHT_DOCKER_IMAGE)$(NC)"

test-playwright: test-playwright-build ## Run playwright tests in Docker
	@echo "$(CYAN)Running playwright tests in Docker...$(NC)"
	$(PLAYWRIGHT_DOCKER_RUN) tests/bash/test-playwright.sh
	@echo "$(GREEN)✓ Playwright tests passed$(NC)"

test-playwright-local: ## Run playwright tests locally (requires browser installed)
	@echo "$(CYAN)Running playwright tests locally...$(NC)"
	@echo "$(YELLOW)Note: Requires playwright browsers to be installed$(NC)"
	tests/bash/test-playwright.sh
	@echo "$(GREEN)✓ Playwright tests passed$(NC)"

test-playwright-shell: test-playwright-build ## Open interactive shell in playwright test container
	@echo "$(CYAN)Opening shell in playwright test container...$(NC)"
	@docker run --rm -it -v $(PWD):/workspace:ro -w /workspace $(PLAYWRIGHT_DOCKER_IMAGE) /bin/bash

lint: ## Run all linting checks (ruff + shellcheck + eslint)
	@echo "$(CYAN)Running all linting checks...$(NC)"
	@$(MAKE) lint-python
	@$(MAKE) lint-shellcheck
	@$(MAKE) lint-typescript

lint-python: ## Run Python linting checks (ruff)
	@echo "$(CYAN)Running Python linting checks...$(NC)"
	@$(UV_RUN) ruff check scripts/ tests/

lint-python-fix: ## Fix Python linting issues automatically
	@echo "$(CYAN)Fixing Python linting issues...$(NC)"
	@$(UV_RUN) ruff check --fix scripts/ tests/

lint-shellcheck: ## Run shellcheck on all bash scripts (report only)
	@echo "$(CYAN)Running shellcheck on bash scripts...$(NC)"
	@echo "$(YELLOW)Checking plugin scripts...$(NC)"
	@find plugins/*/tools -name "*.sh" -type f -print0 | xargs -0 shellcheck --color=auto || true
	@echo "$(YELLOW)Checking test scripts...$(NC)"
	@find tests/bash -name "*.sh" -type f -print0 2>/dev/null | xargs -0 shellcheck --color=auto || true
	@echo "$(GREEN)✓ Shellcheck completed$(NC)"

lint-shellcheck-strict: ## Run shellcheck on all bash scripts (fail on issues)
	@echo "$(CYAN)Running shellcheck on bash scripts (strict mode)...$(NC)"
	@echo "$(YELLOW)Checking plugin scripts...$(NC)"
	@find plugins/*/tools -name "*.sh" -type f -print0 | xargs -0 shellcheck --color=auto
	@echo "$(YELLOW)Checking test scripts...$(NC)"
	@find tests/bash -name "*.sh" -type f -print0 2>/dev/null | xargs -0 shellcheck --color=auto
	@echo "$(GREEN)✓ All shellcheck checks passed$(NC)"

lint-fix: lint-python-fix ## Fix linting issues automatically (Python only)

type-check: ## Run type checking (ty + tsc)
	@echo "$(CYAN)Running type checks with ty...$(NC)"
	@$(UV_RUN) ty check scripts/ tests/
	@$(MAKE) typecheck-typescript

format: ## Format code (Ruff + Prettier)
	@echo "$(CYAN)Formatting Python code with Ruff...$(NC)"
	@$(UV_RUN) ruff format scripts/ tests/
	@$(MAKE) format-typescript

format-check: ## Check code formatting without making changes
	@echo "$(CYAN)Checking code formatting...$(NC)"
	@$(UV_RUN) ruff format --check scripts/ tests/
	@$(MAKE) format-check-typescript

# Playwright Python scripts
PLAYWRIGHT_SCRIPTS := plugins/playwright/scripts

format-playwright: ## Format playwright scripts with ruff
	@echo "$(CYAN)Formatting playwright scripts with ruff...$(NC)"
	@$(UV_RUN) ruff format $(PLAYWRIGHT_SCRIPTS)/
	@echo "$(GREEN)✓ Playwright scripts formatted$(NC)"

format-playwright-check: ## Check playwright script formatting
	@echo "$(CYAN)Checking playwright script formatting...$(NC)"
	@$(UV_RUN) ruff format --check $(PLAYWRIGHT_SCRIPTS)/

lint-playwright: ## Type check playwright scripts with ty
	@echo "$(CYAN)Type checking playwright scripts with ty...$(NC)"
	@$(UV_RUN) ty check $(PLAYWRIGHT_SCRIPTS)/

# Linear plugin TypeScript targets
setup-linear: ## Install linear plugin dependencies
	@echo "$(CYAN)Installing linear plugin dependencies...$(NC)"
	cd plugins/linear && npm install --no-fund --no-audit
	@echo "$(GREEN)✓ Linear plugin dependencies installed$(NC)"

lint-typescript: ## Run ESLint on TypeScript files
	@echo "$(CYAN)Running ESLint on TypeScript files...$(NC)"
	cd plugins/linear && npx eslint scripts/

typecheck-typescript: ## Run TypeScript type checker
	@echo "$(CYAN)Running TypeScript type checker...$(NC)"
	cd plugins/linear && npx tsc --noEmit

format-typescript: ## Format TypeScript files with Prettier
	@echo "$(CYAN)Formatting TypeScript files with Prettier...$(NC)"
	cd plugins/linear && npx prettier --write 'scripts/**/*.ts'

format-check-typescript: ## Check TypeScript formatting
	@echo "$(CYAN)Checking TypeScript formatting...$(NC)"
	cd plugins/linear && npx prettier --check 'scripts/**/*.ts'

test-linear: ## Run linear plugin tests
	@echo "$(CYAN)Running linear plugin tests...$(NC)"
	cd plugins/linear && npx vitest run

# Chrome CDP plugin Python targets
CHROME_CDP_SRC := plugins/chrome-cdp/src/chrome_cdp
CHROME_CDP_TESTS := plugins/chrome-cdp/tests

test-chrome-cdp: ## Run chrome-cdp plugin tests
	@echo "$(CYAN)Running chrome-cdp plugin tests...$(NC)"
	cd plugins/chrome-cdp && uv run --isolated pytest tests/ -v
	@echo "$(GREEN)✓ Chrome CDP tests passed$(NC)"

lint-chrome-cdp: ## Run ruff check on chrome-cdp plugin
	@echo "$(CYAN)Linting chrome-cdp plugin...$(NC)"
	@$(UV_RUN) ruff check $(CHROME_CDP_SRC)/ $(CHROME_CDP_TESTS)/
	@echo "$(GREEN)✓ Chrome CDP lint passed$(NC)"

format-chrome-cdp: ## Format chrome-cdp plugin with ruff
	@echo "$(CYAN)Formatting chrome-cdp plugin...$(NC)"
	@$(UV_RUN) ruff format $(CHROME_CDP_SRC)/ $(CHROME_CDP_TESTS)/
	@echo "$(GREEN)✓ Chrome CDP formatted$(NC)"

format-chrome-cdp-check: ## Check chrome-cdp plugin formatting
	@echo "$(CYAN)Checking chrome-cdp formatting...$(NC)"
	@$(UV_RUN) ruff format --check $(CHROME_CDP_SRC)/ $(CHROME_CDP_TESTS)/

typecheck-chrome-cdp: ## Run ty type check on chrome-cdp plugin
	@echo "$(CYAN)Type checking chrome-cdp plugin...$(NC)"
	@$(UV_RUN) ty check $(CHROME_CDP_SRC)/
	@echo "$(GREEN)✓ Chrome CDP type check passed$(NC)"

# React Best Practices plugin targets
REACT_BP_DIR := plugins/react-best-practices
REACT_BP_SCRIPTS := $(REACT_BP_DIR)/scripts
REACT_BP_TESTS := $(REACT_BP_DIR)/tests

build-react-bp: ## Build React Best Practices AGENTS.md from rules
	@echo "$(CYAN)Building React Best Practices AGENTS.md...$(NC)"
	cd $(REACT_BP_DIR) && uv run python -m scripts build
	@echo "$(GREEN)✓ React Best Practices build complete$(NC)"

validate-react-bp: ## Validate React Best Practices rule files
	@echo "$(CYAN)Validating React Best Practices rules...$(NC)"
	cd $(REACT_BP_DIR) && uv run python -m scripts validate
	@echo "$(GREEN)✓ React Best Practices validation passed$(NC)"

test-react-bp: ## Run React Best Practices tests
	@echo "$(CYAN)Running React Best Practices tests...$(NC)"
	cd $(REACT_BP_DIR) && uv run --isolated --extra dev pytest tests/ -v
	@echo "$(GREEN)✓ React Best Practices tests passed$(NC)"

lint-react-bp: ## Run ruff check on React Best Practices scripts
	@echo "$(CYAN)Linting React Best Practices scripts...$(NC)"
	@$(UV_RUN) ruff check $(REACT_BP_SCRIPTS)/ $(REACT_BP_TESTS)/
	@echo "$(GREEN)✓ React Best Practices lint passed$(NC)"

format-react-bp: ## Format React Best Practices scripts with ruff
	@echo "$(CYAN)Formatting React Best Practices scripts...$(NC)"
	@$(UV_RUN) ruff format $(REACT_BP_SCRIPTS)/ $(REACT_BP_TESTS)/
	@echo "$(GREEN)✓ React Best Practices formatted$(NC)"

format-react-bp-check: ## Check React Best Practices script formatting
	@echo "$(CYAN)Checking React Best Practices formatting...$(NC)"
	@$(UV_RUN) ruff format --check $(REACT_BP_SCRIPTS)/ $(REACT_BP_TESTS)/

typecheck-react-bp: ## Run ty type check on React Best Practices scripts
	@echo "$(CYAN)Type checking React Best Practices scripts...$(NC)"
	@$(UV_RUN) ty check $(REACT_BP_SCRIPTS)/
	@echo "$(GREEN)✓ React Best Practices type check passed$(NC)"

SEQ_THINKING_DIR := plugins/sequential-thinking

test-sequential-thinking: ## Run sequential-thinking MCP server tests
	@echo "$(CYAN)Running sequential-thinking tests...$(NC)"
	cd $(SEQ_THINKING_DIR) && uv run --isolated --extra dev pytest tests/ -v
	@echo "$(GREEN)✓ sequential-thinking tests passed$(NC)"

FILE_SEARCH_DIR := plugins/file-search

test-file-search: ## Run file-search MCP server tests
	@echo "$(CYAN)Running file-search tests...$(NC)"
	cd $(FILE_SEARCH_DIR) && uv run --isolated --extra dev pytest tests/ -v
	@echo "$(GREEN)✓ file-search tests passed$(NC)"

FUZZY_SEARCH_DIR := plugins/fuzzy-search

test-fuzzy-search: ## Run fuzzy-search MCP server tests
	@echo "$(CYAN)Running fuzzy-search tests...$(NC)"
	cd $(FUZZY_SEARCH_DIR) && uv run --isolated --extra dev pytest tests/ -v
	@echo "$(GREEN)✓ fuzzy-search tests passed$(NC)"

SQLITE_DIR := plugins/sqlite

test-sqlite: ## Run sqlite MCP server tests
	@echo "$(CYAN)Running sqlite tests...$(NC)"
	cd $(SQLITE_DIR) && uv run --isolated --extra dev pytest tests/ -v
	@echo "$(GREEN)✓ sqlite tests passed$(NC)"

clean: ## Clean up generated files
	@echo "$(CYAN)Cleaning up...$(NC)"
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf *.egg-info
	rm -rf dist
	rm -rf build
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@echo "$(GREEN)✓ Cleaned up$(NC)"

# CI/CD target for continuous integration
ci: validate-strict check-codex-plugins test lint type-check format-check test-tmux ## Run all CI/CD checks (strict mode)
	@echo "$(GREEN)✓ All CI/CD checks passed$(NC)"

# Quick check target for development
check: validate test ## Quick validation and test (non-strict)
	@echo "$(GREEN)✓ Quick checks passed$(NC)"

# Show project status
status: ## Show project validation status
	@echo "$(CYAN)Project Validation Status$(NC)"
	@echo ""
	@echo "$(YELLOW)Plugins:$(NC)"
	@ls -1 plugins/ 2>/dev/null || echo "  No plugins found"
	@echo ""
	@echo "$(YELLOW)Skills:$(NC)"
	@find plugins -name "SKILL.md" -type f 2>/dev/null | wc -l | xargs echo "  SKILL.md files:"
	@echo ""
	@echo "$(YELLOW)Manifests:$(NC)"
	@find . -name "plugin.json" -type f 2>/dev/null | wc -l | xargs echo "  plugin.json files:"
	@find . -name "marketplace.json" -type f 2>/dev/null | wc -l | xargs echo "  marketplace.json files:"

# Initialize development environment
init: ## Initialize development environment
	@echo "$(CYAN)Initializing development environment...$(NC)"
	@echo "$(YELLOW)1. Syncing dependencies with uv...$(NC)"
	$(UV_SYNC)
	@echo "$(YELLOW)2. Setting up pre-commit hooks...$(NC)"
	@if [ -f .git/hooks/pre-commit ]; then \
		echo "  Pre-commit hook already exists"; \
	else \
		echo '#!/bin/sh' > .git/hooks/pre-commit; \
		echo 'make validate-strict' >> .git/hooks/pre-commit; \
		chmod +x .git/hooks/pre-commit; \
		echo "  $(GREEN)✓ Pre-commit hook installed$(NC)"; \
	fi
	@echo "$(GREEN)✓ Development environment ready$(NC)"
	@echo ""
	@echo "$(CYAN)Next steps:$(NC)"
	@echo "  • Run 'make validate' to check your marketplace"
	@echo "  • Run 'make test' to run tests"
	@echo "  • Run 'make help' to see all available commands"
