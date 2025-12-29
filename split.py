"""
Split large timetable JSON into smaller files by branch
"""

import json
import os
import re

def sanitize_filename(name):
    """Convert branch name to valid filename"""
    # Remove special characters, replace spaces with hyphens
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'[-\s]+', '-', name)
    return name.lower().strip('-')

def split_json(input_file, output_dir='data'):
    """Split the big JSON into separate files per branch"""
    
    print(f"📂 Reading {input_file}...")
    
    # Read the main JSON file
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Create index file (list of all branches)
    branches_index = []
    
    total_size = 0
    
    print(f"\n✂️  Splitting into separate files...\n")
    
    # Split each branch into its own file
    for branch_name, branch_data in data.items():
        # Create safe filename
        filename = sanitize_filename(branch_name) + '.json'
        filepath = os.path.join(output_dir, filename)
        
        # Write branch data to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({branch_name: branch_data}, f, indent=2, ensure_ascii=False)
        
        # Get file size
        size = os.path.getsize(filepath)
        total_size += size
        
        # Add to index
        branches_index.append({
            'name': branch_name,
            'filename': filename,
            'batches': list(branch_data.keys()),
            'size_kb': round(size / 1024, 2)
        })
        
        print(f"✓ {branch_name}")
        print(f"  → {filename} ({size / 1024:.2f} KB)")
        print(f"  → {len(branch_data)} batches")
        print()
    
    # Create index.json with list of all branches
    index_filepath = os.path.join(output_dir, 'index.json')
    with open(index_filepath, 'w', encoding='utf-8') as f:
        json.dump({
            'branches': branches_index,
            'total_branches': len(branches_index),
            'generated_at': __import__('datetime').datetime.now().isoformat()
        }, f, indent=2, ensure_ascii=False)
    
    print("=" * 60)
    print("✅ SPLITTING COMPLETE!")
    print("=" * 60)
    print(f"Total branches: {len(branches_index)}")
    print(f"Total size: {total_size / 1024:.2f} KB ({total_size / 1024 / 1024:.2f} MB)")
    print(f"Average per branch: {total_size / len(branches_index) / 1024:.2f} KB")
    print(f"\nFiles created in: {output_dir}/")
    print(f"Index file: {index_filepath}")
    
    # Show largest files
    print("\n📊 Largest branch files:")
    sorted_branches = sorted(branches_index, key=lambda x: x['size_kb'], reverse=True)
    for branch in sorted_branches[:5]:
        print(f"  {branch['name']}: {branch['size_kb']} KB")

if __name__ == "__main__":
    # Change this to your JSON filename
    input_file = "data1.json"  # Update this!
    
    # Check if file exists
    if not os.path.exists(input_file):
        print(f"❌ File not found: {input_file}")
        print("\nAvailable JSON files:")
        for file in os.listdir('.'):
            if file.endswith('.json'):
                print(f"  - {file}")
        exit(1)
    
    split_json(input_file)
    
    print("\n" + "=" * 60)
    print("📦 NEXT STEPS:")
    print("=" * 60)
    print("1. Check the 'data/' folder")
    print("2. You should see separate JSON files for each branch")
    print("3. Deploy the 'data/' folder along with the HTML")
    print("4. The website will load only the needed branch file!")
    print("=" * 60)