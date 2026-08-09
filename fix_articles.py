import requests
import re
import time
from requests.auth import HTTPBasicAuth

# আপনার ওয়েবসাইটের তথ্য
WP_URL = "https://www.bangladeshcountry.com/wp-json/wp/v2/posts"
USERNAME = "Bangladesh Country"
APP_PASSWORD = "UsW7 6HPK 2Kep YR1c n4oE 83MJ"

def needs_fixing(text):
    """চেক করবে আর্টিকেলে আসলেই কোনো মার্কডাউন সমস্যা আছে কিনা"""
    if not text: 
        return False
    # ১. বোল্ড (**) আছে কিনা
    if '**' in text: 
        return True
    # ২. ইটালিক (*text*) আছে কিনা
    if re.search(r'\*(?!\s)([^\*]+?)(?<!\s)\*', text): 
        return True
    # ৩. যতিচিহ্নের পর স্টার আছে কিনা (HTML ট্যাগ থাকলেও ধরবে)
    if re.search(r'([.?!:])\s*\*(?=\s*|<|[A-Za-z0-9])', text): 
        return True
    # ৪. লাইনের শুরুতে স্টার বা ড্যাশ দিয়ে লিস্ট আছে কিনা
    if re.search(r'(?m)^[\*\-](?=\s*|<|[A-Za-z0-9])', text): 
        return True
    
    return False

def clean_and_format_html(content):
    # অপ্রয়োজনীয় মার্কডাউন সরানো
    text = content.replace('```html', '').replace('```', '')
    
    # বোল্ড এবং ইটালিক ঠিক করা
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(?!\s)([^\*]+?)(?<!\s)\*', r'<em>\1</em>', text)
    
    # যতিচিহ্নের (., :, ?, !) পর থাকা লিস্টগুলোকে আলাদা লাইনে আনা
    text = re.sub(r'([.?!:])\s*\*(?=\s*|<|[A-Za-z0-9])', r'\1\n\n* ', text)
    
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    html_blocks = []
    in_list = False
    
    for line in lines:
        # চেক করা হচ্ছে লাইনটি বুলেট পয়েন্ট কিনা
        if re.match(r'^[\*\-]\s+|^[\*\-](?=[A-Za-z0-9<])', line):
            if not in_list:
                html_blocks.append('<ul>') 
                in_list = True
            item_text = re.sub(r'^[\*\-]\s*', '', line)
            html_blocks.append(f'<li>{item_text}</li>')
        else:
            if in_list:
                html_blocks.append('</ul>') 
                in_list = False
            
            # HTML ট্যাগ বাদে বাকিগুলোকে প্যারাগ্রাফ করা
            if re.match(r'^</?([a-z0-9]+)[^>]*>', line):
                html_blocks.append(line)
            else:
                html_blocks.append(f'<p>{line}</p>')
                
    # লুপ শেষে যদি লিস্ট ওপেন থাকে, তবে তা ক্লোজ করা
    if in_list:
        html_blocks.append('</ul>')
        
    return '\n'.join(html_blocks)

def fix_all_existing_articles():
    print("ওয়েবসাইটের সব পোস্ট স্ক্যান করা শুরু হচ্ছে...")
    page = 1
    fixed_count = 0
    scanned_count = 0 
    skipped_count = 0 

    while True:
        print(f"\n--- Page {page} লোড করা হচ্ছে ---")
        
        try:
            response = requests.get(f"{WP_URL}?context=edit&per_page=100&page={page}", auth=HTTPBasicAuth(USERNAME, APP_PASSWORD), timeout=30)
        except Exception as e:
            print(f"API তে কানেক্ট করতে সমস্যা হচ্ছে: {e}")
            break
            
        if response.status_code != 200:
            if 'rest_post_invalid_page_number' in response.text:
                print("\nসবগুলো পোস্ট স্ক্যান করা সফলভাবে শেষ হয়েছে!")
            else:
                print(f"API Error: {response.status_code} - {response.text}")
            break
            
        posts = response.json()
        if not posts:
            break
            
        for post in posts:
            scanned_count += 1
            content = post['content']['raw'] if 'raw' in post['content'] else post['content']['rendered']
            
            # প্রতি ৫০টি স্ক্যানের পর আপডেট
            if scanned_count % 50 == 0:
                print(f"  [চলমান...] এ পর্যন্ত {scanned_count} টি পোস্ট স্ক্যান করা হয়েছে। (Skipped: {skipped_count})")
            
            if needs_fixing(content):
                print(f"\n[মোট স্ক্যান: {scanned_count}] -> আপডেট করা হচ্ছে: Post ID {post['id']} - '{post['title']['rendered']}'")
                
                gutenberg_ready_content = clean_and_format_html(content)
                update_url = f"{WP_URL}/{post['id']}"
                update_data = {'content': gutenberg_ready_content}
                
                max_retries = 20
                for attempt in range(1, max_retries + 1):
                    try:
                        update_response = requests.post(update_url, json=update_data, auth=HTTPBasicAuth(USERNAME, APP_PASSWORD), timeout=30)
                        
                        if update_response.status_code == 200:
                            print(f"    ✅ সফলভাবে আপডেট হয়েছে! (চেষ্টা: {attempt})")
                            fixed_count += 1
                            break 
                        else:
                            print(f"    ⚠️ আপডেট ব্যর্থ! (চেষ্টা: {attempt}/{max_retries}) Error: {update_response.status_code}")
                            if attempt < max_retries:
                                # আপনার 60 সেকেন্ডের টাইমার
                                print("    ⏳ 60 সেকেন্ড পর পুনরায় চেষ্টা করা হচ্ছে...")
                                time.sleep(60)
                    except Exception as e:
                        print(f"    ⚠️ নেটওয়ার্ক টাইমআউট! Error: {e}")
                        if attempt < max_retries:
                            # আপনার 60 সেকেন্ডের টাইমার
                            print("    ⏳ 60 সেকেন্ড পর পুনরায় চেষ্টা করা হচ্ছে...")
                            time.sleep(60)
                time.sleep(1) 
            else:
                skipped_count += 1

        page += 1

    # আপনার কাঙ্ক্ষিত ফাইনাল রিপোর্ট
    print(f"\n=====================================")
    print(f"          ফাইনাল রিপোর্ট          ")
    print(f"=====================================")
    print(f"মোট স্ক্যান করা পোস্ট: {scanned_count} টি")
    print(f"মোট স্কিপ করা হয়েছে (যেগুলো আগে থেকেই ঠিক): {skipped_count} টি")
    print(f"মোট নতুন করে ঠিক করা পোস্ট: {fixed_count} টি")
    print(f"=====================================")

# প্রোগ্রামটি রান করা
fix_all_existing_articles()