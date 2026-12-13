// BEGIN GENERATED WORKER DEPENDENCIES
// Public build configuration only. Never put client secrets or API keys here.
globalThis.Drive2HireConfig={apiBaseUrl:'http://127.0.0.1:8000',reviewMode:true};
// Installed-host policy shared by background, content scripts and side panel.
(() => {
 function normalize(value){let raw=String(value||'').trim().toLowerCase().replace(/^\*\./,'');if(!raw)return '';try{if(raw.includes('://'))raw=new URL(raw).hostname;}catch{return '';}raw=raw.replace(/\.$/,'');return /^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(raw)?raw:'';}
 function matches(url,hosts){try{const host=new URL(url).hostname.toLowerCase().replace(/\.$/,'');return (hosts||[]).some(value=>{const blocked=normalize(value);return blocked&&(host===blocked||host.endsWith('.'+blocked));});}catch{return false;}}
 async function isExcluded(url){const {excludedHosts=[]}=await chrome.storage.local.get('excludedHosts');return matches(url,excludedHosts);}
 globalThis.Drive2HireSitePolicy={normalize,matches,isExcluded};
})();
// END GENERATED WORKER DEPENDENCIES
const observationUploads=new Map();let progressSyncAt=0,progressSyncPending=false;
async function ensureSiteAllowed(url){if(globalThis.Drive2HireSitePolicy && await Drive2HireSitePolicy.isExcluded(url))throw Error('This host is excluded in Drive2Hire settings.');}
const CANDIDATE_URLS = [globalThis.Drive2HireConfig?.apiBaseUrl||'http://127.0.0.1:8000'];
let activeBackendUrl = null;
let backendCheckedAt=0;
const preparedJobs=new Map();

async function getBackendUrl() {
  // Quick re-check of cached URL first
  if (activeBackendUrl) {
    if(Date.now()-backendCheckedAt<30000)return activeBackendUrl;
    try {
      const c = new AbortController();
      const t = setTimeout(() => c.abort(), 2500);
      const res = await fetch(`${activeBackendUrl}/health`, { signal: c.signal });
      clearTimeout(t);
      if (res.ok) {backendCheckedAt=Date.now();return activeBackendUrl;}
    } catch (_e) {
      activeBackendUrl = null;
    }
  }

  // Probe all candidates
  for (const url of CANDIDATE_URLS) {
    try {
      const c = new AbortController();
      const t = setTimeout(() => c.abort(), 2500);
      const res = await fetch(`${url}/health`, { signal: c.signal });
      clearTimeout(t);
      if (res.ok) {
        activeBackendUrl = url;
        backendCheckedAt=Date.now();
        return url;
      }
    } catch (_e) { }
  }
  return CANDIDATE_URLS[0];
}

const ANALYZER_VERSION = "2026-10-16-live-v11";
const GOOGLE_CLIENT_ID = '';
let googleSignInPromise = null;
let googleLinkRequested=false;

const runSafe = (label, task) => {
  Promise.resolve()
    .then(task)
    .catch((err) => {
      console.error(`[${label}]`, err);
    });
};

if (chrome.sidePanel?.setPanelBehavior) {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch((err) => {
    console.error("[sidePanel]", err);
  });
}

function notifySidePanel(message) {
  try {
    chrome.runtime.sendMessage(message, () => {
      void chrome.runtime.lastError;
    });
  } catch (_e) { }
}

chrome.tabs.onActivated.addListener(({ tabId }) => {
  runSafe("tabActivated", async () => {
    await chrome.storage.session.set({ linkedTabId: tabId });
    try {
      const tab = await chrome.tabs.get(tabId);
    } catch (_e) { }
    analysisGeneration += 1;
    await chrome.storage.session.remove(["liveAnalysis", "liveJobData", "liveAnalysedAt"]);
    notifySidePanel({ type: "activeJobChanged", tabId });
  });
});

const JOB_URL_HINT = /linkedin\.com\/jobs|naukri\.com|indeed\.com|glassdoor\..*job|cutshort|foundit|instahyre|wellfound|jobstreet|careerbuilder|dice\.com|ziprecruiter|\/jobs?\/|\/job\/|\/careers?\/|job_id=|postingid/i;

