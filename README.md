# perf-stats

A command-line website performance auditing tool. Profile any URL for Lighthouse scores, security headers, asset weight, caching, compression, image optimisation, protocol support, and more.

Built for engineers running performance audits — gives you all the data, not a summary.

---

## Screenshot

```
╭──────────────────────────── Performance Report ────────────────────────────╮
│ https://example.com                                                        │
│ Tested: 2026-04-02 10:56:13                                               │
╰────────────────────────────────────────────────────────────────────────────╯

╭───────────────────────── Protocol & TLS ──────────────────────────╮
│   Protocol: h2                                                     │
│   TLS: TLSv1.3                                                     │
│   HTTP/2: yes                                                      │
│   HTTP/3: yes                                                      │
╰────────────────────────────────────────────────────────────────────╯

      Security Headers (Score: 10%)
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Header                       ┃ Status ┃ Value          ┃ Note                    ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Strict-Transport-Security    │  PASS  │ max-age=31536… │ HTTPS enforced via HSTS │
│ Content-Security-Policy      │  FAIL  │ -              │ No CSP                  │
│ X-Content-Type-Options       │  FAIL  │ -              │ No nosniff              │
│ X-Frame-Options              │  FAIL  │ -              │ Clickjacking vuln       │
└──────────────────────────────┴────────┴────────────────┴─────────────────────────┘

                     Lighthouse Scores
┏━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━┳━━━━━━━━━━━━━━━━┓
┃ Viewport ┃ Performance ┃ Accessibility ┃ SEO ┃ Best Practices ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━╇━━━━━━━━━━━━━━━━┩
│ mobile   │      63     │       87      │ 100 │       59       │
│ desktop  │      72     │       87      │ 100 │       59       │
└──────────┴─────────────┴───────────────┴─────┴────────────────┘

                      Core Web Vitals
┏━━━━━━━━━━┳━━━━━━━┳━━━━━━━┳━━━━━━━┳━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━┓
┃ Viewport ┃  LCP  ┃  FID  ┃  CLS  ┃ TTFB ┃ Speed Index ┃  TBT  ┃
┡━━━━━━━━━━╇━━━━━━━╇━━━━━━━╇━━━━━━━╇━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━┩
│ mobile   │ 7.46s │ 627ms │ 0.000 │  4ms │    1.71s    │ 473ms │
│ desktop  │ 1.61s │ 668ms │ 0.000 │  5ms │     466ms   │ 655ms │
└──────────┴───────┴───────┴───────┴──────┴─────────────┴───────┘

╭──────────────────────── Page Diagnostics ─────────────────────────╮
│   Total requests: 196                                              │
│   Total transfer size: 4.0 MB                                      │
│   DOM elements: 847                                                │
│   Scripts: 147  |  Stylesheets: 20  |  Fonts: 0                   │
│   Long tasks: >50ms: 11 | >100ms: 3 | >500ms: 1                   │
╰────────────────────────────────────────────────────────────────────╯

                       Network Waterfall
┏━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━┓
┃  # ┃ Resource                        ┃ Type       ┃     Size ┃  Time ┃
┡━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━┩
│  1 │ https://example.com/            │ Document   │ 34.1 KB  │  0ms  │
│  2 │ example.com/style.css           │ Stylesheet │ 26.7 KB  │  0ms  │
│  3 │ example.com/app.js              │ Script     │ 31.2 KB  │  0ms  │
│ .. │ ...                             │            │          │       │
└────┴─────────────────────────────────┴────────────┴──────────┴───────┘

     Main Thread Work Breakdown
┏━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Category               ┃  Time ┃                                       ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ scriptEvaluation       │ 1.55s │ ████████████████░░░░░░░░░░░░░░ 43%   │
│ scriptParseCompile     │ 735ms │ ████████░░░░░░░░░░░░░░░░░░░░░░ 21%   │
│ other                  │ 729ms │ ████████░░░░░░░░░░░░░░░░░░░░░░ 20%   │
└────────────────────────┴───────┴───────────────────────────────────────┘

   Unused Code (potential savings)            Image Format Audit
┏━━━━━━━━━━━━━━━━━━━┳━━━━━┳━━━━━━━━━━┓   ┏━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━┓
┃ Resource          ┃ Type┃  Wasted  ┃   ┃ Image           ┃Format ┃ Savings ┃
┡━━━━━━━━━━━━━━━━━━━╇━━━━━╇━━━━━━━━━━┩   ┡━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━┩
│ vendor.js         │  JS │ 237.1 KB ┃   │ hero.png        │  PNG  │ 501 KB  │
│ analytics.js      │  JS │ 142.4 KB ┃   │ bg.jpg          │  JPG  │ 148 KB  │
│ Total: 1.2 MB     │     │          ┃   │ Total: 1.8 MB   │       │         │
└───────────────────┴─────┴──────────┘   └─────────────────┴───────┴─────────┘

  Compression: All 10 resources compressed (br)
  Cache: All 26 assets have good cache policies

╭───────────────────────── WordPress Details ───────────────────────╮
│   Plugins detected (1):                                           │
│     - jetpack                                                     │
│   No caching headers detected!                                    │
│   WP assets loading: 7                                            │
│   Render-blocking: 3 CSS, 2 JS                                    │
╰───────────────────────────────────────────────────────────────────╯

  Markdown report saved to: reports/example·com_2026-04-02_105646.md
  JSON report saved to: reports/example·com_2026-04-02_105646.json
```

