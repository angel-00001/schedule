"""
IIT BHU Timetable Extractor using Playwright
Uses your existing Chrome session - no need to login!

Installation:
pip install playwright
playwright install chromium

Usage:
python playwright_extractor.py
"""

from playwright.sync_api import sync_playwright
import json
import time
import re

LOGIN_URL = "https://academicservices.iitbhu.ac.in/studnt_acad/subjects/"

def extract_page_data(page):
    """Extract subjects and timetable grid from current page"""
    data = {
        'subjects': [],
        'timetable': {}
    }
    
    # Wait for page to load with longer timeout
    try:
        page.wait_for_load_state('domcontentloaded', timeout=30000)
        time.sleep(1.5)
    except:
        print("    ⚠ Page load slow, continuing anyway...")
        time.sleep(2)
    
    # Extract subjects from first table
    try:
        rows = page.locator('table tbody tr').all()
        
        for row in rows:
            try:
                cells = row.locator('td').all()
                if len(cells) < 6:
                    continue
                
                subject_text = cells[0].inner_text().strip()
                type_text = cells[1].inner_text().strip()
                credits_text = cells[2].inner_text().strip()
                ltp_text = cells[3].inner_text().strip()
                
                if not subject_text or type_text not in ['C', 'HU', 'DE', 'PC', 'PE', 'OE', 'HS']:
                    continue
                
                try:
                    float(credits_text)
                except:
                    continue
                
                if not re.match(r'^\d+-\d+-\d+$', ltp_text):
                    continue
                
                slot_cell = cells[5].inner_text().strip()
                slot_match = re.search(r'([A-Z])\s*\(Room:\s*([^)]+)\)', slot_cell)
                
                data['subjects'].append({
                    'subject': subject_text,
                    'type': type_text,
                    'credits': credits_text,
                    'ltp': ltp_text,
                    'slot': slot_match.group(1) if slot_match else '',
                    'room': slot_match.group(2) if slot_match else ''
                })
            except:
                continue
        
        # Extract timetable grid
        try:
            # Look for the timetable table with Day/Time header
            timetable_rows = page.locator('table').filter(has_text='Day / Time').locator('tbody tr').all()
            
            for row in timetable_rows:
                cells = row.locator('td, th').all()
                if len(cells) > 0:
                    day_cell = cells[0].inner_text().strip()
                    
                    # Check if this is a day row
                    if day_cell in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']:
                        day = day_cell[:3].upper()  # MON, TUE, etc.
                        day_schedule = []
                        
                        # Extract each time slot (skip first cell which is the day)
                        for i in range(1, len(cells)):
                            cell_text = cells[i].inner_text().strip()
                            day_schedule.append(cell_text if cell_text else '')
                        
                        data['timetable'][day] = day_schedule
                        
        except Exception as e:
            print(f"    ⚠ Timetable grid error: {str(e)[:50]}")
    
    except Exception as e:
        print(f"    ⚠ Error extracting: {e}")
    
    return data

