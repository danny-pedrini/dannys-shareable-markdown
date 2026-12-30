#!/bin/zsh
# One-time (and as-needed) GrowthBook sign-in for the curator's own Chrome profile.
# Run this in a terminal. It opens a Chrome window on the curator's profile
# (~/.cache/project-update-curator/chrome-profile), goes to GrowthBook, and waits up to
# 10 minutes for you to sign in. Quit nothing else: your normal Chrome and the
# interactive chrome-devtools profile are not involved.
# The scheduled run (project-update-curator.sh) reuses this profile, so repeat this
# only if the digest's Source failures say GrowthBook needs a login.

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
export NODE_EXTRA_CA_CERTS="/Library/Application Support/Netskope/STAgent/download/nscacert.pem"

REPO="/Users/dpedrini/Projects/dannys-pm-workspace-care"
cd "$REPO" || exit 1

PROMPT=$(cat <<'EOF'
Use only the chrome-devtools-curator tools. Open https://app.growthbook.io/ in a new page. The user will sign in by hand in the browser window. Call wait_for with the text ["Experiments"] and a timeout of 600000 milliseconds. If it finds the text, take a snapshot and print exactly "GrowthBook: signed in." If it times out, print exactly "GrowthBook: not signed in after 10 minutes." Do nothing else: do not click, type, or navigate after the first page.
EOF
)

claude -p "$PROMPT" \
  --mcp-config "$REPO/.scripts/project-update-curator-mcp.json" \
  --permission-mode acceptEdits \
  --allowedTools mcp__chrome-devtools-curator__new_page mcp__chrome-devtools-curator__wait_for \
    mcp__chrome-devtools-curator__take_snapshot mcp__chrome-devtools-curator__list_pages
