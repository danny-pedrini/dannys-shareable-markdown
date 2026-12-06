import json
p = '/Users/dpedrini/Library/Application Support/Code/User/workspaceStorage/1875930bb98b6888554511d8199925f8/GitHub.copilot-chat/chat-session-resources/855a1978-b45a-4a34-8fa4-17931f37d8d5/call_35843a378c344e3197114413__vscode-1796513934725/content.json'
d = json.load(open(p))
for n in d['issues']['nodes']:
    f = n['fields']
    print(n['key'], '|', (f.get('issuetype') or {}).get('name'), '|', (f.get('status') or {}).get('name'), '|', (f.get('priority') or {}).get('name'), '|', f.get('summary'))
print('total:', len(d['issues']['nodes']))
