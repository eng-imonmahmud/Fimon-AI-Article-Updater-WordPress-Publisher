import sys
import os
import json
import base64
import threading
import time
import io
import traceback
import random
import re
import warnings
import shutil
import stat
import glob
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse, unquote
from requests.auth import HTTPBasicAuth
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Suppress warnings
warnings.filterwarnings("ignore")

# --- 1. Graceful Import Handling ---
try:
    import customtkinter as ctk
    import tkinter as tk
    from tkinter import messagebox, filedialog, simpledialog
    import requests
    import pandas as pd
    import google.generativeai as genai
    from PIL import Image, UnidentifiedImageError

except ImportError as e:
    import tkinter
    from tkinter import messagebox
    root = tkinter.Tk()
    root.withdraw()
    messagebox.showerror("Missing Library", f"Critical Error: Missing Library.\n\nDetails: {e}\n\nPlease run: pip install customtkinter requests pandas google-generativeai openpyxl Pillow beautifulsoup4 urllib3")
    sys.exit(1)

# --- Configuration & Style ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

# --- Backend: Config Manager ---
class ConfigManager:
    config_file_lock = threading.Lock() # Added lock at manager level for safety

    @staticmethod
    def save_config(data):
        with ConfigManager.config_file_lock:
            try:
                config_dir = os.path.dirname(CONFIG_FILE)
                if config_dir and not os.path.exists(config_dir):
                    os.makedirs(config_dir, exist_ok=True)

                json_str = json.dumps(data)
                encoded_bytes = base64.b64encode(json_str.encode("utf-8"))
                with open(CONFIG_FILE, "wb") as f:
                    f.write(encoded_bytes)
            except Exception as e:
                print(f"Error saving config: {e}")

    @staticmethod
    def load_config():
        default_config = {"profiles": {}, "active_profile": "Default", "saved_strategies": {}}
        with ConfigManager.config_file_lock:
            if not os.path.exists(CONFIG_FILE):
                return default_config
            try:
                with open(CONFIG_FILE, "rb") as f:
                    encoded_bytes = f.read()
                decoded_str = base64.b64decode(encoded_bytes).decode("utf-8")
                data = json.loads(decoded_str)
                if "profiles" not in data: data["profiles"] = {}
                if "saved_strategies" not in data: data["saved_strategies"] = {}
                return data
            except:
                return default_config