async function isLikelyJobTab(tabId) {
  try {
    const tab = await chrome.tabs.get(tabId);
    return JOB_URL_HINT.test(tab.url || "");
  } catch (_e) {
    return false;
  }
}

chrome.runtime.onInstalled.addListener(() => {
  runSafe("onInstalled", async () => {
    await chrome.storage.local.remove(["lastJobAnalysis", "lastJobData"]);
    await chrome.storage.local.set({ googleClientId: GOOGLE_CLIENT_ID });
    const stored = await chrome.storage.local.get(["userSkills", "profile"]);
    if (!stored.userSkills) {
      await chrome.storage.local.set({ userSkills: [] });
    }
    if (!stored.profile) {
      await chrome.storage.local.set({
        profile: { name: "", email: "", signedIn: false },
      });
    }
  });
});

async function analyseJob(payload, userSkills, previousSkills) {
  const stored = await chrome.storage.local.get([
    "resumeText", "resumeFormatting",
    "codingStats",
    "githubRepos",
    "projects",
    "proficiencyAnswers",
    "useLLM",
  ]);
  let githubEvidence = "";
  try {
    const repos = (stored.githubRepos || []).filter(r=>r.evidence_eligible !== false);
    githubEvidence = Array.isArray(repos)
      ? repos
        .map(
          (r) =>
            `${r.name || ""} ${r.description || ""} ${(Array.isArray(r.languages) ? r.languages : Object.keys(r.languages || {})).join(" ")} ${(r.frameworks || []).join(" ")}`
        )
        .join("\n")
      : String(stored.githubRepos || "");
  } catch (_e) { }
  // Projects are derived from connected GitHub repositories, not manually pasted descriptions.
  const projectEvidence = "";

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 45000);
  const baseUrl = await getBackendUrl();
  let {backendSession}=await chrome.storage.session.get('backendSession');
  if(!backendSession)backendSession=(await chrome.storage.local.get('guestSession')).guestSession;
  let response;
  try {
    response = await fetch(`${baseUrl}/job/analyse`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(backendSession?.access_token?{Authorization:'Bearer '+backendSession.access_token}:{}) },
      signal: controller.signal,
      body: JSON.stringify({
        use_llm: stored.useLLM === true && payload.fastAnalysis !== true,
        require_llm: stored.useLLM === true && payload.fastAnalysis !== true,
        interview_answers: payload.interviewAnswers || {},
        skill_experience: payload.skillExperience || {},
        interview_language: payload.interviewLanguage || "English",
        title: payload.title || "",
        company: payload.company || "",
        jd: payload.jd || "",
        location: payload.location || "",
        work_mode: payload.work_mode || "",
        salary: payload.salary || "",
        experience: payload.experience || "",
        employment_type: payload.employment_type || "",
        about_company: payload.about_company || "",
        company_followers: payload.company_followers || "",
        is_job_like: payload.is_job_like,
        page_url: payload.source || "",
        user_skills: userSkills || [],
        resume_text: stored.resumeText || "",
        resume_formatting: stored.resumeFormatting || {},
        coding_stats: stored.codingStats || {},
        github_evidence: githubEvidence,
        project_evidence: projectEvidence,
        proficiency_answers: stored.proficiencyAnswers || {},
        previous_skills: previousSkills || [],
        page_skills: payload.page_skills || [],
      }),
    });
  } catch (err) {
    if (err.name === "AbortError") {
      throw new Error(
        "Analysis timed out. Check that the backend server is running in your terminal."
      );
    }
    throw new Error(
      `Could not reach backend at ${baseUrl}. Run 'python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload' in terminal.`
    );
  } finally {
    clearTimeout(timeout);
  }
  if (!response.ok) {
    throw new Error(`API ${response.status}: ${await response.text()}`);
  }
  return response.json();
}

let analysisGeneration = 0;
async function publishAnalysis(analysis){
  await chrome.storage.session.set({liveAnalysis:analysis,liveAnalysedAt:Date.now()});
  chrome.runtime.sendMessage({type:'analysisComplete',ok:true,analysis},()=>{void chrome.runtime.lastError;});
}

