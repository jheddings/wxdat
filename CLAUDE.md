# CLAUDE.md — wxdat

## Overview

wxdat is a weather data collection service that fetches observations from
weather APIs and stores them locally. It exports metrics to Prometheus and
runs as a long-lived service, typically in Docker.

## Where It Lives

The primary repository is `homelab/wxdat` on the lcars Forgejo: branches,
pull requests and issues go there. `jheddings/wxdat` on GitHub is a push
mirror of `main` and the tags. Anything pushed to those on GitHub is
overwritten.

- A merge to `main` builds the image and pushes it to the homelab registry
  (`.forgejo/workflows/publish.yaml`), which is what lcars runs.
- `just release` tags a version. The mirror carries the tag to GitHub, where the
  workflows in `.github/` draft the release, and publish to Docker Hub and PyPI
  once the draft is published.

## Commit Conventions

Use [Conventional Commits](https://www.conventionalcommits.org/) format:

```
<type>(<scope>): <description>
```

Types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `style`, `perf`

Scope is optional but encouraged (e.g. `fix(api): ...`, `feat(metrics): ...`).

Include the issue number when applicable (e.g. `feat: add humidity metric (#8)`).

## Branch Naming

Use the same type prefixes as commits, followed by a short description:

```
<type>/<short-description>
```

Examples: `feat/humidity-metric`, `fix/api-rate-limit`, `chore/update-deps`