---

## What it audits

| Audit | Source | What you get |
|-------|--------|-------------|
| **Lighthouse scores** | PageSpeed Insights API | Performance, Accessibility, SEO, Best Practices per viewport |
| **Core Web Vitals** | PSI API | LCP, FID, CLS, TTFB, Speed Index, TBT |
| **Network waterfall** | PSI API | Every request with type, size, timing, priority |
| **Render-blocking resources** | PSI API | CSS/JS blocking first paint + wasted ms |
| **Critical request chains** | PSI API | Dependency tree of blocking requests |
| **Main thread breakdown** | PSI API | Time spent on scripting, layout, paint, GC |
| **JS bootup time** | PSI API | Per-script execution and parse time |
| **Unused code** | PSI API | Unused CSS + JS with byte savings |
| **Third-party impact** | PSI API | Transfer size, blocking time per third-party |
| **Layout shift elements** | PSI API | What's causing CLS |
| **LCP element** | PSI API | What the largest contentful paint element is |
| **Security headers** | Response headers | CSP, HSTS, X-Frame-Options, CORS, etc. with score |
| **Protocol & TLS** | curl | HTTP/1.1 vs h2 vs h3, TLS version, Alt-Svc |
| **Connection timing** | curl (3 runs) | DNS, TCP, TLS, TTFB, total (median) |
| **Asset breakdown** | HTML parsing | JS, CSS, images, fonts — count and size |
| **Image format audit** | Asset analysis | Modern (WebP/AVIF) vs legacy (PNG/JPG), savings estimate |
| **Compression** | HTTP headers | gzip/brotli check on page + each asset |
| **Cache policy** | HTTP headers | Cache-Control audit per asset |
| **Redirect chain** | HTTP | Every hop with status code |
| **WordPress detection** | HTML + headers | Theme, plugins, WP assets, caching, CDN, render-blocking |

---

## Install

```bash
git clone <repo-url> && cd performance-stats
./setup.sh
source venv/bin/activate
```