async function refineCurrentJob(message){
  const snapshot=await chrome.storage.session.get(['liveAnalysis','liveJobData']);
  const id=message.analysisId;
  if(!id||snapshot.liveAnalysis?.analysis_id!==id)return {ok:false,superseded:true,error:'Analysis replaced'};
  const tab=await resolveTargetTab(message.tabId);
  if(tab?.url!==message.expectedPageUrl)return {ok:false,superseded:true,error:'Job page changed'};
  await ensureSiteAllowed(tab.url);
  const generation=analysisGeneration;
  const local=await chrome.storage.local.get(['analysisConsent','userSkills']);
  if(local.analysisConsent!==true)return {ok:false,superseded:true,error:'Analysis consent disabled'};
  const stillCurrent=async()=>{
    const current=await chrome.storage.session.get('liveAnalysis');
    const privacy=await chrome.storage.local.get('analysisConsent');
    const currentTab=await chrome.tabs.get(tab.id);
    return generation===analysisGeneration&&current.liveAnalysis?.analysis_id===id&&privacy.analysisConsent===true&&currentTab.url===message.expectedPageUrl;
  };
  try{
    const result=await analyseJob({...snapshot.liveJobData,fastAnalysis:false},local.userSkills||[],[]);
    if(!await stillCurrent())return {ok:false,superseded:true,error:'Analysis replaced'};
    Object.assign(result,{analyzer_version:ANALYZER_VERSION,analysis_id:id,analysis_phase:'complete',update_pending:false,initial_response_ms:snapshot.liveAnalysis.initial_response_ms});
    await publishAnalysis(result);
    return {ok:true,analysis:result};
  }catch(error){
    if(!await stillCurrent())return {ok:false,superseded:true,error:'Analysis replaced'};
    const result={...snapshot.liveAnalysis,update_pending:false,background_warning:'Some updates are unavailable. Your initial result is ready.'};
    await publishAnalysis(result);return {ok:true,analysis:result,update_failed:true};
  }
}
async function handleJobData(payload) {
  await ensureSiteAllowed(payload.source || "");
  const generation = ++analysisGeneration;
  const stored = await chrome.storage.local.get(["userSkills", "analysisConsent"]);
  if (stored.analysisConsent !== true) {
    throw new Error(
      "Please review and accept the privacy controls in Settings before analyzing a page."
    );
  }
  const { userSkills = [] } = stored;
  let previousSkills = [];
  try {
    const session = await chrome.storage.session.get([
      "liveAnalysis",
      "liveAnalysedAt",
    ]);
    const prev = session.liveAnalysis;
    if (prev && Array.isArray(prev.mandatory_skills)) {
      const sameJob =
        !payload.source ||
        !prev.page_url ||
        jobIdFromUrl(prev.page_url) === jobIdFromUrl(payload.source);
      if (sameJob) {
        previousSkills = [
          ...prev.mandatory_skills.map((s) => ({
            name: typeof s === "string" ? s : s.name,
            category: "required",
            evidence_text:
              (typeof s === "object" && s.evidence_text) || "",
          })),
          ...(prev.nice_to_have_skills || []).map((s) => ({
            name: typeof s === "string" ? s : s.name,
            category: "preferred",
            evidence_text:
              (typeof s === "object" && s.evidence_text) || "",
          })),
        ].filter((s) => s.name);
      }
    }
  } catch (_e) { }
  const started=Date.now();
  const analysis = await analyseJob(payload, userSkills, previousSkills);
  analysis.initial_response_ms=Date.now()-started;
  if (generation !== analysisGeneration) throw new Error("A newer analysis replaced this request. Analyze the current page again.");
  analysis.analyzer_version = ANALYZER_VERSION;
  analysis.analysis_id=generation+'-'+Date.now();
  analysis.update_pending=payload.fastAnalysis===true;
  analysis.analysis_phase=payload.fastAnalysis===true?'initial':'complete';
  await chrome.storage.session.set({
    liveJobData: payload,
    liveAnalysis: analysis,
    liveAnalysedAt: Date.now(),
  });
  await chrome.storage.local.remove(["lastJobAnalysis", "lastJobData"]);
  return analysis;
}

