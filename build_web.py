#!/usr/bin/env python3
"""
Generates the modern local web viewer for Fazail of Umrah.

The dataset is embedded as inert JSON (``<script type="application/json">``)
and every record field is HTML-escaped in the browser before it is rendered,
so dataset text can never inject markup or script into the page.
"""
import json
import os
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.abspath(__file__)))


def embed_json(data):
    """Serialize ``data`` so it is safe inside an HTML <script> element."""
    return (
        json.dumps(data, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


def build_audio_section(root):
    audio_dir = root / "audio"
    audio_manifest_path = audio_dir / "malayalam_manifest.json"
    if not audio_manifest_path.exists():
        return ""
    audio_manifest = json.loads(audio_manifest_path.read_text(encoding="utf-8"))
    chapter_players = []
    for chapter in audio_manifest["chapters"]:
        stem = chapter["stem"]
        for suffix in (".mp3", ".ogg"):
            if not (audio_dir / f"{stem}{suffix}").is_file():
                raise FileNotFoundError(f"Missing chapter audio: {stem}{suffix}")
        title = chapter.get("title")
        if not title:
            title = (root / "data/tts" / f"{stem}.txt").read_text(
                encoding="utf-8"
            ).splitlines()[0]
        chapter_players.append(f"""
          <li class="py-3">
            <p class="text-sm mb-2" lang="ml">{escape(title)}</p>
            <audio controls preload="none" class="w-full" aria-label="{escape(title)}">
              <source src="audio/{escape(stem)}.ogg" type="audio/ogg; codecs=opus">
              <source src="audio/{escape(stem)}.mp3" type="audio/mpeg">
              <a href="audio/{escape(stem)}.mp3">Download chapter MP3</a>
            </audio>
          </li>""")
    full_stem = "fazail_umrah_malayalam_full"
    for suffix in (".mp3", ".ogg"):
        if not (audio_dir / f"{full_stem}{suffix}").is_file():
            raise FileNotFoundError(f"Missing full Malayalam audio: {suffix}")
    return f"""
    <section class="mb-8 p-5 rounded-2xl bg-slate-900 border border-emerald-900/50" aria-labelledby="malayalamAudioHeading">
      <h2 id="malayalamAudioHeading" class="text-lg font-semibold text-emerald-300">Malayalam Narration</h2>
      <p class="text-sm text-slate-400 mt-2 mb-4">Reviewed thematic meaning-summary, not a full translation or Arabic recitation. Weak/disputed reports are qualified and unverified claims are not used as evidence. Dataset labels may differ from reviewed narration.</p>
      <audio id="malayalamFullAudio" controls preload="none" class="w-full" aria-label="Full Malayalam narration">
        <source src="audio/{full_stem}.ogg" type="audio/ogg; codecs=opus">
        <source src="audio/{full_stem}.mp3" type="audio/mpeg">
        <a href="audio/{full_stem}.mp3">Download full MP3</a>
      </audio>
      <div class="flex gap-4 text-sm mt-3">
        <a href="audio/{full_stem}.mp3" download class="text-emerald-400 hover:underline">Download MP3</a>
        <a href="audio/{full_stem}.ogg" download class="text-emerald-400 hover:underline">Download Opus</a>
      </div>
      <details class="mt-4">
        <summary class="cursor-pointer text-sm text-emerald-300">Listen by chapter ({len(chapter_players)})</summary>
        <ol class="divide-y divide-slate-800">{"".join(chapter_players)}</ol>
      </details>
    </section>
"""


def render(hadiths, audio_section=""):
    """Return the complete viewer HTML for ``hadiths``."""
    replacements = {
        "@@HADITH_JSON@@": embed_json(hadiths),
        "@@AUDIO_SECTION@@": audio_section,
        "@@TOTAL@@": str(len(hadiths)),
        "@@NUM_CATEGORIES@@": str(len({h["category"] for h in hadiths})),
        "@@NUM_COLLECTIONS@@": str(len({h["collection"] for h in hadiths})),
    }
    # One pass over the template, so tokens inside inserted values are never expanded.
    pattern = re.compile("|".join(re.escape(token) for token in replacements))
    return pattern.sub(lambda m: replacements[m.group(0)], HTML_TEMPLATE)


def build(root=ROOT, out_html=None):
    root = Path(root)
    out_html = Path(out_html) if out_html else root / "index.html"
    hadiths = json.loads((root / "data" / "fazail_umrah.json").read_text(encoding="utf-8"))
    html = render(hadiths, build_audio_section(root))
    out_html.write_text(html, encoding="utf-8")
    print(f"Successfully generated: {out_html}")
    return out_html


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="Prophetic virtues and merits of 'Umrah: Arabic text, English translation, grades and references from Sunnah.com, with Malayalam narration.">
  <meta name="color-scheme" content="dark light">
  <title>فضائل العمرة — Fazā'il of 'Umrah</title>
  <script>
    // Apply the saved theme before first paint to avoid a flash.
    try {
      if (localStorage.getItem('umrah_theme') === 'light') {
        document.documentElement.classList.remove('dark');
        document.documentElement.classList.add('light');
      }
    } catch (e) {}
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    if (window.tailwind) tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          fontFamily: {
            amiri: ['Amiri', 'serif', 'Traditional Arabic'],
            sans: ['Inter', 'system-ui', 'sans-serif'],
          },
        }
      }
    };
  </script>
  <style>
    .arabic-text {
      font-family: 'Amiri', 'Traditional Arabic', serif;
      line-height: 2.3;
      word-spacing: 2px;
    }
    .sr-only {
      position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
      overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
    }
    .skip-link { position: absolute; left: 1rem; top: -4rem; z-index: 100; }
    .skip-link:focus { top: 1rem; }
    :focus-visible { outline: 2px solid #34d399; outline-offset: 2px; }
    mark.hl { background: rgba(251, 191, 36, 0.35); color: inherit; border-radius: 2px; padding: 0 1px; }
    article.target-flash { border-color: #10b981 !important; box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.4); }
    kbd { font-family: ui-monospace, monospace; font-size: 0.7rem; padding: 0 0.3rem; border-radius: 0.25rem; border: 1px solid #475569; }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; }
    }

    /* Light theme: remap the dark palette used throughout the markup. */
    html.light body { background: #f8fafc; color: #0f172a; }
    html.light .bg-slate-950, html.light .bg-slate-950\/60 { background-color: #f1f5f9; }
    html.light .bg-slate-900, html.light .bg-slate-900\/80, html.light .bg-slate-900\/90 { background-color: #ffffff; }
    html.light .bg-slate-800, html.light .bg-slate-800\/80, html.light .bg-slate-800\/90 { background-color: #e2e8f0; }
    html.light .hover\:bg-slate-700:hover, html.light .hover\:bg-slate-700\/80:hover { background-color: #cbd5e1; }
    html.light .from-slate-900 { --tw-gradient-from: #ffffff var(--tw-gradient-from-position); --tw-gradient-stops: var(--tw-gradient-from), var(--tw-gradient-to); }
    html.light .to-slate-900\/80 { --tw-gradient-to: #f1f5f9 var(--tw-gradient-to-position); }
    html.light .to-emerald-950\/40 { --tw-gradient-to: #ecfdf5 var(--tw-gradient-to-position); }
    html.light .border-slate-800, html.light .border-slate-800\/80, html.light .border-slate-800\/60,
    html.light .border-slate-700, html.light .border-slate-700\/60 { border-color: #cbd5e1; }
    html.light .divide-slate-800 > * + * { border-color: #cbd5e1; }
    html.light .text-slate-100, html.light .text-slate-200 { color: #0f172a; }
    html.light .text-slate-300 { color: #1e293b; }
    html.light .text-slate-400 { color: #475569; }
    html.light .text-amber-100\/95 { color: #1c1917; }
    html.light .text-amber-300\/80, html.light .text-amber-400\/90, html.light .text-amber-400 { color: #92400e; }
    html.light .text-emerald-300, html.light .text-emerald-400 { color: #047857; }
    html.light .text-sky-400 { color: #0369a1; }
    html.light .bg-emerald-950\/60 { background-color: #d1fae5; }
    html.light .bg-amber-950\/60 { background-color: #fef3c7; }
    html.light .placeholder-slate-500::placeholder { color: #64748b; }
    html.light kbd { border-color: #94a3b8; }
  </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen font-sans antialiased transition-colors duration-200">
  <a href="#hadithsList" class="skip-link px-3 py-2 rounded-lg bg-emerald-600 text-white text-sm">Skip to ahadith</a>

  <!-- Header -->
  <header class="border-b border-emerald-900/50 bg-slate-900/80 backdrop-blur sticky top-0 z-50">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div class="flex items-center justify-between">
        <div>
          <div class="flex items-center gap-3">
            <h1 class="text-2xl font-bold bg-gradient-to-r from-emerald-400 to-amber-300 bg-clip-text text-transparent" lang="ar" dir="rtl">فضائل العمرة</h1>
            <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-emerald-900/60 text-emerald-300 border border-emerald-700/50">Sunnah.com Data</span>
          </div>
          <p class="text-sm text-slate-400 mt-0.5">Prophetic Virtues &amp; Merits of the Minor Pilgrimage ('Umrah)</p>
        </div>
        <button id="themeToggle" type="button" class="theme-toggle md:hidden p-2 rounded-lg bg-slate-800 text-slate-300 hover:text-white" aria-label="Switch to light theme">
          <span aria-hidden="true">🌙</span>
        </button>
      </div>

      <!-- Quick Search & Actions -->
      <div class="flex items-center gap-3" role="search">
        <div class="relative flex-1 md:w-80">
          <label for="searchInput" class="sr-only">Search ahadith</label>
          <input
            type="search"
            id="searchInput"
            autocomplete="off"
            spellcheck="false"
            aria-describedby="searchHint"
            placeholder="Search text, narrator, Arabic, grade or ref…"
            class="w-full pl-9 pr-10 py-2 text-sm rounded-xl bg-slate-800/90 border border-slate-700 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 placeholder-slate-500 text-slate-100 transition"
          >
          <svg class="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
          </svg>
          <kbd class="hidden md:inline absolute right-3 top-2.5 text-slate-400" aria-hidden="true">/</kbd>
          <span id="searchHint" class="sr-only">Arabic search ignores diacritics. Separate words to match all of them. Press slash to focus, Escape to clear.</span>
        </div>

        <button id="bookmarksOnlyBtn" type="button" aria-pressed="false" class="flex items-center gap-1.5 px-3 py-2 text-sm rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 transition">
          <span aria-hidden="true">⭐</span>
          <span class="hidden sm:inline">Saved</span>
          <span class="sr-only sm:hidden">Saved only</span>
          <span id="bookmarkCount" class="text-xs px-1.5 rounded-full bg-emerald-600 text-white">0</span>
        </button>

        <button id="desktopThemeToggle" type="button" class="theme-toggle hidden md:flex p-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 transition" aria-label="Switch to light theme">
          <span aria-hidden="true">🌙</span>
        </button>
      </div>
    </div>
  </header>

  <!-- Main Content -->
  <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">

    <!-- Stats Banner -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
      <div class="p-4 rounded-2xl bg-gradient-to-br from-slate-900 to-emerald-950/40 border border-emerald-900/30 flex flex-col">
        <span class="text-2xl font-bold text-emerald-400" id="totalCount">@@TOTAL@@</span>
        <span class="text-xs text-slate-400 uppercase tracking-wider font-medium mt-1">Ahadith Compiled</span>
      </div>
      <div class="p-4 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-900/80 border border-slate-800 flex flex-col">
        <span class="text-2xl font-bold text-amber-400">@@NUM_CATEGORIES@@</span>
        <span class="text-xs text-slate-400 uppercase tracking-wider font-medium mt-1">Thematic Virtues</span>
      </div>
      <div class="p-4 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-900/80 border border-slate-800 flex flex-col">
        <span class="text-2xl font-bold text-sky-400">@@NUM_COLLECTIONS@@</span>
        <span class="text-xs text-slate-400 uppercase tracking-wider font-medium mt-1">Major Collections</span>
      </div>
      <div class="p-4 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-900/80 border border-slate-800 flex flex-col">
        <span class="text-2xl font-bold text-emerald-300" id="activeShowingCount">@@TOTAL@@</span>
        <span class="text-xs text-slate-400 uppercase tracking-wider font-medium mt-1">Showing Now</span>
      </div>
    </div>

@@AUDIO_SECTION@@

    <!-- Category Filter Tabs -->
    <div class="mb-6">
      <div class="flex items-center justify-between mb-3">
        <h2 id="categoryHeading" class="text-sm font-semibold uppercase tracking-wider text-slate-400">Filter by Prophetic Virtue (<span lang="ar">الفضائل</span>)</h2>
        <button id="resetFiltersBtn" type="button" class="text-xs text-emerald-400 hover:text-emerald-300 hidden">Reset Filters</button>
      </div>
      <div class="flex flex-wrap gap-2" id="categoryFiltersContainer" role="group" aria-labelledby="categoryHeading">
        <!-- Categories populated via JS -->
      </div>
    </div>

    <!-- Collection Filter & Sorters -->
    <div class="flex flex-wrap items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-800">
      <div class="flex items-center gap-2 flex-wrap">
        <label for="collectionFilter" class="text-xs text-slate-400 font-medium">Collection:</label>
        <select id="collectionFilter" class="text-xs rounded-lg bg-slate-800 border border-slate-700 text-slate-200 px-3 py-1.5 focus:outline-none focus:border-emerald-500">
          <option value="ALL">All Collections</option>
        </select>
      </div>
      <p id="resultsStatus" class="text-xs text-slate-400" role="status" aria-live="polite" aria-atomic="true"></p>
      <div class="text-xs text-slate-400">
        Data scraped from <a href="https://sunnah.com" target="_blank" rel="noopener noreferrer" class="text-emerald-400 hover:underline">Sunnah.com</a>
      </div>
    </div>

    <!-- Hadith Cards List -->
    <div id="hadithsList" class="space-y-6" tabindex="-1" aria-label="Ahadith">
      <!-- Hadith cards injected by JS -->
    </div>

    <!-- Empty State -->
    <div id="emptyState" class="hidden py-16 text-center">
      <div class="text-4xl mb-3" aria-hidden="true">🔍</div>
      <h3 class="text-lg font-semibold text-slate-200">No matching hadiths found</h3>
      <p class="text-sm text-slate-400 mt-1 max-w-sm mx-auto">Try adjusting your search keywords or clear your active filters.</p>
      <button id="emptyResetBtn" type="button" class="mt-4 px-4 py-2 text-xs font-medium rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white transition">Clear All Filters</button>
    </div>

  </main>

  <!-- Notification Toast -->
  <div id="toast" role="status" aria-live="polite" class="fixed bottom-6 right-6 z-50 transform translate-y-20 opacity-0 transition-all duration-300 pointer-events-none px-4 py-3 rounded-xl shadow-2xl bg-emerald-700 text-white text-sm font-medium flex items-center gap-2">
    <span aria-hidden="true">✓</span>
    <span id="toastMessage"></span>
  </div>

  <script type="application/json" id="hadithData">@@HADITH_JSON@@</script>
  <script>
    const ALL_HADITHS = JSON.parse(document.getElementById('hadithData').textContent);
    const SUNNAH_ROOT = 'https://sunnah.com';

    const state = { category: 'ALL', collection: 'ALL', query: '', bookmarksOnly: false };

    // ---------- Helpers ----------
    const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[c]);

    // Fold case, diacritics (incl. Arabic tashkil), letter variants and
    // apostrophe-like marks so "umrah" matches "`Umrah" and "العمرة" matches
    // "الْعُمْرَةِ".
    const normalize = (s) => String(s ?? '')
      .normalize('NFKD')
      .replace(/[\p{M}\p{Cf}ـ]/gu, '')
      .replace(/[آأإٱ]/g, 'ا')
      .replace(/ة/g, 'ه')
      .replace(/ى/g, 'ي')
      .replace(/[`'‘’ʻʼʾʿ]/g, '')
      .toLowerCase();

    const tokenize = (q) => normalize(q).split(/\s+/).filter(Boolean);

    const SEARCH_INDEX = new Map(ALL_HADITHS.map((h) => [h.id, normalize([
      h.id, h.reference, h.in_book_reference, h.collection, h.grade,
      h.category, h.category_arabic,
      h.chapter_english, h.chapter_arabic, h.english_text, h.arabic_text,
    ].join(' \u0001 '))]));

    const matchesQuery = (h, terms) => {
      if (!terms.length) return true;
      const hay = SEARCH_INDEX.get(h.id);
      return terms.every((t) => hay.includes(t));
    };

    // Escape `text` and wrap substrings matching any search term in <mark>.
    // Matching is done on normalized characters but the original characters
    // (with their diacritics) are preserved in the output.
    const highlight = (text, terms) => {
      text = String(text ?? '');
      if (!terms.length || !text) return esc(text);
      let norm = '';
      const map = [];
      const mapEnd = [];
      for (let i = 0; i < text.length;) {
        const cp = text.codePointAt(i);
        const ch = String.fromCodePoint(cp);
        const n = normalize(ch);
        for (let k = 0; k < n.length; k++) { norm += n[k]; map.push(i); mapEnd.push(i + ch.length); }
        i += ch.length;
      }
      const ranges = [];
      for (const t of terms) {
        let from = 0, idx;
        while ((idx = norm.indexOf(t, from)) !== -1) {
          // A match may end inside one source character's expansion (e.g. ﷺ),
          // so end after the source character holding the last matched char.
          const start = map[idx];
          const end = mapEnd[idx + t.length - 1];
          ranges.push([start, end]);
          from = idx + Math.max(t.length, 1);
        }
      }
      if (!ranges.length) return esc(text);
      ranges.sort((a, b) => a[0] - b[0]);
      const merged = [ranges[0]];
      for (const r of ranges.slice(1)) {
        const last = merged[merged.length - 1];
        if (r[0] <= last[1]) last[1] = Math.max(last[1], r[1]); else merged.push(r);
      }
      let out = '', pos = 0;
      for (const [s, e] of merged) {
        out += esc(text.slice(pos, s)) + '<mark class="hl">' + esc(text.slice(s, e)) + '</mark>';
        pos = e;
      }
      return out + esc(text.slice(pos));
    };

    const anchorId = (id) => 'h-' + String(id).replace(/[^A-Za-z0-9_-]+/g, '-');
    const hasDirectSource = (h) => !!h.sunnah_url && h.sunnah_url.replace(/\/+$/, '') !== SUNNAH_ROOT;
    const isWeakGrade = (g) => /da.?if|weak/i.test(g || '');

    // ---------- Storage ----------
    const getBookmarks = () => {
      try {
        const b = JSON.parse(localStorage.getItem('umrah_bookmarks') || '[]');
        return Array.isArray(b) ? b : [];
      } catch (e) {
        return [];
      }
    };
    const setBookmarks = (b) => {
      try { localStorage.setItem('umrah_bookmarks', JSON.stringify(b)); } catch (e) {}
    };

    // ---------- Toast ----------
    let toastTimer = null;
    const showToast = (msg) => {
      const toast = document.getElementById('toast');
      document.getElementById('toastMessage').textContent = msg;
      toast.classList.remove('translate-y-20', 'opacity-0');
      toast.classList.add('translate-y-0', 'opacity-100');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        toast.classList.remove('translate-y-0', 'opacity-100');
        toast.classList.add('translate-y-20', 'opacity-0');
      }, 2500);
    };

    const copyText = async (text) => {
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(text);
          return true;
        }
      } catch (e) { /* fall through */ }
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      ta.remove();
      return ok;
    };

    // ---------- Actions ----------
    const toggleBookmark = (id) => {
      let b = getBookmarks();
      if (b.includes(id)) {
        b = b.filter((x) => x !== id);
        showToast('Removed from saved ahadith');
      } else {
        b.push(id);
        showToast('Added to saved ahadith');
      }
      setBookmarks(b);
      render({ refocus: `[data-action="bookmark"][data-id="${CSS.escape(id)}"]` });
    };

    const copyHadith = async (id) => {
      const h = ALL_HADITHS.find((x) => x.id === id);
      if (!h) return;
      const lines = [`${h.reference} (${h.collection})`];
      if (h.grade) lines.push(`Grade: ${h.grade}`);
      lines.push('', 'Arabic:', h.arabic_text, '', 'English:', h.english_text);
      if (hasDirectSource(h)) lines.push('', `Reference: ${h.sunnah_url}`);
      const ok = await copyText(lines.join('\n'));
      showToast(ok ? `Copied ${h.reference} to clipboard` : 'Copy failed — please select the text manually');
    };

    const copyLink = async (id) => {
      const url = new URL(window.location.href);
      url.search = '';
      url.hash = anchorId(id);
      const ok = await copyText(url.toString());
      showToast(ok ? 'Link copied to clipboard' : 'Copy failed');
    };

    // ---------- URL state ----------
    const readUrlState = () => {
      const p = new URLSearchParams(window.location.search);
      state.query = p.get('q') || '';
      state.category = p.get('cat') || 'ALL';
      state.collection = p.get('col') || 'ALL';
      state.bookmarksOnly = p.get('saved') === '1';
      if (state.category !== 'ALL' && !ALL_HADITHS.some((h) => h.category === state.category)) state.category = 'ALL';
      if (state.collection !== 'ALL' && !ALL_HADITHS.some((h) => h.collection === state.collection)) state.collection = 'ALL';
    };

    const writeUrlState = () => {
      const p = new URLSearchParams();
      if (state.query) p.set('q', state.query);
      if (state.category !== 'ALL') p.set('cat', state.category);
      if (state.collection !== 'ALL') p.set('col', state.collection);
      if (state.bookmarksOnly) p.set('saved', '1');
      const qs = p.toString();
      const url = window.location.pathname + (qs ? '?' + qs : '') + window.location.hash;
      try { history.replaceState(null, '', url); } catch (e) {}
    };

    // ---------- Filters UI ----------
    const PILL_ACTIVE = 'cat-btn px-3.5 py-1.5 rounded-xl text-xs font-medium transition bg-emerald-600 text-white shadow-sm shadow-emerald-900/50';
    const PILL_IDLE = 'cat-btn px-3 py-1.5 rounded-xl text-xs font-medium transition bg-slate-800/80 hover:bg-slate-700/80 text-slate-300 border border-slate-700/60';

    const initFilters = () => {
      const categories = new Map();
      const collections = new Set();
      ALL_HADITHS.forEach((h) => {
        if (!categories.has(h.category)) categories.set(h.category, { arabic: h.category_arabic, count: 0 });
        categories.get(h.category).count += 1;
        collections.add(h.collection);
      });

      const container = document.getElementById('categoryFiltersContainer');
      const makePill = (value, label, count, arabic) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = PILL_IDLE;
        btn.dataset.category = value;
        btn.innerHTML = `${esc(label)} <span class="opacity-70 ml-1">(${count})</span>`;
        if (arabic) btn.title = arabic;
        btn.addEventListener('click', () => {
          state.category = value;
          render();
        });
        container.appendChild(btn);
      };
      makePill('ALL', 'All Virtues', ALL_HADITHS.length);
      categories.forEach((info, name) => makePill(name, name, info.count, info.arabic));

      const colSelect = document.getElementById('collectionFilter');
      Array.from(collections).sort().forEach((c) => {
        const opt = document.createElement('option');
        opt.value = c;
        opt.textContent = c;
        colSelect.appendChild(opt);
      });
    };

    const syncControls = () => {
      document.querySelectorAll('.cat-btn').forEach((btn) => {
        const active = btn.dataset.category === state.category;
        btn.className = active ? PILL_ACTIVE : PILL_IDLE;
        btn.setAttribute('aria-pressed', String(active));
      });
      document.getElementById('collectionFilter').value = state.collection;
      const input = document.getElementById('searchInput');
      if (input.value.trim() !== state.query) input.value = state.query;

      const count = getBookmarks().length;
      document.getElementById('bookmarkCount').textContent = count;
      const btn = document.getElementById('bookmarksOnlyBtn');
      btn.setAttribute('aria-pressed', String(state.bookmarksOnly));
      btn.setAttribute('aria-label', `Show saved ahadith only (${count} saved)`);
      const on = ['bg-emerald-700', 'text-white', 'border-emerald-600'];
      const off = ['bg-slate-800', 'text-slate-300', 'border-slate-700'];
      btn.classList.add(...(state.bookmarksOnly ? on : off));
      btn.classList.remove(...(state.bookmarksOnly ? off : on));

      const anyFilter = state.category !== 'ALL' || state.collection !== 'ALL' || !!state.query || state.bookmarksOnly;
      document.getElementById('resetFiltersBtn').classList.toggle('hidden', !anyFilter);
    };

    const resetAllFilters = () => {
      state.category = 'ALL';
      state.collection = 'ALL';
      state.query = '';
      state.bookmarksOnly = false;
      render();
      document.getElementById('searchInput').focus();
    };

    // ---------- Rendering ----------
    const EXT_ICON = '<svg class="w-3.5 h-3.5 opacity-60" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"></path></svg>';
    const COPY_ICON = '<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2h-2M8 7H6a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2v-2"></path></svg>';

    const renderCard = (h, bookmarks, terms) => {
      const isBookmarked = bookmarks.includes(h.id);
      const hl = (t) => highlight(t, terms);
      const direct = hasDirectSource(h);

      const gradeBadge = h.grade
        ? (isWeakGrade(h.grade)
          ? `<span class="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-amber-950/60 text-amber-400 border border-amber-800/60"><span class="sr-only">Grade: </span>${hl(h.grade)}</span>`
          : `<span class="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-emerald-950/60 text-emerald-400 border border-emerald-800/60"><span class="sr-only">Grade: </span>${hl(h.grade)}</span>`)
        : `<span class="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-800 text-slate-400 border border-slate-700">No grade in dataset</span>`;

      const inBook = h.in_book_reference ? `<span class="text-xs text-slate-400">In-book: ${hl(h.in_book_reference)}</span>` : '';

      const chapter = h.chapter_english ? `
          <div class="text-xs text-slate-400 flex items-center gap-1.5 flex-wrap">
            ${/^chapter\b/i.test(h.chapter_english) ? '' : '<span>Chapter:</span>'}
            <span>${hl(h.chapter_english)}</span>
            ${h.chapter_arabic ? `<span class="font-amiri text-sm" lang="ar" dir="rtl">(${hl(h.chapter_arabic)})</span>` : ''}
          </div>` : '';

      const title = direct
        ? `<a href="${esc(h.sunnah_url)}" target="_blank" rel="noopener noreferrer" class="text-base font-bold text-emerald-400 hover:text-emerald-300 hover:underline flex items-center gap-1.5">${hl(h.reference)}${EXT_ICON}<span class="sr-only">(opens Sunnah.com in a new tab)</span></a>`
        : `<span class="text-base font-bold text-emerald-400">${hl(h.reference)}</span>`;

      const sourceLink = direct
        ? `<a href="${esc(h.sunnah_url)}" target="_blank" rel="noopener noreferrer" class="text-emerald-400 hover:text-emerald-300 hover:underline">View on Sunnah.com <span aria-hidden="true">→</span></a>`
        : `<span class="text-slate-400" title="This record cites a secondary compilation and has no direct Sunnah.com page.">Secondary reference — no direct Sunnah.com page</span>`;

      return `
          <article id="${anchorId(h.id)}" aria-labelledby="${anchorId(h.id)}-title" class="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 hover:border-emerald-800/60 transition-all duration-200 shadow-lg shadow-black/20 flex flex-col gap-5 scroll-mt-40">
            <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div class="flex flex-wrap items-center gap-2.5">
                <h3 id="${anchorId(h.id)}-title" class="contents">${title}</h3>
                <span class="text-xs px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">${hl(h.collection)}</span>
                ${gradeBadge}
              </div>

              <div class="flex items-center gap-2">
                <button type="button" data-action="bookmark" data-id="${esc(h.id)}" aria-pressed="${isBookmarked}" aria-label="${isBookmarked ? 'Remove' : 'Save'} ${esc(h.reference)} ${isBookmarked ? 'from' : 'to'} saved" title="${isBookmarked ? 'Remove from saved' : 'Save hadith'}" class="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition">
                  <span aria-hidden="true">${isBookmarked ? '⭐' : '☆'}</span>
                </button>
                <button type="button" data-action="link" data-id="${esc(h.id)}" aria-label="Copy link to ${esc(h.reference)}" title="Copy link to this hadith" class="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition text-xs px-2.5">
                  <span aria-hidden="true">#</span>
                </button>
                <button type="button" data-action="copy" data-id="${esc(h.id)}" aria-label="Copy text of ${esc(h.reference)}" title="Copy hadith text" class="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition text-xs flex items-center gap-1 px-2.5">
                  ${COPY_ICON}
                  Copy
                </button>
              </div>
            </div>

            <div class="flex flex-col gap-1.5">
              <div class="flex items-center gap-2 text-xs font-medium text-amber-400/90 flex-wrap">
                <span><span aria-hidden="true">✦ </span>${hl(h.category)}</span>
                <span class="text-slate-400" aria-hidden="true">•</span>
                <span class="font-amiri text-sm text-amber-300/80" lang="ar" dir="rtl">${hl(h.category_arabic)}</span>
              </div>
              ${chapter}
            </div>

            <div class="p-4 rounded-xl bg-slate-950/60 border border-slate-800/80">
              <p class="arabic-text text-xl sm:text-2xl text-amber-100/95 leading-loose" lang="ar" dir="rtl">${hl(h.arabic_text)}</p>
            </div>

            <div class="text-slate-300 text-sm sm:text-base leading-relaxed pl-3 border-l-2 border-emerald-500/70">
              <p>${hl(h.english_text)}</p>
            </div>

            <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400 pt-2 border-t border-slate-800/60">
              <div>${inBook}</div>
              ${sourceLink}
            </div>
          </article>`;
    };

    const render = ({ refocus } = {}) => {
      const listEl = document.getElementById('hadithsList');
      const emptyEl = document.getElementById('emptyState');
      const bookmarks = getBookmarks();
      const terms = tokenize(state.query);

      const filtered = ALL_HADITHS.filter((h) => {
        if (state.category !== 'ALL' && h.category !== state.category) return false;
        if (state.collection !== 'ALL' && h.collection !== state.collection) return false;
        if (state.bookmarksOnly && !bookmarks.includes(h.id)) return false;
        return matchesQuery(h, terms);
      });

      syncControls();
      writeUrlState();
      document.getElementById('activeShowingCount').textContent = filtered.length;
      document.getElementById('resultsStatus').textContent =
        `Showing ${filtered.length} of ${ALL_HADITHS.length} ahadith`;

      if (filtered.length === 0) {
        listEl.innerHTML = '';
        emptyEl.classList.remove('hidden');
      } else {
        emptyEl.classList.add('hidden');
        listEl.innerHTML = filtered.map((h) => renderCard(h, bookmarks, terms)).join('');
      }

      if (refocus) {
        const el = document.querySelector(refocus);
        if (el) el.focus(); else listEl.focus();
      }
    };

    // ---------- Theme ----------
    const applyThemeButtons = () => {
      const dark = document.documentElement.classList.contains('dark');
      document.querySelectorAll('.theme-toggle').forEach((b) => {
        b.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
        b.querySelector('span').textContent = dark ? '🌙' : '☀️';
      });
    };
    const toggleTheme = () => {
      const html = document.documentElement;
      const toLight = html.classList.contains('dark');
      html.classList.toggle('dark', !toLight);
      html.classList.toggle('light', toLight);
      try { localStorage.setItem('umrah_theme', toLight ? 'light' : 'dark'); } catch (e) {}
      applyThemeButtons();
    };

    // ---------- Events ----------
    document.getElementById('hadithsList').addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-action]');
      if (!btn) return;
      const id = btn.dataset.id;
      if (btn.dataset.action === 'bookmark') toggleBookmark(id);
      else if (btn.dataset.action === 'copy') copyHadith(id);
      else if (btn.dataset.action === 'link') copyLink(id);
    });

    const searchInput = document.getElementById('searchInput');
    let searchTimer = null;
    searchInput.addEventListener('input', (e) => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        state.query = e.target.value.trim();
        render();
      }, 120);
    });
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && searchInput.value) {
        e.preventDefault();
        searchInput.value = '';
        state.query = '';
        render();
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
      const t = e.target;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      e.preventDefault();
      searchInput.focus();
      searchInput.select();
    });

    document.getElementById('collectionFilter').addEventListener('change', (e) => {
      state.collection = e.target.value;
      render();
    });
    document.getElementById('bookmarksOnlyBtn').addEventListener('click', () => {
      state.bookmarksOnly = !state.bookmarksOnly;
      render();
    });
    document.getElementById('resetFiltersBtn').addEventListener('click', resetAllFilters);
    document.getElementById('emptyResetBtn').addEventListener('click', resetAllFilters);
    document.querySelectorAll('.theme-toggle').forEach((b) => b.addEventListener('click', toggleTheme));
    window.addEventListener('storage', (e) => { if (e.key === 'umrah_bookmarks') render(); });

    // ---------- Init ----------
    readUrlState();
    initFilters();
    applyThemeButtons();
    render();

    const focusHashTarget = () => {
      let id;
      try { id = decodeURIComponent(window.location.hash.slice(1)); } catch (e) { return; }
      if (!id) return;
      let el = document.getElementById(id);
      if (!el && id.startsWith('h-') && (state.category !== 'ALL' || state.collection !== 'ALL' || state.query || state.bookmarksOnly)) {
        // Linked hadith is hidden by filters: clear them so it is shown.
        state.category = 'ALL'; state.collection = 'ALL'; state.query = ''; state.bookmarksOnly = false;
        render();
        el = document.getElementById(id);
      }
      if (el && el.tagName === 'ARTICLE') {
        el.scrollIntoView({ block: 'start' });
        el.classList.add('target-flash');
        setTimeout(() => el.classList.remove('target-flash'), 2500);
      }
    };
    focusHashTarget();
    window.addEventListener('hashchange', focusHashTarget);
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    build(out_html=sys.argv[1] if len(sys.argv) > 1 else None)