Setup will:
- Create a Python virtual environment
- Install all dependencies
- Create a `.env` file from `.env.example` (if one doesn't exist)

### Get an API key (free)

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Enable **PageSpeed Insights API**
3. Create an API key
4. Add it to `.env`:

```
PSI_API_KEY=your_key_here
```

Without a key, Lighthouse scores are skipped. Everything else still runs.

---

## Usage

### Interactive mode (TUI)

```bash
python -m perf_stats
```

Walks you through URL entry, viewport selection, run count, and options.

### CLI mode

```bash
# Single URL
python -m perf_stats https://example.com

# Multiple URLs
python -m perf_stats https://site1.com https://site2.com https://site3.com

# Mobile only
python -m perf_stats https://example.com -v mobile

# 3 runs with 10s delay (for cache-warmed results)
python -m perf_stats https://example.com --runs 3 --delay 10

# Skip Lighthouse (faster, no API key needed)
python -m perf_stats https://example.com --skip-lighthouse

# Skip asset analysis
python -m perf_stats https://example.com --skip-assets

# Custom output directory
python -m perf_stats https://example.com -o my_reports
```

### All flags

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--key` | `-k` | `.env` / `PSI_API_KEY` | PageSpeed Insights API key |
| `--viewport` | `-v` | `mobile tablet desktop` | Viewports to test |
| `--output` | `-o` | `reports` | Output directory |
| `--runs` | `-r` | `1` | Number of runs per URL |
| `--delay` | `-d` | `5` | Seconds between runs |
| `--skip-lighthouse` | | `false` | Skip Lighthouse audits |
| `--skip-assets` | | `false` | Skip asset analysis |

---

## Output

Each URL gets its own pair of report files:

```
reports/
  example·com_2026-04-02_105646.md
  example·com_2026-04-02_105646.json
  example·com÷blog÷_2026-04-02_105646.md
  example·com÷blog÷_2026-04-02_105646.json
```

- **Markdown** — human-readable, full audit report
- **JSON** — machine-readable, all raw data for comparison/dashboards

### Filename encoding

URLs are encoded into filenames using special characters so the original URL is preserved unambiguously:

| URL character | Filename character |
|:---:|:---:|
| `.` | `·` |
| `/` | `÷` |
| `?` | `¬` |
| `=` | `Ð` |
| `&` | `µ` |
| `+` | `×` |
| `@` | `œ` |
| `~` | `¶` |
| `#` | `³` |
| `%` | `²` |

So `https://example.com/blog/?page=2&sort=date` becomes `example·com÷blog÷¬pageÐ2µsortÐdate_2026-04-02.md`

---

## Multiple runs

Use `--runs` to profile the same URLs multiple times. Each run produces its own timestamped reports. This is useful for:

- Getting cache-warmed Lighthouse scores (first run is often cold)
- Measuring variance in performance metrics
- Before/after comparisons

```bash
python -m perf_stats https://example.com --runs 3 --delay 10
```

Produces:
```
example·com_2026-04-02_110726.md
example·com_2026-04-02_110741.md
example·com_2026-04-02_110756.md
```

---

## Requirements

- Python 3.10+
- `curl` (system)
- Dependencies: `typer`, `rich`, `requests`, `beautifulsoup4`, `python-dotenv`

---

## Project structure

```
performance-stats/
  setup.sh           Setup script (venv + deps + .env)
  requirements.txt   Python dependencies
  .env.example       Template for API key config
  .env               Your local config (git-ignored)
  .gitignore         Excludes .env, reports/, temp/, venv/
  README.md
  reports/           Generated reports (git-ignored)
  temp/              Working files, audits (git-ignored)
  perf_stats/
    __main__.py      Entry point, routes TUI vs CLI
    cli.py           CLI flags and profiling orchestration
    tui.py           Interactive terminal UI
    config.py        Constants (viewports, thresholds, timeouts)
    models.py        Dataclasses for all audit results
    lighthouse.py    PageSpeed Insights API client
    curl_timing.py   Connection timing via curl
    assets.py        HTML asset discovery and sizing
    wordpress.py     WordPress-specific detection
    security.py      Security headers audit
    protocol.py      HTTP/2, HTTP/3, TLS detection
    images.py        Image format optimisation audit
    compression.py   gzip/brotli compression check
    caching.py       Cache-Control policy audit
    redirects.py     Redirect chain detection
    report.py        Terminal + Markdown report output
    export.py        JSON export
```
