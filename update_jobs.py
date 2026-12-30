import requests
from datetime import datetime
import html
import re

def clean_html(raw_html):
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, ' ', raw_html or '')
    return html.escape(" ".join(cleantext.split())[:350] + "...")

def fetch_all_jobs():
    jobs = []
    seen_urls = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    def add_job(job_dict):
        url = job_dict.get("url", "#")
        if url and url != "#" and url not in seen_urls:
            seen_urls.add(url)
            jobs.append(job_dict)

    # ১. Remotive API
    remotive_paths = [
        "/api/remote-jobs",
        "/api/remote-jobs?search=health",
        "/api/remote-jobs?search=intern"
    ]
    for path in remotive_paths:
        try:
            r1 = requests.get("https://remotive.com" + path, headers=headers, timeout=20)
            if r1.status_code == 200 and r1.text.strip():
                for item in r1.json().get("jobs", []):
                    add_job({
                        "id": f"rem_{item.get('id')}",
                        "title": html.escape(item.get("title", "N/A")),
                        "company": html.escape(item.get("company_name", "N/A")),
                        "category": html.escape(item.get("category", "Tech")),
                        "location": html.escape(item.get("candidate_required_location", "Worldwide") or "Worldwide"),
                        "type": html.escape(item.get("job_type", "Full-time").replace("_", " ").title()),
                        "salary": html.escape(item.get("salary", "") or "Not Disclosed"),
                        "desc": clean_html(item.get("description", "")),
                        "url": item.get("url", "#"),
                        "date": item.get("publication_date", "")[:10] or "Recent",
                        "source": "Remotive"
                    })
        except Exception as e:
            print(f"Remotive Error: {e}")

    # ২. Arbeitnow API (Pages 1 to 3)
    for page in range(1, 4):
        try:
            r2 = requests.get("https://arbeitnow.com" + f"/api/job-board-api?page={page}", headers=headers, timeout=20)
            if r2.status_code == 200 and r2.text.strip():
                for idx, item in enumerate(r2.json().get("data", [])):
                    is_remote = item.get("remote", False)
                    loc = "Worldwide / Remote" if is_remote else html.escape(item.get("location", "Remote"))
                    tags = ", ".join(item.get("tags", [])[:2]) or "Engineering"
                    date_str = datetime.utcfromtimestamp(item.get("created_at", 0)).strftime("%Y-%m-%d") if item.get("created_at") else "Recent"
                    add_job({
                        "id": f"arb_{page}_{idx}_{item.get('slug', '')[:8]}",
                        "title": html.escape(item.get("title", "N/A")),
                        "company": html.escape(item.get("company_name", "N/A")),
                        "category": html.escape(tags.title()),
                        "location": loc,
                        "type": "Remote" if is_remote else "Hybrid/On-site",
                        "salary": "Competitive",
                        "desc": clean_html(item.get("description", "")),
                        "url": item.get("url", "#"),
                        "date": date_str,
                        "source": "Arbeitnow"
                    })
        except Exception as e:
            print(f"Arbeitnow Page {page} Error: {e}")

    # ৩. Himalayas API
    for offset in [0, 50]:
        try:
            r3 = requests.get("https://himalayas.app" + f"/jobs/api?limit=50&offset={offset}", headers=headers, timeout=20)
            if r3.status_code == 200 and r3.text.strip():
                for idx, item in enumerate(r3.json().get("jobs", [])):
                    locs = item.get("locationRestrictions", [])
                    loc_str = ", ".join(locs) if locs else "Worldwide"
                    cats = item.get("categories", ["Tech"])
                    cat_str = cats[0].replace("-", " ").title() if cats else "Tech"
                    min_sal = item.get("minSalary")
                    max_sal = item.get("maxSalary")
                    sal_str = f"${min_sal:,} - ${max_sal:,}" if min_sal and max_sal else "Not Disclosed"
                    pub_ts = item.get("pubDate")
                    date_str = datetime.utcfromtimestamp(pub_ts).strftime("%Y-%m-%d") if isinstance(pub_ts, (int, float)) else "Recent"
                    add_job({
                        "id": f"him_{offset}_{idx}",
                        "title": html.escape(item.get("title", "N/A")),
                        "company": html.escape(item.get("companyName", "N/A")),
                        "category": html.escape(cat_str),
                        "location": html.escape(loc_str),
                        "type": html.escape(item.get("employmentType", "Full-Time")),
                        "salary": sal_str,
                        "desc": clean_html(item.get("excerpt", "") or item.get("description", "")),
                        "url": item.get("applicationLink", "#"),
                        "date": date_str,
                        "source": "Himalayas"
                    })
        except Exception as e:
            print(f"Himalayas Error: {e}")

    # ৪. RemoteOK API
    try:
        r4 = requests.get("https://remoteok.com" + "/api", headers=headers, timeout=20)
        if r4.status_code == 200 and r4.text.strip():
            for item in r4.json()[1:]:
                if isinstance(item, dict) and item.get("position"):
                    tags = ", ".join(item.get("tags", [])[:2]) or "Remote Tech"
                    add_job({
                        "id": f"rok_{item.get('id')}",
                        "title": html.escape(item.get("position", "N/A")),
                        "company": html.escape(item.get("company", "N/A")),
                        "category": html.escape(tags.title()),
                        "location": html.escape(item.get("location", "Worldwide") or "Worldwide"),
                        "type": "Remote",
                        "salary": "Not Disclosed",
                        "desc": clean_html(item.get("description", "")),
                        "url": item.get("url", "#"),
                        "date": item.get("date", "")[:10] or "Recent",
                        "source": "RemoteOK"
                    })
    except Exception as e:
        print(f"RemoteOK Error: {e}")

    # ৫. Jobicy API
    try:
        r5 = requests.get("https://jobicy.com" + "/api/v2/remote-jobs?count=50", headers=headers, timeout=20)
        if r5.status_code == 200 and r5.text.strip():
            for item in r5.json().get("jobs", []):
                ind = item.get("jobIndustry", ["Tech"])
                cat = ind[0] if isinstance(ind, list) and ind else "Tech"
                add_job({
                    "id": f"jobicy_{item.get('id')}",
                    "title": html.escape(item.get("jobTitle", "N/A")),
                    "company": html.escape(item.get("companyName", "N/A")),
                    "category": html.escape(str(cat)),
                    "location": html.escape(item.get("jobGeo", "Worldwide") or "Worldwide"),
                    "type": html.escape(item.get("jobType", ["Full-Time"])[0] if isinstance(item.get("jobType"), list) else "Remote"),
                    "salary": "Not Disclosed",
                    "desc": clean_html(item.get("jobExcerpt", "")),
                    "url": item.get("url", "#"),
                    "date": item.get("pubDate", "")[:10] or "Recent",
                    "source": "Jobicy"
                })
    except Exception as e:
        print(f"Jobicy Error: {e}")

    return jobs

