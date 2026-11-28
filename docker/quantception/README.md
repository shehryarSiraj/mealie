# Quantception deployment

This fork's `quantception` branch is deployed by Dokploy (project `mealie`) at https://mealie.quantception.nl, using `docker-compose.quantception.yml` in the repo root.

A GitHub webhook on this repo (push events) calls the Dokploy service's deploy URL, so every push to `quantception` redeploys. Pushes to other branches are ignored.

Changes against upstream `mealie-recipes/mealie`:
- `docker/Dockerfile`: an extra final stage, `quantception`, appended after `production`.
- `docker/quantception/`: `demo_seed.py` and `start.sh`. On first start these load Mealie's bundled foods, labels and units and import the sample recipes from `tests/data/migrations` (`mealie.zip`, `chowdown.zip`), then write `/app/data/.demo-seeded` so it never runs again.
- `docker-compose.quantception.yml`.

To update to a new Mealie release: `git fetch upstream --tags && git rebase <new tag>` on this branch, then push.

Default login on a fresh volume is `changeme@example.com` / `MyPassword`. Change it right away.
