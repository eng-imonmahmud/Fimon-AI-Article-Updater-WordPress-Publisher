import pandas as pd
import requests
from urllib.parse import urlparse

# --- কনফিগারেশন ---
WP_URL = "https://www.bangladeshcountry.com/wp-json/wp/v2/posts"
USERNAME = "Bangladesh Country"
APP_PASSWORD = "UsW7 6HPK 2Kep YR1c n4oE 83MJ"
EXCEL_FILE = "bangladeshcountry.com_http_4xx_client_errors_20260222.xlsx"

def find_broken_links_source():
    try:
        df = pd.read_excel(EXCEL_FILE)
        print("সার্চ শুরু হচ্ছে...\n")
        
        for index, row in df.iterrows():
            broken_url = str(row['Page URL']).strip()
            
            path = urlparse(broken_url).path
            search_query = path.strip('/')
            
            if not search_query:
                continue

            # API Call: কন্টেন্ট ফিল্ডটিও নিয়ে আসছি যাচাই করার জন্য
            params = {
                'search': search_query,
                'status': 'publish,draft',
                '_fields': 'id,title,content', # 'content' যোগ করা হয়েছে
                'per_page': 15 # কিছুটা বাড়ানো হলো যাতে কোন সম্ভাব্য ম্যাচ বাদ না পড়ে
            }
            
            response = requests.get(WP_URL, params=params, auth=(USERNAME, APP_PASSWORD))
            
            if response.status_code == 200:
                posts = response.json()
                found_exact_match = False
                
                if posts:
                    for post in posts:
                        # আর্টিকেলের মূল HTML কন্টেন্ট নিচ্ছি
                        content = post.get('content', {}).get('rendered', '')
                        title = post['title']['rendered']
                        post_id = post['id']
                        
                        # পাইথন দিয়ে চেক করছি exact URL টি কন্টেন্টের কোথাও আছে কিনা
                        if broken_url in content:
                            if not found_exact_match:
                                print(f"[+] পাওয়া গেছে! Broken Link: {broken_url}")
                            print(f"    -> সোর্স আর্টিকেল: {title} (Post ID: {post_id})")
                            found_exact_match = True
                            
                if not found_exact_match:
                    print(f"[-] কোথাও পাওয়া যায়নি: {broken_url}")
            else:
                print(f"[!] API Error ({response.status_code}) for {broken_url}")
            
            print("-" * 50)
            
    except FileNotFoundError:
        print(f"এরর: {EXCEL_FILE} ফাইলটি পাওয়া যায়নি।")
    except Exception as e:
        print(f"একটি সমস্যা হয়েছে: {e}")

if __name__ == "__main__":
    find_broken_links_source()