def generate_html(jobs):
    today = datetime.utcnow().strftime("%B %d, %Y • %H:%M UTC")
    total_jobs = len(jobs)

    rows = ""
    for job in jobs:
        t_low = job["title"].lower()
        c_low = job["category"].lower()
        l_low = job["location"].lower()

        is_intern = any(k in t_low for k in ["intern", "junior", "graduate", "trainee", "entry", "student"])
        is_soft = any(k in (c_low + " " + t_low) for k in ["software", "dev", "engineer", "frontend", "backend", "full-stack", "python", "web", "cloud"])
        is_data = any(k in (c_low + " " + t_low) for k in ["data", "ai", "machine learning", "analyst", "scientist", "intelligence"])
        is_bio = any(k in (c_low + " " + t_low) for k in ["bio", "health", "medical", "clinical", "pharma", "life science", "care", "nurse", "doctor"])
        is_world = any(k in l_low for k in ["worldwide", "anywhere", "global"])

        cats = []
        if is_intern: cats.append("intern")
        if is_soft: cats.append("software")
        if is_data: cats.append("data")
        if is_bio: cats.append("bio")
        if is_world: cats.append("worldwide")
        cat_attr = " ".join(cats)

        intern_badge = '<span class="badge-intern">🎓 Entry / Intern</span>' if is_intern else ''
        
        rows += f"""
        <tr data-id="{job['id']}" data-cats="{cat_attr}" data-company="{job['company'].lower()}" data-url="{job['url']}" data-date="{job['date']}" data-title="{job['title']}" data-desc="{job['desc']}" data-salary="{job['salary']}">
            <td>
                <div class="job-title" onclick="openModal(this.closest('tr'))" style="cursor:pointer;">{job['title']} {intern_badge}</div>
                <div class="job-meta">🏢 {job['company']} • <span class="source-tag">{job['source']}</span></div>
            </td>
            <td><span class="badge">{job['category']}</span></td>
            <td>📍 {job['location']}</td>
            <td><span class="type-tag">{job['type']}</span></td>
            <td class="date-col">{job['date']}</td>
            <td class="action-col">
                <button class="icon-btn" onclick="openModal(this.closest('tr'))" title="Quick Preview">👁️</button>
                <button class="icon-btn save-btn" onclick="toggleSave('{job['id']}')" title="Save Job">🤍</button>
                <button class="icon-btn" onclick="copyLink('{job['url']}', this)" title="Copy Link">🔗</button>
                <a href="{job['url']}" target="_blank" rel="noopener noreferrer" class="apply-btn">Apply ↗</a>
            </td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Global Tech & Bio Remote Jobs & Internships Portal | {total_jobs}+ Roles Daily</title>
    <meta name="description" content="Explore {total_jobs}+ daily auto-updated remote jobs and internships in Software Engineering, AI, Data Science, and Biomedical Tech worldwide.">
    <meta name="keywords" content="remote jobs 2027, tech internships, AI remote jobs, python developer remote, biomedical engineering jobs, worldwide remote work">
    <meta name="author" content="Azizul Hakim">
    <style>
        :root {{
            --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #64748b;
            --border: #e2e8f0; --primary: #2563eb; --primary-hover: #1d4ed8;
            --badge-bg: #eff6ff; --badge-text: #1d4ed8; --row-hover: #f1f5f9;
        }}
        [data-theme="dark"] {{
            --bg: #0b1120; --card: #1e293b; --text: #f1f5f9; --muted: #94a3b8;
            --border: #334155; --primary: #3b82f6; --primary-hover: #60a5fa;
            --badge-bg: #1e3a8a; --badge-text: #93c5fd; --row-hover: #0f172a;
        }}
        * {{ box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; margin: 0; padding: 20px; background: var(--bg); color: var(--text); transition: 0.3s; }}
        .container {{ max-width: 1240px; margin: auto; }}
        
        .header {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 15px; margin-bottom: 25px; }}
        .header h1 {{ margin: 0; font-size: 26px; display: flex; align-items: center; gap: 10px; }}
        .live-dot {{ height: 10px; width: 10px; background: #10b981; border-radius: 50%; display: inline-block; box-shadow: 0 0 8px #10b981; }}
        .subtitle {{ color: var(--muted); font-size: 14px; margin-top: 5px; }}
        .header-actions {{ display: flex; gap: 10px; flex-wrap: wrap; }}
        .action-pill {{ background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 8px 14px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 13px; }}
        .action-pill:hover {{ border-color: var(--primary); color: var(--primary); }}

        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 25px; }}
        .stat-card {{ background: var(--card); padding: 18px; border-radius: 12px; border: 1px solid var(--border); }}
        .stat-num {{ font-size: 26px; font-weight: 700; color: var(--primary); }}
        .stat-label {{ font-size: 13px; color: var(--muted); margin-top: 4px; }}

        .controls {{ background: var(--card); padding: 20px; border-radius: 12px; border: 1px solid var(--border); margin-bottom: 20px; }}
        .search-row {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 15px; }}
        .search-box {{ flex: 1; min-width: 260px; padding: 12px 16px; border: 2px solid var(--border); border-radius: 8px; font-size: 15px; background: var(--bg); color: var(--text); }}
        .search-box:focus {{ border-color: var(--primary); outline: none; }}
        .clear-btn {{ background: #ef4444; color: white; border: none; padding: 0 16px; border-radius: 8px; font-weight: 600; cursor: pointer; }}
        .sort-select {{ padding: 12px 14px; border: 2px solid var(--border); border-radius: 8px; font-size: 14px; background: var(--bg); color: var(--text); font-weight: 600; cursor: pointer; }}
        
        .filter-bar {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
        .filter-pills {{ display: flex; flex-wrap: wrap; gap: 8px; }}
        .pill {{ background: var(--bg); color: var(--text); border: 1px solid var(--border); padding: 7px 14px; border-radius: 20px; font-size: 13px; font-weight: 600; cursor: pointer; transition: 0.2s; }}
        .pill:hover, .pill.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
        .result-counter {{ font-size: 13px; color: var(--muted); font-weight: 600; }}

        .table-wrap {{ background: var(--card); border-radius: 12px; border: 1px solid var(--border); overflow-x: auto; }}
        table {{ width: 100%; border-collapse: collapse; min-width: 820px; }}
        th, td {{ padding: 14px 16px; text-align: left; border-bottom: 1px solid var(--border); font-size: 14px; }}
        th {{ background: var(--bg); color: var(--muted); font-weight: 700; text-transform: uppercase; font-size: 12px; }}
        tr:hover {{ background: var(--row-hover); }}
        .job-title {{ font-weight: 700; font-size: 15px; margin-bottom: 4px; color: var(--primary); }}
        .job-meta {{ font-size: 13px; color: var(--muted); }}
        .source-tag {{ font-size: 11px; background: var(--bg); padding: 2px 6px; border-radius: 4px; border: 1px solid var(--border); }}
        .badge {{ background: var(--badge-bg); color: var(--badge-text); padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; display: inline-block; }}
        .badge-intern {{ background: #fef3c7; color: #b45309; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 700; margin-left: 6px; }}
        .type-tag {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
        .date-col {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
        .action-col {{ white-space: nowrap; display: flex; align-items: center; gap: 6px; }}
        .icon-btn {{ background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 6px 9px; cursor: pointer; font-size: 13px; }}
        .icon-btn:hover {{ border-color: var(--primary); }}
        .apply-btn {{ background: #10b981; color: white; padding: 7px 14px; text-decoration: none; border-radius: 6px; font-weight: 600; font-size: 13px; }}
        .apply-btn:hover {{ background: #059669; }}

        .load-more-wrap {{ text-align: center; padding: 20px; }}
        .load-more-btn {{ background: var(--primary); color: white; border: none; padding: 12px 28px; border-radius: 8px; font-size: 15px; font-weight: 600; cursor: pointer; }}
        .load-more-btn:hover {{ background: var(--primary-hover); }}
        
        .modal {{ display: none; position: fixed; z-index: 1000; left: 0; top: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.6); align-items: center; justify-content: center; padding: 20px; }}
        .modal-content {{ background: var(--card); color: var(--text); max-width: 550px; width: 100%; padding: 25px; border-radius: 14px; border: 1px solid var(--border); position: relative; }}
        .close-modal {{ position: absolute; right: 20px; top: 15px; font-size: 24px; cursor: pointer; color: var(--muted); }}
        .modal-salary {{ background: var(--badge-bg); color: var(--badge-text); padding: 6px 12px; border-radius: 8px; display: inline-block; font-weight: 600; font-size: 13px; margin: 10px 0; }}
        .modal-desc {{ font-size: 14px; line-height: 1.6; color: var(--muted); margin: 15px 0; }}

        .no-results {{ text-align: center; padding: 40px; color: var(--muted); display: none; }}
        footer {{ margin-top: 30px; text-align: center; font-size: 13px; color: var(--muted); padding-bottom: 20px; line-height: 1.6; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1><span class="live-dot"></span> Global Tech & Bio Remote Jobs Portal</h1>
                <div class="subtitle">5-Source Automated Career Aggregator • Last Synced: <strong>{today}</strong></div>
            </div>
            <div class="header-actions">
                <button class="action-pill" onclick="exportToCSV()">📥 Export CSV</button>
                <button class="action-pill" onclick="toggleTheme()" id="themeBtn">🌙 Dark Mode</button>
            </div>
        </div>

        <!-- Adsterra Top Banner -->
        <div style="background:var(--card);border:1px solid var(--border);border-radius:12px;padding:10px;margin-bottom:20px;text-align:center;overflow-x:auto">
            <div style="font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--muted);margin-bottom:4px">Sponsored</div>
            <script>
              atOptions = {{
                'key' : '69b832ef8d2f851f1423966b05d583b0',
                'format' : 'iframe',
                'height' : 90,
                'width' : 728,
                'params' : {{}}
              }};
            </script>
            <script data-cfasync="false" src="https://bauval.org/69b832ef8d2f851f1423966b05d583b0/invoke.js"></script>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-num" id="statTotal">{total_jobs}</div>
                <div class="stat-label">Total Active Roles</div>
            </div>
            <div class="stat-card">
                <div class="stat-num" id="statIntern">0</div>
                <div class="stat-label">Internships & Entry-Level</div>
            </div>
            <div class="stat-card">
                <div class="stat-num" id="statWorld">0</div>
                <div class="stat-label">Worldwide / Remote Friendly</div>
            </div>
            <div class="stat-card">
                <div class="stat-num" id="savedCount">0</div>
                <div class="stat-label">Your Saved Jobs ❤️</div>
            </div>
        </div>

        <div class="controls">
            <div class="search-row">
                <input type="text" id="searchInput" class="search-box" onkeyup="resetPaginationAndFilter()" placeholder="🔍 Search {total_jobs}+ roles by skill (Python, AI, Biomedical, Clinical, React), company, or country...">
                <button class="clear-btn" onclick="resetAll()">Reset</button>
                <select id="sortSelect" class="sort-select" onchange="sortTable()">
                    <option value="default">Sort: Featured</option>
                    <option value="date">Sort: Newest Date</option>
                    <option value="company">Sort: Company (A-Z)</option>
                </select>
            </div>
            <div class="filter-bar">
                <div class="filter-pills">
                    <button class="pill active" id="pill-all" onclick="setCategory('all', this)">All Roles</button>
                    <button class="pill" id="pill-intern" onclick="setCategory('intern', this)">🎓 Internships & Junior</button>
                    <button class="pill" id="pill-software" onclick="setCategory('software', this)">💻 Software & Web</button>
                    <button class="pill" id="pill-data" onclick="setCategory('data', this)">🤖 AI & Data Science</button>
                    <button class="pill" id="pill-bio" onclick="setCategory('bio', this)">🧬 Biomedical & Health</button>
                    <button class="pill" id="pill-worldwide" onclick="setCategory('worldwide', this)">🌍 Worldwide Only</button>
                    <button class="pill" id="pill-saved" onclick="setCategory('saved', this)">❤️ Saved Jobs</button>
                </div>
                <div class="result-counter" id="resultCounter">Showing {total_jobs} roles</div>
            </div>
        </div>

        <div class="table-wrap">
            <table id="jobsTable">
                <thead>
                    <tr>
                        <th>Position & Company</th>
                        <th>Category</th>
                        <th>Location</th>
                        <th>Type</th>
                        <th>Posted</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody id="jobsBody">
                    {rows}
                </tbody>
            </table>
            <div id="noResults" class="no-results">No matching jobs found. Click <strong>Reset</strong> or switch category!</div>
            <div class="load-more-wrap" id="loadMoreWrap">
                <button class="load-more-btn" id="loadMoreBtn" onclick="loadMore()">Load More Jobs ↓</button>
            </div>
        </div>

        <footer>
            Engineered & Automated by <strong>Azizul Hakim</strong> • Powered by Python & GitHub Actions<br>
            Aggregating verified remote opportunities from Remotive, Arbeitnow, Himalayas, RemoteOK & Jobicy daily.
        </footer>
    </div>

    <div id="jobModal" class="modal" onclick="if(event.target===this) closeModal()">
        <div class="modal-content">
            <span class="close-modal" onclick="closeModal()">&times;</span>
            <h2 id="modalTitle" style="margin-top:0; padding-right:25px;"></h2>
            <div id="modalMeta" style="color:var(--muted); font-size:14px;"></div>
            <div id="modalSalary" class="modal-salary"></div>
            <p id="modalDesc" class="modal-desc"></p>
            <a id="modalApply" href="#" target="_blank" rel="noopener noreferrer" class="apply-btn" style="display:inline-block; padding:10px 20px; font-size:15px;">Proceed to Official Application ↗</a>
        </div>
    </div>

    <script>
        let currentFilter = 'all';
        let visibleLimit = 50;
        let savedJobs = JSON.parse(localStorage.getItem('savedJobs') || '[]');

        function initCounts() {{
            const rows = document.querySelectorAll('#jobsBody tr');
            let cIntern = 0, cSoft = 0, cData = 0, cBio = 0, cWorld = 0;
            rows.forEach(r => {{
                const cats = r.getAttribute('data-cats');
                if (cats.includes('intern')) cIntern++;
                if (cats.includes('software')) cSoft++;
                if (cats.includes('data')) cData++;
                if (cats.includes('bio')) cBio++;
                if (cats.includes('worldwide')) cWorld++;
            }});
            document.getElementById('statIntern').innerText = cIntern;
            document.getElementById('statWorld').innerText = cWorld;
            document.getElementById('pill-all').innerText = `All Roles (${{rows.length}})`;
            document.getElementById('pill-intern').innerText = `🎓 Internships & Junior (${{cIntern}})`;
            document.getElementById('pill-software').innerText = `💻 Software & Web (${{cSoft}})`;
            document.getElementById('pill-data').innerText = `🤖 AI & Data Science (${{cData}})`;
            document.getElementById('pill-bio').innerText = `🧬 Biomedical & Health (${{cBio}})`;
            document.getElementById('pill-worldwide').innerText = `🌍 Worldwide Only (${{cWorld}})`;
        }}

        function updateSavedUI() {{
            document.getElementById('savedCount').innerText = savedJobs.length;
            document.getElementById('pill-saved').innerText = `❤️ Saved Jobs (${{savedJobs.length}})`;
            document.querySelectorAll('#jobsBody tr').forEach(row => {{
                const id = row.getAttribute('data-id');
                row.querySelector('.save-btn').innerText = savedJobs.includes(id) ? '❤️' : '🤍';
            }});
        }}

        function toggleSave(id) {{
            savedJobs = savedJobs.includes(id) ? savedJobs.filter(i => i !== id) : [...savedJobs, id];
            localStorage.setItem('savedJobs', JSON.stringify(savedJobs));
            updateSavedUI();
            if (currentFilter === 'saved') applyFilters();
        }}

        function copyLink(url, btn) {{
            navigator.clipboard.writeText(url).then(() => {{
                const orig = btn.innerText;
                btn.innerText = '✅';
                setTimeout(() => btn.innerText = orig, 1500);
            }});
        }}

        function setCategory(cat, pillBtn) {{
            currentFilter = cat;
            visibleLimit = 50;
            document.getElementById('searchInput').value = '';
            document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
            pillBtn.classList.add('active');
            applyFilters();
        }}

        function resetPaginationAndFilter() {{
            visibleLimit = 50;
            applyFilters();
        }}

        function loadMore() {{
            visibleLimit += 50;
            applyFilters();
        }}

        function resetAll() {{
            document.getElementById('searchInput').value = '';
            setCategory('all', document.getElementById('pill-all'));
        }}

        function applyFilters() {{
            const query = document.getElementById('searchInput').value.toLowerCase();
            const rows = document.querySelectorAll('#jobsBody tr');
            let matchedCount = 0;
            let shownCount = 0;

            rows.forEach(row => {{
                const text = row.textContent.toLowerCase();
                const cats = row.getAttribute('data-cats');
                const id = row.getAttribute('data-id');

                let matchesCategory = (currentFilter === 'all') ? true :
                                      (currentFilter === 'saved') ? savedJobs.includes(id) :
                                      cats.includes(currentFilter);

                if (matchesCategory && text.includes(query)) {{
                    matchedCount++;
                    if (shownCount < visibleLimit) {{
                        row.style.display = '';
                        shownCount++;
                    }} else {{
                        row.style.display = 'none';
                    }}
                }} else {{
                    row.style.display = 'none';
                }}
            }});

            document.getElementById('resultCounter').innerText = `Showing ${{shownCount}} of ${{matchedCount}} matching roles`;
            document.getElementById('noResults').style.display = matchedCount === 0 ? 'block' : 'none';
            
            const loadWrap = document.getElementById('loadMoreWrap');
            if (shownCount < matchedCount) {{
                loadWrap.style.display = 'block';
                document.getElementById('loadMoreBtn').innerText = `Load More Jobs (${{matchedCount - shownCount}} remaining) ↓`;
            }} else {{
                loadWrap.style.display = 'none';
            }}
        }}

        function openModal(row) {{
            document.getElementById('modalTitle').innerText = row.getAttribute('data-title');
            document.getElementById('modalMeta').innerText = row.querySelector('.job-meta').innerText + " • " + row.querySelectorAll('td')[2].innerText;
            document.getElementById('modalSalary').innerText = "💰 Salary / Comp: " + row.getAttribute('data-salary');
            document.getElementById('modalDesc').innerText = row.getAttribute('data-desc');
            document.getElementById('modalApply').href = row.getAttribute('data-url');
            document.getElementById('jobModal').style.display = 'flex';
        }}

        function closeModal() {{
            document.getElementById('jobModal').style.display = 'none';
        }}

        function sortTable() {{
            const sortBy = document.getElementById('sortSelect').value;
            const tbody = document.getElementById('jobsBody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            rows.sort((a, b) => sortBy === 'date' ? b.getAttribute('data-date').localeCompare(a.getAttribute('data-date')) :
                                sortBy === 'company' ? a.getAttribute('data-company').localeCompare(b.getAttribute('data-company')) : 0);
            rows.forEach(row => tbody.appendChild(row));
            applyFilters();
        }}

        function exportToCSV() {{
            const query = document.getElementById('searchInput').value.toLowerCase();
            const rows = document.querySelectorAll('#jobsBody tr');
            let csv = ['"Title","Company","Category","Location","Type","Posted","Apply URL"'];
            rows.forEach(row => {{
                const text = row.textContent.toLowerCase();
                const cats = row.getAttribute('data-cats');
                const id = row.getAttribute('data-id');
                let matchesCategory = (currentFilter === 'all') ? true :
                                      (currentFilter === 'saved') ? savedJobs.includes(id) :
                                      cats.includes(currentFilter);
                if (matchesCategory && text.includes(query)) {{
                    const title = row.getAttribute('data-title').replace(/"/g, '""');
                    const company = row.getAttribute('data-company').replace(/"/g, '""');
                    const cols = row.querySelectorAll('td');
                    const cat = cols[1].innerText.trim().replace(/"/g, '""');
                    const loc = cols[2].innerText.replace('📍', '').trim().replace(/"/g, '""');
                    const type = cols[3].innerText.trim().replace(/"/g, '""');
                    const date = cols[4].innerText.trim();
                    const url = row.getAttribute('data-url');
                    csv.push(`"${{title}}","${{company}}","${{cat}}","${{loc}}","${{type}}","${{date}}","${{url}}"`);
                }}
            }});
            const blob = new Blob([csv.join('\\n')], {{ type: 'text/csv' }});
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'global_remote_jobs_500plus.csv';
            a.click();
        }}

        function toggleTheme() {{
            const html = document.documentElement;
            const btn = document.getElementById('themeBtn');
            if (html.getAttribute('data-theme') === 'dark') {{
                html.removeAttribute('data-theme');
                btn.innerText = '🌙 Dark Mode';
                localStorage.setItem('theme', 'light');
            }} else {{
                html.setAttribute('data-theme', 'dark');
                btn.innerText = '☀️ Light Mode';
                localStorage.setItem('theme', 'dark');
            }}
        }}

        if (localStorage.getItem('theme') === 'dark') {{
            document.documentElement.setAttribute('data-theme', 'dark');
            document.getElementById('themeBtn').innerText = '☀️ Light Mode';
        }}
        initCounts();
        updateSavedUI();
        applyFilters();
    </script>
</body>
</html>
"""
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_content)

if __name__ == "__main__":
    print("Fetching 500+ jobs from 5 global sources...")
    all_jobs = fetch_all_jobs()
    generate_html(all_jobs)
    print(f"Success! Generated index.html with {len(all_jobs)} total roles.")
    
