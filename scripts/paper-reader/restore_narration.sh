#!/usr/bin/env bash
# Only completed, successful deployments of the named workflow on this repository's main.
set -euo pipefail
out=$1
notes="$out.download"
if ! run=$(timeout 60 gh api --method GET \
  "repos/$GITHUB_REPOSITORY/actions/workflows/cooling-lab-pages.yml/runs" \
  -f branch=main -f status=success -f per_page=5 \
  --jq '[.workflow_runs[] | select(.conclusion == "success" and .head_branch == "main" and (.event == "push" or .event == "workflow_dispatch") and .repository.full_name == .head_repository.full_name)] | .[0].id // empty'); then
  echo 'Could not locate verified narration; will render.'
  exit 0
fi
if [[ "$run" =~ ^[0-9]+$ ]] &&
  [[ "$(timeout 60 gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run/jobs" \
    --jq 'any(.jobs[]; .name == "deploy" and .conclusion == "success" and any(.steps[]; .name == "Verify all public routes and assets match the tested artifact" and .conclusion == "success"))')" == true ]] &&
  timeout 90 gh run download "$run" --repo "$GITHUB_REPOSITORY" \
  --name provenloom-verified-narration-v1 --dir "$notes"; then
  mv -T -- "$notes" "$out"
  echo "Checking narration from successful Pages run $run."
else
  echo 'No verified narration bundle to restore; will render.'
fi
