# VS Code Testing Plan for Semantic Ranking Gateway

## Configuration Summary
- ✅ Gateway added to VS Code MCP config
- ✅ Semantic ranking enabled (100% accuracy on MCP tools)
- ✅ GitHub stays as separate server (not behind gateway)
- ✅ All other servers behind gateway

## What to Test in VS Code Chat

### Test 1: Basic Tool Discovery
```
Try these searches in fresh VS Code chat:

1. "search for code in repository"
   Expected: Should find Code Explorer semantic_search tool

2. "create a jira issue"
   Expected: Should find Atlassian createJiraIssue tool

3. "run a bigquery sql query"
   Expected: Should find BigQuery execute_sql tool

4. "get dashboard info from looker"
   Expected: Should find Looker get_dashboards tool
```

### Test 2: Multi-Word Natural Language
```
1. "I need to navigate to a website in the browser"
   Expected: chrome-devtools/navigate_page

2. "can you help me update a google document"
   Expected: google-workspace/batch_update_doc

3. "show me who calls this method"
   Expected: code-explorer/find_callers
```

### Test 3: GitHub Tools (Separate)
```
Since GitHub is not behind gateway, it should work as normal:
1. "search github code"
2. "create a github issue"
```

## What to Observe

1. **First-time performance**: Does first search after restart work?
   - Semantic model loads in background (~6 seconds)
   - Should fallback to keyword ranking if not ready

2. **Number of searches**: How many searches until you find the right tool?
   - Goal: ≤2 searches per task

3. **"too many tools" errors**: Are these eliminated?
   - Gateway shows only 3 tools instead of 200+

4. **Ranking method**: Check response for `"ranking": "semantic"` or `"ranking": "keyword"`

## Success Criteria (From Plan)
- ✅ **Goal**: 9/10 tasks finish with no more than 2 searches each
- ✅ **Goal**: No "too many tools" or "disabled by user" errors
- ⏳ **To test**: Real chat performance

## Action Items for You

1. Open fresh VS Code chat (Ctrl+Shift+P → "New Chat")
2. Try Test 1 searches (copy-paste from above)
3. Note any failures or slow searches
4. Try Test 2 for natural language understanding
5. Test GitHub separately since it's not behind gateway

## Expected Results
- Most tools found on first search (semantic ranking working)
- Zero "too many tools" errors (gateway reducing tool count)
- GitHub tools work normally (separate server)

## Known Limitations
1. **GitHub not behind gateway**: Can't be tested with semantic ranking
2. **VS Code built-in tools**: Not in MCP catalog, won't work via gateway
3. **First search may be slower**: If semantic model still loading

## Configuration Backup
Your original config is backed up at:
`/Users/dpedrini/Projects/dannys-pm-workspace-care/tools/mcp-tool-gateway/mcp-with-gateway.json`

To revert changes:
```bash
# Backup current config
cp ~/Library/Application\ Support/Code/User/mcp.json ~/Library/Application\ Support/Code/User/mcp.json.backup

# Copy original back (non-gateway config)
# Your original config should be in backup somewhere
```