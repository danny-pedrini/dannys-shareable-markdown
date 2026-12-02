#!/usr/bin/env python3
"""Generate test queries for semantic ranking evaluation."""
import json
import random
from pathlib import Path

def main():
    cache_path = Path("~/.cache/mcp-tool-gateway/catalog.json").expanduser()
    if not cache_path.exists():
        print("no catalog found")
        return
    
    with cache_path.open() as f:
        data = json.load(f)
    
    # Gather all tools across servers
    all_tools = []
    all_details = {}
    
    for server_name, entry in data.items():
        if isinstance(entry, dict) and entry.get("tools"):
            for tool in entry["tools"]:
                tool_id = f"{server_name}/{tool['name']}"
                description = tool.get("description", "")
                name = tool['name']
                
                # Store details for generating queries
                all_details[tool_id] = {
                    "server": server_name,
                    "name": name,
                    "description": description,
                    "id": tool_id,
                }
                
                # Add tool to candidate list
                all_tools.append(tool_id)
    
    print(f"Found {len(all_tools)} total tools.")
    
    # Create test queries
    # We'll create queries based on different patterns
    
    test_queries = []
    
    # Sample from different servers
    servers_to_cover = {
        "bigquery": [
            ("run a bigquery sql query", "bigquery/execute_sql"),
            ("analyze contribution to metrics", "bigquery/analyze_contribution"),
            ("get data insights from my data", "bigquery/ask_data_insights"),
        ],
        "looker": [
            ("search for looks in looker", "looker/get_looks"),
            ("get available models in looker", "looker/get_models"),
            ("create a dashboard", "looker/make_dashboard"),
            ("run a looker query", "looker/run_look"),
            ("add a filter to a dashboard", "looker/add_dashboard_filter"),
        ],
        "chrome-devtools": [
            ("click on a button", "chrome-devtools/click"),
            ("take a screenshot", "chrome-devtools/take_screenshot"),
            ("navigate to a url", "chrome-devtools/navigate_page"),
            ("hover over an element", "chrome-devtools/hover"),
        ],
        "code-explorer": [
            ("search code semantically", "code-explorer/semantic_search"),
            ("find who calls a method", "code-explorer/find_callers"),
            ("find what a method calls", "code-explorer/find_callees"),
            ("read source code", "code-explorer/read_source"),
        ],
        "google-workspace": [
            ("search gmail messages", "google-workspace/search_gmail_messages"),
            ("read gmail message content", "google-workspace/get_gmail_message_content"),
            ("update a google doc", "google-workspace/batch_update_doc"),
            ("find and replace in a document", "google-workspace/find_and_replace_doc"),
            ("inspect document structure", "google-workspace/inspect_doc_structure"),
        ],
        "atlassian-hh": [
            ("create a jira issue", "atlassian-hh/createJiraIssue"),
            ("search jira issues", "atlassian-hh/searchJiraIssuesUsingJql"),
            ("add a comment to jira issue", "atlassian-hh/addCommentToJiraIssue"),
            ("get jira issue details", "atlassian-hh/getJiraIssue"),
        ],
        "airtable": [
            ("list records from a table", "airtable/list_records"),
            ("create a new record", "airtable/create_record"),
            ("search records in a table", "airtable/search_records"),
        ],
    }
    
    # Add base questions from the plan
    base_questions = [
        ("file a new ticket for a bug", "atlassian-hh/createJiraIssue"),
        ("what columns does this table have", "bigquery/get_table_info"),
        ("find files by name", "code-explorer/file_search"),
        ("edit a file in the workspace", "replace_string_in_file"),  # VS Code built-in
        ("create a new file", "create_file"),  # VS Code built-in
        ("run a terminal command", "run_in_terminal"),  # VS Code built-in
        ("read file contents", "read_file"),  # VS Code built-in
        ("grep search in files", "grep_search"),  # VS Code built-in
    ]
    
    # Collect all queries
    for server, queries in servers_to_cover.items():
        for query, tool_id in queries:
            if tool_id in all_tools:
                test_queries.append((query, tool_id))
    
    for query, tool_id in base_questions:
        # Check if it exists in our tools
        if tool_id in all_tools or "/" not in tool_id:  # VS Code built-ins
            test_queries.append((query, tool_id))
    
    # Add some general queries based on descriptions
    general_queries = [
        ("search for files", "grep_search"),
        ("list directory contents", "list_dir"),
        ("create a directory", "create_directory"),
        ("get information about a table", "bigquery/get_table_info"),
        ("forecast data", "bigquery/forecast"),
        ("execute sql", "bigquery/execute_sql"),
        ("get dataset info", "bigquery/get_dataset_info"),
        ("create presentation", "google-workspace/create_presentation"),
        ("create google doc", "google-workspace/create_doc"),
        ("copy drive file", "google-workspace/copy_drive_file"),
        ("create drive folder", "google-workspace/create_drive_folder"),
        ("append rows to a table", "google-workspace/append_table_rows"),
        ("check drive file access", "google-workspace/check_drive_file_public_access"),
    ]
    
    for query, tool_id in general_queries:
        if tool_id in all_tools or "/" not in tool_id:
            test_queries.append((query, tool_id))
    
    print(f"\nGenerated {len(test_queries)} test queries.")
    
    # Randomize and split 50/50
    random.seed(42)  # For reproducibility
    random.shuffle(test_queries)
    
    split_point = len(test_queries) // 2
    tuning_set = test_queries[:split_point]
    held_out_set = test_queries[split_point:]
    
    # Save to files
    with open("test_queries_tuning.json", "w") as f:
        json.dump(tuning_set, f, indent=2)
    
    with open("test_queries_held_out.json", "w") as f:
        json.dump(held_out_set, f, indent=2)
    
    print(f"\nSplit into:")
    print(f"  Tuning set: {len(tuning_set)} queries")
    print(f"  Held-out set: {len(held_out_set)} queries")
    
    # Display sample queries
    print("\nSample tuning queries:")
    for query, tool_id in tuning_set[:5]:
        print(f"  {query} -> {tool_id}")
    
    print("\nTools breakdown by server:")
    server_counts = {}
    for _, tool_id in test_queries:
        if "/" in tool_id:
            server = tool_id.split("/")[0]
            server_counts[server] = server_counts.get(server, 0) + 1
        else:
            server_counts["vscode-builtin"] = server_counts.get("vscode-builtin", 0) + 1
        
    for server, count in server_counts.items():
        print(f"  {server}: {count} queries")

if __name__ == "__main__":
    main()