async function resolveTargetTab(preferredTabId) {
  if (preferredTabId) {
    try {
      const t = await chrome.tabs.get(preferredTabId);
      if (t && t.id) return t;
    } catch (_e) { }
  }
  let activeTabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  if (activeTabs[0]) return activeTabs[0];

  activeTabs = await chrome.tabs.query({ active: true, currentWindow: true });
  if (activeTabs[0]) return activeTabs[0];

  activeTabs = await chrome.tabs.query({ active: true });
  if (activeTabs[0]) return activeTabs[0];

  const bySession = await chrome.storage.session.get("linkedTabId");
  if (bySession.linkedTabId) {
    try {
      const t = await chrome.tabs.get(bySession.linkedTabId);
      if (t && t.id) return t;
    } catch (_e) { }
  }
  return undefined;
}

async function extractFromTab(tabId) {
  await ensureSiteAllowed((await chrome.tabs.get(tabId)).url);
  const injected = await chrome.scripting.executeScript({
    target: { tabId },
    world: "ISOLATED",
    files: ["shared/site-policy.js", "content-scripts/job-page-extractor.js"],
  });
  return injected && injected[0]
    ? injected[0].result
    : { ok: false, hint: "No extract result" };
}

function waitForPageUpdate(delayMs) {
  return new Promise((resolve) => setTimeout(resolve, delayMs));
}

async function extractFromTabWithRetry(tabId) {
  let lastResult = { ok: false, hint: "No extract result" };
  let lastError;
  for (let attempt = 0; attempt < 3; attempt += 1) {
    try {
      lastResult = await extractFromTab(tabId);
      if (lastResult?.ok) return lastResult;
    } catch (err) {
      lastError = err;
    }
    if (attempt < 2) await waitForPageUpdate(250);
  }
  if (lastError) throw lastError;
  return lastResult;
}

async function extractCompanyContext(tabId) {
  await ensureSiteAllowed((await chrome.tabs.get(tabId)).url);
  const injected = await chrome.scripting.executeScript({
    target: { tabId },
    func: () => {
      const url = window.location.href;
      let parsed;
      try {
        parsed = new URL(url);
      } catch (_e) {
        return { ok: false };
      }
      if (!/(^|\.)linkedin\.com$/i.test(parsed.hostname) || !/^\/company\//i.test(parsed.pathname)) {
        return { ok: false };
      }
      const text = (value) => (value || "").replace(/\s+/g, " ").trim();
      const candidates = [
        ".org-top-card-summary__title",
        ".org-top-card-summary-info-list__info-item",
        "h1",
      ];
      let company = "";
      for (const selector of candidates) {
        const element = document.querySelector(selector);
        const value = text(element?.innerText);
        if (value && value.length < 200) {
          company = value;
          break;
        }
      }
      if (!company) {
        const ogTitle = document.querySelector('meta[property="og:title"]')?.content;
        company = text(ogTitle).replace(/\s*\|\s*LinkedIn\s*$/i, "");
      }

      let followers = "";
      const followerSelectors = [
        ".org-top-card-summary-info-list__info-item",
        "[class*='followers']",
        ".artdeco-entity-lockup__subtitle",
      ];
      for (const sel of followerSelectors) {
        const els = document.querySelectorAll(sel);
        for (const el of els) {
          const t = text(el.innerText);
          const m = t.match(/\b([\d,.]+\s*(?:[kKmMbB]|thousand|million)?\+?\s+followers?)\b/i);
          if (m && m[1]) {
            followers = m[1].trim();
            break;
          }
        }
        if (followers) break;
      }
      if (!followers) {
        const pageMatch = document.body?.innerText?.match(/\b([\d,.]+\s*(?:[kKmMbB]|thousand|million)?\+?\s+followers?)\b/i);
        if (pageMatch && pageMatch[1]) followers = pageMatch[1].trim();
      }

      let about = "";
      const aboutSelectors = [
        ".org-about-us-organization-description__text",
        "[data-test-id='about-us__description']",
        ".org-grid__core-rail section p",
        "[class*='about-us']",
      ];
      for (const sel of aboutSelectors) {
        const el = document.querySelector(sel);
        if (el) {
          const t = text(el.innerText);
          if (t.length >= 25) {
            about = t.slice(0, 3000);
            break;
          }
        }
      }

      return {
        ok: !!company,
        company_name: company,
        page_title: company,
        page_url: url,
        about_company: about,
        company_followers: followers,
        page_text: text(document.body?.innerText).slice(0, 20000),
      };
    },
  });
  return injected?.[0]?.result || { ok: false };
}

