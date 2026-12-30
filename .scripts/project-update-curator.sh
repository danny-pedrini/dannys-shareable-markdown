#!/bin/zsh
# Weekday run of the project-update-curator skill. Reads Danny's five-project sources, edits
# Stakeholder Management/Weekly-Project-Updates/Project-Updates-Current.md where the gates allow,
# and writes the day's digest to Stakeholder Management/Weekly-Project-Updates/daily/.
# Scheduled by ~/Library/LaunchAgents/com.dpedrini.project-update-curator.plist (Mon to Fri, 9:00 AM,
# the Mac's local time, which is Eastern). Uses the default model: no --model flag.
# Delivery: a macOS notification of digest line 1 when the run ends. It sends no email.
# Requires: claude CLI, and the MCP servers the skill reads (Slack, Gmail and Drive through the
# claude.ai connectors, google-workspace, atlassian-v2) already signed in. GrowthBook is read through
# the curator's own Chrome profile (project-update-curator-mcp.json); sign in once with
# project-update-curator-login.sh.

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
# launchd does not source ~/.zshrc; without this, Netskope TLS interception breaks all HTTPS from node.
export NODE_EXTRA_CA_CERTS="/Library/Application Support/Netskope/STAgent/download/nscacert.pem"

REPO="/Users/dpedrini/Projects/dannys-pm-workspace-care"
WORK="$REPO/Stakeholder Management/Weekly-Project-Updates"
LOG_FILE="$REPO/.scripts/project-update-curator.log"
MARKER="$(mktemp -t curator-run-start)"
TODAY=$(date +%Y-%m-%d)

# The skill reads CLAUDE.md and .claude/skills/ from the repo, so run from its root.
cd "$REPO" || { echo "=== $(date) cannot cd to $REPO ===" >> "$LOG_FILE"; exit 1; }

PROMPT=$(cat <<'EOF'
This is the scheduled unattended run of the project-update-curator skill. Invoke the skill with the Skill tool and follow SKILL.md from Step 0 through Step 10. Rules for this run:
- Nobody is available to answer questions. Do not ask any. Where the skill says to bring something to Danny, put it in the digest.
- The watermarks in curator/state.json decide how far back each source reads. Do not widen them.
- Every connector call is a read. Never send, post, edit, comment on, or create anything outside the Weekly-Project-Updates folder.
- For GrowthBook, use only the chrome-devtools-curator tools (the curator's own Chrome profile), never the plain chrome-devtools tools. Do not kill processes or clear browser locks. If GrowthBook needs a login or the browser is locked, mark that source unreadable, as the skill says.
- Write the digest even when a gate fails or a source is down. This is an unattended run, so stop after Step 10 and do not update the Last Result column of evals.md.
EOF
)

# File writes are limited to the Weekly-Project-Updates folder (the skill's own rule: it writes nowhere else).
# Claude Code accepts only Edit(path) rules; an Edit rule covers Write too. "/$WORK" makes the "//" absolute prefix.
ALLOWED=(
  Read "Edit(/$WORK/**)" Glob Grep Skill ToolSearch Agent
  "Bash(python3:*)" "Bash(date:*)" "Bash(diff:*)" "Bash(cmp:*)" "Bash(cp:*)" "Bash(mkdir:*)"
  "Bash(ls:*)" "Bash(cat:*)" "Bash(grep:*)" "Bash(sed:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)"
  mcp__claude_ai_Slack__slack_read_channel mcp__claude_ai_Slack__slack_read_thread
  mcp__claude_ai_Slack__slack_search_public_and_private mcp__claude_ai_Slack__slack_search_channels
  mcp__claude_ai_Gmail__search_threads mcp__claude_ai_Gmail__get_thread
  mcp__claude_ai_Google_Drive__get_file_metadata mcp__claude_ai_Google_Drive__search_files
  mcp__claude_ai_Google_Drive__read_file_content
  mcp__google-workspace__get_doc_as_markdown mcp__google-workspace__read_sheet_values
  mcp__google-workspace__search_gmail_messages mcp__google-workspace__get_gmail_message_content
  mcp__google-workspace__get_drive_file_content
  mcp__atlassian-v2__getConfluenceContent mcp__atlassian-v2__searchJiraIssuesUsingJql
  mcp__atlassian-v2__getJiraIssue
  mcp__atlassian-hh__getConfluencePage mcp__atlassian-hh__searchJiraIssuesUsingJql
  mcp__chrome-devtools-curator__list_pages mcp__chrome-devtools-curator__new_page
  mcp__chrome-devtools-curator__select_page mcp__chrome-devtools-curator__navigate_page
  mcp__chrome-devtools-curator__click mcp__chrome-devtools-curator__evaluate_script
  mcp__chrome-devtools-curator__take_snapshot mcp__chrome-devtools-curator__wait_for
)

echo "=== Run started $(date) ===" >> "$LOG_FILE"
claude -p "$PROMPT" \
  --mcp-config "$REPO/.scripts/project-update-curator-mcp.json" \
  --permission-mode acceptEdits \
  --allowedTools "${ALLOWED[@]}" \
  >> "$LOG_FILE" 2>&1 &
CLAUDE_PID=$!
# Prevent idle sleep while the run is in flight (a stalled Mac hangs the API stream).
# Note: caffeinate -i does not block lid-close sleep, only idle sleep.
caffeinate -i -w $CLAUDE_PID &
# Watchdog: a run that outlives 30 min is hung; kill it so it can't block tomorrow's firing
# (launchd won't start a new instance while one is alive). The watermarks only move on a
# committed run, so the next run re-reads the same window.
( sleep 1800; kill $CLAUDE_PID 2>/dev/null; sleep 10; kill -9 $CLAUDE_PID 2>/dev/null ) &
WATCHDOG_PID=$!
wait $CLAUDE_PID
rc=$?
kill $WATCHDOG_PID 2>/dev/null
echo "=== Run finished $(date), exit $rc ===" >> "$LOG_FILE"

# Notify with digest line 1. Pick a digest written by this run (newer than the start marker).
DIGEST=$(find "$WORK/daily" -name "${TODAY}-digest*.md" -newer "$MARKER" 2>/dev/null | sort | tail -1)
if [ -n "$DIGEST" ]; then
  MESSAGE=$(head -1 "$DIGEST" | cut -c1-220)
  TITLE="Project updates"
else
  MESSAGE="No digest written (exit $rc). See .scripts/project-update-curator.log"
  TITLE="Project update curator failed"
fi
# Pass the text as arguments so quotes in the digest can't break the AppleScript.
osascript -e 'on run argv' -e 'display notification (item 1 of argv) with title (item 2 of argv)' -e 'end run' \
  "$MESSAGE" "$TITLE" >> "$LOG_FILE" 2>&1
rm -f "$MARKER"
exit $rc
