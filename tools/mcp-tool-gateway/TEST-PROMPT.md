# Testing Semantic Ranking Gateway

## What I Need You to Do

I've just updated my VS Code MCP configuration with a new semantic ranking gateway. Please help me test it by performing these searches in this fresh chat session:

## Test Sequence

### 1. First Test: Code Explorer
**Search query:**
```
search for code semantically in the repository
```

**Expected tool:** `code-explorer/semantic_search`

**What to look for:**
- Does it find the right tool on the first try?
- Check if the response includes `"ranking": "semantic"`

### 2. Second Test: Jira/Bug Tracking
**Search query:**
```
file a new bug ticket in jira
```

**Expected tool:** `atlassian-hh/createJiraIssue`

### 3. Third Test: Data Analysis
**Search query:**
```
execute a sql query on bigquery
```

**Expected tool:** `bigquery/execute_sql`

### 4. Fourth Test: Natural Language
**Search query:**
```
I need to navigate to a website in the browser
```

**Expected tool:** `chrome-devtools/navigate_page`

## What I'm Testing

1. **Semantic ranking accuracy**: The gateway uses AI embeddings to understand natural language requests
2. **First-try success rate**: Should find most tools on first search (≥90% per our eval)
3. **Performance**: First search may be slower while model loads, then should be fast

## Background

I've implemented a semantic ranking system that:
- Uses BGE-small-en-v1.5 embeddings (100% accuracy on MCP tools in testing)
- Falls back to keyword search if semantic model isn't ready
- Reduces 200+ MCP tools to just 3 gateway tools shown to you
- Eliminates "too many tools" errors

**Note:** GitHub tools work through a separate MCP server (not behind this gateway), so they'll function normally.

## Please Report Back

For each test, let me know:
- ✅ Success on first try?
- 🔄 How many searches needed?
- 🐛 Any errors or issues?
- 📊 Did you see `"ranking": "semantic"` or `"ranking": "keyword"` in the response?

## Success Criteria (From Implementation Plan)
- 9/10 tasks finish with ≤2 searches each
- No "too many tools" or "disabled by user" errors
- First search works (even if slower while model loads)

Ready when you are! Start with test #1 above.