const analysesInProgress = new Map();

async function analyseTabIdInternal(tabId, interviewAnswers = {}, skillExperience = {}, interviewLanguage = "English", fastAnalysis=false) {
  const { analysisConsent } = await chrome.storage.local.get("analysisConsent");
  if (!analysisConsent) {
    return {
      ok: false,
      error:
        "Review and accept the privacy controls in Settings before analyzing a page.",
    };
  }
  let tab;
  try {
    tab = await resolveTargetTab(tabId);
  } catch (_e) {
    return { ok: false, error: "No browser tab found." };
  }
  if (!tab?.id) return { ok: false, error: "No browser tab found." };
  if (/^chrome:|^chrome-extension:|^about:/i.test(tab.url || "")) {
    return {
      ok: false,
      error: "Open a normal website (not chrome:// pages), then Analyze.",
    };
  }

  const extractionGeneration = analysisGeneration;
  let result;
  try {
    const prepared=preparedJobs.get(tab.id);
    result = fastAnalysis && prepared?.url===tab.url && Date.now()-prepared.at<300000 ? {ok:true,payload:prepared.payload} : await extractFromTabWithRetry(tab.id);
  } catch (err) {
    try {
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        world: "ISOLATED",
        files: ["shared/site-policy.js", "content-scripts/job-page-extractor.js"],
      });
      result = await extractFromTabWithRetry(tab.id);
    } catch (_retryErr) {
      return {
        ok: false,
        error: `Could not read this page without reloading it (${err.message}). Open the full job description on the page and press Re-analyze again.`,
      };
    }
  }
  if (!result?.ok) {
    return {
      ok: false,
      error: result?.hint || "Could not read text from this page.",
    };
  }

  try {
    if (extractionGeneration !== analysisGeneration) throw new Error("The active page changed during extraction. Analyze the current page again.");
    const currentTab = await chrome.tabs.get(tab.id);
    if (currentTab.url !== tab.url) throw new Error("The page navigated during extraction. Analyze again.");
    const analysis = await handleJobData({...result.payload, interviewAnswers,skillExperience,interviewLanguage,fastAnalysis});
    return { ok: true, analysis };
  } catch (err) {
    return {
      ok: false,
      error: err.message || "Backend error. Is the server running?",
    };
  }
}

async function analyseTabId(tabId, interviewAnswers = {}, skillExperience = {}, interviewLanguage = "English",fastAnalysis=false) {
  const key = tabId || "active";
  if (analysesInProgress.has(key)) return analysesInProgress.get(key);
  const pending = analyseTabIdInternal(tabId, interviewAnswers,skillExperience,interviewLanguage,fastAnalysis).finally(() =>
    analysesInProgress.delete(key)
  );
  analysesInProgress.set(key, pending);
  return pending;
}


function jobIdFromUrl(u) {
  try {
    const url = new URL(u);
    const id =
      url.searchParams.get("currentJobId") ||
      url.searchParams.get("jobId") ||
      url.searchParams.get("postingId");
    if (id) return `${url.hostname}:id:${id}`;
    const viewMatch = url.pathname.match(/\/jobs\/view\/(\d+)/);
    if (viewMatch) return `${url.hostname}:id:${viewMatch[1]}`;
    return `${url.origin}${url.pathname}`;
  } catch (_e) {
    return u || "";
  }
}

