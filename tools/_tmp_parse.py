import json

base = '/Users/dpedrini/Library/Application Support/Code/User/workspaceStorage/1875930bb98b6888554511d8199925f8/GitHub.copilot-chat/chat-session-resources/855a1978-b45a-4a34-8fa4-17931f37d8d5/'
path = base + 'call_da4011cf21ba428bb0f3cb0e__vscode-1796513934694/content.json'
d = json.load(open(path))

def walk(o, depth=0):
    if isinstance(o, dict):
        if 'key' in o and 'name' in o and 'id' in o:
            print(o.get('key'), '|', o.get('name'), '|', o.get('id'))
        for v in o.values():
            walk(v, depth + 1)
    elif isinstance(o, list):
        for v in o:
            walk(v, depth + 1)

walk(d)
