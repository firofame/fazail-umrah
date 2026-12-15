#!/usr/bin/env python3
"""
Scraper for Fazail (Virtues and Merits) of Umrah from sunnah.com
Extracts Arabic text, English translation, grades, book/chapter names,
and references across Kutub al-Sittah and other primary collections.
"""

import subprocess
import re
import html
import json
import csv
import time
import os
import sys

# (English category, Arabic category, sunnah.com paths)
CATEGORIES = [
    (
        "Expiation of Sins Between Two Umrahs",
        "العمرة إلى العمرة كفارة لما بينهما",
        [
            "/bukhari:1773", "/muslim:1349a", "/tirmidhi:933", "/nasai:2629",
            "/ibnmajah:2888", "/riyadussalihin:1275", "/mishkat:2526",
        ],
    ),
    (
        "Removal of Poverty and Sins via Alternating Hajj & Umrah",
        "نفي الفقر والذنوب بالمتابعة بين الحج والعمرة",
        [
            "/tirmidhi:810", "/nasai:2630", "/nasai:2631", "/ibnmajah:2887",
            "/mishkat:2524", "/mishkat:2525",
        ],
    ),
    (
        "Umrah in Ramadan Equivalent to Hajj with the Prophet (ﷺ)",
        "عمرة في رمضان تعدل حجة مع النبي ﷺ",
        [
            "/bukhari:1782", "/bukhari:1863", "/muslim:1256", "/tirmidhi:939",
            "/abudawud:1988", "/nasai:2117", "/ibnmajah:2991", "/mishkat:2530",
        ],
    ),
    (
        "Performers of Umrah are the Honored Delegation of Allah (Wafdullah)",
        "المعتمرون وفد الله (مستجابو الدعاء ومغفورو الذنب)",
        [
            "/ibnmajah:2893", "/nasai:2625", "/nasai:3121", "/mishkat:2536",
        ],
    ),
    (
        "Umrah is the Jihad of Women, the Elderly, and the Weak",
        "العمرة جهاد الضعفاء والنساء وكبار السن (جهاد لا قتال فيه)",
        [
            "/bukhari:1520", "/bukhari:2875", "/nasai:2626", "/ibnmajah:2901",
            "/bulugh:709",
        ],
    ),
    (
        "Reward of Umrah is According to Hardship and Expenditure",
        "أجر العمرة على قدر النصب والنفقة",
        [
            "/bukhari:1787", "/ibnmajah:3000",
        ],
    ),
    (
        "Virtues of Tawaf and Touching the Sacred Corners during Umrah",
        "فضل الطواف بالبيت واستلام الحجر والركن اليماني",
        [
            "/tirmidhi:959", "/nasai:2919", "/mishkat:2579",
        ],
    ),
    (
        "Supplication and Blessed Return from Umrah",
        "دعاء وفضل الرجوع من العمرة",
        [
            "/bukhari:1797", "/muslim:1342",
        ],
    ),
    (
        "Universal Chorus of the Talbiyah (Cosmic Resonance with Rocks and Trees)",
        "عظيم فضل التلبية ومشاركة الكائنات من حجر وشجر",
        [
            "/ibnmajah:2921", "/tirmidhi:828",
        ],
    ),
    (
        "Perpetual Reward for One Who Dies on Umrah or in Ihram",
        "ثواب من مات معتمراً أو في حال الإحرام يبعث ملبياً",
        [
            "/bukhari:1265", "/muslim:1206a",
        ],
    ),
    (
        "Seeking the Supplication of the Umrah Pilgrim",
        "طلب الدعاء من المعتمر واستجابة دعائه",
        [
            "/tirmidhi:3562", "/abudawud:1498", "/riyadussalihin:713",
        ],
    ),
    (
        "Threefold Mercy & Supplication for Shaving the Head (Halq)",
        "فضل الحلق والتقصير وتثليث الرحمة للمحلقين",
        [
            "/bukhari:1727", "/bukhari:1728", "/muslim:1301",
        ],
    ),
    (
        "Virtues of Sa'i & Counting Tawaf Circuits as Freeing Slaves",
        "فضل السعي بين الصفا والمروة وإحصاء الطواف كعتق الرقاب",
        [
            "/ibnmajah:2956",
        ],
    ),
    (
        "Entering Ihram from Masjid al-Aqsa to the Sacred Mosque",
        "الإهلال بالعمرة من المسجد الأقصى ومغفرة الذنوب",
        [
            "/abudawud:1741", "/ibnmajah:3001",
        ],
    ),
    (
        "Heavenly Origin and Day of Resurrection Testimony of the Black Stone",
        "أصل الحجر الأسود من الجنة وشهادته لمن استلمه يوم القيامة",
        [
            "/tirmidhi:877", "/tirmidhi:961", "/ibnmajah:2944",
        ],
    ),
    (
        "Miracle, Nourishment & Cure of Zamzam Water",
        "بركة ماء زمزم والشرب بنية الاستجابة والشفاء",
        [
            "/ibnmajah:3062", "/muslim:2473",
        ],
    ),
    (
        "100,000x Multiplied Prayer in Masjid al-Haram during Umrah",
        "مضاعفة الصلاة في المسجد الحرام بمائة ألف صلاة",
        [
            "/ibnmajah:1406",
        ],
    ),
    (
        "The Prophet's Sunnah of Four Umrahs in Dhu al-Qa'dah",
        "سنة النبي ﷺ في أداء العمرة في ذي القعدة",
        [
            "/bukhari:1778", "/muslim:1253a",
        ],
    ),
    (
        "Deeds Equivalent to the Complete Reward of Umrah (Without Travel)",
        "أعمال صالحة تعدل أجر حجة وعمرة تامة دون سفر",
        [
            "/ibnmajah:1412", "/tirmidhi:324", "/tirmidhi:586", "/abudawud:558",
        ],
    ),
]