chrome.tabs.onUpdated.addListener((tabId, changeInfo) => {
  if (changeInfo.status === 'complete') {
    runSafe('jobPageReady', async()=>{const {linkedTabId}=await chrome.storage.session.get('linkedTabId');if(linkedTabId===tabId)notifySidePanel({type:'activeJobChanged',tabId});});
  }
  if (!changeInfo.url && changeInfo.status !== "loading") return;
  runSafe("tabUpdated", async () => {
    const { linkedTabId } = await chrome.storage.session.get("linkedTabId");
    if (linkedTabId !== tabId) return;
    analysisGeneration += 1;
    await chrome.storage.session.remove(["liveAnalysis", "liveJobData", "liveAnalysedAt"]);
    notifySidePanel({ type: "activeJobChanged", tabId });
  });
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message?.type) return false;
  if (message.type === "liveCodingUpdate") {
    runSafe("liveCodingUpdate", async () => {
      await ensureSiteAllowed(_sender?.tab?.url || message.payload?.activeProblem?.url || "");
      const {codingTrackingConsent} = await chrome.storage.local.get('codingTrackingConsent');
      if (codingTrackingConsent !== true) return;
      const payload = message.payload || {};
      await chrome.storage.session.set({ liveCodingSession: payload });
      await chrome.storage.local.set({ liveCodingSession: payload });
      const now=Date.now();
      if(payload.sessionId && now-(observationUploads.get(payload.sessionId)||0)>30000){
        observationUploads.set(payload.sessionId,now);
        let {backendSession}=await chrome.storage.session.get('backendSession');
        if(!backendSession)backendSession=(await chrome.storage.local.get('guestSession')).guestSession;
        if(backendSession?.access_token){
          const base=await getBackendUrl();const {liveAnalysis}=await chrome.storage.session.get('liveAnalysis');
          const headers={'Content-Type':'application/json',Authorization:'Bearer '+backendSession.access_token};
          try{const response=await fetch(base+'/progress/observe',{method:'POST',headers,body:JSON.stringify({session_id:payload.sessionId,platform:payload.activeProblem.platform,problem_id:payload.activeProblem.problem_id,title:payload.activeProblem.problem_name,visible_seconds:payload.visibleSeconds||0,job_url:liveAnalysis?.page_url||''}),signal:AbortSignal.timeout(12000)});if(!response.ok)observationUploads.delete(payload.sessionId);}catch(_){observationUploads.delete(payload.sessionId);}
          if(!progressSyncPending && now-progressSyncAt>120000){progressSyncAt=now;progressSyncPending=true;fetch(base+'/progress/sync',{method:'POST',headers,body:'{}',signal:AbortSignal.timeout(60000)}).then(async response=>{if(response.ok){const value=await response.json();await chrome.storage.local.set({codingStats:value.stats||{},codingSyncedAt:Date.now(),progressUpdatedAt:Date.now()});}}).catch(console.info).finally(()=>{progressSyncPending=false;});}
        }
      }
    });
    sendResponse({ ok: true });
    return true;
  }
  if (message.type === "jobData") {
    sendResponse({ok:false,error:'Use the Analyze button and complete the job interview first.'});
    return false;
  }
  if (message.type === "prepareJobContext") {
    (async () => {
      const {analysisConsent} = await chrome.storage.local.get('analysisConsent');
      if (analysisConsent !== true) throw new Error('Enable analysis consent in Settings first.');
      const tab = await resolveTargetTab(message.tabId);
      if (!tab?.id || !/^https?:/i.test(tab.url || '')) throw new Error('Open a job website first.');
      let result;
      try { result = await extractFromTabWithRetry(tab.id); }
      catch (_) {
        await chrome.scripting.executeScript({target:{tabId:tab.id},world:'ISOLATED',files:['shared/site-policy.js','content-scripts/job-page-extractor.js']});
        result = await extractFromTabWithRetry(tab.id);
      }
      if (!result?.ok) throw new Error(result?.hint || 'Could not read this job page.');
      preparedJobs.set(tab.id,{url:tab.url,payload:result.payload,at:Date.now()});
      if(preparedJobs.size>8)preparedJobs.delete(preparedJobs.keys().next().value);
      return {ok:true,payload:result.payload,tabId:tab.id,page_url:tab.url};
    })().then(sendResponse).catch(error=>sendResponse({ok:false,error:error.message}));
    return true;
  }
  if (message.type === "analyseCurrentTab") {
    runSafe("analyseCurrentTab", async () => {
      try {
        if (message.expectedPageUrl) {
          const current = await resolveTargetTab(message.tabId);
          if (current?.url !== message.expectedPageUrl) throw new Error('The job page changed during your interview. Start analysis again.');
        }
        const response = await analyseTabId(message.tabId, message.interviewAnswers || {},message.skillExperience || {},message.interviewLanguage || "English",message.fastAnalysis===true);
        sendResponse(response);
      } catch (err) {
        sendResponse({ ok: false, error: err.message || String(err) });
      }
    });
    return true;
  }
  if(message.type==='refineCurrentJob'){
    refineCurrentJob(message).then(sendResponse).catch(error=>sendResponse({ok:false,error:error.message}));
    return true;
  }
  if (message.type === "getCompanyContext") {
    runSafe("getCompanyContext", async () => {
      try {
        const tab = await resolveTargetTab(message.tabId);
        if (!tab?.id) {
          sendResponse({ ok: false, error: "No browser tab found." });
          return;
        }
        sendResponse(await extractCompanyContext(tab.id));
      } catch (err) {
        sendResponse({ ok: false, error: err.message || String(err) });
      }
    });
    return true;
  }
  if (message.type === "ping") {
    runSafe("ping", async () => {
      const url = await getBackendUrl();
      try {
        const c = new AbortController();
        const t = setTimeout(() => c.abort(), 1500);
        const res = await fetch(`${url}/health`, { signal: c.signal });
        clearTimeout(t);
        sendResponse({ ok: res.ok, backend: url, online: res.ok });
      } catch (e) {
        sendResponse({
          ok: false,
          backend: url,
          online: false,
          error: e.message || String(e),
        });
      }
    });
    return true;
  }
  if (message.type === "googleSignIn") {
    runSafe("googleSignIn", async () => {
      try {
        googleLinkRequested=message.linkExisting===true;
        const user = await googleSignIn();
        sendResponse({ ok: true, user });
      } catch (err) {
        sendResponse({ ok: false, error: err.message || String(err) });
      }
    });
    return true;
  }
  if(message.type==='connectPrivateGitHub'){
    (async()=>{try{const base=await getBackendUrl();const {backendSession}=await chrome.storage.session.get('backendSession');const redirect=chrome.identity.getRedirectURL('google');const response=await fetch(base+'/github/private/start',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+backendSession?.access_token},body:JSON.stringify({redirect_uri:redirect})});const out=await response.json();if(!response.ok)throw Error(out.detail||'GitHub setup is incomplete.');const returned=await chrome.identity.launchWebAuthFlow({url:out.authorization_url,interactive:true});const parsed=new URL(returned);if(parsed.origin+parsed.pathname!==redirect||parsed.searchParams.get('github')!=='connected')throw Error('GitHub connection was not confirmed.');sendResponse({ok:true});}catch(e){sendResponse({ok:false,error:e.message});}})();return true;
  }
  return false;
});

