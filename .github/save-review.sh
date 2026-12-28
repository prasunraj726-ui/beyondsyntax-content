set -euo pipefail
for path in data/review.enc data/queue.json publish; do
  if [[ -e "$path" ]]; then git add -- "$path"; fi
done
if ! git diff --cached --quiet; then
  git commit -m "Save daily review state [skip ci]"
  git push
fi