# --- Main Application ---
class FimonAIUpdater(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("FIMON AI ARTICLE UPDATER - v1.0")
        self.geometry("1150x900")
        self.resizable(True, True)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        icon_path = os.path.join(BASE_DIR, "ai_icon.ico")
        if os.path.exists(icon_path):
            try: self.iconbitmap(icon_path)
            except: pass

        # FIX: Ensure initial config loading is thread-safe using RLock to prevent internal deadlocks
        self.config_lock = threading.RLock() 
        with self.config_lock:
            self.config_data = ConfigManager.load_config()
        
        self.is_running = False 
        self.worker_thread = None
        
        self.term_cache = {"categories": {}, "tags": {}} 

        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.footer_frame = ctk.CTkFrame(self, height=30, fg_color="transparent")
        self.footer_frame.pack(fill="x", side="bottom", padx=10, pady=5)
        
        self.dev_label = ctk.CTkLabel(
            self.footer_frame, 
            text="Developer: Imon Mahmud | +8801739319407 | Version: 1.0",
            font=("Arial", 10, "bold"), text_color="gray"
        )
        self.dev_label.pack(side="right")

        # FIX: Initialize HTTP Session with robust retry logic
        self.http_session = self.get_robust_session()

        self.show_step_1()

    def get_robust_session(self):
        """Creates a requests session with automatic retries and backoff for network stability"""
        session = requests.Session()
        retry = Retry(
            total=5,
            read=5,
            connect=5,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def on_closing(self):
        self.is_running = False
        self.destroy()
        sys.exit(0)

    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def save_config_to_file(self):
        # FIX: Ensure saving is thread-safe by copying data while locked
        with self.config_lock:
            import copy
            data_copy = copy.deepcopy(self.config_data)
        ConfigManager.save_config(data_copy)

    def get_safe_attr(self, obj, key, default):
        if isinstance(obj, dict):
            return obj.get(key, default)
        else:
            return getattr(obj, key, default)

    # --- Thread Safe UI Updaters ---
    def log(self, msg, error=False):
        tag = "error" if error else "info"
        def _update():
            if not self.winfo_exists(): return
            if hasattr(self, 'console') and self.console and self.console.winfo_exists():
                try:
                    textbox_widget = self.console._textbox if hasattr(self.console, "_textbox") else self.console
                    is_at_bottom = textbox_widget.yview()[1] >= 0.99 

                    try:
                        textbox_widget.tag_config("error", foreground="#FF5555")
                        textbox_widget.tag_config("info", foreground="#FFFFFF")
                    except: pass 

                    self.console.insert("end", f"{msg}\n", tag)
                    
                    if is_at_bottom:
                        self.console.see("end")
                    
                    if error and hasattr(self, 'error_log') and self.error_log.winfo_exists():
                        err_widget = self.error_log._textbox if hasattr(self.error_log, "_textbox") else self.error_log
                        err_at_bottom = err_widget.yview()[1] >= 0.99
                        
                        self.error_log.insert("end", f"{datetime.now().strftime('%H:%M:%S')} - Error occurred (See Console)\n")
                        
                        if err_at_bottom:
                            self.error_log.see("end")
                            
                except Exception as e:
                    print(f"[UI Log Error]: {e} | Message: {msg}")
            else:
                prefix = "ERROR" if error else "INFO"
                print(f"[{prefix}] {msg}")

        self.after(0, _update)

    def update_ui(self, current, total):
        val = current / total if total > 0 else 0
        def _update():
            if not self.winfo_exists(): return
            if hasattr(self, 'progress_bar') and self.progress_bar.winfo_exists():
                try:
                    self.progress_bar.set(val)
                    self.progress_lbl.configure(text=f"Progress: {current}/{total}")
                except: pass
        self.after(0, _update)

    def toggle_ui_state(self, widget, state="normal", text=None):
        def _update():
            if not self.winfo_exists(): return
            try:
                if widget.winfo_exists():
                    widget.configure(state=state)
                    if text: widget.configure(text=text)
            except: pass
        self.after(0, _update)

    # =================================================
    # STEP 1: Multi-Profile Website Credentials
    # =================================================
    def show_step_1(self):
        self.clear_frame()
        ctk.CTkLabel(self.main_frame, text="STEP 1: Website Profiles & Credentials", font=("Arial", 20, "bold")).pack(pady=10)

        profile_frame = ctk.CTkFrame(self.main_frame)
        profile_frame.pack(fill="x", padx=50, pady=10)
        
        ctk.CTkLabel(profile_frame, text="Select Profile:").pack(side="left", padx=10)
        
        # FIX: Consistent locking for config reads
        with self.config_lock:
            self.profile_names = list(self.config_data["profiles"].keys())
            active_profile = self.config_data.get("active_profile", "Default")

        if not self.profile_names: self.profile_names = ["Default"]
        
        self.combo_profile = ctk.CTkComboBox(profile_frame, values=self.profile_names, command=self.load_profile_data, width=250)
        self.combo_profile.set(active_profile)
        self.combo_profile.pack(side="left", padx=10)

        ctk.CTkButton(profile_frame, text="Save/Update Profile", fg_color="#27AE60", width=120, command=self.save_current_profile).pack(side="left", padx=5)
        ctk.CTkButton(profile_frame, text="Delete", fg_color="#C0392B", width=80, command=self.delete_profile).pack(side="left", padx=5)

        self.entries_step1 = {}
        fields = {
            "wp_url": "WP URL (e.g. https://site.com)", 
            "wp_user": "Username", 
            "wp_app_pass": "Application Password"
        }
        
        self.input_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.input_frame.pack(fill="x", padx=50, pady=10)

        for key, label in fields.items():
            row = ctk.CTkFrame(self.input_frame, fg_color="transparent")
            row.pack(fill="x", pady=5)
            ctk.CTkLabel(row, text=label, width=250, anchor="w").pack(side="left")
            entry = ctk.CTkEntry(row, width=400)
            entry.pack(side="left", padx=10)
            if key == "wp_app_pass": entry.configure(show="*")
            self.entries_step1[key] = entry

        self.load_profile_data(self.combo_profile.get())

        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(pady=20)

        self.btn_verify = ctk.CTkButton(btn_frame, text="Verify Connection", width=150, fg_color="#3498DB", command=self.verify_wp_connection)
        self.btn_verify.pack(side="left", padx=10)
        
        self.btn_next_s1 = ctk.CTkButton(btn_frame, text="NEXT >", command=self.validate_and_next_step_1)
        self.btn_next_s1.pack(side="left", padx=10)

    def validate_and_next_step_1(self):
        url = self.entries_step1['wp_url'].get().strip()
        user = self.entries_step1['wp_user'].get().strip()
        pwd = self.entries_step1['wp_app_pass'].get().strip()

        if not url or not user or not pwd:
            messagebox.showerror("Validation Error", "All fields are mandatory!")
            return
        
        active_prof = self.combo_profile.get()
        
        # FIX: Safe and strict write to config
        with self.config_lock:
            if active_prof not in self.config_data["profiles"]:
                self.config_data["profiles"][active_prof] = {}
            for key, entry in self.entries_step1.items():
                self.config_data["profiles"][active_prof][key] = entry.get()
            self.config_data["active_profile"] = active_prof
        
        self.save_config_to_file()
        self.show_step_2()

    def load_profile_data(self, profile_name):
        for entry in self.entries_step1.values(): entry.delete(0, 'end')
        
        with self.config_lock:
            data = self.config_data["profiles"].get(profile_name, {})
            
        for key, entry in self.entries_step1.items():
            if key in data: entry.insert(0, data[key])
            
        with self.config_lock:
            self.config_data["active_profile"] = profile_name

    def save_current_profile(self):
        current = self.combo_profile.get()
        new_name = simpledialog.askstring("Save Profile", "Enter Profile Name:", initialvalue=current)
        if new_name:
            profile_data = {}
            for key, entry in self.entries_step1.items():
                profile_data[key] = entry.get()
                
            with self.config_lock:
                self.config_data["profiles"][new_name] = profile_data
                self.config_data["active_profile"] = new_name
                self.profile_names = list(self.config_data["profiles"].keys())
                
            self.save_config_to_file()
            self.combo_profile.configure(values=self.profile_names)
            self.combo_profile.set(new_name)
            messagebox.showinfo("Saved", f"Profile '{new_name}' saved successfully!")

    def delete_profile(self):
        current = self.combo_profile.get()
        with self.config_lock:
            exists = current in self.config_data["profiles"]
            
        if exists:
            if messagebox.askyesno("Confirm", f"Delete profile '{current}'?"):
                with self.config_lock:
                    del self.config_data["profiles"][current]
                    self.profile_names = list(self.config_data["profiles"].keys())
                    if not self.profile_names: self.profile_names = ["Default"]
                    
                self.save_config_to_file()
                self.combo_profile.configure(values=self.profile_names)
                self.combo_profile.set(self.profile_names[0])
                self.load_profile_data(self.profile_names[0])

    def verify_wp_connection(self):
        url = self.entries_step1['wp_url'].get().rstrip('/')
        user = self.entries_step1['wp_user'].get()
        pwd = self.entries_step1['wp_app_pass'].get()

        if not url or not user or not pwd:
            messagebox.showerror("Error", "All fields are required!")
            return

        self.btn_verify.configure(text="Checking...", state="disabled")
        threading.Thread(target=self._run_verify, args=(url, user, pwd), daemon=True).start()

    def _run_verify(self, url, user, pwd):
        try:
            endpoint = f"{url}/wp-json/wp/v2/users/me"
            # FIX: Using robust session instead of bare requests.get
            res = self.http_session.get(endpoint, auth=HTTPBasicAuth(user, pwd), timeout=20)
            if res.status_code == 200:
                self.toggle_ui_state(self.btn_verify, "normal", "Verified ✔ (Green)")
                self.after(0, lambda: self.btn_verify.configure(fg_color="green"))
            else:
                self.toggle_ui_state(self.btn_verify, "normal", f"Failed ({res.status_code}) ❌")
                self.after(0, lambda: self.btn_verify.configure(fg_color="red"))
        except Exception as e:
            self.toggle_ui_state(self.btn_verify, "normal", "Error ❌")
            self.after(0, lambda: self.btn_verify.configure(fg_color="red"))
            print(f"Verify Error: {e}")

    # =================================================
    # STEP 2: API Configuration
    # =================================================
    def show_step_2(self):
        self.clear_frame()
        ctk.CTkLabel(self.main_frame, text="STEP 2: API & Model Configuration", font=("Arial", 20, "bold")).pack(pady=20)
        
        container = ctk.CTkFrame(self.main_frame)
        container.pack(fill="x", padx=50, pady=10)

        ctk.CTkLabel(container, text="Google Gemini API Setup", font=("Arial", 14, "bold"), text_color="#3498DB").pack(pady=5)

        self.api_input_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.api_input_frame.pack(fill="x", padx=20, pady=10)
        self.api_input_frame.columnconfigure(0, weight=1)
        
        self.api_key_entry = ctk.CTkEntry(self.api_input_frame, placeholder_text="Enter Gemini API Key Here", show="*", height=40, font=("Arial", 12))
        
        with self.config_lock:
            api_key = self.config_data.get('api_key', '')
            
        if api_key: 
            self.api_key_entry.insert(0, api_key)
        
        self.api_key_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        ctk.CTkButton(self.api_input_frame, text="Check Models", height=40, command=self.check_api_models).grid(row=0, column=1)
        
        self.model_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.model_frame.pack(pady=10, fill="x")
        
        if api_key: 
            self.after(100, lambda: self.check_api_models(silent=True))

        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(pady=20)
        ctk.CTkButton(btn_frame, text="< BACK", fg_color="gray", command=self.show_step_1).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Clear Data", fg_color="#C0392B", width=80, command=self.clear_step_2).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="NEXT >", command=self.save_step_2).pack(side="left", padx=10)

    def clear_step_2(self):
        self.api_key_entry.delete(0, 'end')
        for widget in self.model_frame.winfo_children(): widget.destroy()
        keys_to_remove = ['api_key', 'text_model', 'vision_model', 'img_gen_model']
        with self.config_lock:
            for k in keys_to_remove:
                if k in self.config_data: del self.config_data[k]
        self.save_config_to_file()

    def check_api_models(self, silent=False):
        api_key = self.api_key_entry.get().strip()
        if not api_key:
            if not silent: messagebox.showerror("Error", "Please enter API Key!")
            return
        
        for widget in self.model_frame.winfo_children(): widget.destroy()
        
        def fetch_models():
            text_models = []
            vision_models = []
            gen_models = [] 
            
            try:
                genai.configure(api_key=api_key)
                all_models_api = genai.list_models()
                
                for m in all_models_api:
                    name = self.get_safe_attr(m, 'name', '')
                    methods = self.get_safe_attr(m, 'supported_generation_methods', [])
                    
                    if 'generateContent' in methods:
                        text_models.append(name)
                        vision_models.append(name)
                    
                    gen_models.append(name)

                if not text_models: text_models = ["models/gemini-2.5-pro", "models/gemini-2.5-pro"]
                if not vision_models: vision_models = ["models/gemini-2.5-pro", "models/gemini-2.5-pro"]
                
                if "models/imagen-4.0-fast-generate-001" not in gen_models:
                    gen_models.insert(0, "models/imagen-4.0-fast-generate-001")
                
                text_models.sort(reverse=True)
                vision_models.sort(reverse=True)
                gen_models.sort(reverse=True) 
                
                self.after(0, lambda: self.update_model_ui(text_models, vision_models, gen_models, silent))
            except Exception as e:
                err_msg = str(e)
                if not silent: self.after(0, lambda: messagebox.showerror("API Error", f"Error: {err_msg}"))

        threading.Thread(target=fetch_models, daemon=True).start()

    def update_model_ui(self, text_m, vision_m, gen_m, silent):
        try:
            if not self.model_frame.winfo_exists(): return
        except: return

        r1 = ctk.CTkFrame(self.model_frame, fg_color="transparent")
        r1.pack(fill="x", pady=5)
        ctk.CTkLabel(r1, text="Text Gen Model:", width=150, anchor="w").pack(side="left")
        self.combo_text = ctk.CTkComboBox(r1, values=text_m, width=350)
        
        with self.config_lock:
            saved_text = self.config_data.get('text_model', text_m[0])
            saved_vision = self.config_data.get('vision_model', vision_m[0])
            saved_gen = self.config_data.get('img_gen_model')

        self.combo_text.set(saved_text)
        self.combo_text.pack(side="left")

        r2 = ctk.CTkFrame(self.model_frame, fg_color="transparent")
        r2.pack(fill="x", pady=5)
        ctk.CTkLabel(r2, text="Vision (Read Img):", width=150, anchor="w").pack(side="left")
        self.combo_vision = ctk.CTkComboBox(r2, values=vision_m, width=350)
        
        self.combo_vision.set(saved_vision)
        self.combo_vision.pack(side="left")

        r3 = ctk.CTkFrame(self.model_frame, fg_color="transparent")
        r3.pack(fill="x", pady=5)
        ctk.CTkLabel(r3, text="Image Gen Model:", width=150, anchor="w").pack(side="left")
        
        if not gen_m: gen_m = ["models/imagen-4.0-fast-generate-001"]
        self.combo_gen = ctk.CTkComboBox(r3, values=gen_m, width=350)
        
        if saved_gen and saved_gen in gen_m:
            self.combo_gen.set(saved_gen)
        else:
            self.combo_gen.set(gen_m[0])
            
        self.combo_gen.pack(side="left")

        if not silent: messagebox.showinfo("Success", "Models connected successfully! (All Models Unlocked)")

    def save_step_2(self):
        with self.config_lock:
            self.config_data['api_type'] = "Gemini"
            self.config_data['api_key'] = self.api_key_entry.get().strip()
            
            if hasattr(self, 'combo_text'):
                self.config_data['text_model'] = self.combo_text.get()
                self.config_data['vision_model'] = self.combo_vision.get()
                self.config_data['img_gen_model'] = self.combo_gen.get()
            
        self.save_config_to_file()
        self.show_step_3()

    # =================================================
    # STEP 3: HUB & SPOKE CONTENT SETUP
    # =================================================
    def show_step_3(self):
        self.clear_frame()
        
        # Check if we have previous saved state (Back button pressed)
        has_saved_state = hasattr(self, 'plain_content_structure') and bool(self.plain_content_structure)
        
        self.content_structure = [] # Reset active UI variables
        
        self.scroll_frame = ctk.CTkScrollableFrame(self.main_frame, width=900, height=600)
        self.scroll_frame.pack(fill="both", expand=True, pady=(10, 0))
        
        ctk.CTkLabel(self.scroll_frame, text="STEP 3: Hub & Spoke Content Setup (Excel Only)", font=("Arial", 20, "bold")).pack(pady=10)
        
        # Container for all dynamic Pillar blocks
        self.pillars_container = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        self.pillars_container.pack(fill="x", expand=True, padx=10)
        
        # Add Pillar Button
        btn_add_pillar = ctk.CTkButton(self.scroll_frame, text="+ Add New Pillar Page File", fg_color="#8E44AD", hover_color="#732D91", command=self.add_pillar_ui_block)
        btn_add_pillar.pack(pady=15)
        
        # Global Settings
        global_frame = ctk.CTkFrame(self.scroll_frame)
        global_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(global_frame, text="Global Settings", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=5)
        
        # Retrieve saved settings if returning
        with self.config_lock:
            saved_auto_tags = self.config_data.get('auto_tags', 'on')
            saved_cat = self.config_data.get('wp_category', "Click 'Load' ->")

        self.var_tags = ctk.StringVar(value=saved_auto_tags)
        ctk.CTkCheckBox(global_frame, text="Regenerate Tags by AI", variable=self.var_tags, onvalue="on", offvalue="off").pack(anchor="w", padx=20, pady=10)

        # 5. Categories Setup (From Website)
        cat_frame = ctk.CTkFrame(self.scroll_frame)
        cat_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(cat_frame, text="5. Categories Setup", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=5)
        
        row_cat = ctk.CTkFrame(cat_frame, fg_color="transparent")
        row_cat.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(row_cat, text="Select Website Category:").pack(side="left", padx=10)
        self.combo_wp_cats = ctk.CTkComboBox(row_cat, values=[saved_cat], width=200)
        self.combo_wp_cats.set(saved_cat)
        self.combo_wp_cats.pack(side="left", padx=5)
        
        btn_fetch_cats = ctk.CTkButton(row_cat, text="Load Categories", width=120, fg_color="#2980B9", command=self.load_wp_categories)
        btn_fetch_cats.pack(side="left", padx=5) 
 
        # Navigation Buttons
        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="< BACK", fg_color="gray", command=self.show_step_2).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="NEXT >", command=self.save_step_3_and_proceed).pack(side="left", padx=10)
        
        # Restore blocks if data exists, otherwise add a blank one
        if has_saved_state:
            for p_data in self.plain_content_structure:
                self.add_pillar_ui_block(init_data=p_data)
        else:
            self.add_pillar_ui_block()

    def add_pillar_ui_block(self, init_data=None):
        pillar_dict = {
            'type': 'pillar',
            'full_path': init_data['full_path'] if init_data else '',
            'file_path_var': ctk.StringVar(value=init_data['file_path'] if init_data else "No file selected"),
            'col_url_var': ctk.StringVar(value=init_data['col_url'] if init_data else ""),
            'col_kw_var': ctk.StringVar(value=init_data['col_kw'] if init_data else ""),
            'col_lsi_var': ctk.StringVar(value=init_data['col_lsi'] if init_data else ""),
            'col_cluster_var': ctk.StringVar(value=init_data['col_cluster'] if init_data else ""),               
            'main_row_var': ctk.StringVar(value=init_data['main_row'] if init_data else "4"),         
            'lsi_start_var': ctk.StringVar(value=init_data['lsi_start'] if init_data else "4"),        
            'lsi_end_var': ctk.StringVar(value=init_data['lsi_end'] if init_data else "16"),         
            'cluster_start_var': ctk.StringVar(value=init_data['cluster_start'] if init_data else "4"),    
            'cluster_end_var': ctk.StringVar(value=init_data['cluster_end'] if init_data else "4"),      
            'sub_pages': []
        }
        
        p_frame = ctk.CTkFrame(self.pillars_container, border_width=2, border_color="#3498DB")
        p_frame.pack(fill="x", pady=10, ipadx=5, ipady=5)
        
        header = ctk.CTkFrame(p_frame, fg_color="transparent")
        header.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(header, text=f"Pillar Page {len(self.content_structure) + 1}", font=("Arial", 14, "bold"), text_color="#3498DB").pack(side="left")
        
        self._build_excel_row(p_frame, pillar_dict)
        
        # Sub-pages container (indented)
        subs_container = ctk.CTkFrame(p_frame, fg_color="transparent")
        subs_container.pack(fill="x", padx=30, pady=5) 
        
        # Add Sub-page button
        btn_add_sub = ctk.CTkButton(p_frame, text="+ Add More Sub page File", fg_color="#E67E22", hover_color="#D35400", 
                                    command=lambda: self.add_subpage_ui_block(pillar_dict, subs_container))
        btn_add_sub.pack(pady=10)
        
        if init_data and init_data.get('sub_pages'):
            for sub_data in init_data['sub_pages']:
                self.add_subpage_ui_block(pillar_dict, subs_container, init_data=sub_data)
                
        self.content_structure.append(pillar_dict)

    def add_subpage_ui_block(self, pillar_dict, container, init_data=None):
        sub_dict = {
            'type': 'sub',
            'full_path': init_data['full_path'] if init_data else '',
            'file_path_var': ctk.StringVar(value=init_data['file_path'] if init_data else "No file selected"),
            'col_url_var': ctk.StringVar(value=init_data['col_url'] if init_data else ""),
            'col_kw_var': ctk.StringVar(value=init_data['col_kw'] if init_data else ""),
            'col_lsi_var': ctk.StringVar(value=init_data['col_lsi'] if init_data else ""),
            'col_cluster_var': ctk.StringVar(value=init_data['col_cluster'] if init_data else ""),               
            'main_row_var': ctk.StringVar(value=init_data['main_row'] if init_data else "4"),         
            'lsi_start_var': ctk.StringVar(value=init_data['lsi_start'] if init_data else "4"),        
            'lsi_end_var': ctk.StringVar(value=init_data['lsi_end'] if init_data else "16"),         
            'cluster_start_var': ctk.StringVar(value=init_data['cluster_start'] if init_data else "4"),    
            'cluster_end_var': ctk.StringVar(value=init_data['cluster_end'] if init_data else "4")       
        }
        
        s_frame = ctk.CTkFrame(container, border_width=1, border_color="#2ECC71")
        s_frame.pack(fill="x", pady=5)
        
        lbl = ctk.CTkLabel(s_frame, text=f"Sub-page {len(pillar_dict['sub_pages']) + 1}", font=("Arial", 12, "bold"), text_color="#2ECC71")
        lbl.pack(anchor="w", padx=10, pady=2)
        
        self._build_excel_row(s_frame, sub_dict)
        
        pillar_dict['sub_pages'].append(sub_dict)

    def _build_excel_row(self, parent_frame, data_dict):
        # Row 1: File Selection
        f_row = ctk.CTkFrame(parent_frame, fg_color="transparent")
        f_row.pack(fill="x", padx=10, pady=5)
        
        combo_url = ctk.CTkComboBox(f_row, variable=data_dict['col_url_var'], values=[], width=110)
        combo_kw = ctk.CTkComboBox(f_row, variable=data_dict['col_kw_var'], values=[], width=110)
        combo_lsi = ctk.CTkComboBox(f_row, variable=data_dict['col_lsi_var'], values=[], width=110)
        combo_cluster = ctk.CTkComboBox(f_row, variable=data_dict['col_cluster_var'], values=[], width=110) # NEW
        
        btn_browse = ctk.CTkButton(f_row, text="Select Excel File", width=120, command=lambda: self.browse_excel(data_dict, combo_url, combo_kw, combo_lsi, combo_cluster))
        btn_browse.pack(side="left", padx=5)
        
        lbl_file = ctk.CTkLabel(f_row, textvariable=data_dict['file_path_var'], text_color="#F1C40F", width=150, anchor="w")
        lbl_file.pack(side="left", padx=10)
        
        # Populate combobox values if file already selected (State retention)
        if data_dict.get('full_path') and os.path.exists(data_dict['full_path']):
            try:
                df = pd.read_excel(data_dict['full_path'], nrows=0)
                cols = [str(c) for c in df.columns.tolist()]
                if cols:
                    combo_url.configure(values=cols)
                    combo_kw.configure(values=cols)
                    combo_lsi.configure(values=cols)
                    combo_cluster.configure(values=cols)
            except: pass
        
        # Row 2: Column Mapping
        m_col_row = ctk.CTkFrame(parent_frame, fg_color="transparent")
        m_col_row.pack(fill="x", padx=10, pady=(5,0))
        
        ctk.CTkLabel(m_col_row, text="URL/Slug:").pack(side="left", padx=2)
        combo_url.pack(side="left", padx=2)
        
        ctk.CTkLabel(m_col_row, text="Focus KW:").pack(side="left", padx=(10, 2))
        combo_kw.pack(side="left", padx=2)
        
        ctk.CTkLabel(m_col_row, text="LSI KW:").pack(side="left", padx=(10, 2))
        combo_lsi.pack(side="left", padx=2)

        ctk.CTkLabel(m_col_row, text="Row Labels:").pack(side="left", padx=(10, 2))
        combo_cluster.pack(side="left", padx=2)
        
        # Row 3: Row Ranges Mapping
        m_row_row = ctk.CTkFrame(parent_frame, fg_color="transparent")
        m_row_row.pack(fill="x", padx=10, pady=(5,5))
        
        ctk.CTkLabel(m_row_row, text="Main Row:").pack(side="left", padx=(2, 2))
        ctk.CTkEntry(m_row_row, textvariable=data_dict['main_row_var'], width=30).pack(side="left")
        
        ctk.CTkLabel(m_row_row, text="LSI Start:").pack(side="left", padx=(15, 2))
        ctk.CTkEntry(m_row_row, textvariable=data_dict['lsi_start_var'], width=30).pack(side="left")

        ctk.CTkLabel(m_row_row, text="LSI End:").pack(side="left", padx=(5, 2))
        ctk.CTkEntry(m_row_row, textvariable=data_dict['lsi_end_var'], width=30).pack(side="left")
        
        ctk.CTkLabel(m_row_row, text="Cluster Start:").pack(side="left", padx=(15, 2))
        ctk.CTkEntry(m_row_row, textvariable=data_dict['cluster_start_var'], width=30).pack(side="left")

        ctk.CTkLabel(m_row_row, text="Cluster End:").pack(side="left", padx=(5, 2))
        ctk.CTkEntry(m_row_row, textvariable=data_dict['cluster_end_var'], width=30).pack(side="left")

    def browse_excel(self, data_dict, combo_url, combo_kw, combo_lsi, combo_cluster):
        file_path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx *.xls")])
        if file_path:
            try:
                df = pd.read_excel(file_path, nrows=0)
                cols = [str(c) for c in df.columns.tolist()]
                if not cols:
                    messagebox.showwarning("Error", "No columns found in Excel file.")
                    return
                
                data_dict['full_path'] = file_path
                data_dict['file_path_var'].set(os.path.basename(file_path))
                
                combo_url.configure(values=cols)
                combo_kw.configure(values=cols)
                combo_lsi.configure(values=cols)
                combo_cluster.configure(values=cols)
                
                # FIX: Auto-select columns based on user's exact requirements
                data_dict['col_url_var'].set("")
                data_dict['col_kw_var'].set("")
                data_dict['col_lsi_var'].set("")
                data_dict['col_cluster_var'].set("")

                for c in cols:
                    cl = c.lower().strip()
                    if cl == "page":
                        data_dict['col_url_var'].set(c)
                        data_dict['col_kw_var'].set(c)
                    elif cl == "keyword":
                        data_dict['col_lsi_var'].set(c)
                    elif cl in ["row labels", "topic", "cluster"]: # FIX: Topic added
                        data_dict['col_cluster_var'].set(c)

                # Fallback guessing if exact match wasn't found
                for c in cols:
                    cl = c.lower().strip()
                    if not data_dict['col_url_var'].get() and ("url" in cl or "slug" in cl or "link" in cl):
                        data_dict['col_url_var'].set(c)
                    if not data_dict['col_kw_var'].get() and ("focus" in cl):
                        data_dict['col_kw_var'].set(c)
                    if not data_dict['col_lsi_var'].get() and ("lsi" in cl or "secondary" in cl):
                        data_dict['col_lsi_var'].set(c)
                        
            except Exception as e:
                messagebox.showerror("Error", f"Failed to read Excel:\n{e}")

    def load_wp_categories(self):
        self.combo_wp_cats.set("Fetching...")
        def _fetch():
            try:
                # FIX: Thread-safe config reading
                with self.config_lock:
                    prof = self.config_data.get("active_profile", "Default")
                    p_data = self.config_data["profiles"].get(prof, {})
                    url = p_data.get('wp_url', '').rstrip('/')
                    user = p_data.get('wp_user', '')
                    pwd = p_data.get('wp_app_pass', '')
                
                if not url or not user or not pwd:
                    self.after(0, lambda: self.combo_wp_cats.set("Credentials Missing!"))
                    return
                
                # FIX: Using robust self.http_session
                res = self.http_session.get(f"{url}/wp-json/wp/v2/categories?per_page=100", auth=HTTPBasicAuth(user, pwd), timeout=15)
                if res.status_code == 200:
                    cats = [c['name'] for c in res.json()]
                    if not cats: cats = ["General"]
                    self.after(0, lambda: self.combo_wp_cats.configure(values=cats))
                    self.after(0, lambda: self.combo_wp_cats.set(cats[0]))
                else:
                    self.after(0, lambda: self.combo_wp_cats.set("Failed to fetch"))
            except Exception as e:
                self.after(0, lambda: self.combo_wp_cats.set("Error!"))
        
        threading.Thread(target=_fetch, daemon=True).start()

    def save_step_3_and_proceed(self):
        # Validate if at least one Pillar has an Excel file selected
        if not self.content_structure or not self.content_structure[0].get('full_path'):
            messagebox.showerror("Validation Error", "Please select an Excel file for the first Pillar Page!")
            return
            
        # FIX: Serialize Tkinter Variables before destroying the frame
        self.plain_content_structure = []
        for pillar in self.content_structure:
            plain_pillar = {
                'type': pillar['type'],
                'full_path': pillar['full_path'],
                'file_path': pillar['file_path_var'].get(),
                'col_url': pillar['col_url_var'].get(),
                'col_kw': pillar['col_kw_var'].get(),
                'col_lsi': pillar['col_lsi_var'].get(),
                'col_cluster': pillar['col_cluster_var'].get(),
                'main_row': pillar['main_row_var'].get(),
                'lsi_start': pillar['lsi_start_var'].get(),
                'lsi_end': pillar['lsi_end_var'].get(),
                'cluster_start': pillar['cluster_start_var'].get(),
                'cluster_end': pillar['cluster_end_var'].get(),
                'sub_pages': []
            }
            for sub in pillar['sub_pages']:
                plain_sub = {
                    'type': sub['type'],
                    'full_path': sub['full_path'],
                    'file_path': sub['file_path_var'].get(),
                    'col_url': sub['col_url_var'].get(),
                    'col_kw': sub['col_kw_var'].get(),
                    'col_lsi': sub['col_lsi_var'].get(),
                    'col_cluster': sub['col_cluster_var'].get(),
                    'main_row': sub['main_row_var'].get(),
                    'lsi_start': sub['lsi_start_var'].get(),
                    'lsi_end': sub['lsi_end_var'].get(),
                    'cluster_start': sub['cluster_start_var'].get(),
                    'cluster_end': sub['cluster_end_var'].get()
                }
                plain_pillar['sub_pages'].append(plain_sub)
            self.plain_content_structure.append(plain_pillar)
            
        with self.config_lock:
            self.config_data['auto_tags'] = self.var_tags.get()
            self.config_data['url_src'] = "Excel"
            self.config_data['img_src'] = "Generated by AI" 
            self.config_data['wp_category'] = self.combo_wp_cats.get()
            
        self.save_config_to_file()
        
        # Proceed to the Execution Dashboard
        self.show_step_4()

    # =================================================
    # STEP 4: Execution Dashboard
    # =================================================
    def show_step_4(self):
        self.show_step_5()

    def show_step_5(self):
        self.clear_frame()
        ctk.CTkLabel(self.main_frame, text="STEP 4: Execution Dashboard", font=("Arial", 20, "bold")).pack(pady=10)
        self.btn_toggle = ctk.CTkButton(self.main_frame, text="START AUTOMATION", fg_color="#27AE60", width=250, height=50, font=("Arial", 16, "bold"), command=self.toggle_automation)
        self.btn_toggle.pack(pady=10)
        self.progress_bar = ctk.CTkProgressBar(self.main_frame, width=600); self.progress_bar.set(0); self.progress_bar.pack(pady=10)
        self.progress_lbl = ctk.CTkLabel(self.main_frame, text="Progress: 0/0"); self.progress_lbl.pack()
        log_frame = ctk.CTkFrame(self.main_frame); log_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.console = ctk.CTkTextbox(log_frame, width=500); self.console.pack(side="left", fill="both", expand=True, padx=5); self.console.insert("0.0", "System Ready...\n")
        self.error_log = ctk.CTkTextbox(log_frame, width=200, text_color="#FF5555"); self.error_log.pack(side="right", fill="y", padx=5); self.error_log.insert("0.0", "--- ERRORS ---\n")
        ctk.CTkButton(self.main_frame, text="< BACK", fg_color="gray", command=self.show_step_3).pack(pady=10)

    def toggle_automation(self):
        if not self.is_running:
            self.is_running = True
            self.btn_toggle.configure(text="STOP AUTOMATION", fg_color="#C0392B")
            self.log(">> Automation Started...", False)
            self.worker_thread = threading.Thread(target=self.run_master_automation, daemon=True)
            self.worker_thread.start()
        else:
            self.is_running = False
            self.btn_toggle.configure(text="Stopping...", state="disabled")

    # --- HELPER: Link Pool Fetcher for Internal Linking ---
    def fetch_link_pool(self, url, user, pwd):
        pool = []
        try:
            # FIX: Using robust self.http_session
            res = self.http_session.get(f"{url}/posts?per_page=100&_fields=id,link,title,categories", auth=HTTPBasicAuth(user, pwd), timeout=20)
            if res.status_code == 200:
                posts = res.json()
                for p in posts:
                    pool.append({
                        'title': p['title']['rendered'],
                        'link': p['link'],
                        'category': 'General', 
                        'usage_count': 0
                    })
        except Exception as e:
            self.log(f"Link Pool Fetch Error: {e}", True)
        return pool

    # =================================================
    # MASTER AUTOMATION LOGIC 
    # =================================================
    def run_master_automation(self):
        try:
            # FIX: Ensure all config reads are thread-safe at the start of automation
            with self.config_lock:
                active_prof_name = self.config_data.get("active_profile")
                if not active_prof_name or active_prof_name not in self.config_data["profiles"]:
                     self.log(f"CRITICAL: Active Profile '{active_prof_name}' not found!", True)
                     raise Exception("Profile Configuration Error")

                active_profile = self.config_data["profiles"][active_prof_name]
                wp_url = active_profile.get('wp_url', '').rstrip('/')
                wp_user = active_profile.get('wp_user', '')
                wp_pass = active_profile.get('wp_app_pass', '')
                
                api_key = str(self.config_data.get('api_key', '')).strip()
                text_model_name = self.config_data.get('text_model', 'models/gemini-2.5-pro')
                vision_model_name = self.config_data.get('vision_model', 'models/gemini-2.5-pro')
                img_gen_model_name = self.config_data.get('img_gen_model')
                
                auto_tags_opt = self.config_data.get('auto_tags')
                selected_cat = self.config_data.get('wp_category', 'General')

            wp_api_base = f"{wp_url}/wp-json/wp/v2"
            
            if not api_key: 
                self.log("CRITICAL: API Key Missing", True)
                raise Exception("API Key Missing")

            # --- PRE-FLIGHT CHECK: Validate WP Credentials ---
            self.log(" > Verifying WordPress Connection & Credentials...")
            try:
                # FIX: Using robust session for pre-flight check
                check_res = self.http_session.get(f"{wp_api_base}/users/me", auth=HTTPBasicAuth(wp_user, wp_pass), timeout=20)
                if check_res.status_code != 200:
                    self.log(f"CRITICAL: WP Login Failed (HTTP {check_res.status_code}). Check Step 1 Credentials!", True)
                    raise Exception("WP Auth Failed")
                self.log(" > WP Connection Verified successfully.")
            except Exception as e:
                if "WP Auth Failed" in str(e):
                    raise e
                self.log(f"CRITICAL: WP Connection Error: {e}", True)
                raise Exception("WP Connection Error")

            # --- 1. HUB & SPOKE MEMORY MAP ---
            self.log(" > [Hub & Spoke] Building hierarchical memory map from Excel files (1 File = 1 Article)...")
            
            self.virtual_link_pool = [] # FIX: Made accessible to class for usage tracking
            hierarchical_map = {}
            tasks_to_process = [] 

            for p_idx, pillar in enumerate(self.plain_content_structure):
                p_file = pillar.get('full_path')
                if not p_file or not os.path.exists(p_file): continue
                
                try:
                    p_df = pd.read_excel(p_file)
                    
                    # ইউজারের ইনপুট করা রো নম্বর (FIXED: -2 for exact row mapping)
                    p_main_idx = int(pillar.get('main_row', 4)) - 2
                    p_lsi_start = int(pillar.get('lsi_start', 4)) - 2
                    p_lsi_end = int(pillar.get('lsi_end', 4)) - 2
                    p_cluster_start = int(pillar.get('cluster_start', 4)) - 2
                    p_cluster_end = int(pillar.get('cluster_end', 4)) - 2
                    
                    # বাউন্ডারি চেক
                    p_main_idx = max(0, min(p_main_idx, len(p_df) - 1))
                    
                    # ১. ফোকাস কিওয়ার্ড এবং স্লাগ সংগ্রহ
                    p_row = p_df.iloc[p_main_idx]
                    p_kw = str(p_row.get(pillar['col_kw'], '')).strip()
                    p_slug_raw = str(p_row.get(pillar['col_url'], '')).strip()
                    
                    if not p_slug_raw or p_slug_raw.lower() == 'nan':
                        p_slug = p_kw.lower().replace(' ', '-')
                    else:
                        p_slug = unquote(p_slug_raw).lower().replace(' ', '-')
                    
                    # ২. LSI কিওয়ার্ডগুলো সংগ্রহ
                    lsi_list = []
                    if pillar.get('col_lsi'):
                        for idx in range(max(0, p_lsi_start), min(p_lsi_end + 1, len(p_df))):
                            lsi_val = str(p_df.iloc[idx].get(pillar['col_lsi'], '')).strip()
                            if lsi_val and lsi_val.lower() != 'nan':
                                lsi_list.append(lsi_val)
                    # FIX: Remove duplicates from LSI list
                    p_lsi = ", ".join(list(dict.fromkeys(lsi_list)))

                    # ৩. Cluster/Row Labels কিওয়ার্ডগুলো সংগ্রহ
                    cluster_list = []
                    if pillar.get('col_cluster'):
                        for idx in range(max(0, p_cluster_start), min(p_cluster_end + 1, len(p_df))):
                            c_val = str(p_df.iloc[idx].get(pillar['col_cluster'], '')).strip()
                            if c_val and c_val.lower() != 'nan':
                                cluster_list.append(c_val)
                    # FIX: Remove duplicates from Cluster list
                    p_cluster = ", ".join(list(dict.fromkeys(cluster_list)))
                    
                    # ৪. টাস্ক হিসেবে যুক্ত করা
                    p_url = f"{wp_url}/{p_slug}/"
                    
                    hierarchical_map[p_slug] = {'url': p_url, 'kw': p_kw, 'lsi': p_lsi, 'type': 'pillar', 'subs': []}
                    self.virtual_link_pool.append({'link': p_url, 'keyword': p_kw, 'type': 'pillar', 'usage_count': 0})
                    
                    tasks_to_process.append({
                        'type': 'pillar', 'keyword': p_kw, 'slug': p_slug,
                        'lsi': p_lsi, 'cluster_kw': p_cluster, 'title': p_kw.title(), 
                        'parent_slug': None, 'category_name': selected_cat
                    })
                    
                    # --- সাব-পেজগুলোর প্রসেসিং (Sub-pages) ---
                    for s_idx, sub in enumerate(pillar['sub_pages']):
                        s_file = sub.get('full_path')
                        if not s_file or not os.path.exists(s_file): continue
                        
                        s_df = pd.read_excel(s_file)
                        
                        # FIX: -2 for exact mapping
                        s_main_idx = int(sub.get('main_row', 4)) - 2
                        s_lsi_start = int(sub.get('lsi_start', 4)) - 2
                        s_lsi_end = int(sub.get('lsi_end', 4)) - 2
                        s_cluster_start = int(sub.get('cluster_start', 4)) - 2
                        s_cluster_end = int(sub.get('cluster_end', 4)) - 2
                        
                        s_main_idx = max(0, min(s_main_idx, len(s_df) - 1))
                        
                        s_row = s_df.iloc[s_main_idx]
                        s_kw = str(s_row.get(sub['col_kw'], '')).strip()
                        s_slug_raw = str(s_row.get(sub['col_url'], '')).strip()
                        
                        if not s_slug_raw or s_slug_raw.lower() == 'nan':
                            s_slug = s_kw.lower().replace(' ', '-')
                        else:
                            s_slug = unquote(s_slug_raw).lower().replace(' ', '-')
                            
                        s_lsi_list = []
                        if sub.get('col_lsi'):
                            for idx in range(max(0, s_lsi_start), min(s_lsi_end + 1, len(s_df))):
                                lsi_val = str(s_df.iloc[idx].get(sub['col_lsi'], '')).strip()
                                if lsi_val and lsi_val.lower() != 'nan':
                                    s_lsi_list.append(lsi_val)
                        s_lsi = ", ".join(list(dict.fromkeys(s_lsi_list))) # FIX: Deduplicate

                        s_cluster_list = []
                        if sub.get('col_cluster'):
                            for idx in range(max(0, s_cluster_start), min(s_cluster_end + 1, len(s_df))):
                                c_val = str(s_df.iloc[idx].get(sub['col_cluster'], '')).strip()
                                if c_val and c_val.lower() != 'nan':
                                    s_cluster_list.append(c_val)
                        s_cluster = ", ".join(list(dict.fromkeys(s_cluster_list))) # FIX: Deduplicate
                        
                        s_url = f"{wp_url}/{s_slug}/"
                        
                        hierarchical_map[p_slug]['subs'].append({'url': s_url, 'kw': s_kw, 'slug': s_slug})
                        self.virtual_link_pool.append({'link': s_url, 'keyword': s_kw, 'type': 'sub', 'parent_slug': p_slug, 'usage_count': 0})
                        
                        tasks_to_process.append({
                            'type': 'sub', 'keyword': s_kw, 'slug': s_slug,
                            'lsi': s_lsi, 'cluster_kw': s_cluster, 'title': s_kw.title(),
                            'parent_slug': p_slug, 'category_name': selected_cat
                        })
                        
                except Exception as e:
                    self.log(f"Error processing Excel files: {e}", True)

            if not tasks_to_process:
                raise Exception("No valid data found to process. Please check your Excel files and row numbers.")
            
            self.log(f" > Virtual Pool Ready: {len(self.virtual_link_pool)} Links. Total Tasks: {len(tasks_to_process)}")

            genai.configure(api_key=api_key)
            text_model = genai.GenerativeModel(text_model_name)
            vision_model = genai.GenerativeModel(vision_model_name)
            
            total_items = len(tasks_to_process)

            # --- মেইন এক্সিকিউশন লুপ শুরু ---
            for i, task in enumerate(tasks_to_process):
                if not self.is_running: break
                
                keyword = task['keyword']
                target_slug = task['slug']
                h1_title = task['title']
                lsi_keywords = task['lsi']
                cluster_keyword = task.get('cluster_kw', '') # NEW: Row Labels / Cluster Keyword
                current_article_type = task['type']
                parent_slug = task['parent_slug']
                current_silo = task['category_name']

                self.log(f"\n[Task {i+1}/{total_items}] Processing: {keyword} | Type: {current_article_type.upper()}")
                self.update_ui(i+1, total_items)
                
                existing_id = None
                try:
                    # FIX: Using robust self.http_session to check existing posts
                    res = self.http_session.get(f"{wp_api_base}/posts", params={'slug': target_slug}, auth=HTTPBasicAuth(wp_user, wp_pass), timeout=10)
                    if res.status_code == 200 and res.json(): existing_id = res.json()[0].get('id')
                except: pass

                if not h1_title or h1_title.lower() == 'nan':
                    h1_title = keyword.title() 

                # --- STEP 4: GENERATE TITLES (AI Smart Variation Mode) ---
                self.log(" > Generating Optimized H1 & SEO Titles...")
                
                current_year = datetime.now().year

                h1_prompt = f"""
                Rewrite this blog title: "{h1_title}"
                Target Keyword: "{keyword}"
                
                STRICT RULES:
                1. Length: MUST be under 60 characters.
                2. MUST include the exact keyword.
                3. MUST include a Number (e.g., 7, 10, {current_year}). Do NOT use 2023, 2024, or 2025.
                4. MUST include a Power Word (e.g., Best, Ultimate, Proven).
                5. Output ONLY the raw title text. No quotes.
                """
                optimized_h1 = self.get_clean_content(h1_prompt, text_model).replace('"', '').strip()
                
                if not optimized_h1 or len(optimized_h1) > 65: 
                    optimized_h1 = f"7 Best {keyword} Tips ({current_year})"

                seo_title_prompt = f"""
                Write 3 different high-CTR SEO Meta Titles for the keyword: "{keyword}".
                
                CONTEXT:
                - The H1 is: "{optimized_h1}"
                - The SEO Title MUST be DIFFERENT from H1.
                
                STRICT RULES:
                1. Each title MUST be under 58 characters.
                2. MUST include a Number (like 5, 7, 9, or {current_year}). Do NOT use 2023, 2024, or 2025.
                3. MUST include a Power Word (Top, Best, Review, Guide).
                4. Make them catchy and human-written.
                
                OUTPUT FORMAT:
                Title 1
                Title 2
                Title 3
                """
                
                raw_seo_titles = self.get_clean_content(seo_title_prompt, text_model)
                
                # FIX: Clean up AI markdown (like **Title 1**) that caused "****" issue
                cleaned_titles = raw_seo_titles.replace('*', '').replace('"', '').replace('#', '')
                cleaned_titles = re.sub(r'(?i)Title \d+[:\-]?\s*', '', cleaned_titles)
                
                candidates = [t.strip() for t in cleaned_titles.split('\n') if len(t.strip()) > 5]

                smart_seo_title = ""
                
                for cand in candidates:
                    if len(cand) > 60: continue
                    if cand.lower().replace(' ', '') == optimized_h1.lower().replace(' ', ''): continue
                    smart_seo_title = cand
                    break
                
                if not smart_seo_title:
                    patterns = [
                        f"Top 7 {keyword} Reviews",
                        f"{keyword}: 5 Key Facts",
                        f"Best {keyword} Guide ({current_year})",
                        f"{keyword} Review: Is It Worth It?"
                    ]
                    for pat in patterns:
                        if len(pat) <= 60:
                            smart_seo_title = pat
                            break
                    
                    if not smart_seo_title:
                        smart_seo_title = keyword[:60]

                self.log(f" > H1: {optimized_h1}")
                self.log(f" > SEO: {smart_seo_title}")

                self.log(" > Generating Meta Description...")
                meta_desc_prompt = f"""
                Write a compelling Meta Description for: '{keyword}'.
                STRICT RULES:
                1. **Use 100% ACTIVE VOICE.** (No Passive Voice allowed).
                2. Include the keyword naturally early.
                3. Max length: 155 characters.
                4. Output ONLY the description text. No quotes.
                """
                meta_desc = self.get_clean_content(meta_desc_prompt, text_model).replace('"', '').strip()

                self.log(" > Generating Hub & Spoke Internal Linking Context...")
                
                internal_link_context = ""
                
                if current_article_type == 'pillar':
                    current_pillar_subs = hierarchical_map.get(target_slug, {}).get('subs', [])
                    if current_pillar_subs:
                        # FIX 1: Limit AI prompt to max 10 sub-pages to prevent token overload. 
                        # The rest will be appended programmatically at the end.
                        subs_to_prompt = random.sample(current_pillar_subs, min(10, len(current_pillar_subs)))
                        sub_pages_text = "\n".join([f"- Topic: {s['kw']} | URL: {s['url']}" for s in subs_to_prompt])
                        
                        internal_link_context = f"""
                        **INTERNAL LINKING RULES (PILLAR PAGE):**
                        You are writing a Main Pillar Page. You MUST cover the following sub-topics and link to them:
                        {sub_pages_text}
                        
                        - When writing the section about a sub-topic, insert an internal link to its URL using a natural, descriptive anchor text (Primary or Secondary keyword).
                        - Limit to 1 link per target URL.
                        - NEVER use generic anchors like "Click here", "Read more", or "Learn more".
                        - Do not force the link; integrate it smoothly into the sentence structure.
                        - IMPORTANT: Internal links MUST open in the SAME tab (do NOT use target="_blank").
                        """
                    else:
                        internal_link_context = "No sub-pages defined for this Pillar. No downward internal links required."
                        
                else:
                    parent_info_text = ""
                    sibling_info_text = ""
                    cross_cluster_text = ""
                    
                    if parent_slug and parent_slug in hierarchical_map:
                        p_data = hierarchical_map[parent_slug]
                        parent_info_text = f"URL: {p_data['url']} | Keyword: {p_data['kw']}"
                        
                        # FIX 2: Sibling Usage Tracking (Rule 3 - Distribute evenly, prevent orphans)
                        sibling_pool = [x for x in self.virtual_link_pool if x['type'] == 'sub' and x.get('parent_slug') == parent_slug and x['link'] != f"{wp_url}/{target_slug}/"]
                        # Sort by lowest usage count first
                        sibling_pool.sort(key=lambda x: x.get('usage_count', 0))
                        selected_siblings = sibling_pool[:4] # Take top 4 least used
                        
                        if selected_siblings:
                            sibling_info_text = "\n".join([f"- Topic: {sib['keyword']} | URL: {sib['link']}" for sib in selected_siblings])
                            
                    # FIX 3: Cross-Cluster Usage Tracking (Rule 4 - Distribute evenly)
                    cross_cluster_pool = [x for x in self.virtual_link_pool if x['type'] == 'sub' and x.get('parent_slug') != parent_slug and x['link'] != f"{wp_url}/{target_slug}/"]
                    # Sort by lowest usage count first
                    cross_cluster_pool.sort(key=lambda x: x.get('usage_count', 0))
                    selected_cross = cross_cluster_pool[:5] # Take top 5 least used
                    
                    if selected_cross:
                        cross_cluster_text = "\n".join([f"- Topic: {x['keyword']} | URL: {x['link']}" for x in selected_cross])
                        
                    internal_link_context = f"""
                    **INTERNAL LINKING RULES (SUB-PAGE):**
                    1. MANDATORY UPWARD LINK: Always include 1 internal link to the parent Pillar Page ({parent_info_text}) using the exact or partial match keyword within the first 300 words (Intro or first H2).
                    """
                    
                    if sibling_info_text:
                        internal_link_context += f"""
                    2. HORIZONTAL LINKING (Siblings): If the content naturally discusses these related concepts, smoothly integrate an internal link:
                    {sibling_info_text}
                    Use natural long-tail keywords as anchors. Do not force if irrelevant.
                    """
                    
                    if cross_cluster_text:
                        internal_link_context += f"""
                    3. CROSS-CLUSTER LINKING: Here is a glossary of other available topics:
                    {cross_cluster_text}
                    If any of these topics naturally arise, insert an internal link. Limit cross-cluster links to a maximum of 2 per article.
                    """
                    
                        internal_link_context += """
                    - NEVER use "Click here", "Read more", or "Learn more".
                    - Limit to 1 link per target URL.
                    - IMPORTANT: Internal links MUST open in the SAME tab (do NOT use target="_blank").
                    """

                self.log(" > Writing Article")

                now_date = datetime.now().strftime("%d %B %Y")
                now_year = datetime.now().year

                strategy_prompt = f"""
                TODAY'S DATE IS: {now_date} (Year: {now_year})

                You are an SEO strategist for United States audiences.

                Create a short SEO strategy for writing ONE article for this keyword:
                {keyword}

                Return ONLY in this exact numbered format:

                1. Search intent (informational / commercial / transactional / navigational / mixed)
                2. Best article type (guide / list / review / comparison / tutorial / explainer)
                3. Content angle (what specific problem to solve for US users)
                4. Monetization angle (Google AdSense Friendly topic focus)

                Rules:
                - Do NOT write any introduction or explanation.
                - Do NOT repeat the keyword.
                - Do NOT add extra lines or text.
                - Output must contain ONLY 4 numbered lines.
                """

                article_strategy = self.get_clean_content(strategy_prompt, text_model)

                if not article_strategy:
                    raise ValueError("Failed to generate article strategy")


                if current_article_type == 'pillar':
                    role_instruction = f"You are writing a comprehensive 'Pillar Page' (Hub) about '{h1_title}'. Your goal is to provide a broad, authoritative overview of the topic and seamlessly introduce its sub-topics."
                else:
                    role_instruction = f"You are writing a detailed 'Sub-page' (Spoke) about '{h1_title}'. This is a deep-dive into a specific sub-topic that belongs to a broader Pillar topic."

                # FIX: Add specific instruction for the Cluster/Row Labels keyword in the introduction
                cluster_instruction = ""
                if cluster_keyword:
                    cluster_instruction = f"\n                   - **TOPICAL AUTHORITY (CRITICAL)**: You MUST naturally include the exact phrase '{cluster_keyword}' in the very first introduction paragraph (e.g., 'If you're looking for {cluster_keyword}, finding quality {keyword} can be challenging.')."

                article_prompt = f"""
                TODAY'S DATE IS: {now_date} (Year: {now_year})
                CURRENT YEAR = {now_year}

                {role_instruction}
                
                Write with the depth and clarity of a knowledgeable professional writing for a United States audience. Write with mechanistic understanding and observational clarity, not personal storytelling unless explicitly verifiable. Explain the topic the way a careful professional would explain it to a smart friend — practical, specific, and honest about limitations. Write a 2000+ word detailed blog post on '{h1_title}'. Your goal is to produce a naturally useful article that is capable of ranking on Google in 2026 that reads naturally and credibly, requiring only light human review for publishing context.

                CRITICAL:
                - Treat the current year as {now_year}.

                --- CONTENT CONTEXT ---
                KEYWORD: {keyword}
                AUDIENCE: United States
                ARTICLE STRATEGY: {article_strategy}
                LSI KEYWORDS: {lsi_keywords}
                
                --- STRICT GUIDELINES (FOLLOW SILENTLY) ---
                1. **STRUCTURE (CRITICAL WRITING RULES:):**
                   - Write from first-principles thinking, not by copying or paraphrasing existing articles.
                   - Do not blindly copy common blog templates. Use a structure that feels natural and logical to the topic, even if it overlaps with how good pages are typically organized.
                   - Do NOT use generic intro phrases or blog clichés.
                   - Do NOT sound like an AI, textbook, or academic paper.
                   - When explaining experience or observations, only describe situations that can be reasonably inferred, tested, or verified by a knowledgeable reader. Do not invent insider knowledge.
                   - Avoid over-polished or robotic language.
                   - Use natural U.S. English spelling, tone, and phrasing.
                   - Use contractions naturally (you’ll, it’s, don’t).
                   - Vary sentence length naturally (short, medium, occasional long).
                   - Be confident, honest, and practical — never exaggerated or salesy.
                   - Do not force transitions at the start of paragraphs. If a transition feels unnecessary, omit it. Clarity and natural flow matter cover formal cohesion.
                   - If the topic is YMYL and any sensitive topic then don't give professional advice and applicable disclaimers must be included in the content because we are not licensed professionals.{cluster_instruction}

                2. **CONTENT QUALITY REQUIREMENTS:**
                   - Write with grounded, observable understanding based on how the topic works in real situations, not personal anecdotes, career history, clients, or unverifiable first-hand claims.
                   - Include practical insights and examples that are logically inevitable, widely observable, or commonly encountered by informed readers — avoid specific personal experiences.
                   - Explain things the way a knowledgeable person would explain to a friend.
                   - Focus on being genuinely helpful, not only “SEO optimized”.
                   - Prioritize usefulness for a real reader over pleasing search engines.
                   - Base explanations on logic, observable patterns, and widely accepted industry understanding, without inventing personal authority or insider access. Avoid exaggerated authority or claims that imply hidden expertise.
                
                3. **READABILITY REQUIREMENTS:**
                   - Clear, plain English appropriate to the topic and audience, without oversimplifying important details.
                   - Use simple, clear words without dumbing things down.
                   - Write short, skimmable paragraphs (2–3 lines max).
                   - Optimize for mobile readers and easy scanning.
                   - Use transitions naturally and sparingly. Prefer simple, conversational bridges (or none at all) instead of formal connective adverbs such as “Moreover,” “Furthermore,” or “Additionally.” When appropriate, let ideas flow without explicit transition words.
                
                4. **PLAGIARISM & AI-SAFETY:**
                   - Do NOT copy, paraphrase, or mimic existing content.
                   - Use original structure, flow, and wording.
                   - Avoid predictable AI patterns or repetitive phrasing.
                   - Before finalizing, silently review the article and rewrite any part that feels AI-generated,generic, unnatural, or overly polished until the entire article feels genuinely human-written.
                   - A fully original, human-sounding, U.S.-focused article that is safe to publish and capable of ranking on Google in 2026 without any human rewriting.
                
                5. **SEARCH ENGINE ALIGNMENT:**
                   - Satisfy the dominant search intent fully before expanding into related angles.
                   - Clearly answer the primary query early, then deepen understanding.
                   - Use simple examples, comparisons, or explanations that reduce cognitive effort.
                   - Avoid fluff; every section should justify its existence.
                   - Address implicit follow-up questions a reader is likely to have after the main answer.
                   - Stay strictly within what can be supported by logic, clear reasoning, and observable reality. Avoid exaggerated authority or claims that imply hidden expertise.
                
                6. **STRUCTURE (CRITICAL):** - **START IMMEDIATELY WITH AN INTRODUCTION PARAGRAPH <p>.**
                   - **DO NOT START WITH A HEADING (H1/H2).**
                   - The first H2 tag must appear ONLY AFTER the introduction paragraph.
                   - Use proper H2, H3, <ul>, <ol> structure thereafter.
                   - Logical H2 and H3 sections.
                   - Clean, easy-to-follow flow.
                   - Include one section like “What most people get wrong” or “Things people usually miss”.
                   - Add a natural FAQ section (People Also Ask style).
                   - Optimize naturally for featured snippets and voice search.
                   - **OUTPUT FORMAT:** Return ONLY raw HTML. Do NOT print instructions. Strictly DO NOT use Markdown formatting (e.g., never use ** for bolding). Use standard HTML tags like <strong> instead.
                
                7. **TONE & STYLE:**
                   - **Passive Voice:** MUST BE LESS THAN 6% (Strictly enforced). Use active, engaging language.
                   - **Keyword Density:** Include '{keyword}' at least 5-6 times naturally (~1.5% density).
                
                8. **CRITICAL LINKING RULES (INTEGRATE NATURALLY):**
                   - **EXTERNAL LINKS:** You MUST include at least **3 external links** to High Authority sites (Wikipedia, Forbes, Govt sites) naturally within the content.
                   - **INTERNAL LINKS:** Weave the following links into the text where relevant:
                     {internal_link_context}
                   - **IMPORTANT:** Do NOT create a section called "Internal Links" or "External Links". Just hyperlink the words naturally inside paragraphs.
                   - **STRICT PROHIBITION FOR LSI:** Do NOT create any fake, guessed, or hallucinated hyperlinks. STRICTLY DO NOT turn the provided "LSI KEYWORDS" into hyperlinks unless they exactly match a target URL provided in the INTERNAL LINKS section above.
                
                9. **IMAGES:** Add [IMG_PROMPT: detailed description] after every H2.
                """
                
                content = self.get_clean_content(article_prompt, text_model)
                content = content.replace('```html', '').replace('```', '')
                content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', content)
                content = re.sub(r'(?m)^[ \t]*[\*\-][ \t]+(.*)$', r'<li>\1</li>', content)
                content = re.sub(r'(<li>.*?</li>(?:\s*<li>.*?</li>)*)', r'<ul>\n\g<1>\n</ul>', content)
                content = re.sub(r'(?m)^(?![< \t])(.+)$', r'<p>\1</p>', content)

                used_links = re.findall(r'href=[\'"]([^\'"]+)[\'"]', content)
                normalized_used_links = set([u.lower().rstrip('/') for u in used_links])

                for norm_u in normalized_used_links:
                    for v_dict in self.virtual_link_pool:
                        if v_dict['link'].lower().rstrip('/') == norm_u:
                            v_dict['usage_count'] = v_dict.get('usage_count', 0) + 1

                if current_article_type == 'pillar':
                    current_pillar_subs = hierarchical_map.get(target_slug, {}).get('subs', [])
                    
                    unlinked_subs = []
                    for s_item in current_pillar_subs:
                        norm_sub_url = s_item["url"].lower().rstrip('/')
                        if norm_sub_url not in normalized_used_links:
                            unlinked_subs.append(s_item)
                            
                    if unlinked_subs:
                        self.log(f" > Injecting {len(unlinked_subs)} unlinked sub-pages into directory at the bottom...")
                        directory_html = "\n<h2>Explore More Related Topics</h2>\n<ul>\n"
                        for s_item in unlinked_subs:
                            directory_html += f'<li><a href="{s_item["url"]}">{s_item["kw"]}</a></li>\n'
                            
                            for v_dict in self.virtual_link_pool:
                                if v_dict['link'].lower().rstrip('/') == s_item["url"].lower().rstrip('/'):
                                    v_dict['usage_count'] = v_dict.get('usage_count', 0) + 1
                                    
                        directory_html += "</ul>\n"
                        content += directory_html
                    else:
                        self.log(" > All sub-pages were naturally linked by AI. Skipping directory injection.")

                feature_img_id = 0
                feature_img_url = ""
                
                self.log(f" > Handling Feature Image...")

                if img_gen_model_name: 
                    self.log(f" > 🎨 Generating Feature Image ({img_gen_model_name})...")
                    feature_img_id = self.generate_and_upload_image(
                        f"Feature image: {keyword}",    
                        keyword,                        
                        img_gen_model_name,             
                        text_model,                     
                        wp_api_base, wp_user, wp_pass, api_key 
                    )
                else:
                    self.log(" > ⚠️ No Image Gen model selected. Post will have no feature image.", True)

                if feature_img_id:
                    try:
                        # FIX: Using robust self.http_session
                        m_res = self.http_session.get(f"{wp_api_base}/media/{feature_img_id}", auth=HTTPBasicAuth(wp_user, wp_pass), timeout=10)
                        if m_res.status_code == 200:
                            feature_img_url = m_res.json().get('source_url', '')
                    except: pass

                if img_gen_model_name:
                    placeholders = re.findall(r'\[IMG_PROMPT: (.*?)\]', content)[:3] # Max 3 images per post
                    for idx, ph_text in enumerate(placeholders):
                        if not self.is_running: break
                        full_ph_str = f"[IMG_PROMPT: {ph_text}]"
                        if full_ph_str not in content: continue
                        
                        clean_desc = ph_text.strip()
                        
                        b_img_id = self.generate_and_upload_image(
                            f"Illustration: {clean_desc[:400]}", 
                            f"{keyword}-{idx}", 
                            img_gen_model_name, 
                            text_model, 
                            wp_api_base, 
                            wp_user, 
                            wp_pass, 
                            api_key
                        )
                        
                        rep_html = ""
                        if b_img_id:
                            try:
                                # FIX: Using robust self.http_session
                                m_res = self.http_session.get(f"{wp_api_base}/media/{b_img_id}", auth=HTTPBasicAuth(wp_user, wp_pass), timeout=10)
                                if m_res.status_code == 200:
                                    src = m_res.json().get('source_url', '')
                                    rep_html = f'<figure class="wp-block-image size-large"><img src="{src}" alt="{clean_desc[:150]}" class="wp-image-{b_img_id}"/><figcaption>{clean_desc}</figcaption></figure>'
                            except: pass
                        content = content.replace(full_ph_str, rep_html)
                    content = re.sub(r'\[IMG_PROMPT: .*?\]', '', content)

                final_content = self.convert_to_gutenberg_blocks(content)

                tag_ids = []
                if auto_tags_opt == 'on':
                    tags_str = self.get_clean_content(f"Generate 5 SEO tags for '{keyword}'. Return as a comma-separated list only.", text_model)
                    tag_list = [t.strip() for t in tags_str.split(',') if t.strip()]
                    tag_ids = self.get_term_ids(tag_list, "tags", wp_api_base, wp_user, wp_pass)
                
                cat_ids = []
                if current_silo and current_silo not in ["Click 'Load' ->", "Fetching...", "Error!"]:
                    cat_ids = self.get_term_ids([current_silo], "categories", wp_api_base, wp_user, wp_pass)

                # --- STEP 7: SITESEO PAYLOAD & FINAL POSTING ---
                siteseo_payload = {
                    'h1': optimized_h1,         
                    'seo_title': smart_seo_title, 
                    'desc': meta_desc,
                    'keyword': keyword,
                    'img_url': feature_img_url
                }
                
                final_post_id = self.post_to_wp(
                    existing_id, 
                    optimized_h1,     
                    final_content, 
                    target_slug, 
                    feature_img_id, 
                    tag_ids, 
                    cat_ids, 
                    wp_api_base, 
                    wp_user, 
                    wp_pass,
                    siteseo_data=siteseo_payload 
                )
                
                if final_post_id: self.log(f" >> SUCCESS! Post ID: {final_post_id}")
                else: self.log(" >> FAILED.", True)

            self.after(0, self.finish_automation)

        except Exception as e:
            self.log(f"CRITICAL ERROR: {traceback.format_exc()}", True)
            self.after(0, self.finish_automation)

    # --- Helper: Convert raw HTML to Gutenberg Blocks ---
    def convert_to_gutenberg_blocks(self, html_content):
        html_content = html_content.replace('\n', '')
        parts = re.split(r'(<h[1-6]>.*?</h[1-6]>|<p>.*?</p>|<ul.*?>.*?</ul>|<figure.*?>.*?</figure>)', html_content)
        
        final_blocks = []
        for part in parts:
            if not part.strip(): continue
            final_blocks.append(part)
            
        return "\n\n".join(final_blocks)

    def get_slug_from_url(self, raw_input, base_url):
        try:
            if not raw_input: return ""
            if 'http' in raw_input:
                path = urlparse(raw_input).path
                if path.endswith('/'): path = path[:-1]
                return path.split('/')[-1]
            return raw_input.strip()
        except: return str(raw_input).strip()

    # FIX: Implemented robust RETRY LOGIC for Rate Limits & Server Errors (500, 503)
    def get_clean_content(self, prompt, model, retries=3):
        for attempt in range(retries):
            try:
                res = model.generate_content(prompt)
                final_text = ""
                if hasattr(res, 'text'): final_text = res.text
                elif hasattr(res, 'parts'): final_text = "".join([p.text for p in res.parts if hasattr(p, 'text')])
                elif hasattr(res, 'candidates') and res.candidates:
                     c0 = res.candidates[0]
                     if hasattr(c0, 'content') and hasattr(c0.content, 'parts'):
                         final_text = "".join([p.text for p in c0.content.parts if hasattr(p, 'text')])
                
                text = final_text.replace('```html', '').replace('```', '')
                text = re.sub(r'^(Here is|Sure|Certainly).*?\n', '', text, flags=re.IGNORECASE)
                return text.strip()
            except Exception as e:
                error_msg = str(e).lower()
                # FIX: Check if it's a quota, rate limit, or server error (500, 503)
                if "429" in error_msg or "quota" in error_msg or "too many requests" in error_msg or "500" in error_msg or "503" in error_msg:
                    if attempt < retries - 1:
                        self.log(f"API Rate/Server Error hit. Retrying in 10s... (Attempt {attempt+1}/{retries}) | Error: {error_msg[:50]}", True)
                        time.sleep(10) # Specific sleep ONLY for rate limits and server availability
                        continue
                self.log(f"AI Text Gen Error: {e}", True)
                if attempt == retries - 1:
                    return ""
                time.sleep(5) # Brief pause for unexpected network errors
        return ""

    def get_term_ids(self, terms, taxonomy, url, user, pwd):
        ids = []
        if taxonomy not in self.term_cache: self.term_cache[taxonomy] = {}
        for term in terms:
            term = term.strip()
            if not term: continue
            if term.lower() in self.term_cache[taxonomy]:
                ids.append(self.term_cache[taxonomy][term.lower()])
                continue
            try:
                # FIX: Using robust self.http_session
                res = self.http_session.get(f"{url}/{taxonomy}", params={'search': term}, auth=HTTPBasicAuth(user, pwd), timeout=20)
                found = False
                if res.status_code == 200:
                    for item in res.json():
                        if item['name'].lower() == term.lower():
                            ids.append(item['id'])
                            self.term_cache[taxonomy][term.lower()] = item['id']
                            found = True; break
                if not found:
                    c_res = self.http_session.post(f"{url}/{taxonomy}", json={'name': term}, auth=HTTPBasicAuth(user, pwd), timeout=20)
                    if c_res.status_code == 201:
                        new_id = c_res.json().get('id')
                        ids.append(new_id)
                        self.term_cache[taxonomy][term.lower()] = new_id
                    else:
                        self.log(f"Failed to create {taxonomy} '{term}': HTTP {c_res.status_code}", True)
            except Exception as e:
                self.log(f"Error fetching/creating {taxonomy} '{term}': {e}", True)
        return ids

    # FIX: Deep error handling for Image Gen, eliminating silent passes
    def generate_and_upload_image(self, prompt, filename_keyword, model_name, text_model, url, user, pwd, api_key):
        full_prompt = f"High quality, photorealistic image, {prompt}, 4k resolution, no text"
        pil_img = None
        clean_model = model_name.replace("models/", "")
        clean_key = str(api_key).strip()

        try:
            if "imagen" in clean_model.lower() and hasattr(genai, 'ImageGenerationModel'):
                imagen_model = genai.ImageGenerationModel(model_name)
                response = imagen_model.generate_images(prompt=full_prompt, number_of_images=1)
                if hasattr(response, 'images') and response.images:
                    first_img = response.images[0]
                    img_byte_arr = io.BytesIO()
                    if hasattr(first_img, 'save'): first_img.save(img_byte_arr, format="PNG")
                    img_byte_arr.seek(0)
                    pil_img = Image.open(img_byte_arr)
            elif "imagen" not in clean_model.lower():
                 gen_model = genai.GenerativeModel(model_name)
                 response = gen_model.generate_content(full_prompt)
                 if hasattr(response, 'parts'):
                      for part in response.parts:
                           if hasattr(part, 'inline_data') and part.inline_data:
                                img_data = part.inline_data.data
                                try:
                                    pil_img = Image.open(io.BytesIO(img_data))
                                    pil_img.load() 
                                except Exception as img_e:
                                    self.log(f"SDK Image Decode Error: {img_e}", True)
                                    pil_img = None
                                break
        except Exception as e: 
            self.log(f"SDK Image Gen Warning: {e}. Falling back to REST API...", True)

        # FIX: Robust REST API fallback logic using self.http_session
        if pil_img is None:
            try:
                headers = {"Content-Type": "application/json", "x-goog-api-key": clean_key}
                api_url = ""
                payload = {}

                if "imagen" not in clean_model.lower():
                     api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
                     payload = {"contents": [{"parts": [{"text": full_prompt}]}]}
                else:
                     api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:predict"
                     payload = {"instances": [{"prompt": full_prompt}], "parameters": {"sampleCount": 1}}

                res = self.http_session.post(api_url, headers=headers, json=payload, timeout=60) 

                if res.status_code == 200:
                    json_data = res.json()
                    b64_data = None
                    if 'predictions' in json_data and json_data['predictions']:
                        b64_data = json_data['predictions'][0].get('bytesBase64Encoded')
                    elif 'candidates' in json_data:
                         for candidate in json_data.get('candidates', []):
                             if candidate.get('finishReason') not in ['STOP', None]: continue
                             for part in candidate.get('content', {}).get('parts', []):
                                 if 'inlineData' in part:
                                     b64_data = part['inlineData'].get('data')
                                     break
                             if b64_data: break
                    
                    if b64_data:
                        try:
                            img_data = base64.b64decode(b64_data)
                            pil_img = Image.open(io.BytesIO(img_data))
                            pil_img.load()
                        except Exception as e:
                            self.log(f"Failed to decode REST image data: {e}", True)
                    else:
                        self.log(f"REST API Response contained no valid image payload.", True)
                else:
                     if res.status_code != 400: self.log(f"REST API Error {res.status_code}: {res.text[:100]}", True)
                     else: self.log(f"REST API Bad Request (400): {res.text[:100]}", True)
            except Exception as e:
                self.log(f"REST API Image Gen Failed Exception: {e}", True)

        if not pil_img: 
            self.log(f"Failed to generate image for '{filename_keyword}'. Returning 0.", True)
            return 0

        try:
            pil_img.thumbnail((1200, 800))
            final_buf = io.BytesIO()
            pil_img.save(final_buf, format="WEBP", quality=80)
            final_buf.seek(0)
            
            meta_prompt = f"Create SEO metadata for an image about '{filename_keyword}'. Output strictly valid JSON only: {{\"alt_text\": \"description...\", \"caption\": \"caption...\"}}"
            meta_raw = self.get_clean_content(meta_prompt, text_model)
            try:
                match = re.search(r'\{.*\}', meta_raw, re.DOTALL)
                meta_dict = json.loads(match.group()) if match else {}
            except Exception as meta_e: 
                self.log(f"Metadata Parse Error: {meta_e}", True)
                meta_dict = {}

            alt_text = meta_dict.get('alt_text', f"Image about {filename_keyword}")
            caption_text = meta_dict.get('caption', f"Detailed view of {filename_keyword}")

            clean_name = re.sub(r'[^a-zA-Z0-9\-\_]', '', filename_keyword.replace(' ', '-').lower()) + "-img"
            files = {'file': (f"{clean_name}.webp", final_buf, 'image/webp')}
            
            # FIX: Using robust self.http_session for WordPress media upload
            res = self.http_session.post(f"{url}/media", auth=HTTPBasicAuth(user, pwd), files=files, timeout=60)
            if res.status_code == 201:
                img_id = res.json().get('id')
                self.update_media_metadata(url, user, pwd, img_id, alt_text, caption_text)
                return img_id
            else:
                self.log(f"Media Upload Error HTTP {res.status_code}: {res.text[:100]}", True)
        except Exception as e:
             self.log(f"Image Upload Exception: {e}", True)
             
        return 0

    def update_media_metadata(self, url, user, pwd, img_id, alt, caption):
        data = {'alt_text': alt, 'caption': caption, 'description': caption}
        try: 
            # FIX: Using robust self.http_session
            res = self.http_session.post(f"{url}/media/{img_id}", auth=HTTPBasicAuth(user, pwd), json=data, timeout=20)
            if res.status_code != 200:
                self.log(f"Failed to update media meta (ID {img_id}): HTTP {res.status_code}", True)
        except Exception as e:
            self.log(f"Error updating media meta for ID {img_id}: {e}", True)

    def process_content_with_bs4(self, html_content, my_domain):
        try: from bs4 import BeautifulSoup
        except ImportError:
            self.log("Error: BeautifulSoup not found. Run 'pip install beautifulsoup4'", True)
            return html_content

        soup = BeautifulSoup(html_content, 'html.parser')
        
        for text_node in soup.find_all(string=True):
            if text_node.parent.name not in ['script', 'style']: 
                new_text = re.sub(r'\.([A-Z])', r'. \1', text_node)
                if new_text != text_node: text_node.replace_with(new_text)

        rand_val = random.randint(1, 100)
        if rand_val <= 60: allowed_ext_links = 1
        elif rand_val <= 80: allowed_ext_links = 2
        else: allowed_ext_links = 0

        all_links = soup.find_all('a')
        external_links_processed = 0
        
        # FIX: Track seen internal URLs to prevent Duplicate Internal Linking
        seen_internal_urls = set()

        for link in all_links:
            href = link.get('href', '')
            if not href:
                link.unwrap()
                continue
                
            is_internal = my_domain in href or href.startswith('/') or href.startswith('#')

            if is_internal:
                parsed_href_path = urlparse(href).path.rstrip('/').lower()
                valid_paths = [urlparse(item['link']).path.rstrip('/').lower() for item in self.virtual_link_pool]
                
                if not href.startswith('#') and parsed_href_path not in valid_paths:
                    link.unwrap()
                    continue

                normalized_href = href.lower().rstrip('/')
                
                if normalized_href in seen_internal_urls:
                    link.unwrap()
                    continue
                else:
                    if not href.startswith('#'): 
                        seen_internal_urls.add(normalized_href)
                    
                    if link.has_attr('target'): del link['target'] 
                    if link.has_attr('rel'): del link['rel']
            else:
                if external_links_processed < allowed_ext_links:
                    external_links_processed += 1
                    link['target'] = '_blank'
                    if external_links_processed == 1:
                        if link.has_attr('rel'): del link['rel'] 
                    elif external_links_processed == 2:
                        link['rel'] = 'nofollow'
                else: 
                    link.unwrap()

        return str(soup)
    
    # --- WORDPRESS POSTING (WITH SITESEO SUPPORT) ---
    def post_to_wp(self, post_id, title, content, slug, img_id, tag_ids, cat_ids, url, user, pwd, siteseo_data=None):
        try: domain = urlparse(url).netloc
        except: domain = "bangladeshcountry.com"

        clean_h1_title = str(title).strip()
        final_seo_title = clean_h1_title 
        final_content = self.process_content_with_bs4(content, domain)

        # --- ১. Basic WP Payload ---
        data = {
            "title": clean_h1_title,
            "content": final_content,
            "status": "publish",
            "categories": cat_ids,
            "tags": tag_ids
        }
        
        if slug: data["slug"] = slug
        if img_id: data["featured_media"] = img_id
        
        # --- ২. SiteSEO Metadata Payload ---
        if siteseo_data:
            meta_payload = {}
            if siteseo_data.get('seo_title'): final_seo_title = siteseo_data['seo_title']
            desc = siteseo_data.get('desc', '')

            meta_payload['_siteseo_titles_title'] = final_seo_title
            meta_payload['_siteseo_titles_desc'] = desc
            meta_payload['_siteseo_social_fb_title'] = final_seo_title
            meta_payload['_siteseo_social_twitter_title'] = final_seo_title
            meta_payload['_siteseo_social_fb_desc'] = desc
            meta_payload['_siteseo_social_twitter_desc'] = desc
            
            if siteseo_data.get('img_url'):
                meta_payload['_siteseo_social_fb_img'] = siteseo_data['img_url']
                meta_payload['_siteseo_social_twitter_img'] = siteseo_data['img_url']

            if siteseo_data.get('keyword'):
                meta_payload['_siteseo_analysis_target_kw'] = siteseo_data['keyword']
                
            data["meta"] = meta_payload

        # --- ৩. API Request with Retry & Verification Logic ---
        max_retries = 3
        headers = {'Content-Type': 'application/json'}

        for attempt in range(1, max_retries + 1):
            published_id = None
            try:
                self.log(f"   -> Publishing attempt {attempt}/{max_retries}...")
                if post_id:
                    res = self.http_session.post(f"{url}/posts/{post_id}", auth=HTTPBasicAuth(user, pwd), json=data, headers=headers, timeout=30)
                    if res.status_code == 404:
                         res = self.http_session.post(f"{url}/posts", auth=HTTPBasicAuth(user, pwd), json=data, headers=headers, timeout=30)
                else:
                    res = self.http_session.post(f"{url}/posts", auth=HTTPBasicAuth(user, pwd), json=data, headers=headers, timeout=30)
                
                if res.status_code in [200, 201]: 
                    published_id = res.json().get('id')
                else: 
                    self.log(f"WP Error {res.status_code}: {res.text[:100]}", True)

            except Exception as e:
                self.log(f"Connection Error during publish: {e}", True)

            if not published_id:
                if attempt < max_retries:
                    self.log(f"   -> Failed to get Post ID. Retrying in 5s...", True)
                    time.sleep(5)
                    continue
                else:
                    return None

            # --- ৪. Post-Publish Verification (ডাবল-চেক) ---
            self.log(f"   -> Verifying Post ID {published_id} on live site...")
            time.sleep(4) # ডাটাবেস সিঙ্ক হওয়ার জন্য ৪ সেকেন্ড সময় 

            is_valid = False
            try:
                verify_res = self.http_session.get(f"{url}/posts/{published_id}", auth=HTTPBasicAuth(user, pwd), timeout=15)
                if verify_res.status_code == 200:
                    v_data = verify_res.json()
                    rendered_content = v_data.get('content', {}).get('rendered', '')
                    
                    # চেক করছি পোস্ট স্ট্যাটাস পাবলিশ কিনা এবং কন্টেন্ট করাপ্ট কিনা (কমপক্ষে ২০০ ক্যারেক্টার আছে কিনা)
                    if v_data.get('status') == 'publish' and len(rendered_content) > 200:
                        is_valid = True
            except Exception as e:
                self.log(f"Verification request failed: {e}", True)

            # --- ৫. Handle Success or Corrupt Data ---
            if is_valid:
                self.log(f"   -> Verification Passed! Article is intact.")
                return published_id
            else:
                self.log(f"   -> VERIFICATION FAILED! Post ID {published_id} is missing or corrupted.", True)
                
                # করাপ্ট পোস্টটি ডিলিট করে দেওয়া (যাতে সাইটে আবর্জনা না জমে)
                try:
                    self.log(f"   -> Force deleting corrupted post ID {published_id} before retry...")
                    self.http_session.delete(f"{url}/posts/{published_id}?force=true", auth=HTTPBasicAuth(user, pwd), timeout=15)
                except Exception as del_e:
                    self.log(f"   -> Failed to delete corrupted post: {del_e}", True)

                # আবার ট্রাই করার আগে অপেক্ষা
                if attempt < max_retries:
                    self.log(f"   -> Preparing to re-upload exact same content. Waiting 5s...")
                    time.sleep(5)
                else:
                    self.log(f"   -> MAX RETRIES REACHED. Final failure for this article.", True)
                    return None

        return None

    def finish_automation(self):
        if not self.winfo_exists(): return
        self.is_running = False
        try: self.btn_toggle.configure(text="START AUTOMATION", fg_color="#27AE60", state="normal")
        except: pass
        self.log(">> Automation Cycle Completed.", False)

if __name__ == "__main__":
    app = FimonAIUpdater()
    app.mainloop()