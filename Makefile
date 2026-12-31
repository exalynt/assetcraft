.PHONY: help docqet-preview docqet-down

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

## --- Docqet ---

# The port is whichever compose.override.yml publishes.
docqet-preview: ## See the Docqet docs in the browser, uncommitted changes included: again after each change, then reload
	@test -f compose.override.yml || cp compose.override.example.yml compose.override.yml
	@docker compose up -d --wait docqet
	@address=$$(docker compose port docqet 8093) || exit 1; \
	docqet preview --port "$${address##*:}"

docqet-down: ## Stop the Docqet preview server
	docker compose down docqet
