# GitHub Actions: Docker CI with Trivy Scan

At work I mostly use Jenkins and Azure Pipelines. I built this repo to set up the same CI flow in GitHub Actions: test, build a Docker image, scan it with Trivy, and push to GitHub Container Registry. The app is a small Flask API called `health-api`.

## Architecture

```mermaid
flowchart LR
    A["Push or PR to main"] --> B["Test job: ruff + pytest on 3.11 and 3.12"]
    B --> C["Docker build with GHA cache"]
    C --> D["Trivy scan HIGH and CRITICAL"]
    D --> E["SARIF to Security tab"]
    D --> F{"Pull request?"}
    F -- "no" --> G["Push to ghcr.io"]
    F -- "yes" --> H["Stop, no push"]
```

## What's inside

```
.github/workflows/ci.yml   the whole pipeline: test job + build-scan-push job
Dockerfile                 two-stage build on python:3.12-slim, non-root user
app/main.py                Flask app: /health, /info, /disk/<path>
tests/test_main.py         pytest tests for the 3 endpoints
requirements.txt           flask, gunicorn
requirements-dev.txt       pytest, ruff
pyproject.toml             pytest path and ruff line length
```

## Pipeline stages

1. **test** - runs on Python 3.11 and 3.12 (matrix). Installs deps with pip cache, runs `ruff check .` and `pytest`. JUnit results are uploaded as an artifact.
2. **Build** - builds the image locally as `health-api:scan` using Buildx with `cache-from/cache-to: type=gha`.
3. **Scan** - Trivy checks the image for HIGH and CRITICAL CVEs (`ignore-unfixed: true`). If it finds one, the job fails.
4. **Upload SARIF** - results go to the GitHub Security tab, even when the scan fails.
5. **Push** - only for push events (not PRs). Logs in to `ghcr.io` with `GITHUB_TOKEN` and pushes.

Image tags from `docker/metadata-action`:

- short commit SHA, for example `ghcr.io/<owner>/health-api:3f2a1bc`
- branch name, for example `main`
- version from a `v*` git tag, for example `v1.2.0` gives `1.2.0`

## How to run

**In GitHub**: nothing extra is needed. The workflow uses the built-in `GITHUB_TOKEN`, and permissions are set per job (`packages: write` and `security-events: write` only for the build job).

**Locally**

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest -q
docker build -t health-api .
docker run -p 5000:5000 health-api
curl localhost:5000/health
curl localhost:5000/info
```

**Release a version**

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Problems I faced / Notes

- **Trivy gate failed on a CVE I did not add.** The first scan failed on a HIGH CVE in `setuptools 70.3.0`. It was not from my code. pip vendors it inside the Python base image. pip is not needed at runtime, so in the final stage I run `pip uninstall -y pip setuptools` after installing the wheels. The scan passed after that and the image got smaller.
- **SARIF did not match the gate.** The gate only fails on HIGH and CRITICAL, but the SARIF file showed every severity, so the Security tab was full of LOW and MEDIUM noise. Setting `limit-severities-for-sarif: true` fixed it, now both show the same thing.
- **Slow builds.** Without cache every run installed all packages again. The GHA cache (`type=gha,mode=max`) brings rebuilds down when only app code changes.
- **No push from PRs.** PR builds still test, build and scan, but the login and push steps are skipped. So nothing from a fork or a draft PR ends up in the registry.

## Next steps

- Push the exact image that was scanned instead of building again in the push step (now it rebuilds from cache).
- Sign the image with cosign and add an SBOM.
- Add a deploy job to a test cluster after the push.