HADITH_ENTRIES = [
    {"category": category, "category_arabic": category_arabic, "url_path": path}
    for category, category_arabic, paths in CATEGORIES
    for path in paths
]

def fetch_html(url_path):
    url = f"https://sunnah.com{url_path}"
    headers = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    cmd = ["curl", "-fsS", "-A", headers, url]
    res = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"curl failed for {url} (exit {res.returncode}): {res.stderr.strip()}"
        )
    return res.stdout

def clean_text(raw_html):
    if not raw_html:
        return ""
    text = re.sub(r'<[^>]+>', ' ', raw_html)
    text = html.unescape(text)
    return ' '.join(text.split())

def parse_hadith_page(url_path, category, category_arabic):
    print(f"Fetching: {url_path}...")
    html_text = fetch_html(url_path)

    # Reference Sticky
    ref_match = re.search(r'<div\s+class=[\"\']?hadith_reference_sticky[\"\']?[^>]*>(.*?)</div>', html_text)
    reference = clean_text(ref_match.group(1)) if ref_match else url_path.strip('/')

    # Book Names
    b_eng_m = re.search(r'<div\s+class=[\"\']?book_page_english_name[\"\']?[^>]*>(.*?)</div>', html_text)
    book_eng = clean_text(b_eng_m.group(1)) if b_eng_m else ""

    b_ara_m = re.search(r'<div\s+class=[\"\']?book_page_arabic_name[^\"]*[\"\']?[^>]*>(.*?)</div>', html_text)
    book_ara = clean_text(b_ara_m.group(1)) if b_ara_m else ""

    # Chapter Names
    c_eng_m = re.search(r'<div\s+class=[\"\']?englishchapter[\"\']?[^>]*>(.*?)</div>', html_text)
    chapter_eng = clean_text(c_eng_m.group(1)) if c_eng_m else ""

    c_ara_m = re.search(r'<div\s+class=[\"\']?arabicchapter[^\"]*[\"\']?[^>]*>(.*?)</div>', html_text)
    chapter_ara = clean_text(c_ara_m.group(1)) if c_ara_m else ""

    # English text
    eng_match = re.search(r'<div\s+class=[\"\']?english_hadith_full[\"\']?[^>]*>(.*?)<div\s+class=[\"\']?clear[\"\']?>', html_text, re.DOTALL)
    if not eng_match:
        eng_match = re.search(r'<div\s+class=[\"\']?englishcontainer[\"\']?[^>]*>(.*?)<div\s+class=[\"\']?arabic_hadith_full', html_text, re.DOTALL)
    english_text = clean_text(eng_match.group(1)) if eng_match else ""

    # Arabic text
    ara_match = re.search(r'<div\s+class=[\"\']?arabic_hadith_full[^\"]*[\"\']?[^>]*>(.*?)</div>', html_text, re.DOTALL)
    arabic_text = clean_text(ara_match.group(1)) if ara_match else ""

    # Grade
    grade = ""
    grade_cells = re.findall(r'<td\s+class=[\"\']?[^\"\'>]*english_grade[^\"\'>]*[\"\']?[^>]*>(.*?)</td>', html_text, re.DOTALL)
    for gc in grade_cells:
        c_val = clean_text(gc)
        if c_val and "Grade" not in c_val:
            grade = c_val
            break

    if not grade:
        if "bukhari" in url_path:
            grade = "Sahih (Sahih al-Bukhari - Authentic)"
        elif "muslim" in url_path:
            grade = "Sahih (Sahih Muslim - Authentic)"
        elif "riyadussalihin" in url_path:
            grade = "Authentic (Muttafaqun 'Alayh / Agreed Upon)"
        elif "mishkat" in url_path:
            grade = "Authentic (Mishkat al-Masabih)"
        elif "bulugh" in url_path:
            grade = "Sahih (Bulugh al-Maram)"

    # Additional References (in-book, English translation)
    in_book_ref = ""
    in_book_m = re.search(r'In-book reference\s*&nbsp;:&nbsp;\s*([^<]+)', html_text)
    if in_book_m:
        in_book_ref = clean_text(in_book_m.group(1))

    collection_slug = url_path.split(':')[0].strip('/')
    collection_names = {
        "bukhari": "Sahih al-Bukhari",
        "muslim": "Sahih Muslim",
        "tirmidhi": "Jami` at-Tirmidhi",
        "nasai": "Sunan an-Nasa'i",
        "abudawud": "Sunan Abi Dawud",
        "ibnmajah": "Sunan Ibn Majah",
        "malik": "Muwatta Malik",
        "riyadussalihin": "Riyad as-Salihin",
        "mishkat": "Mishkat al-Masabih",
        "bulugh": "Bulugh al-Maram"
    }

    collection_name = collection_names.get(collection_slug, collection_slug.capitalize())

    return {
        "id": url_path.strip('/'),
        "collection": collection_name,
        "reference": reference,
        "in_book_reference": in_book_ref,
        "category": category,
        "category_arabic": category_arabic,
        "book_english": book_eng,
        "book_arabic": book_ara,
        "chapter_english": chapter_eng,
        "chapter_arabic": chapter_ara,
        "grade": grade,
        "english_text": english_text,
        "arabic_text": arabic_text,
        "sunnah_url": f"https://sunnah.com{url_path}"
    }

