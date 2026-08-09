import requests
import os

def get_wp_post_links():
    # ওয়েবসাইটের API URL
    base_url = "https://www.bangladeshcountry.com/wp-json/wp/v2/posts"
    
    # আপনার ওয়ার্ডপ্রেস ইউজারনেম এবং অ্যাপলিকেশন পাসওয়ার্ড এখানে দিন
    username = "Bangladesh Country"
    app_password = "UsW7 6HPK 2Kep YR1c n4oE 83MJ"
    
    # প্রোগ্রামের ঠিক পাশেই ফাইলের লোকেশন সেট করা
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_filename = os.path.join(script_dir, "bangladeshcountry_links.txt")
    
    page = 1
    total_links = 0
    
    print(f"লিংক সংগ্রহ করা শুরু হচ্ছে...\nফাইল সেভ হবে এখানে: {output_filename}\n")
    
    # 'w' মোডে ফাইল খোলা হচ্ছে (ফাইল না থাকলে এটি নিজেই তৈরি করে নেবে)
    with open(output_filename, "w", encoding="utf-8") as file:
        while True:
            # API প্যারামিটার (প্রতি পেজে ১০০টি করে পোস্ট আনবে)
            params = {
                'per_page': 100,
                'page': page
            }
            
            # API রিকোয়েস্ট পাঠানো হচ্ছে
            response = requests.get(base_url, auth=(username, app_password), params=params)
            
            # যদি রিকোয়েস্ট সফল না হয়
            if response.status_code != 200:
                if response.status_code == 400:
                     print("সবগুলো পেজ স্ক্যান করা শেষ!")
                else:
                    print(f"ত্রুটি (Error): API রিকোয়েস্ট ব্যর্থ হয়েছে। স্ট্যাটাস কোড: {response.status_code}")
                break
                
            posts = response.json()
            
            # যদি কোনো পোস্ট না পাওয়া যায়, তবে লুপ বন্ধ করে দাও
            if not posts:
                break
                
            # প্রতিটি পোস্টের লিংক ফাইলে লেখা হচ্ছে
            for post in posts:
                link = post.get('link')
                if link:
                    file.write(link + "\n")
                    total_links += 1
                    
            print(f"পেজ {page} থেকে ডেটা সংগ্রহ করা হয়েছে।")
            page += 1

    print(f"\nকাজ সম্পন্ন হয়েছে! মোট {total_links} টি লিংক আপনার স্ক্রিপ্টের পাশে '.txt' ফাইলে সেভ করা হয়েছে।")

if __name__ == "__main__":
    get_wp_post_links()