async function googleSignIn() {
  if (googleSignInPromise) return googleSignInPromise;
  googleSignInPromise = completeGoogleSignIn();
  try {
    return await googleSignInPromise;
  } finally {
    googleSignInPromise = null;
  }
}

async function completeGoogleSignIn() {
  const baseUrl=await getBackendUrl();
  const redirectUri=chrome.identity.getRedirectURL('google');
  const {backendSession:priorSession}=await chrome.storage.session.get('backendSession');
  const begun=await fetch(baseUrl+'/auth/google/start',{method:'POST',headers:{'Content-Type':'application/json',...(priorSession?.access_token?{Authorization:'Bearer '+priorSession.access_token}:{})},body:JSON.stringify({redirect_uri:redirectUri,link_existing:googleLinkRequested})});
  if(!begun.ok){const error=await begun.json();throw Error(error.detail||'Google sign-in setup is incomplete.');}
  const start=await begun.json();
  const redirect=await chrome.identity.launchWebAuthFlow({url:start.authorization_url,interactive:true});
  const callback=new URL(redirect);
  if(callback.origin+callback.pathname!==redirectUri||callback.searchParams.get('state')!==start.state)throw Error('Google sign-in response did not match this request.');
  if(callback.searchParams.has('error'))throw Error('Google sign-in was cancelled or denied.');
  const user=await fetchGoogleUser(callback.searchParams.get('code'),start.state);
  const { backendSession: newBackendSession } = await chrome.storage.session.get("backendSession");
  const existing = await chrome.storage.local.get([
    "profile",
    "accountData",
    "userSkills",
    "resumeText", "resumeFormatting",
    "resumeFilename",
    "resumeParsedAt",
    "applications",
    "savedJobs",
    "codingHandles",
    "codingSessions",
    "codingStats",
    "codingSyncedAt",
    "analysisConsent",
    "actionPlanTasks",
  ]);
  const accountData = existing.accountData || {};
  if(!existing.profile?.id&&existing.profile?.email)accountData['legacy:'+existing.profile.email.toLowerCase()]=Object.fromEntries(Object.entries(existing).filter(([key])=>!['profile','accountData'].includes(key)));
  const userKey = "account:"+user.id;
  if(existing.profile?.id)accountData["account:"+existing.profile.id]={...(accountData["account:"+existing.profile.id]||{}),...Object.fromEntries(Object.entries(existing).filter(([key])=>!["profile","accountData"].includes(key)))};
  const legacyFields = {
    userSkills: existing.userSkills,
    resumeText: existing.resumeText,
    resumeFormatting: existing.resumeFormatting,
    resumeFilename: existing.resumeFilename,
    resumeParsedAt: existing.resumeParsedAt,
    applications: existing.applications,
    savedJobs: existing.savedJobs,
    codingHandles: existing.codingHandles,
    codingSessions: existing.codingSessions,
    codingStats: existing.codingStats,
    codingSyncedAt: existing.codingSyncedAt,
    analysisConsent: existing.analysisConsent,
    actionPlanTasks: existing.actionPlanTasks,
  };
  if (
    existing.profile?.email &&
    existing.profile.id === user.id &&
    !accountData[userKey]
  ) {
    accountData[userKey] = legacyFields;
  }
  if (existing.profile?.id !== user.id) {
    const {installationMeta,excludedHosts} = await chrome.storage.local.get(['installationMeta','excludedHosts']);
      await chrome.storage.local.clear();
      if (installationMeta) await chrome.storage.local.set({installationMeta});
      if(excludedHosts)await chrome.storage.local.set({excludedHosts});
    await chrome.storage.session.clear();
    await chrome.storage.local.set({
      googleClientId: GOOGLE_CLIENT_ID,
      accountData,
    });
  }
  const activeData = accountData[userKey] || {};
  await chrome.storage.local.remove('guestSession');
  await chrome.storage.session.set({ backendSession: newBackendSession });
  await chrome.storage.local.set({
    accountData,
    ...activeData,
    profile: {
      id: user.id,
      name: user.name,
      email: user.email,
      picture: user.picture,
      signedIn: true,
      provider: "google",
      google_id:user.google_id,
    },
  });
  return user;
}

async function fetchGoogleUser(code,state) {
  const baseUrl=await getBackendUrl();
  const response=await fetch(baseUrl+'/auth/google',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code,state}),signal:AbortSignal.timeout(20000)});
  if(!response.ok){const error=await response.json();throw Error(error.detail||'Google sign-in failed.');}
  const session=await response.json();
  await chrome.storage.session.set({backendSession:session});return session.user;
}

if(chrome.storage.onChanged)chrome.storage.onChanged.addListener((changes,area)=>{if(area==='local'&&changes.excludedHosts){analysisGeneration++;chrome.storage.session.remove(['liveAnalysis','liveJobData','liveCodingSession']);}});
