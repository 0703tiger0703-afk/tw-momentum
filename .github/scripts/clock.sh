#!/bin/bash
# 等到台北時間 $1（HH:MM）再叫 daily.yml 執行。GitHub 的定時常延遲數小時，所以提早排隊、到了再等。
# 用法：clock.sh 16:55 | 20:55 | 07:55 | now
set -euo pipefail
export TZ=Asia/Taipei
target="$1"
if [ "$target" != now ]; then
  now=$(date +%s); t=$(date -d "today $target" +%s); wait=$((t - now))
  echo "現在 $(date '+%F %T')，目標 $target，差 $((wait / 60)) 分鐘"
  if [ "$wait" -gt 20400 ]; then echo "離目標超過 5 小時 40 分，這次不等，交給之後的時段"; exit 0; fi
  # 已經過了目標時間：同一個時段的別次執行若已叫過 daily，就不重複
  if [ "$wait" -le 0 ]; then
    since=$(date -u -d "@$t" +%Y-%m-%dT%H:%M:%SZ)
    n=$(gh run list -R "$GITHUB_REPOSITORY" -w daily.yml --created ">=$since" --json databaseId --jq length)
    if [ "$n" -gt 0 ]; then echo "這個時段已經執行過 $n 次，結束"; exit 0; fi
  else
    sleep "$wait"
  fi
fi
gh workflow run daily.yml -R "$GITHUB_REPOSITORY" --ref main
echo "已叫 daily.yml 執行 $(date '+%F %T')"
