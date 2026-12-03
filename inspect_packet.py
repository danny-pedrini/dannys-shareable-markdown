import sys
import re

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 inspect_packet.py <file_path> <packet_id>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    packet_id = sys.argv[2]
    
    with open(file_path, "r") as f:
        content = f.read()
    
    # Split by equal lines of length 10 or more
    blocks = re.split(r'\n={10,}\n', content)
    
    # The structure of blocks is:
    # block 0: header of the file
    # block 1: packet 1 header
    # block 2: packet 1 body
    # block 3: packet 2 header
    # block 4: packet 2 body
    # ...
    
    found = False
    for idx, block in enumerate(blocks):
        if f"PACKET {packet_id}" in block:
            found = True
            print("="*80)
            print(block.strip())
            print("="*80)
            if idx + 1 < len(blocks):
                print(blocks[idx+1].strip())
            print("="*80)
            break
            
    if not found:
        print(f"Packet {packet_id} not found in {file_path}")

if __name__ == "__main__":
    main()