def merge_records(existing, scraped):
    """Update existing records by id and append new ones, keeping any
    records (some were added by hand) that were not scraped."""
    scraped_by_id = {r["id"]: r for r in scraped}
    merged = [scraped_by_id.pop(r["id"], r) for r in existing]
    merged.extend(r for r in scraped if r["id"] in scraped_by_id)
    return merged


def main(output_dir=None):
    output_dir = output_dir or os.path.dirname(os.path.abspath(__file__))
    print(f"Scraping Fazail of Umrah from Sunnah.com into: {output_dir}")

    all_data = []
    seen = set()
    failures = []

    for item in HADITH_ENTRIES:
        path = item["url_path"]
        if path in seen:
            continue
        try:
            hadith_data = parse_hadith_page(path, item["category"], item["category_arabic"])
            if hadith_data["english_text"] and hadith_data["arabic_text"]:
                all_data.append(hadith_data)
                seen.add(path)
                print(f"  [SUCCESS] {hadith_data['reference']} ({hadith_data['category']})")
            else:
                print(f"  [WARNING] Partial data for {path}")
                failures.append(path)
            # polite throttle
            time.sleep(0.3)
        except Exception as e:
            print(f"  [ERROR] Failed {path}: {e}")
            failures.append(path)

    print(f"\nTotal Hadiths Successfully Scraped: {len(all_data)}")
    if failures:
        print(
            f"Aborting: {len(failures)} entries failed ({', '.join(failures)}). "
            "Dataset files were not modified."
        )
        sys.exit(1)

    data_dir = os.path.join(output_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    json_path = os.path.join(data_dir, "fazail_umrah.json")
    if os.path.exists(json_path):
        with open(json_path, encoding="utf-8") as f:
            all_data = merge_records(json.load(f), all_data)
    print(f"Total Hadiths after merge: {len(all_data)}")

    # 1. Save JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    print(f"Saved JSON: {json_path}")

    # 2. Save CSV
    csv_path = os.path.join(data_dir, "fazail_umrah.csv")
    fields = [
        "id", "collection", "reference", "category", "category_arabic",
        "grade", "in_book_reference", "book_english", "chapter_english",
        "english_text", "arabic_text", "sunnah_url"
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(all_data)
    print(f"Saved CSV: {csv_path}")

    # 3. Save Markdown Report
    md_path = os.path.join(data_dir, "FAZAIL_OF_UMRAH.md")
    generate_markdown(all_data, md_path)
    print(f"Saved Markdown: {md_path}")

def generate_markdown(data, md_path):
    # Group by category
    categories = {}
    for h in data:
        cat = h["category"]
        if cat not in categories:
            categories[cat] = {
                "arabic": h["category_arabic"],
                "hadiths": []
            }
        categories[cat]["hadiths"].append(h)

    collections = set(h["collection"] for h in data)

    lines = []
    lines.append("# Fazā'il of 'Umrah (فضائل العمرة) — Comprehensive Compendium\n")
    lines.append("> **Comprehensive compilation of prophetic hadiths on the virtues, spiritual merits, and rewards of performing 'Umrah.**\n")
    lines.append(f"**Total Hadiths Compiled:** {len(data)}  \n")
    lines.append(f"**Thematic Categories:** {len(categories)}  \n")
    lines.append(f"**Collections Included:** {', '.join(sorted(collections))}.\n")
    lines.append("\n---\n")

    lines.append("## Table of Contents")
    for i, (cat_name, cat_obj) in enumerate(categories.items(), 1):
        slug = cat_name.lower().replace(' ', '-').replace('&', '').replace('(', '').replace(')', '').replace(',', '').replace("'", "")
        lines.append(f"{i}. [{cat_name} ({cat_obj['arabic']})](#{slug})")
    lines.append("\n---\n")

    for cat_name, cat_obj in categories.items():
        slug = cat_name.lower().replace(' ', '-').replace('&', '').replace('(', '').replace(')', '').replace(',', '').replace("'", "")
        lines.append(f"## {cat_name}")
        lines.append(f"### {cat_obj['arabic']}\n")

        for h in cat_obj["hadiths"]:
            lines.append(f"#### [{h['reference']}]({h['sunnah_url']})")
            lines.append(f"- **Collection:** {h['collection']}")
            if h.get('grade'):
                lines.append(f"- **Grade:** `{h['grade']}`")
            if h.get('chapter_english'):
                lines.append(f"- **Chapter:** {h['chapter_english']} / {h.get('chapter_arabic', '')}")
            if h.get('in_book_reference'):
                lines.append(f"- **In-Book Reference:** {h['in_book_reference']}")
            lines.append("")
            lines.append(f"> **Arabic Text:**  \n> {h['arabic_text']}\n")
            lines.append(f"> **English Translation:**  \n> {h['english_text']}\n")
            lines.append(f"🔗 [View Hadith on Sunnah.com]({h['sunnah_url']})\n")
            lines.append("---\n")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

if __name__ == "__main__":
    main()