def extract_all_data():
    """Main extraction function"""
    all_data = {}
    
    with sync_playwright() as p:
        # Connect to existing Chrome instance
        print("🌐 Opening browser...")
        print("💡 Make sure you're already logged into the IIT BHU portal in Chrome!")
        
        # Launch browser (will open new window)
        browser = p.chromium.launch(
            headless=False,
            channel='chrome',  # Use your installed Chrome
            slow_mo=100  # Slow down by 100ms
        )
        
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        
        # Set longer timeout
        context.set_default_timeout(60000)  # 60 seconds
        context.set_default_navigation_timeout(60000)
        
        page = context.new_page()
        
        # Go to the page with retry
        print(f"\n📂 Navigating to {LOGIN_URL}")
        max_retries = 3
        for attempt in range(max_retries):
            try:
                page.goto(LOGIN_URL, timeout=60000, wait_until='domcontentloaded')
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"⚠️  Attempt {attempt + 1} failed, retrying...")
                    time.sleep(2)
                else:
                    raise e
        
        input("\n⏸️  Please login if needed, then press Enter to continue...")
        
        print("\n🚀 Starting extraction...\n")
        
        # Get all branch options
        branch_options = page.locator('select').first.locator('option').all()
        branches = []
        
        for opt in branch_options:
            value = opt.get_attribute('value')
            text = opt.inner_text().strip()
            if value and value.strip():
                branches.append({'value': value, 'text': text})
        
        print(f"📚 Found {len(branches)} branches\n")
        
        for i, branch in enumerate(branches, 1):
            print(f"[{i}/{len(branches)}] {branch['text']}")
            
            # Navigate fresh for each branch
            try:
                page.goto(LOGIN_URL, timeout=60000, wait_until='domcontentloaded')
                time.sleep(2)
            except Exception as e:
                print(f"  ⚠ Navigation failed: {e}")
                continue
            
            # Select branch
            try:
                page.locator('select').first.select_option(branch['value'])
                time.sleep(2)
            except Exception as e:
                print(f"  ⚠ Could not select branch: {e}")
                continue
            
            # Get year options
            year_options = page.locator('select').nth(1).locator('option').all()
            years = [{'value': opt.get_attribute('value'), 'text': opt.inner_text().strip()} 
                    for opt in year_options 
                    if opt.get_attribute('value') and '2025-26' in opt.inner_text() and 'Even' in opt.inner_text()]
            
            print(f"  Found {len(years)} matching years")
            
            all_data[branch['text']] = {}
            
            for j, year in enumerate(years, 1):
                print(f"  [{j}/{len(years)}] {year['text']}")
                
                # Navigate fresh
                page.goto(LOGIN_URL)
                page.wait_for_load_state('networkidle')
                time.sleep(1)
                
                page.locator('select').first.select_option(branch['value'])
                page.wait_for_load_state('networkidle')
                time.sleep(1)
                
                page.locator('select').nth(1).select_option(year['value'])
                page.wait_for_load_state('networkidle')
                time.sleep(2)
                
                # Get batch options
                batch_options = page.locator('select').nth(2).locator('option').all()
                batches = [{'value': opt.get_attribute('value'), 'text': opt.inner_text().strip()} 
                          for opt in batch_options 
                          if opt.get_attribute('value') and opt.get_attribute('value').strip()]
                
                print(f"    Found {len(batches)} batches")
                
                for k, batch in enumerate(batches, 1):
                    print(f"    [{k}/{len(batches)}] {batch['text']}", end='')
                    
                    # Navigate fresh
                    page.goto(LOGIN_URL)
                    page.wait_for_load_state('networkidle')
                    time.sleep(1)
                    
                    page.locator('select').first.select_option(branch['value'])
                    page.wait_for_load_state('networkidle')
                    time.sleep(1)
                    
                    page.locator('select').nth(1).select_option(year['value'])
                    page.wait_for_load_state('networkidle')
                    time.sleep(1)
                    
                    page.locator('select').nth(2).select_option(batch['value'])
                    page.wait_for_load_state('networkidle')
                    time.sleep(2)
                    
                    # Extract data
                    batch_data = extract_page_data(page)
                    all_data[branch['text']][batch['text']] = batch_data
                    
                    has_timetable = 'Yes' if batch_data['timetable'] else 'No'
                    print(f" → {len(batch_data['subjects'])} subjects, grid: {has_timetable}")
        
        browser.close()
    
    return all_data

def main():
    print("=" * 60)
    print("IIT BHU Timetable Data Extractor (Playwright)")
    print("=" * 60)
    
    try:
        all_data = extract_all_data()
        
        if all_data:
            total_subjects = sum(
                len(all_data[b][batch]['subjects'])
                for b in all_data
                for batch in all_data[b]
            )
            
            print("\n" + "=" * 60)
            print("✅ EXTRACTION COMPLETE!")
            print("=" * 60)
            print(f"Branches: {len(all_data)}")
            print(f"Total batches: {sum(len(all_data[b]) for b in all_data)}")
            print(f"Total subjects: {total_subjects}")
            
            filename = f"timetable_data_{int(time.time())}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n💾 Saved to: {filename}")
        else:
            print("\n❌ No data extracted")
    
    except KeyboardInterrupt:
        print("\n\n⛔ Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()