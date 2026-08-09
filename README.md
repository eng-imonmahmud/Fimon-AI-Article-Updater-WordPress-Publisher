<div align="center">

# 🚀 Fimon AI Article Updater & WordPress Publisher

**An Enterprise-Grade AI-Powered Desktop Automation Suite for SEO Content Generation, Hub & Spoke Content Modeling, Gutenberg HTML Sanitization, and Automated WordPress Publishing.**

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-CustomTkinter-blueviolet.svg)](https://customtkinter.tomschimansky.com/)
[![AI Engine](https://img.shields.io/badge/AI%20Engine-Google%20Gemini%20API-orange.svg?logo=google&logoColor=white)](https://ai.google.dev/)
[![CMS Integration](https://img.shields.io/badge/Integration-WordPress%20REST%20API-21759B.svg?logo=wordpress&logoColor=white)](https://developer.wordpress.org/rest-api/)
[![Project Status](https://img.shields.io/badge/Status-Completed%20%26%20Production--Ready-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Maintenance](https://img.shields.io/badge/Maintained%3F-yes-green.svg)]()

---

</div>

## 📌 Table of Contents
- [📖 Project Overview](#-project-overview)
- [✨ Key Features](#-key-features)
- [📊 Project Completion Status](#-project-completion-status)
- [🧩 Python Scripts Reference & Utility Breakdown](#-python-scripts-reference--utility-breakdown)
- [🏗️ System Architecture & Workflow](#️-system-architecture--workflow)
- [🛠️ Tech Stack](#️-tech-stack)
- [⚙️ Installation & Setup](#️-installation--setup)
- [📋 Configuration Guide](#-configuration-guide)
- [👨‍💻 Author & Contact](#-author--contact)

---

## 📖 Project Overview

**Fimon AI Article Updater & WordPress Publisher** is an end-to-end desktop automation application built for content creators, SEO specialists, and web publishers. By leveraging the advanced reasoning of the **Google Gemini AI API** and the robust communication of the **WordPress REST API**, it streamlines bulk content generation, semantic quality enhancement, internal linking (Hub & Spoke architecture), Gutenberg block sanitization, and live publishing.

In addition to the central CustomTkinter GUI application, this repository provides specialized CLI utilities designed to fix 404 broken links, standardize post title casings, clean up markdown formatting errors in bulk, and crawl site-wide URLs.

---

## ✨ Key Features

- 🖥️ **Modern Dark-Mode Desktop GUI**: Designed with CustomTkinter for a sleek, responsive, and intuitive desktop experience.
- 🔑 **Multi-Profile Credential Management**: Securely encrypts (Base64) and stores multiple WordPress site profiles for rapid switching without re-entering credentials.
- 🤖 **Dynamic Google Gemini AI Integration**: Automatically detects and queries active models (Gemini 1.5 Pro, Flash, Gemini 2.0, etc.) for content rewriting, SEO enrichment, and tag generation.
- 🌐 **Hub & Spoke SEO Content Architecture**: Organize Pillar and Spoke content workflows from Excel files with automated bi-directional and contextual interlinking.
- 🔗 **Smart Internal Link Engine**: Fetches existing published post links from the live site and injects relevant contextual backlinks without spamming or broken links.
- 🧼 **BeautifulSoup4 Gutenberg HTML Sanitizer**: Converts raw markdown artifacts (`**bold**`, `*italic*`, unformatted lists, markdown code blocks) into clean, semantic Gutenberg-ready HTML (`<p>`, `<strong>`, `<em>`, `<ul><li>`).
- 🏷️ **AI Category & Tag Allocation**: Categorizes content dynamically and generates contextual SEO tags via AI.
- 🛡️ **Resilient Network Architecture**: Equipped with `urllib3` retry logic, exponential backoff, and timeouts to gracefully handle network latency and API rate limits.
- ⚡ **Multi-Threaded Execution**: Non-blocking asynchronous processing with live console output, dedicated error streaming, and real-time progress indicators.

---

## 📊 Project Completion Status

| Module / Component | Status | Description |
| :--- | :---: | :--- |
| **GUI Framework & Multi-Profile Auth** | ✅ Completed | Secure credential storage, multi-profile manager, and connection validation. |
| **Gemini AI API Engine** | ✅ Completed | Model auto-discovery, prompt engineering, and content generation pipeline. |
| **Hub & Spoke Content Pipeline** | ✅ Completed | Dynamic Excel sheet loader with Pillar-to-Spoke interlinking logic. |
| **Gutenberg HTML Sanitizer Engine** | ✅ Completed | BeautifulSoup4 and RegEx-based parser for clean semantic HTML output. |
| **Site-Wide Post Crawler** | ✅ Completed | Pagination-ready URL crawler and exporter via WordPress REST API (`collecttitle.py`). |
| **404 Broken Link Source Finder** | ✅ Completed | Identifies source articles hosting broken outbound/internal URLs (`fix_404.py`). |
| **Batch Title Case Standardizer** | ✅ Completed | Enforces standard title casing across all existing posts (`fix_title.py`). |
| **Batch Content & Markdown Fixer** | ✅ Completed | Live REST API bulk content updater with automated retry mechanisms (`fix_articles.py`). |

**Overall Status:** 🟢 **100% Completed & Production Ready**

---

## 🧩 Python Scripts Reference & Utility Breakdown

```
├── main.py             # 🌟 Core Desktop Application (CustomTkinter GUI & AI Automation Pipeline)
├── collecttitle.py     # 📥 WordPress Post URL Crawler & File Exporter
├── fix_404.py          # 🔍 Broken Link (404 Error) Source Article Hunter
├── fix_articles.py     # 🛠️ Batch Content Sanitizer & Gutenberg Markdown Formatter
└── fix_title.py        # 🔤 Batch Post Title Case Standardizer
```

### 1. [`main.py`](main.py) — Core GUI & AI Automation Dashboard
* **Purpose:** The primary desktop application coordinating the full publishing pipeline.
* **Workflow:**
  - **Step 1 (Website Profiles & Credentials):** Configure and verify WordPress URL, username, and Application Password. Supports saving multiple domain profiles.
  - **Step 2 (API & Model Configuration):** Enter Google Gemini API key and automatically fetch and select preferred text, vision, and generation models.
  - **Step 3 (Hub & Spoke Content Setup):** Load Excel files containing Pillar and Spoke articles, set global category options, and toggle AI tag generation.
  - **Step 4 (Execution Dashboard):** Start the multithreaded publishing worker with real-time console logs, error tracking, progress bars, and start/stop controls.

### 2. [`collecttitle.py`](collecttitle.py) — Post Link Crawler & Exporter
* **Purpose:** Crawls and exports all published post URLs from a WordPress website into a clean text file.
* **Key Functionality:**
  - Connects to `/wp-json/wp/v2/posts` with automated pagination (100 posts per page).
  - Fetches live permalinks and writes them line-by-line to `bangladeshcountry_links.txt`.
  - Useful for site mapping, auditing, and feeding internal link pools.

### 3. [`fix_404.py`](fix_404.py) — Broken Link (404/4xx) Source Hunter
* **Purpose:** Identifies which specific WordPress articles contain broken/404 URLs discovered during SEO audits.
* **Key Functionality:**
  - Reads a list of error URLs from an Excel file (e.g., from Screaming Frog, Ahrefs, or Google Search Console).
  - Queries the WordPress REST API to search raw post content across published posts.
  - Returns the exact Post ID and Title where the broken URL is embedded.

### 4. [`fix_articles.py`](fix_articles.py) — Batch Content & Markdown Sanitizer
* **Purpose:** Scans the entire WordPress database to detect and clean broken markdown syntax in legacy articles.
* **Key Functionality:**
  - Identifies raw markdown artifacts such as `**bold**`, `*italic*`, unclosed backticks (` ```html `), and raw bullet points.
  - Converts invalid markdown into valid semantic HTML tags (`<strong>`, `<em>`, `<ul><li>`, `<p>`).
  - Automatically updates the posts via REST API with a 60-second retry timer for network resiliency.

### 5. [`fix_title.py`](fix_title.py) — Batch Title Case Standardizer
* **Purpose:** Standardizes all WordPress post titles into proper English Title Case for SEO consistency.
* **Key Functionality:**
  - Scans all published posts using raw title data (`context=edit`) to prevent HTML entity corruption.
  - Applies title casing rules, keeping minor conjunctions/prepositions lowercase (`a`, `an`, `the`, `and`, `in`, `of`, `for`) unless positioned at the start or end.
  - Batch updates modified titles back to WordPress via REST API.

---

## 🏗️ System Architecture & Workflow

### 🔄 Master Automation Pipeline

```mermaid
flowchart TD
    A[Start: Launch main.py GUI] --> B[Step 1: Configure & Verify WordPress Profile]
    B --> C[Step 2: Authenticate Gemini AI & Select Models]
    C --> D[Step 3: Load Hub & Spoke Content Strategy from Excel]
    D --> E[Step 4: Execute Master Automation Engine]
    
    subgraph Execution Pipeline
        E --> F[Fetch Live Site Link Pool via REST API]
        F --> G[Extract Row Data from Excel]
        G --> H[Generate & Optimize Content via Gemini AI]
        H --> I[Execute Context-Aware Internal Linking]
        I --> J[Sanitize & Format Gutenberg HTML via BS4]
        J --> K[Assign Category & Generate SEO Tags]
        K --> L[Publish / Update Post via WordPress REST API]
    end
    
    L --> M{More Articles in Queue?}
    M -- Yes --> G
    M -- No --> N[Complete Execution & Display Summary Report]
```

### 🗂️ Hub & Spoke Content Architecture

```mermaid
graph TD
    Hub[📌 Pillar Page / Hub Article]
    Spoke1[📄 Spoke Article 1]
    Spoke2[📄 Spoke Article 2]
    Spoke3[📄 Spoke Article 3]
    Spoke4[📄 Spoke Article 4]
    
    Hub <-->|Bi-directional Contextual Backlink| Spoke1
    Hub <-->|Bi-directional Contextual Backlink| Spoke2
    Hub <-->|Bi-directional Contextual Backlink| Spoke3
    Hub <-->|Bi-directional Contextual Backlink| Spoke4
    
    Spoke1 -.->|Inter-Spoke Contextual Link| Spoke2
    Spoke3 -.->|Inter-Spoke Contextual Link| Spoke4
```

---

## 🛠️ Tech Stack

- **Core Programming Language:** Python 3.10+
- **Graphical User Interface (GUI):** CustomTkinter, Tkinter
- **AI & LLM Services:** Google Generative AI SDK (`google-generativeai`) — Gemini 1.5 Pro / Flash / 2.0
- **HTTP Client & Resilience:** Requests, Urllib3 with HTTPAdapter & Retry Logic
- **HTML Parsing & DOM Sanitization:** BeautifulSoup4 (BS4), Regular Expressions (RegEx)
- **Data & Spreadsheet Processing:** Pandas, OpenPyXL
- **Image Handling:** Pillow (PIL)
- **CMS Integration:** WordPress REST API v2

---

## ⚙️ Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/eng-imonmahmud/Fimon-AI-Article-Updater-WordPress-Publisher.git
cd Fimon-AI-Article-Updater-WordPress-Publisher
```

### 2. Create and Activate a Virtual Environment (Recommended)
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Launch the Application
```bash
# Run the primary GUI application
python main.py

# Or run individual standalone utilities
python collecttitle.py
python fix_404.py
python fix_articles.py
python fix_title.py
```

---

## 📋 Configuration Guide

1. **WordPress Application Passwords:**
   - In your WordPress Admin Dashboard, navigate to: `Users` > `Profile` > `Application Passwords`.
   - Create a new application password and use it in Step 1 of the application.
2. **Google Gemini API Key:**
   - Obtain an API key from [Google AI Studio](https://aistudio.google.com/).
3. **Excel Content File Structure (Step 3):**
   - Prepare Excel spreadsheets (`.xlsx`) containing your content columns (e.g., `Title`, `Keyword`, `Content`, `Category`).

---

## 👨‍💻 Author & Contact

* **Developer:** Imon Mahmud
* **Phone / WhatsApp:** [+8801739319407](tel:+8801739319407)
* **GitHub Profile:** [@eng-imonmahmud](https://github.com/eng-imonmahmud)
* **Repository:** [Fimon-AI-Article-Updater-WordPress-Publisher](https://github.com/eng-imonmahmud/Fimon-AI-Article-Updater-WordPress-Publisher.git)

---

<div align="center">
  <sub>Built with ❤️ for SEO Specialists, Content Creators, and WordPress Publishers</sub>
</div>
