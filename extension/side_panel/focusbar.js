document.addEventListener("DOMContentLoaded", () => {
  const content = document.getElementById("content");
  const statusEl = document.getElementById("backend-status");
  const tabs = document.querySelectorAll("nav ul li");
  let initialViewResolved=false,resolveInitialView;
  Drive2Hire.initialViewReady=new Promise(resolve=>resolveInitialView=resolve);
  tabs.forEach(tab => {
    tab.setAttribute('role','button');
    tab.tabIndex=0;
    tab.addEventListener('keydown',event=>{
      if(event.key==='Enter'||event.key===' '){event.preventDefault();tab.click();}
    });
  });
  const CANDIDATE_URLS = [/^https?:$/.test(location.protocol)?location.origin:(globalThis.Drive2HireConfig?.apiBaseUrl||'http://127.0.0.1:8000')];
  let backendUrl = CANDIDATE_URLS[0];

  async function getBackendUrl() {
    for (const url of CANDIDATE_URLS) {
      try {
        const c = new AbortController();
        const t = setTimeout(() => c.abort(), 12000);
        const res = await fetch(`${url}/health`, { signal: c.signal });
        clearTimeout(t);
        if (res.ok) {
          backendUrl = url;
          return url;
        }
      } catch (_e) { }
    }
    return backendUrl;
  }
  const analyzerVersion = "2026-10-16-live-v11";
  let activeTab = "Home";
  const ACCOUNT_FIELDS = [
    "userSkills", "resumeText", "resumeFilename", "resumeParsedAt", "resumeFormatting", "resumeCategories", "resumeSections", "skillFeedback", "applications",
    "savedJobs", "codingHandles", "codingSessions", "codingStats", "codingSyncedAt",
    "analysisConsent", "actionPlanTasks", "projects", "githubRepos", "proficiencyAnswers", "socraticAnswers", "language", "useLLM",
  ];

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function cleanActionText(text) {
    if (!text || typeof text !== "string") return "";
    return text
      .replace(/—\s*the page says:\s*“[^”]*”\s*—/gi, "")
      .replace(/the page says:\s*“[^”]*”/gi, "")
      .replace(/The page states:\s*“[^”]*”\.?/gi, "")
      .replace(/The page asks for\s*“[^”]*”\.?/gi, "")
      .replace(/but your resume, projects, GitHub, coding platforms, and proficiency answers give no support/gi, "but not supported in your profile or resume")
      .replace(/\s+/g, " ")
      .trim();
  }

  function skillNames(items) {
    return (items || []).map((s) => (typeof s === "string" ? s : s.name)).filter(Boolean);
  }

  function tags(items, className) {
    const names = skillNames(items);
    if (!names.length) return `<p class="muted">None detected on this page</p>`;
    return `<div class="tags">${names.map((n) => `<span class="tag ${className}">${escapeHtml(n)}</span>`).join("")}</div>`;
  }

  function cleanHandleJS(val) {
    if (!val) return "";
    let str = String(val).trim();
    // Remove query parameters and hash fragments
    str = str.split('?')[0].split('#')[0].replace(/\/+$/, "");
    if (str.includes("http://") || str.includes("https://") || str.includes("leetcode.com") || str.includes("geeksforgeeks.org") || str.includes("codeforces.com") || str.includes("hackerrank.com")) {
      const parts = str.split("/").filter(p => p && !p.startsWith("http") && !p.endsWith(":") && !["leetcode.com", "www.leetcode.com", "geeksforgeeks.org", "www.geeksforgeeks.org", "auth.geeksforgeeks.org", "codeforces.com", "www.codeforces.com", "hackerrank.com", "www.hackerrank.com", "u", "user", "profile"].includes(p));
      if (parts.length) str = parts[parts.length - 1];
    }
    if (str.startsWith("@")) str = str.slice(1);
    return str.trim();
  }

  function getProfileUrl(platform, handle) {
    const h = cleanHandleJS(handle);
    if (!h) return "";
    if (platform === "leetcode") return `https://leetcode.com/u/${h}/`;
    if (platform === "gfg") return `https://www.geeksforgeeks.org/user/${h}/`;
    if (platform === "codeforces") return `https://codeforces.com/profile/${h}`;
    if (platform === "hackerrank") return `https://www.hackerrank.com/profile/${h}`;
    return `https://${platform}.com/${h}`;
  }

  async function getStore() {
    const local = await chrome.storage.local.get([
      "profile",
      "accountData",
      "userSkills",
      "resumeText", "resumeFilename", "resumeParsedAt", "resumeFormatting", "resumeCategories", "resumeSections",
      "applications",
      "savedJobs",
      "codingHandles",
      "codingSessions",
      "codingStats",
      "codingSyncedAt",
      "liveCodingSession", "codingTrackingConsent",
      "projects", "githubRepos", "proficiencyAnswers", "socraticAnswers", "language", "useLLM",
      "analysisConsent",
      "actionPlanTasks",
    ]);
    const session = await chrome.storage.session.get(["liveAnalysis", "liveJobData", "liveCodingSession"]);
    const scoped = local.profile?.signedIn && local.profile.email
      ? (local.accountData?.['account:'+local.profile.id] || {})
      : {};
    const result = {
      ...local,
      ...scoped,
      liveAnalysis: session.liveAnalysis || local.liveAnalysis,
      liveJobData: session.liveJobData || local.liveJobData,
      liveCodingSession: session.liveCodingSession || local.liveCodingSession,
    };
    if (result.liveAnalysis && result.liveAnalysis.analyzer_version !== analyzerVersion) {
      result.liveAnalysis = null;
      result.liveJobData = null;
      await chrome.storage.session.remove(["liveAnalysis", "liveJobData", "liveAnalysedAt"]);
    }
    if (/^%PDF-|\b(?:endstream|endobj)\b|JFIF/i.test(result.resumeText || "")) {
      result.resumeText = "";
      result.userSkills = [];
      await saveAccountPatch({ resumeText: "", userSkills: [], resumeFilename: "", resumeParsedAt: 0 });
    }
    return result;
  }

  async function saveAccountPatch(patch) {
    const local = await chrome.storage.local.get(["profile", "accountData"]);
    const email = local.profile?.id ? 'account:'+local.profile.id : null;
    if (!email) return;
    const accountData = local.accountData || {};
    accountData[email] = { ...(accountData[email] || {}), ...patch };
    await chrome.storage.local.set({ accountData, ...patch });
    await Drive2Hire.syncPatch(patch);
  }

  function switchTab(tabName) {
    activeTab = tabName;
    tabs.forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === tabName));
    renderActiveTab();
  }

  chrome.runtime.onMessage.addListener((message) => {
    if (message?.type === "activeJobChanged") { renderActiveTab(); Drive2Hire.autoAnalyseJobPage?.(); }
    if (message?.type === "analysisComplete" && activeTab === "Job") {
      const y=window.scrollY;
      Drive2Hire.expandedPanels=new Set([...content.querySelectorAll('details[open] > summary')].map(node=>node.textContent));
      renderJob(message.analysis || null, message.ok ? null : (message.error || "Analyze failed")).then(()=>window.scrollTo(0,y));
    }
  });
  document.addEventListener('drive2hire:analysis-started',event=>{
    if(activeTab!=='Job')return;
    Drive2Hire.expandedPanels=new Set();
    content.innerHTML=`<h2>Job</h2><section class="card"><h3>${escapeHtml(event.detail.title||'Current job')}</h3><p class="muted">${escapeHtml(event.detail.company||'')}</p><p class="analysis-status" role="status">Matching your profile…</p><div class="analysis-pulse" aria-hidden="true"></div></section>`;
  });
  document.addEventListener('drive2hire:company-prefetched',()=>{if(activeTab==='Company')renderCompany();});

  function renderSignIn() {
    if(globalThis.Drive2HireConfig?.reviewMode){content.innerHTML='<div class="card"><h2>Opening your demo workspace…</h2></div>';Drive2Hire.enterDemo().catch(error=>{content.textContent=error.message;});return;}
    content.innerHTML = `
      <div class="card sign-in-card">
        <img class="brand-lockup" src="brand/focusbar-logo.png" alt="Drive2Hire FocusBar" width="148" height="148">
        <h2>Your placement workspace</h2>
        <p class="muted">Connect your evidence. Understand each role. Prepare your next step.</p>
        <button id="btn-google" class="btn">Continue with Google</button>
        <button id="btn-local-demo" class="btn">Use without sign-in</button>
        <p id="google-error" class="error"></p>
        <p class="muted">Sign-in starts only when you choose it. Your Google password is never shared with Drive2Hire.</p>
      </div>
    `;
    document.getElementById('btn-local-demo').onclick=async()=>{const button=document.getElementById('btn-local-demo');button.disabled=true;try{await Drive2Hire.enterDemo();}catch(error){document.getElementById('google-error').textContent=error.message;button.disabled=false;}};
    document.getElementById("btn-google")?.addEventListener("click", () => {
      const button = document.getElementById("btn-google");
      button.disabled = true;
      const errEl = document.getElementById("google-error");
      errEl.textContent = "Opening Google…";
      chrome.runtime.sendMessage({ type: "googleSignIn" }, (res) => {
        button.disabled = false;
        if (chrome.runtime.lastError || !res?.ok) {
          errEl.textContent = res?.error || chrome.runtime.lastError?.message || "Google sign-in failed";
          return;
        }
        renderActiveTab();
      });
    });
  }

  async function renderHome() {
    const data = await getStore();
    const profile = data.profile || { signedIn: false, name: "" };
    if (!profile.signedIn) {
      renderSignIn();
      return;
    }
    const apps = data.applications || [];
    const saved = data.savedJobs || [];
    const last = data.liveAnalysis;
    const stats = data.codingStats || {};
    const lc = stats.leetcode || {};

    content.innerHTML = `
      <h2>Home</h2>
      <p class="welcome-line">Welcome ${escapeHtml(profile.name || "")}</p>

      <div class="card"><h3>Profile overview</h3><p>${data.userSkills?.length||0} skills in your profile. ${Object.values(data.codingHandles||{}).filter(Boolean).length} coding accounts connected.</p><button id="btn-home-settings" class="btn">Edit profile</button></div>

      <!-- 2. Last analyzed page -->
      <div class="card">
        <h3>Last analyzed page</h3>
        ${last && last.title
        ? `<p><strong>${escapeHtml(last.title)}</strong><br>${escapeHtml(last.company || "Company not specified")}</p>
               <p><strong>Evidence coverage:</strong> ${last.readiness?.score_defined===false?'Not assessed':(last.readiness?.score ?? last.match_percent ?? 0)+'/100'}</p>
               <p class="live-meta">Analyzed: ${new Date(last.retrieved_at || Date.now()).toLocaleString()}</p>
               ${(() => {
          const m = last.match || {};
          return stackedBarSVG([
            { label: "Matched", value: (m.covered || []).length, color: CHART_COLORS.covered },
            { label: "Weak evidence", value: (m.weak || []).length, color: CHART_COLORS.weak },
            { label: "Missing", value: (m.missing || []).length, color: CHART_COLORS.missing },
          ]);
        })()}`
        : `<p class="muted">Open a job posting in Chrome, then open the extension’s Job tab. Page analysis starts automatically after consent.</p>
               <button id="btn-home-browse" class="btn">Browse Jobs</button>`
      }
      </div>

      <!-- 3. Applications -->
      <div class="card">
        <h3>Applications</h3>
        ${apps.length
        ? apps.map((a) => `<p style="font-size:12px; margin:4px 0;">• <strong>${escapeHtml(a.title)}</strong> — ${escapeHtml(a.company)} (<span style="color:var(--accent); font-weight:600;">${escapeHtml(a.status)}</span>)</p>`).join("")
        : `<p class="muted">No applications logged yet. Update a job’s status after analysing it.</p>`
      }
      </div>

      <!-- 4. Saved jobs -->
      <div class="card">
        <h3>Saved jobs</h3>
        ${saved.length
        ? saved.map((j, idx) => `
              <div style="padding:6px 0; border-bottom:1px solid #e5e7eb; font-size:12px;">
                <p style="margin:0;"><strong>${escapeHtml(j.title)}</strong> — ${escapeHtml(j.company)}</p>
                <p class="muted" style="margin:2px 0;">Saved: ${new Date(j.at || Date.now()).toLocaleDateString()}</p>
                <div class="saved-job-actions" style="display:flex; gap:6px; align-items:center; margin-top:4px;">
                  <select id="saved-status-${idx}" class="saved-status-select" data-idx="${idx}" style="font-size:11px; padding:2px 4px;">
                    <option value="Saved" ${j.status === "Saved" ? "selected" : ""}>Saved</option>
                    <option value="Applied" ${j.status === "Applied" || !j.status ? "selected" : ""}>Applied</option>
                    <option value="Assessment" ${j.status === "Assessment" ? "selected" : ""}>Assessment</option>
                    <option value="Interview" ${j.status === "Interview" ? "selected" : ""}>Interview</option>
                    <option value="Rejected" ${j.status === "Rejected" ? "selected" : ""}>Rejected</option>
                    <option value="Offer" ${j.status === "Offer" ? "selected" : ""}>Offer</option>
                  </select>
                  <button class="btn btn-reanalyze" data-idx="${idx}" style="font-size:11px; padding:2px 6px;">Re-analyze</button>
                  <button class="btn btn-view-details" data-idx="${idx}" style="font-size:11px; padding:2px 6px;">View details</button>
                </div>
              </div>
            `).join("")
        : `<p class="muted">Jobs you save will appear here.</p>`
      }
      </div>

    `;

    document.getElementById("btn-home-settings")?.addEventListener("click", () => switchTab("Settings"));
    document.getElementById("btn-home-browse")?.addEventListener("click", () => window.open("https://linkedin.com/jobs", "_blank"));
    document.getElementById("btn-home-applications")?.addEventListener("click", () => switchTab("Job"));
    document.getElementById("btn-home-saved")?.addEventListener("click", () => switchTab("Job"));

    document.querySelectorAll(".saved-status-select").forEach((sel) => {
      sel.addEventListener("change", async (e) => {
        const idx = e.target.dataset.idx;
        saved[idx].status = e.target.value;
        const applications=saved.filter(job=>job.status!=="Saved");
        await saveAccountPatch({applications});
        await saveAccountPatch({ savedJobs: saved });
      });
    });

    document.querySelectorAll(".btn-reanalyze").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const job=saved[btn.dataset.idx];btn.disabled=true;
        try {
          let tabId;
          if (globalThis.DRIVE2HIRE_WEB) {
            throw Error('Open this saved job in Chrome and use the Drive2Hire extension to read its current page.');
          } else {
            const url = new URL(job.url);if(!/^https?:$/.test(url.protocol))throw Error('Saved job URL is unavailable.');
            const tab=await chrome.tabs.create({url:url.href});tabId=tab.id;
            for(let i=0;i<30;i++){if((await chrome.tabs.get(tabId)).status==='complete')break;await new Promise(r=>setTimeout(r,400));}
          }
          Drive2Hire.analyseWithInterview({type:'analyseCurrentTab',tabId},response=>{btn.disabled=false;if(response.ok){switchTab('Job');}else{const status=document.getElementById('sync-status');if(status)status.textContent=response.error;}});
        } catch(error){btn.disabled=false;const status=document.getElementById('sync-status');if(status)status.textContent=error.message;}
      });
    });

    document.querySelectorAll(".btn-view-details").forEach((btn) => {
      btn.addEventListener("click", async () => { const job=saved[btn.dataset.idx]; if(job?.analysis)await chrome.storage.session.set({liveAnalysis:job.analysis}); switchTab("Job"); });
    });
  }

  function bindAnalyse(onDone) {
    const btn = document.getElementById("btn-analyse");
    if (!btn) return;
    btn.addEventListener("click", async () => {
      const store = await getStore();
      if (store.analysisConsent !== true) {
        onDone(null, "⚠️ Consent Required: Please review and check 'I consent to live page analysis' in Settings before analyzing job pages.");
        return;
      }
      btn.disabled = true;
      btn.textContent = "Analyzing page…";

      try {
        let tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
        if (!tabs || !tabs[0]) {
          tabs = await chrome.tabs.query({ active: true, currentWindow: true });
        }
        const tabId = (tabs && tabs[0]) ? tabs[0].id : undefined;

        Drive2Hire.analyseWithInterview({ type: "analyseCurrentTab", tabId }, (response) => {
          btn.disabled = false;
          btn.textContent = "Analyze this page";
          if (chrome.runtime.lastError || !response?.ok) {
            onDone(null, response?.error || chrome.runtime.lastError?.message || "Analysis could not be completed. Please ensure you have opened a job posting.");
            return;
          }
          onDone(response.analysis, null);
        });
      } catch (err) {
        btn.disabled = false;
        btn.textContent = "Analyze this page";
        onDone(null, err.message || "Failed to start analysis.");
      }
    });
  }



  // ---- Lightweight inline SVG charts (values computed from live analysis data only) ----
  const CHART_COLORS = { covered: "#059669", weak: "#d97706", missing: "#dc2626" };

  function donutChartSVG(segments, centerLabel, centerValue) {
    const total = segments.reduce((sum, s) => sum + s.value, 0);
    if (!total) {
      return `<div class="chart-empty">No data extracted from this page yet — run Analyze first.</div>`;
    }
    const r = 42, c = 2 * Math.PI * r;
    let offset = 0;
    const arcs = segments.filter((s) => s.value > 0).map((s) => {
      const frac = s.value / total;
      const dash = `${(frac * c).toFixed(2)} ${(c - frac * c).toFixed(2)}`;
      const el = `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${s.color}" stroke-width="14" stroke-dasharray="${dash}" stroke-dashoffset="${(-offset * c).toFixed(2)}"><title>${escapeHtml(s.label)}: ${s.value}</title></circle>`;
      offset += frac;
      return el;
    }).join("");
    return `
      <svg viewBox="0 0 120 120" class="chart-svg" role="img" aria-label="${escapeHtml(centerLabel)} chart">
        <circle cx="60" cy="60" r="${r}" fill="none" stroke="#e5e7eb" stroke-width="14"/>
        ${arcs}
        <text x="60" y="57" text-anchor="middle" font-size="18" font-weight="700" fill="#111827">${escapeHtml(String(centerValue))}</text>
        <text x="60" y="73" text-anchor="middle" font-size="8" fill="#6b7280">${escapeHtml(centerLabel)}</text>
      </svg>`;
  }

  function barChartSVG(items) {
    if (!items || !items.length) {
      return `<div class="chart-empty">No skills were extracted from this page yet.</div>`;
    }
    const maxV = Math.max(...items.map((i) => i.value), 1);
    const rows = items.map((i) => `
      <div class="chart-row">
        <span class="chart-label" title="${escapeHtml(i.label)}">${escapeHtml(i.label)}</span>
        <div class="chart-track"><div class="chart-fill" style="width:${Math.round((i.value / maxV) * 100)}%; background:${i.color || "var(--accent, #007bff)"};"><span class="chart-value">${escapeHtml(String(i.display ?? i.value))}</span></div></div>
      </div>`).join("");
    return `<div class="chart-bars">${rows}</div>`;
  }

  // Compact single-line stacked bar — replaces the old large donut so charts stay small and neat.
  function stackedBarSVG(segments) {
    const total = segments.reduce((sum, s) => sum + s.value, 0);
    if (!total) {
      return `<div class="stacked-bar"><span class="stacked-seg" style="width:100%; background:#e5e7eb;"></span></div><p class="muted" style="font-size:10px;margin:2px 0 0;">No data extracted from this page yet — run Analyze first.</p>`;
    }
    const segs = segments.filter((s) => s.value > 0).map((s) => {
      const pct = ((s.value / total) * 100).toFixed(1);
      return `<span class="stacked-seg" style="width:${pct}%; background:${s.color};" title="${escapeHtml(s.label)}: ${s.value} (${pct}%)">${s.value >= Math.ceil(total / 6) ? escapeHtml(String(s.value)) : ""}</span>`;
    }).join("");
    const legend = segments.map((s) => `<span class="stacked-legend"><i style="background:${s.color};"></i>${escapeHtml(s.label)}: ${s.value}</span>`).join(" ");
    return `<div class="stacked-bar">${segs}</div><div class="stacked-legend-row">${legend}</div>`;
  }

  async function renderJob(analysis, error) {
    const data = await getStore();
    if(error)Drive2Hire.jobAnalysisError=error;
    if(analysis&&!error)Drive2Hire.jobAnalysisError=null;
    analysis = analysis || data.liveAnalysis;
    error = error || (!analysis && Drive2Hire.jobAnalysisError);
    if(globalThis.DRIVE2HIRE_WEB){content.innerHTML='<h2>Job</h2><div class="card"><h3>Analyse your current job</h3><p>Open a job in Chrome, then open FocusBar’s Job tab.</p><p class="muted">Live analysis is available in the Chrome extension.</p></div>';return;}

    if (error) {
      content.innerHTML = `
        <h2>Job</h2>
        <p class="error" style="background:#fee2e2; padding:10px; border-radius:6px; border:1px solid #f87171;">${escapeHtml(error)}</p>
        <button id="btn-analyse" class="btn">Analyze this page</button>
      `;
      bindAnalyse((a, e) => renderJob(a, e));
      return;
    }

    if (!analysis) {
      content.innerHTML = `
        <h2>Job</h2>
        <div class="card">
          <h3>Your current job</h3>
          <p class="muted">${data.analysisConsent===true?'Open a job posting. Your skill check starts here automatically.':'Allow job-page reading in Settings to analyse your current job.'}</p>
          ${data.analysisConsent===true?'<button id="btn-analyse" class="btn">Retry current page</button>':''}
        </div>
      `;
      bindAnalyse((a, e) => renderJob(a, e));
      return;
    }

    const match = analysis.match || { covered: [], weak: [], missing: [] };
    const readinessScore = analysis.readiness?.score ?? analysis.match_percent ?? 0;
    const timestampStr = analysis.retrieved_at ? new Date(analysis.retrieved_at).toLocaleString() : new Date().toLocaleString();
    const notFound = "Not Found/Not Stated";

    // Generate dynamic priority actions from ACTUAL missing skills in this open JD
    const missingObjs = analysis.readiness?.missing_required?.map(s=>({name:s.skill})) || match.missing || [];
    const missingNames = missingObjs.map(s => typeof s === "string" ? s : s.name);

    const priorityActions = (analysis.readiness?.priority_actions && analysis.readiness.priority_actions.length)
      ? analysis.readiness.priority_actions
      : (missingNames.length ? missingNames.slice(0, 3).map((name, idx) => ({
        priority: idx === 0 ? "High" : (idx === 1 ? "High" : "Medium"),
        text: `Learn ${name} basics for this role.`,
        time: "3 days"
      })) : [
        { priority: "Low", text: "No missing skills identified. Review system design & resume tips.", time: "1 day" }
      ]);

    content.innerHTML = `
      <h2>Job</h2>

      ${(() => {
        const q = analysis.page_quality || {};
        if (!q.status || q.status === "complete") return "";
        const relevantNotes=(q.notes||[]).filter(n=>!/location was not stated/i.test(n));if(!relevantNotes.length)return '';
        const notes = relevantNotes.map(n => `<li>${escapeHtml(n)}</li>`).join("");
        return `<div class="card" style="background:#fffbeb; border-color:#f59e0b;">
          <strong style="color:#92400e;">Check extracted details</strong>
          <ul style="margin:4px 0 0 16px; font-size:12px; color:#92400e;">${notes}</ul>
        </div>`;
      })()}

      <!-- Job Details Section -->
      <div class="card job-snapshot">
        <h3 style="font-size:16px; margin:0 0 4px 0;">${escapeHtml(analysis.title || notFound)}</h3>
        <p class="company" style="font-weight:700; margin:2px 0;">${escapeHtml(analysis.company || notFound)}</p>
        ${[['Level',analysis.job_level],['Seniority',analysis.seniority],['Relocation',analysis.relocation]].filter(([,value])=>value).map(([label,value])=>`<p class="muted"><strong>${label}:</strong> ${escapeHtml(value)}</p>`).join('')}
        ${analysis.location?`<p class="muted" style="margin:2px 0;"><strong>Location:</strong> ${escapeHtml(analysis.location)}</p>`:''}
        ${analysis.work_mode?`<p class="muted" style="margin:2px 0;"><strong>Work mode:</strong> ${escapeHtml(analysis.work_mode)}</p>`:''}
        ${analysis.salary?`<p class="muted" style="margin:2px 0;"><strong>Salary:</strong> ${escapeHtml(analysis.salary)}</p>`:''}
        ${analysis.experience_text?`<p class="muted" style="margin:2px 0;"><strong>Experience:</strong> ${escapeHtml(analysis.experience_text)}</p>`:''}
        ${analysis.employment_type?`<p class="muted" style="margin:2px 0;"><strong>Employment:</strong> ${escapeHtml(analysis.employment_type)}</p>`:''}
        <p class="muted" style="margin:2px 0;">Source URL: <a href="${escapeHtml(analysis.page_url || '#')}" target="_blank" style="color:var(--accent);">${escapeHtml((analysis.page_url || "Current Page").slice(0, 45))}...</a></p>
        <p class="live-meta" style="margin:4px 0 8px 0;">Analyzed at: ${escapeHtml(timestampStr)}</p>
        <button id="btn-reanalyze-top" class="btn" style="font-size:12px; padding:4px 8px;">Re-analyze</button>
      </div>

      <!-- Skills Extracted Section -->
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <h3>Skills Extracted</h3>
          <button id="btn-edit-skills" class="btn" style="font-size:11px; padding:3px 8px;">Edit detected skills</button>
        </div>
        <div class="skill-group" style="margin-top:8px;">
          <strong>Required Skills:</strong>
          ${tags(analysis.mandatory_skills, "mandatory")}
        </div>
        <div class="skill-group">
          <strong>Preferred Skills:</strong>
          ${tags((analysis.nice_to_have_skills || []).filter((skill) => (skill.priority || "preferred") !== "unspecified"), "nice")}
        </div>
        <div class="skill-group">
          <strong>Unspecified Skills:</strong>
          ${tags((analysis.nice_to_have_skills || []).filter((skill) => skill.priority === "unspecified"), "nice")}
        </div>
      </div>

      <!-- Skills for this role (current-job correction engine) -->
      <div class="card">
        <h3>Skills for this role</h3>
        ${(() => {
        const findings = (analysis.readiness && analysis.readiness.findings) || [];
        if (!findings.length) return `<p class="muted" style="font-size:12px;">No skills detected on this page.</p>`;
        const statusColor = { "Supported": "#059669", "Partially Supported": "#d97706", "Unverified": "#dc2626", "Missing": "#dc2626" };
        const isBoilerplate = (txt) => {
          if (!txt || typeof txt !== "string") return true;
          const lower = txt.toLowerCase();
          return [
            "promoted by hirer", "show match details", "applicants", "company review time",
            "your profile and resume match", "set alert", "hiring insights", "employee growth",
            "chart with", "chartchart", "askeva", "similar jobs", "unlock hiring"
          ].some((b) => lower.includes(b));
        };
        return findings.map((f) => {
          return `
            <div style="padding:6px 0; border-bottom:1px solid #e5e7eb; font-size:12px;">
              <div style="display:flex; justify-content:space-between; gap:8px;">
                <strong>${escapeHtml(f.skill)}</strong>
                <span style="color:${statusColor[f.candidate_status] || "#374151"}; font-weight:600; white-space:nowrap;">${escapeHtml(f.candidate_status || f.status)}</span>
              </div>
              <p class="muted" style="margin:2px 0;"><strong>Priority:</strong> ${escapeHtml(f.priority || "")}</p>
              ${f.evidence?.length ? `<p class="muted" style="margin:2px 0;"><strong>Evidence:</strong> ${escapeHtml(f.evidence.join(", "))}</p>` : ""}
            </div>
          `;
        }).join("");
      })()}
        ${analysis.correction ? `
          <p class="muted" style="font-size:11px; margin:6px 0 0 0;">
            Correction vs previous extraction: ${analysis.correction.preserved || 0} preserved,
            ${(analysis.correction.added || []).length} added (${escapeHtml((analysis.correction.added || []).map((a) => a.name).join(", ") || "none")}),
            ${(analysis.correction.removed || []).length} removed (${escapeHtml((analysis.correction.removed || []).map((r) => r.name).join(", ") || "none")}).
          </p>` : ""}
      </div>

      <!-- Your match Section -->
      <div class="card">
        ${analysis.personalized_coaching ? `<h3>Your job interview follow-up</h3><ul>${(analysis.personalized_coaching.recommendations || []).map(r=>`<li>${escapeHtml(r)}</li>`).join('')}</ul><p class="muted">Your answers guide preparation; they do not certify competency.</p>` : ''}
        ${analysis.readiness?.assessment ? `<h3>Skill check</h3><p>${analysis.readiness.assessment.attempted?`${analysis.readiness.assessment.correct}/${analysis.readiness.assessment.attempted} choice answers correct · ${analysis.readiness.assessment.score}%`:'Your written answers are saved.'}</p><details><summary>Review answers</summary>${analysis.readiness.assessment.results.map(r=>`<p><strong>${escapeHtml(r.skill)}: ${r.correct===null?'Written answer saved':r.correct?'Correct':'Review'}</strong><br>${r.other_answer?escapeHtml(r.other_answer)+'<br>':''}${escapeHtml(r.explanation)}</p>`).join('')}</details>`:''}
        ${analysis.experience_alignment?.requirement?`<h3>Experience requirement</h3><p><strong>Posting:</strong> ${escapeHtml(analysis.experience_alignment.requirement.text)}</p><p>${escapeHtml(analysis.experience_alignment.message)}</p>`:''}
        <h3>Your match</h3>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <span>Evidence coverage:</span>
          <span style="font-size:18px; font-weight:700; color:var(--accent);">${analysis.readiness?.score_defined===false?'Not assessed':readinessScore+'/100'}</span>
        </div>
        <p class="muted" style="font-size:11px; margin:0 0 8px 0;" title="Formula breakdown">
          ℹ Score derived live from skills detected on this page vs. your profile, resume and coding evidence.
        </p>
        <div class="charts-grid">
          <div class="chart-box">
            <h4>Skill match (this page)</h4>
            ${stackedBarSVG([
        { label: "Matched", value: (match.covered || []).length, color: CHART_COLORS.covered },
        { label: "Weak evidence", value: (match.weak || []).length, color: CHART_COLORS.weak },
        { label: "Missing", value: (match.missing || []).length, color: CHART_COLORS.missing },
      ])}
          </div>
          <div class="chart-box">
            <h4>Detection counts</h4>
            ${analysis.readiness?.score_defined===false?'<p class="muted">No requirements were assessed.</p>':barChartSVG([{ label: "Coverage", value: readinessScore, display: readinessScore + "/100", color: readinessScore >= 70 ? CHART_COLORS.covered : (readinessScore >= 40 ? CHART_COLORS.weak : CHART_COLORS.missing) }])}
            ${barChartSVG([
        { label: "Required skills detected", value: (analysis.mandatory_skills || []).length, color: "#623960" },
        { label: "Preferred skills detected", value: (analysis.nice_to_have_skills || []).length, color: "#7c3aed" },
      ])}
          </div>
        </div>

        <div class="skill-group">
          <strong>Matched Skills:</strong>
          ${(match.covered && match.covered.length) ? match.covered.map(s => `<p style="font-size:12px; margin:2px 0;">• ${escapeHtml(typeof s === "string" ? s : s.name)} (multiple supporting sources)</p>`).join("") : `<p class="muted" style="font-size:12px; margin:2px 0;">None matched yet</p>`}
        </div>

        <div class="skill-group">
          <strong>Missing Required Skills:</strong>
          ${(missingObjs && missingObjs.length) ? missingObjs.map(s => `<p style="font-size:12px; margin:2px 0; color:#dc2626;">• ${escapeHtml(typeof s === "string" ? s : s.name)}</p>`).join("") : `<p class="muted" style="font-size:12px; margin:2px 0;">No missing required skills</p>`}
        </div>

        <div class="skill-group">
          <strong>Weak Evidence Skills:</strong>
          ${(match.weak && match.weak.length) ? match.weak.map(s => `<p style="font-size:12px; margin:2px 0; color:#d97706;">• ${escapeHtml(typeof s === "string" ? s : s.name)} (limited supporting evidence)</p>`).join("") : `<p class="muted" style="font-size:12px; margin:2px 0;">None</p>`}
        </div>

        <div class="skill-group">
          <strong>Priority Actions:</strong>
          ${priorityActions.map(act => `
            <p style="font-size:12px; margin:4px 0;">
              <strong style="color:${act.priority === 'High' ? '#dc2626' : (act.priority === 'Medium' ? '#d97706' : '#623960')};">${escapeHtml(act.priority)}:</strong> ${escapeHtml(cleanActionText(act.text))}
            </p>
          `).join("")}
        </div>
      </div>

      <!-- Job Action Buttons -->
      <div style="display:flex; gap:6px; margin-bottom:12px;">
        <button id="btn-save-job" class="btn" style="flex:1;">Save Job</button>
        <button id="btn-gen-plan" class="btn" style="flex:1; background:#059669;">Generate Action Plan</button>
        <button id="btn-analyse" class="btn" style="flex:1;">Re-analyze</button>
      </div>

      <!-- Dynamic notice -->

      <!-- Preparation plan Section -->
      <div id="action-plan-container" class="card" style="display:block;">
        <h3>Preparation plan</h3>
        <p style="font-size:13px; font-weight:700; margin:0 0 4px 0;">Your Preparation Plan for ${escapeHtml(analysis.title || "this role (title not detected on page)")}</p>
        <p class="live-meta" style="margin:0 0 8px 0;">Generated at: ${escapeHtml(timestampStr)}</p>

        <div id="plan-tasks-list">
          ${priorityActions.map((act, idx) => `
            <div class="finding finding-${act.priority === 'High' ? 'missing' : (act.priority === 'Medium' ? 'weak' : 'matched')}" style="margin-bottom:8px;">
              <p style="margin:0; font-size:12px;"><strong>${idx + 1}. ${escapeHtml(act.priority)} Priority:</strong> ${escapeHtml(cleanActionText(act.text))}</p>
              <p class="muted" style="margin:2px 0;"><strong>Suggested time:</strong> ${escapeHtml(act.time || '3 days')}</p>
              <label style="font-size:12px; margin-top:4px;"><input type="checkbox" class="plan-task-check" data-weight="${act.priority === 'High' ? 40 : 30}"> Completed</label>
              <button class="btn btn-recheck-readiness" style="font-size:11px; padding:2px 6px; margin-top:4px;">Re-check readiness</button>
            </div>
          `).join("")}
        </div>

        <div style="margin-top:10px;">
          <div style="display:flex; justify-content:space-between; font-size:12px; font-weight:600;">
            <span>Preparation Progress:</span>
            <span id="plan-progress-percent" style="color:var(--accent);">0%</span>
          </div>
          <div class="match-progress-container" style="margin-top:4px;">
            <div id="plan-progress-bar" class="match-progress-bar" style="width:0%;"></div>
          </div>
        </div>
      </div>
    `;


    bindAnalyse((a, e) => renderJob(a, e));
    const runReanalyze = (btn) => {
      if (!btn) return;
      btn.addEventListener("click", async () => {
        const store = await getStore();
        if (store.analysisConsent !== true) {
          alert("Please allow page analysis in Settings first.");
          return;
        }
        btn.disabled = true;
        const original = btn.textContent;
        btn.textContent = "Analyzing…";
        let tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
        if (!tabs || !tabs[0]) {
          tabs = await chrome.tabs.query({ active: true, currentWindow: true });
        }
        const tabId = (tabs && tabs[0]) ? tabs[0].id : undefined;
        Drive2Hire.analyseWithInterview({ type: "analyseCurrentTab", tabId }, (response) => {
          btn.disabled = false;
          btn.textContent = original;
          if (chrome.runtime.lastError || !response?.ok) {
            renderJob(null, response?.error || chrome.runtime.lastError?.message || "Analyze failed");
            return;
          }
          renderJob(response.analysis, null);
        });
      });
    };
    runReanalyze(document.getElementById("btn-reanalyze-top"));
    document.dispatchEvent(new CustomEvent('drive2hire:job-result',{detail:{analysis}}));

    document.getElementById("btn-edit-skills")?.addEventListener("click", async () => {
      const edited = prompt("Edit detected skills (comma-separated):", (analysis.mandatory_skills || []).map(s => s.name).join(", "));
      if (edited !== null) {
        try {
          const {liveJobData={}}=await chrome.storage.session.get('liveJobData');
          const required=edited.split(',').map(name=>name.trim()).filter(Boolean).map(name=>({name,category:'required'}));
          const request={...liveJobData,page_url:liveJobData.source||analysis.page_url,user_skills:data.userSkills||[],resume_text:data.resumeText||'',coding_stats:data.codingStats||{},proficiency_answers:data.proficiencyAnswers||{},interview_answers:liveJobData.interviewAnswers||{},skill_experience:liveJobData.skillExperience||{},interview_language:liveJobData.interviewLanguage||"English",requirement_overrides:[...required,...(analysis.nice_to_have_skills||[]).map(s=>({name:s.name,category:'preferred'}))]};
          const updated=await Drive2Hire.api('/job/analyse',{method:'POST',body:JSON.stringify(request)});
          Object.assign(updated,{analyzer_version:analyzerVersion,analysis_id:'edited-'+Date.now(),update_pending:false});
          await chrome.storage.session.set({liveAnalysis:updated});renderJob(updated);
        } catch(error) { alert(error.message); }
      }
    });

    document.getElementById("btn-save-job")?.addEventListener("click", async () => {
      const saved = data.savedJobs || [];
      const duplicate=saved.findIndex(job=>job.url===analysis.page_url && job.title===analysis.title);
      if(duplicate>=0)saved.splice(duplicate,1);
      saved.unshift({
        title: analysis.title || "(title not detected on page)",
        company: analysis.company || "(company not detected on page)",
        url: analysis.page_url || "",
        status: "Saved",
        analysis,
        jobData: data.liveJobData || null,
        at: Date.now()
      });
      await saveAccountPatch({ savedJobs: saved.slice(0, 50) });
      const notice = document.getElementById("sync-status"); if (notice) notice.textContent = "Job saved to Home → Saved jobs";
    });

    document.getElementById("btn-gen-plan")?.addEventListener("click", () => {
      const el = document.getElementById("action-plan-container");
      if (el) el.scrollIntoView({ behavior: "smooth" });
    });

    function updatePlanProgress() {
      const checks = document.querySelectorAll(".plan-task-check");
      let totalWeight = 0;
      let doneWeight = 0;
      checks.forEach((chk) => {
        const w = parseInt(chk.dataset.weight || "33", 10);
        totalWeight += w;
        if (chk.checked) doneWeight += w;
      });
      const pct = totalWeight > 0 ? Math.round((doneWeight / totalWeight) * 100) : 0;
      const pctEl = document.getElementById("plan-progress-percent");
      const barEl = document.getElementById("plan-progress-bar");
      if (pctEl) pctEl.textContent = `${pct}%`;
      if (barEl) barEl.style.width = `${pct}%`;
    }

    const taskKey = (analysis.page_url || analysis.title || 'job') + '|' + (analysis.company || '');
    const completedTasks = data.actionPlanTasks || {};
    document.querySelectorAll(".plan-task-check").forEach((chk, index) => {
      chk.checked = completedTasks[taskKey]?.includes(index) || false;
      chk.addEventListener("change", async () => {
        updatePlanProgress();
        const indices = Array.from(document.querySelectorAll(".plan-task-check")).flatMap((c,i)=>c.checked?[i]:[]);
        await saveAccountPatch({actionPlanTasks:{...completedTasks,[taskKey]:indices}});
      });
    });
    updatePlanProgress();
    document.querySelectorAll(".btn-recheck-readiness").forEach((btn) => {
      btn.addEventListener("click", () => {
        updatePlanProgress();
        document.getElementById("btn-reanalyze-top")?.click();
      });
    });
  }

  const companyInsightsCache = {};
  let companyRenderGeneration = 0;

  async function renderCompany() {
    const generation = ++companyRenderGeneration;
    const data = await getStore();
    const last = data.liveAnalysis || {};
    const currentJob = data.liveJobData || {};

    const targetComp = last.company || currentJob.company || "";
    const targetTitle = last.title || currentJob.title || "";

    if (!targetComp && !targetTitle) {
      content.innerHTML = `
        <h2>Company</h2>
        <div class="card">
          <p class="muted">Analyze a job page first. Insights come from that page, not a generic company template.</p>
          <button id="btn-company-job" class="btn" style="width:100%;">Open Job tab</button>
        </div>
      `;
      document.getElementById("btn-company-job").onclick=()=>switchTab("Job");
      return;
    }

    const companyCacheKey=JSON.stringify([targetComp,targetTitle,last.page_url||currentJob.source||'']);
    const prefetched=(await chrome.storage.session.get('prefetchedCompanies')).prefetchedCompanies?.[companyCacheKey];
    if(prefetched&&Date.now()-Date.parse(prefetched.fetched_at||0)<60000)companyInsightsCache[companyCacheKey]={...prefetched,isLoading:false};
    const cached=companyInsightsCache[companyCacheKey];
    if(cached && Date.now()-Date.parse(cached.fetched_at||0)>60000)delete companyInsightsCache[companyCacheKey];
    const extractedStack = (last.mandatory_skills || []).concat(last.nice_to_have_skills || []).map(s => typeof s === "string" ? s : s.name);
    let companyInfo = companyInsightsCache[companyCacheKey] || {
      name: targetComp,
      about_company: last.about_company || currentJob.about_company || "",
      company_followers: last.company_followers || currentJob.company_followers || "",
      tech_stack: extractedStack,
      sources: [],
      fetched_at: new Date().toISOString(),
      isLoading: !companyInsightsCache[companyCacheKey],
    };

    function renderCompanyHTML(info) {
      content.innerHTML=`<h2>Company</h2><section class="card"><h3>${escapeHtml(info.name||targetComp)}</h3><p class="muted">${info.isLoading?'Fetching current public company sources…':''}</p>${info.company_followers?`<p><strong>Followers:</strong> ${escapeHtml(info.company_followers)}</p>`:''}<button id="btn-refresh-company" class="btn" ${info.isLoading?'disabled':''}>Refresh company sources</button></section>`;
      if(!info.isLoading)document.dispatchEvent(new CustomEvent('drive2hire:company-result',{detail:info}));
      document.getElementById('btn-refresh-company').onclick=()=>{delete companyInsightsCache[companyCacheKey];renderCompany();};
    }

    // 1. Immediately render what we have (0ms lag)
    renderCompanyHTML(companyInfo);

    // 2. If not cached, fetch live insights in background and seamlessly update
    if (!companyInsightsCache[companyCacheKey]) {
      try {
        const controller = new AbortController();
        const tId = setTimeout(() => controller.abort(), 35000);
        const res = await fetch(`${backendUrl}/company/from-page`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          signal: controller.signal,
          body: JSON.stringify({
            company_name: targetComp,
            job_title: targetTitle,
            about_company: last.about_company || currentJob.about_company || "",
            company_followers: last.company_followers || currentJob.company_followers || "",
            jd: currentJob.jd || last.jd || "",
            location: last.location || currentJob.location || "",
            page_url: last.page_url || "",
            page_salary: last.salary || currentJob.salary || "",
          }),
        });
        clearTimeout(tId);
        if (!res.ok) throw Error(`Company lookup failed (${res.status})`);
        if (res.ok) {
          const fresh = await res.json();
          companyInsightsCache[companyCacheKey] = {
            ...fresh,
            about_company: fresh.about_company || fresh.public_description || "",
            company_followers: fresh.company_followers || last.company_followers || currentJob.company_followers || "",
            tech_stack: fresh.tech_stack || [],
            isLoading: false,
          };
          if (activeTab === "Company" && generation===companyRenderGeneration) {
            renderCompanyHTML(companyInsightsCache[companyCacheKey]);
          }
        }
      } catch (_e) {
        companyInfo.warnings=[_e.name==='AbortError'?'Company lookup timed out. Retry the source refresh.':_e.message];
        if (companyInfo.isLoading) {
          companyInfo.isLoading = false;
          companyInsightsCache[companyCacheKey] = companyInfo;
          if (activeTab === "Company" && generation===companyRenderGeneration) renderCompanyHTML(companyInfo);
        }
      }
    }
  }

  function formatCodingObservation(value){const p=value?.activeProblem;if(!p)return 'No visible coding problem observed yet.';return `${p.platform}: ${p.problem_name}. Difficulty: ${p.difficulty||'not stated'}. Visible topics: ${(p.topics||[]).join(', ')||'not stated'}. Visible page time: ${value.elapsedMinutes||0} min. Observed: ${new Date(value.timestamp).toLocaleString()}. Solved status is verified through public account sync, not inferred from page text.`;}

  async function renderCoding() {
    const data = await getStore();
    const stats = data.codingStats || {};
    const handles = data.codingHandles || {};
    const lc = stats.leetcode || {};
    const platformLabels = { leetcode: "LeetCode", gfg: "GeeksforGeeks", codeforces: "Codeforces", hackerrank: "HackerRank" };
    const hasAnyHandle = handles.leetcode || handles.gfg || handles.codeforces || handles.hackerrank || lc.handle || stats.gfg || stats.codeforces || stats.hackerrank;

    if (!hasAnyHandle) {
      content.innerHTML=`<h2>Coding</h2><div class="card"><h3>Connect your coding profiles</h3><p class="muted">See solved problems and track your practice.</p><button id="btn-coding-settings" class="btn">Connect profiles</button></div>`;
      document.getElementById('btn-coding-settings').onclick=()=>switchTab('Settings');
      return;
    }

    const lastSynced = data.codingSyncedAt ? new Date(data.codingSyncedAt).toLocaleString() : "Not Synced";

    const codingCards = Object.entries(stats).map(([platform, result]) => {
      const label = platformLabels[platform] || platform;
      const profileUrl = getProfileUrl(platform, result?.handle || handles[platform]);
      if (!result?.ok) {
        return `
          <div class="card">
            <h3>${escapeHtml(label)}</h3>
            <p style="font-size:12px; margin:4px 0;"><strong>Profile:</strong> ${profileUrl ? `<a href="${escapeHtml(profileUrl)}" target="_blank" style="color:var(--accent); text-decoration:none; word-break:break-all;">View profile ↗</a>` : "Not connected"}</p>
            <p class="error" style="font-size:12px; margin:4px 0;">Could not load this profile. Check the username or try refreshing.</p>
          </div>
        `;
      }
      const counts = result.total_solved ?? "Unavailable";
      return `
        <div class="card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
            <h3 style="margin:0;">${escapeHtml(label)}</h3>
            <span style="background:#f5eff5; color:#623960; font-size:11px; font-weight:600; padding:2px 8px; border-radius:12px; border:1px solid #dfcfdf;">Public profile found</span>
          </div>
          <p style="font-size:12px; margin:4px 0;"><strong>Profile:</strong> <a href="${escapeHtml(profileUrl)}" target="_blank" style="color:var(--accent); text-decoration:underline; font-weight:500; word-break:break-all;">View profile ↗</a></p>
          <p style="font-size:13px; margin:4px 0;"><strong>Total solved:</strong> <span style="color:#059669; font-weight:700;">${escapeHtml(String(counts))}</span></p>
          ${result.easy !== undefined ? `<p style="font-size:11px; color:#6b7280; margin:2px 0;"><strong>Easy:</strong> ${result.easy} · <strong>Medium:</strong> ${result.medium || 0} · <strong>Hard:</strong> ${result.hard || 0}</p>` : ""}
          ${result.rating ? `<p style="font-size:12px; margin:2px 0;"><strong>Rating:</strong> ${escapeHtml(String(result.rating))}</p>` : ""}
          ${result.rank || result.ranking ? `<p style="font-size:12px; margin:2px 0;"><strong>Rank:</strong> ${escapeHtml(String(result.rank || result.ranking))}</p>` : ""}
          ${(result.recent_activity||[]).length ? `<details><summary>Recent accepted activity (${result.recent_activity.length} sampled)</summary>${result.recent_activity.map(a=>`<p>${escapeHtml(a.title||a.problem||'Accepted submission')} — ${escapeHtml(new Date(Number(a.timestamp||a.accepted_at_unix)*1000).toLocaleString())}</p>`).join('')}</details>` : `<p class="muted">${result.activity_available===false?'Recent activity unavailable.':'No recent activity returned by this source.'}</p>`}
          <p class="live-meta" style="margin-top:6px;">Source: ${escapeHtml(result.source || "Public profile")}. Fetched: ${escapeHtml(result.retrieved_at || "unknown")}</p><p class="muted">${escapeHtml(result.count_scope || "Public snapshot; counts depend on source availability.")}</p>
        </div>
      `;
    }).join("");

    content.innerHTML = `
      <h2>Coding</h2>

      ${codingCards}
      <p class="live-meta">Last Synced: ${escapeHtml(lastSynced)}</p>

      <div style="display:flex; gap:6px; margin-top:8px;">
        <button id="btn-refresh-coding" class="btn" style="flex:1; font-size:12px; padding:6px 10px;">Refresh stats</button>
      </div>

      <p class="muted">Manage linked coding accounts in Settings.</p>

      ${(() => {
        const entries = Object.entries(stats).filter(([, r]) => r && r.ok && Number.isFinite(r.total_solved));
        if (!entries.length) return "";
        return `<div class="chart-box card"><h4>Problems solved (live sync)</h4>${barChartSVG(entries.map(([platform, r]) => ({
          label: platformLabels[platform] || platform,
          value: Number(r.total_solved) || 0,
          display: String(r.total_solved ?? 0),
          color: "#623960",
        })))}</div>`;
      })()}

      <!-- Mapping to Current JD -->
      <div class="card">
        <h3>Mapping to Current JD</h3>
        ${(() => {
        const lastAnalysis = data.liveAnalysis || {};
        const titleLower = (lastAnalysis.title || "").toLowerCase();
        const mandatoryNames = (lastAnalysis.mandatory_skills || []).map(s => typeof s === "string" ? s : s.name);
        const niceNames = (lastAnalysis.nice_to_have_skills || []).map(s => typeof s === "string" ? s : s.name);
        const allSkills = mandatoryNames.concat(niceNames);

        const isSystemsRole = /systems|support|it|administrator|desktop|helpdesk|endpoint/i.test(titleLower);
        const isBackendRole = /backend|software|developer|sde|full stack/i.test(titleLower) || (allSkills.includes("Go") || allSkills.includes("PHP") || allSkills.includes("MySQL") || allSkills.includes("ClickHouse") || allSkills.includes("RabbitMQ"));

        if (isSystemsRole) {
          return `<p style="font-size:12px; margin:2px 0; color:#623960;">Current role: ${escapeHtml(lastAnalysis.title || "Not Found")}. Coding evidence is mapped only to the extracted JD requirements.</p>`;
        } else if (isBackendRole) {
          return `<p style="font-size:12px; margin:2px 0; color:#d97706;">Current JD requirements: ${escapeHtml(mandatoryNames.join(", ") || "Not Found")}. Match your coding evidence to these requirements.</p>`;
        }
        return `<p style="font-size:12px; margin:2px 0; color:#374151;">Skill profile mapped against: <strong>${escapeHtml(lastAnalysis.title || "Not Found")}</strong> at <strong>${escapeHtml(lastAnalysis.company || "Not Found")}</strong>.</p>`;
      })()}
      </div>
    `;

    document.getElementById("btn-refresh-coding")?.addEventListener("click", async () => {
      const button = document.getElementById("btn-refresh-coding");
      button.disabled = true;
      button.textContent = "Syncing...";
      let syncMessage='';
      try {
        const result=await syncCodingHandles(data.codingHandles || {});
        syncMessage=result.ok?'Coding activity refreshed.':(result.error||'Some coding profiles are unavailable. Try again shortly.');
      } catch (error) {
        syncMessage=['TimeoutError','AbortError'].includes(error.name)?'Coding profiles took too long to respond. Your saved activity is still available. Try again.':'Could not refresh coding activity. Your saved activity is still available. Try again.';
      } finally {
        button.disabled=false;button.textContent='Refresh coding activity';
      }
      try {await renderActiveTab();} catch (_error) { /* Keep the existing view available. */ }
      let message=document.getElementById('coding-sync-feedback');
      if(!message){message=document.createElement('p');message.id='coding-sync-feedback';message.setAttribute('role','status');document.getElementById('btn-refresh-coding')?.after(message);}
      message.textContent=syncMessage;
    });

    document.getElementById("btn-save-edit-urls")?.addEventListener("click", async () => {
      const btn = document.getElementById("btn-save-edit-urls");
      const msg = document.getElementById("edit-url-msg");
      btn.disabled = true;
      btn.textContent = "Saving…";
      const raw = {
        leetcode: document.getElementById("edit-url-lc").value.trim(),
        gfg: document.getElementById("edit-url-gfg").value.trim(),
        codeforces: document.getElementById("edit-url-cf").value.trim(),
        hackerrank: document.getElementById("edit-url-hr").value.trim(),
      };
      const cleaned = {
        leetcode: cleanHandleJS(raw.leetcode),
        gfg: cleanHandleJS(raw.gfg),
        codeforces: cleanHandleJS(raw.codeforces),
        hackerrank: cleanHandleJS(raw.hackerrank),
      };
      await saveAccountPatch({ codingHandles: cleaned });
      try {
        const out = await syncCodingHandles(cleaned);
        msg.textContent = out.ok ? "Synced live stats!" : (out.error || "Sync completed.");
      } catch (_e) {
        msg.textContent = "Saved profile URLs.";
      } finally {
        await renderActiveTab();
      }
    });
  }


  async function syncCodingHandles(handles) {
    const cleaned = {
      leetcode: cleanHandleJS(handles.leetcode || ""),
      gfg: cleanHandleJS(handles.gfg || ""),
      codeforces: cleanHandleJS(handles.codeforces || ""),
      hackerrank: cleanHandleJS(handles.hackerrank || ""),
    };

    try {
      const out = await Drive2Hire.api('/progress/sync',{method:'POST',body:JSON.stringify({handles:cleaned}),signal:AbortSignal.timeout(60000)});
      if (out.stats) await saveAccountPatch({ codingStats: out.stats, codingSyncedAt: Date.now() });
      return out;
    } catch (error) {
      return {ok:false,error:['TimeoutError','AbortError'].includes(error?.name)?'Coding profiles took too long to respond. Your saved activity is unchanged. Try again.':'Unable to refresh coding profiles. Your saved activity is unchanged. Try again.'};
    }
  }

  async function renderSettings() {
    const data = await getStore();
    const profile = data.profile || {};
    if(!profile.signedIn){renderSignIn();return;}
    const skills = data.userSkills || [];
    const handles = data.codingHandles || {};
    const parsedAtStr = data.resumeParsedAt ? new Date(data.resumeParsedAt).toLocaleString() : "Not Found";

    content.innerHTML = `
      <h2>Settings</h2>
      <p class="muted" id="running-build">Version 0.5.52</p>

      <!-- Account Section -->
      <div class="card">
        <h3>Account</h3>
        <p style="font-size:13px; margin:4px 0;">${profile.email?.endsWith('@guest.invalid')?'Guest workspace on this device':`<strong>Email:</strong> ${escapeHtml(profile.email || 'Not provided')}`}</p>
        <button id="btn-signout" class="btn">Sign out</button>
      </div>

      <!-- Resume Section -->
      <div class="card">
        <h3>Resume</h3>
        <label style="font-size:12px;">Upload resume (PDF/DOCX/TXT):
          <input id="resume-file" type="file" accept=".pdf,.docx,.txt" style="margin-top:4px; display:block; width:100%;">
        </label>
        <p id="resume-status" role="status" aria-live="polite" class="muted">${data.resumeFilename ? `Uploaded: ${escapeHtml(data.resumeFilename)} · ${skills.length} detected skills` : 'Upload once. We’ll organise it automatically.'}</p>
        <div id="resume-categories"></div>
        <details><summary>Extracted resume text</summary><pre id="resume-preview" class="resume-preview">${escapeHtml(data.resumeText || 'No resume uploaded yet.')}</pre></details>
        <p class="live-meta">${data.resumeParsedAt ? `Updated ${escapeHtml(parsedAtStr)}` : ''}</p>
        ${data.resumeText ? '<button id="btn-delete-resume" class="btn btn-danger">Delete resume</button>' : ''}
      </div>
      </div>

      <!-- Coding Profile URLs Section -->
      <div class="card">
        <h3>Coding profiles</h3>
        <label style="font-size:12px; font-weight:600; display:block; margin:6px 0 2px 0;">LeetCode Profile URL:
          <input id="h-lc" placeholder="https://leetcode.com/u/your_username/" value="${escapeHtml(getProfileUrl('leetcode', handles.leetcode) || handles.leetcode || "")}" style="width:100%; margin-top:2px; font-size:12px; padding:4px 6px;">
        </label>
        <label style="font-size:12px; font-weight:600; display:block; margin:6px 0 2px 0;">GeeksforGeeks Profile URL:
          <input id="h-gfg" placeholder="https://www.geeksforgeeks.org/user/your_username/" value="${escapeHtml(getProfileUrl('gfg', handles.gfg) || handles.gfg || "")}" style="width:100%; margin-top:2px; font-size:12px; padding:4px 6px;">
        </label>
        <label style="font-size:12px; font-weight:600; display:block; margin:6px 0 2px 0;">Codeforces Profile URL:
          <input id="h-cf" placeholder="https://codeforces.com/profile/your_username" value="${escapeHtml(getProfileUrl('codeforces', handles.codeforces) || handles.codeforces || "")}" style="width:100%; margin-top:2px; font-size:12px; padding:4px 6px;">
        </label>
        <label style="font-size:12px; font-weight:600; display:block; margin:6px 0 2px 0;">HackerRank Profile URL:
          <input id="h-hr" placeholder="https://www.hackerrank.com/profile/your_username" value="${escapeHtml(getProfileUrl('hackerrank', handles.hackerrank) || handles.hackerrank || "")}" style="width:100%; margin-top:2px; font-size:12px; padding:4px 6px;">
        </label>

        <button id="btn-save-handles" class="btn" style="width:100%; margin-top:10px;">Save &amp; sync profile URLs</button>
        <p class="muted" style="margin-top:4px; font-size:11px;">Paste full profile URLs. We extract the username and request public platform statistics.</p>
        <p id="handle-msg" class="muted" style="margin-top:2px; font-size:11px;"></p>
      </div>

      <!-- Privacy & Consent -->
      <div class="card">
        <h3>Privacy &amp; Consent</h3>
        <label><input type="checkbox" id="chk-coding-observation" ${data.codingTrackingConsent===true?'checked':''}> Observe visible coding problem pages locally (title, visible tags and time on page). This does not verify a solved submission.</label>
        <label style="font-size:12px; display:block;">
          <input id="chk-consent-job" type="checkbox" ${data.analysisConsent === true ? "checked" : ""}>
          Allow FocusBar to read the current job page when I open the Job tab or click Analyze.
        </label>
        <p class="muted">Resume text stays in this browser until deleted. Skills, projects, coaching answers, saved jobs and coding summaries sync to your backend account. Analysis sends selected evidence to the configured backend. Saved server records require sign-in. Gemini is optional and requires your explicit opt-in. Job text and coaching answers are then sent to Google.</p>
        <button id="btn-export-data" class="btn">Export my data</button>
        <button id="btn-delete-server" class="btn">Delete server account</button>

        <button id="btn-delete-all-data" class="btn" style="background:#dc2626; width:100%; margin-top:8px;">Delete all local data</button>
        <p class="muted" style="margin-top:6px; font-size:11px;">FocusBar reads the current page when the Job tab is open or you press Analyze. Job-specific questions appear before the full analysis.</p>
      </div>
    `;

    document.getElementById('chk-coding-observation')?.addEventListener('change',async(event)=>{await saveAccountPatch({codingTrackingConsent:event.target.checked});if(!event.target.checked){await chrome.storage.session.remove('liveCodingSession');await chrome.storage.local.remove('liveCodingSession');}});
    document.getElementById("chk-consent-job")?.addEventListener("change", async (e) => {
      await saveAccountPatch({ analysisConsent: e.target.checked });
    });

    document.getElementById("btn-signout")?.addEventListener("click", async () => {
      const { backendSession } = await chrome.storage.session.get("backendSession");
      if (backendSession?.access_token) {
        try {
          const response = await fetch(`${backendUrl}/auth/logout`, {
            method: "POST", headers: { Authorization: `Bearer ${backendSession.access_token}` },
            signal: AbortSignal.timeout(10000)
          });
          if (!response.ok && response.status !== 401) throw new Error("Server logout failed");
        } catch (_e) { alert("Server session could not be revoked. It remains valid until its recorded expiry."); }
      }
      try {
        await chrome.identity.clearAllCachedAuthTokens();
      } catch (_e) { }
      const accountData = (await chrome.storage.local.get("accountData")).accountData || {};
      const beforeLogout=await chrome.storage.local.get(null);
      const demoSession=beforeLogout.demoSession;
      const demoData=beforeLogout.profile?.provider==='demo'?Object.fromEntries(Object.entries(beforeLogout).filter(([key])=>!['profile','accountData','guestSession','demoSession','demoData'].includes(key))):beforeLogout.demoData;
      const {installationMeta,excludedHosts}=beforeLogout;
      await chrome.storage.local.clear();
      if(demoData)await chrome.storage.local.set({demoData,...(demoSession?{demoSession}:{})});
      if (installationMeta) await chrome.storage.local.set({installationMeta});
      if(excludedHosts)await chrome.storage.local.set({excludedHosts});
      await chrome.storage.session.clear();
      await chrome.storage.local.set({ accountData, profile: { name: "", email: "", signedIn: false } });
      renderActiveTab();
    });

    function renderResumeGroups(categories, sections) {
      const root=document.getElementById('resume-categories');
      root.replaceChildren();
      for(const [name,items] of Object.entries(categories||{})) {
        const group=document.createElement('section');group.className='resume-category';
        const title=document.createElement('h4');title.textContent=name;
        const tags=document.createElement('div');tags.className='tags';
        for(const name of items){const tag=document.createElement('span');tag.className='tag';tag.textContent=name;tags.append(tag);}
        group.append(title,tags);root.append(group);
      }
      for(const [name,value] of Object.entries(sections||{})){
        if(name==='skills')continue;
        const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent=name.charAt(0).toUpperCase()+name.slice(1);
        const body=document.createElement('pre');body.className='resume-preview';body.textContent=value;details.append(summary,body);root.append(details);
      }
      if(Object.keys(categories||{}).length) {const note=document.createElement('p');note.className='muted';note.textContent='Detected from your resume. Please review.';root.append(note);}
    }
    renderResumeGroups(data.resumeCategories,data.resumeSections);
    let uploadController;
    document.getElementById('resume-file')?.addEventListener('change',async event=>{
      const file=event.target.files?.[0];if(!file)return;
      uploadController?.abort();const controller=new AbortController();uploadController=controller;
      const status=document.getElementById('resume-status');
      status.textContent='Reading and organizing '+file.name+'…';status.className='muted';
      const timeout=setTimeout(()=>controller.abort(),30000);
      try {
        if(file.size>5*1024*1024)throw Error('Choose a resume smaller than 5 MiB.');
        if(!/\.(pdf|docx|txt)$/i.test(file.name))throw Error('Choose a PDF, DOCX or TXT resume.');
        const form=new FormData();form.append('file',file,file.name);
        const result=await Drive2Hire.api('/user/resume/upload',{method:'POST',body:form,signal:controller.signal});
        if(controller!==uploadController||!status.isConnected)return;
        if(!result.ok)throw Error('Resume could not be parsed.');
        await saveAccountPatch({resumeText:result.resume_text||'',resumeFilename:file.name,resumeFormatting:result.formatting||{},resumeCategories:result.skill_categories||{},resumeSections:result.resume_sections||{},userSkills:[...new Set(result.skills||[])].map(name=>({name,level:'moderate'})),resumeParsedAt:Date.now()});
        if(status.isConnected)await renderActiveTab();
      } catch(error){if(controller===uploadController&&status.isConnected){status.className='error';status.textContent=error.name==='AbortError'?'Parsing timed out. Select the file again to retry.':error.message;}}
      finally{clearTimeout(timeout);}
    });

    document.getElementById("btn-delete-resume")?.addEventListener("click", async () => {
      await chrome.storage.local.remove(["resumeText", "resumeFilename", "resumeParsedAt", "userSkills"]);
      await saveAccountPatch({ resumeText: "", resumeFilename: "", resumeFormatting:{}, resumeCategories:{},resumeSections:{},resumeParsedAt: 0, userSkills: [] });
      renderActiveTab();
    });

    document.getElementById("btn-save-handles")?.addEventListener("click", async () => {
      const raw = {
        leetcode: document.getElementById("h-lc").value.trim(),
        gfg: document.getElementById("h-gfg").value.trim(),
        codeforces: document.getElementById("h-cf").value.trim(),
        hackerrank: document.getElementById("h-hr").value.trim(),
      };
      const cleaned = {
        leetcode: cleanHandleJS(raw.leetcode),
        gfg: cleanHandleJS(raw.gfg),
        codeforces: cleanHandleJS(raw.codeforces),
        hackerrank: cleanHandleJS(raw.hackerrank),
      };
      await saveAccountPatch({ codingHandles: cleaned });
      const msg = document.getElementById("handle-msg");
      msg.textContent = "Saved profile URLs! Syncing live stats…";
      try {
        const out = await syncCodingHandles(cleaned);
        msg.textContent = out.ok ? "Synced live stats!" : (out.error || "Sync completed.");
      } catch (_e) {
        msg.textContent = "Saved profile URLs.";
      }
    });

    async function accountRequest(path, method = "GET") {
      const { backendSession } = await chrome.storage.session.get("backendSession");
      if (!backendSession?.access_token) throw new Error("Continue with Google to manage server records.");
      const response = await fetch(`${backendUrl}${path}`, {
        method, headers: { Authorization: `Bearer ${backendSession.access_token}` },
        signal: AbortSignal.timeout(15000)
      });
      if (!response.ok) throw new Error(`Account request failed (${response.status}). Sign in again if your session expired.`);
      return response.json();
    }
    document.getElementById("btn-export-data")?.addEventListener("click", async () => {
      try {
        const local = await chrome.storage.local.get(null);
        delete local.guestSession;
        const { backendSession } = await chrome.storage.session.get("backendSession");
        const server = backendSession?.access_token ? await accountRequest("/account/export") : null;
        const url = URL.createObjectURL(new Blob([JSON.stringify({ local, server }, null, 2)], { type: "application/json" }));
        const link = document.createElement("a"); link.href = url; link.download = "drive2hire-data.json"; link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (error) { alert(error.message); }
    });
    document.getElementById("btn-delete-server")?.addEventListener("click", async () => {
      if (!confirm("Delete your server account and its saved records? Browser-local data is deleted separately.")) return;
      try {
        await accountRequest("/account/me", "DELETE");
        await chrome.storage.session.remove("backendSession");
        alert("Server account deleted. Use Delete all local data to clear this browser too.");
      } catch (error) { alert(error.message); }
    });
    document.getElementById("btn-delete-all-data")?.addEventListener("click", async () => {
      if (confirm("Are you sure you want to delete all local data?")) {
        const {installationMeta,excludedHosts} = await chrome.storage.local.get(['installationMeta','excludedHosts']);
      await chrome.storage.local.clear();
      if (installationMeta) await chrome.storage.local.set({installationMeta});
      if(excludedHosts)await chrome.storage.local.set({excludedHosts});
        await chrome.storage.session.clear();
        await chrome.storage.local.set({ profile: { name: "", email: "", signedIn: false } });
        alert("All local data deleted.");
        renderActiveTab();
      }
    });
  }

  let rendering=false,renderAgain=false;
  async function renderActiveTab() {
    renderAgain=true;
    if(rendering)return;
    rendering=true;
    try{
      await Drive2Hire.localReady;
      do{
        renderAgain=false;
        const selected=activeTab;
        const renderer={Home:renderHome,Job:renderJob,Company:renderCompany,Coding:renderCoding,Settings:renderSettings}[selected];
        if(renderer)await renderer();
        if(selected!==activeTab){renderAgain=true;continue;}
        document.dispatchEvent(new CustomEvent('drive2hire:tab-rendered',{detail:{tab:selected}}));
        if(!initialViewResolved){initialViewResolved=true;resolveInitialView();}
      }while(renderAgain);
    }finally{rendering=false;}
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
  });

  chrome.storage.onChanged.addListener((_changes, areaName) => {
    const metadata=new Set(['backendSession','guestSession','demoSession','demoData','accountData','installationMeta','automaticJobReadingVersion']);
    if(Object.keys(_changes).every(key=>metadata.has(key)))return;
    // Saving an answer must not destroy the practice form and its feedback.
    if(areaName==='local' && activeTab==='Coding' && Object.keys(_changes).every(key=>['assessmentAnswers','accountData'].includes(key)))return;
    if(Object.keys(_changes).length===1 && 'liveCodingSession' in _changes){chrome.storage.session.get('liveCodingSession').then(({liveCodingSession})=>{const target=document.getElementById('live-coding-observation');if(target)target.textContent=formatCodingObservation(liveCodingSession);});return;}
    if (Object.keys(_changes).length === 1 && ("socraticAnswers" in _changes)) return;
    if (areaName === "local" || areaName === "session") renderActiveTab();
  });

  renderActiveTab();

  async function refreshBackendStatus() {
    if (!statusEl) return;
    const urlsToTry = [backendUrl, ...CANDIDATE_URLS.filter((u) => u !== backendUrl)];
    for (const url of urlsToTry) {
      try {
        const controller = new AbortController();
        const t = setTimeout(() => controller.abort(), 5000);
        const res = await fetch(`${url}/health`, { signal: controller.signal });
        clearTimeout(t);
        if (res.ok) {
          const data = await res.json();
          backendUrl = url;
          statusEl.textContent = data.database==='connected'?'Backend available':'Service available · account storage unavailable';
          statusEl.title = `Backend: ${data.status || "ok"}, database: ${data.database || "unknown"}`;
          statusEl.className = "status-online";
          return;
        }
      } catch (_err) { }
    }
    statusEl.textContent = "Service unavailable";
    statusEl.title = "Start the local Drive2Hire backend, then reopen the panel.";
    statusEl.className = "status-offline";
  }

  refreshBackendStatus();
  setInterval(refreshBackendStatus, 10000);
});
