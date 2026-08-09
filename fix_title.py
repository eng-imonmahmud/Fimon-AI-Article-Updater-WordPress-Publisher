import requests
import time
from requests.auth import HTTPBasicAuth

# আপনার ওয়েবসাইটের তথ্য (এখানে আপনার অ্যাপ পাসওয়ার্ড দিন)
WP_URL = "https://www.bangladeshcountry.com/wp-json/wp/v2/posts"
USERNAME = "Bangladesh Country"
APP_PASSWORD = "UsW7 6HPK 2Kep YR1c n4oE 83MJ"

def to_title_case(title):
    """টাইটেলকে স্ট্যান্ডার্ড Title Case-এ রূপান্তর করার ফাংশন"""
    if not title:
        return title
        
    # যে শব্দগুলো সাধারণত ছোট হাতের থাকে (যদি বাক্যের শুরুতে বা শেষে না হয়)
    minor_words = ['a', 'an', 'the', 'and', 'but', 'or', 'for', 'nor', 'on', 'at', 'to', 'from', 'by', 'with', 'in', 'of']
    
    words = title.split()
    if not words: return title
    
    title_words = []
    for i, word in enumerate(words):
        # প্রথম এবং শেষ শব্দ সবসময় বড় হাতের হবে
        if i == 0 or i == len(words) - 1:
            title_words.append(word.capitalize())
        # যদি শব্দটি minor_words এর তালিকায় থাকে, তবে ছোট হাতের হবে
        elif word.lower() in minor_words:
            title_words.append(word.lower())
        # বাকি সব শব্দের প্রথম অক্ষর বড় হাতের হবে
        else:
            title_words.append(word.capitalize())
            
    return ' '.join(title_words)

def fix_all_post_titles():
    print("ওয়েবসাইটের সব পোস্টের টাইটেল স্ক্যান করা শুরু হচ্ছে...")
    page = 1
    fixed_count = 0
    scanned_count = 0 
    skipped_count = 0 

    while True:
        print(f"\n--- Page {page} লোড করা হচ্ছে ---")
        
        try:
            # context=edit ব্যবহার করলে raw টাইটেল পাওয়া যায়, যা HTML entity (যেমন &#8211;) মুক্ত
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
            
            # টাইটেলের ডেটা নেওয়া হচ্ছে
            old_title = post['title']['raw'] if 'raw' in post['title'] else post['title']['rendered']
            new_title = to_title_case(old_title)
            
            # প্রতি ৫০টি স্ক্যানের পর আপডেট জানানো
            if scanned_count % 50 == 0:
                print(f"  [চলমান...] এ পর্যন্ত {scanned_count} টি পোস্ট স্ক্যান করা হয়েছে। (Skipped: {skipped_count})")
            
            # যদি পুরনো টাইটেল এবং নতুন টাইটেল আলাদা হয়, তার মানে আপডেট করা প্রয়োজন
            if old_title != new_title:
                print(f"\n[মোট স্ক্যান: {scanned_count}] -> আপডেট করা হচ্ছে: Post ID {post['id']}")
                print(f"    পুরনো: {old_title}")
                print(f"    নতুন:  {new_title}")
                
                update_url = f"{WP_URL}/{post['id']}"
                update_data = {'title': new_title} # শুধু টাইটেল ফিল্ড আপডেট করা হচ্ছে
                
                max_retries = 3
                for attempt in range(1, max_retries + 1):
                    try:
                        update_response = requests.post(update_url, json=update_data, auth=HTTPBasicAuth(USERNAME, APP_PASSWORD), timeout=30)
                        
                        if update_response.status_code == 200:
                            print(f"    ✅ সফলভাবে টাইটেল আপডেট হয়েছে!")
                            fixed_count += 1
                            break 
                        else:
                            print(f"    ⚠️ আপডেট ব্যর্থ! (চেষ্টা: {attempt}/{max_retries}) Error: {update_response.status_code}")
                            if attempt < max_retries:
                                time.sleep(60)
                    except Exception as e:
                        print(f"    ⚠️ নেটওয়ার্ক টাইমআউট! Error: {e}")
                        if attempt < max_retries:
                            time.sleep(60)
                time.sleep(1) # API Rate limit এড়ানোর জন্য ১ সেকেন্ড বিরতি
            else:
                skipped_count += 1

        page += 1

    print(f"\n=====================================")
    print(f"          ফাইনাল রিপোর্ট          ")
    print(f"=====================================")
    print(f"মোট স্ক্যান করা পোস্ট: {scanned_count} টি")
    print(f"আগে থেকেই Title Case এ ছিল (Skipped): {skipped_count} টি")
    print(f"নতুন করে ঠিক করা টাইটেল: {fixed_count} টি")
    print(f"=====================================")

# প্রোগ্রামটি রান করা
if __name__ == '__main__':
    fix_all_post_titles()