import json
p = '/Users/dpedrini/Library/Application Support/Code/User/workspaceStorage/1875930bb98b6888554511d8199925f8/GitHub.copilot-chat/chat-session-resources/855a1978-b45a-4a34-8fa4-17931f37d8d5/call_8fc7f86294d14de9af76a870__vscode-1796513934729/content.json'
d = json.load(open(p))
for n in d['issues']['nodes']:
    print('=====', n['key'], (n['fields'].get('summary')))
    print((n['fields'].get('description') or '')[:1200])
