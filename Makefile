IMAGE = yubi-auditor

.PHONY: run test dashboard lock

run:
	docker build -t $(IMAGE) .
	docker run --rm $(IMAGE)

test:
	docker build --target test -t $(IMAGE)-test .
	docker run --rm $(IMAGE)-test

dashboard:
	docker build --target ui -t $(IMAGE)-ui .
	docker run --rm -p 127.0.0.1:8501:8501 $(IMAGE)-ui

# Regenerate after changing dependencies.
lock:
	uv export --no-default-groups -o requirements.txt
	uv export --no-default-groups --group ui -o requirements-ui.txt
	uv export --all-groups -o requirements-test.txt
