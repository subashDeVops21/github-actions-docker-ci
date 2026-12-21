# GitHub Actions: Docker CI with Security Scanning

CI/CD for a small Python Flask API using GitHub Actions:

1. **Test** – lint with `ruff`, unit tests with `pytest` on Python 3.11 and 3.12
2. **Build** – multi-stage Docker image with layer caching
3. **Scan** – Trivy scans the image and fails the build on HIGH / CRITICAL CVEs
4. **Push** – image pushed to GitHub Container Registry (`ghcr.io`) only from `main` and tags
5. **Release** – a `v*` git tag also pushes a versioned image

```
push / PR ─► test (matrix) ─► build ─► trivy scan ─► push to ghcr.io (main, tags)
```

## Run locally

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
docker build -t health-api .
docker run -p 5000:5000 health-api
curl localhost:5000/health
```

## Why these choices

- `docker/build-push-action` with `cache-from: type=gha` cuts rebuild time when only code changes.
- The runtime image runs as a non-root user and only contains the installed wheel, not build tools.
- Workflow permissions are set per job (least privilege); `GITHUB_TOKEN` is used for ghcr.io, no personal tokens.
