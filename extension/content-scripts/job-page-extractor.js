// Drive2Hire on-demand page extractor, revision 0.5.33.
// Injected in Chrome's isolated world by the service worker, not at page load.
// Return a result (including failures) to the service worker.
(async function () {
  if((await chrome.storage.local.get("analysisConsent")).analysisConsent!==true)return {ok:false,hint:"Enable job-page analysis consent in Settings first."};
  const pageUrl = document.URL;
  if(globalThis.Drive2HireSitePolicy && await Drive2HireSitePolicy.isExcluded(pageUrl))return {ok:false,hint:"This host is excluded in Drive2Hire settings."};
  function textOf(el) {
    return (el && el.innerText ? el.innerText : "").replace(/\s+/g, " ").trim();
  }

  function pickText(root, selectors) {
    for (let i = 0; i < selectors.length; i++) {
      const el = root.querySelector(selectors[i]);
      const t = textOf(el);
      if (t.length > 1 && t.length < 300) return t;
    }
    return "";
  }

  function pickLong(root, selectors) {
    for (let i = 0; i < selectors.length; i++) {
      const candidates=Array.from(root.querySelectorAll(selectors[i]));
      if(root.matches?.(selectors[i]))candidates.unshift(root);
      const nodes = candidates.filter(el=>!el.closest?.("aside, [class*='recommend'], [class*='similar-job'], [class*='suggested-job'], .job-card-container"));
      // Without an identified detail pane, multiple descriptions are ambiguous.
      if(root===document && nodes.length>1)return "";
      let best = "";
      nodes.forEach((el) => {
        const clone = el.cloneNode ? el.cloneNode(true) : el;
        clone.querySelectorAll?.("aside, nav, [class*='recommend'], [class*='similar-job'], [class*='similarJob'], [class*='suggested-job'], [data-testid*='recommend'], .jobs-similar-jobs, .job-card-container, .jobs-search-results-list").forEach(node=>node.remove());
        const t = stripMarkup(clone.innerHTML) || (clone.innerText || clone.textContent || "").trim();
        if (t.length > best.length) best = t;
      });
      if (best.length > 40) return best;
    }
    return "";
  }

  function stripMarkup(value) {
    if (!value) return "";
    const wrapper = document.createElement("div");
    wrapper.innerHTML = String(value)
      .replace(/<br\s*\/?>/gi, "\n")
      .replace(/<\/(p|div|li|h[1-6]|tr|section|article)>/gi, "\n");
    return (wrapper.textContent || wrapper.innerText || "")
      .replace(/[^\S\r\n]+/g, " ")
      .replace(/\n\s*\n+/g, "\n")
      .trim();
  }

  function expandCollapsibleSections(root) {
    // SAFETY: We NEVER dispatch synthetic clicks on the page. A real <a> element
    // clicked this way navigates LinkedIn and Chrome reloads the whole tab.
    // Instead we reveal collapsed content purely via DOM/CSS changes:

    // 1. Open <details> accordions without firing events.
    root.querySelectorAll("details:not([open])").forEach((d) => { d.open = true; });

    // 2. Neutralise CSS height clipping on common "show more" containers so the
    //    full innerText becomes readable (innerText respects overflow clipping).
    const clipSelectors = [
      ".show-more-less-html__markup",
      ".clamped-lines",
      "[class*='show-more']",
      "[class*='showMore']",
      "[class*='clamp']",
      "[class*='truncat']",
      "#job-description",
      ".jobs-description-content__text",
      ".jobsearch-JobComponent-description",
    ];
    for (const sel of clipSelectors) {
      try {
        root.querySelectorAll(sel).forEach((el) => {
          el.style.maxHeight = "none";
          el.style.overflow = "visible";
          el.style.webkitLineClamp = "unset";
          el.classList.remove("clamped-lines");
        });
      } catch (_e) { }
    }

    // Only explicit description expansion buttons are activated; never links,
    // generic "more" menus, application controls, or neighbouring job cards.
    for(const selector of ['button.jobs-description__footer-button','button.show-more-less-html__button','button[aria-controls="job-details"]']){
      root.querySelectorAll(selector).forEach(button=>{
        if(button.tagName==='BUTTON'&&!button.disabled&&/show more|see more|read more/i.test(button.innerText||button.getAttribute('aria-label')||'')&&button.getAttribute('aria-expanded')!=='true')button.click();
      });
    }
    // NOTE: Previously this function called el.click() on every "Show more"
    // button and role=tab element — that caused the LinkedIn page to navigate
    // or re-render when Re-analyze was pressed. Removed intentionally.
  }

  function extractDescription(root, structuredJob) {
    const structured = stripMarkup(structuredJob.description);
    if (structured.length >= 80) return structured;

    const selected = pickLong(root, [
      ".jobs-description-content__text",
      ".jobs-description__content",
      ".jobs-description__container",
      "[data-testid='job-details-description']",
      "[data-test-id='job-description']",
      "[data-view-name='job-details-description']",
      "#job-description",
      ".description__text",
      ".jobs-box__html-content",
      "#job-details",
      ".jobs-description__container [class*='inline-show-more']",
      "[data-testid='job-description']",
      ".show-more-less-html__markup",
      ".jobs-description",
      ".jobsearch-JobComponent-description",
      ".dang-inner-html",
      "[data-testid*='job-description']",
      "[class*='job-description']",
    ]);
    if (selected.length >= 80) return selected;

    // New LinkedIn layouts can use generated classes. Anchor to the exact
    // description heading and take its own section, never the page/main text.
    const headings=Array.from(root.querySelectorAll("h2, h3, [role='heading']"))
      .filter(node=>/^(about the job|job description)$/i.test(textOf(node)) && !node.closest?.("aside, [class*='recommend'], [class*='similar-job'], .job-card-container"));
    if(headings.length===1){
      const heading=headings[0];
      let section=heading.closest?.('section, article');
      if(!section||section===root||section===document.body){
        section=heading.parentElement;
        for(let depth=0;depth<3&&section&&textOf(section).length<100;depth++)section=section.parentElement;
      }
      if(section&&section!==document.body&&section!==document&&section.tagName!=='MAIN'){
        const clone=section.cloneNode(true);
        clone.querySelectorAll("aside, nav, script, style, button, [class*='recommend'], [class*='similar-job'], .job-card-container").forEach(node=>node.remove());
        const text=(stripMarkup(clone.innerHTML)||clone.innerText||'').trim();
        const marker=text.search(/(?:about the job|job description)/i);
        if(marker>=0){
          const description=text.slice(marker).replace(/^(about the job|job description)\s*[:\-]?\s*/i,'')
            .split(/(?:^|\n)\s*(?:similar jobs|recommended jobs|jobs you may be interested in|people also viewed|about the company|meet the hiring team)\s*(?:\n|$)/i)[0].trim();
          if(description.length>=80)return description;
        }
      }
    }
    // Never fall back to main/body: they may contain many unrelated vacancies.
    return "";
  }

  function collectPageSkills(root, structuredJob) {
    const names = [];
    const seen = new Set();
    const JUNK_SKILL_RE = /^(?:easy apply|apply|save|follow|message|job summary|roles?|responsibilit\w*|qualifications?|requirements?|how you match|skills?|see more|show more|show less|about\s+(?:the\s+)?(?:company|job|us)|chart|points|applicant|seniority|education|level|kochi|kerala|india|bangalore|hyderabad|pune|mumbai|delhi|on-site|hybrid|remote|\d+:\d+|\d+\s*years?)$/i;
    const VERB_START_RE = /^(?:build|deliver|support|collaborate|write|participate|apply|following|translate|develop|ensure|maintain|manage|work|lead|create|design|review|test|deploy|optimize|scale)\b/i;

    function add(raw) {
      let t = String(raw || "").replace(/\s+/g, " ").trim();
      t = t.replace(/^(add|remove)\s+/i, "").replace(/\s+(skill|match(es)?)$/i, "").trim();
      if (t.length < 2 || t.length > 35) return;
      if (t.split(" ").length > 4) return;
      if (JUNK_SKILL_RE.test(t) || VERB_START_RE.test(t)) return;
      if (/[\n\r]|(?:\d{2,}:\d{2,})|00:00/i.test(t)) return;
      const key = t.toLowerCase();
      if (seen.has(key)) return;
      seen.add(key);
      names.push(t);
    }

    const ld = structuredJob && (structuredJob.skills || structuredJob.skill || structuredJob.knownList);
    if (typeof ld === "string") ld.split(/[,;|/]/).forEach(add);
    else if (Array.isArray(ld)) ld.forEach((item) => add(typeof item === "string" ? item : item && (item.name || item.value)));

    const chipSelectors = [
      "[data-test-skill]",
      "[data-testid*='skill-chip']",
      "span.job-details-how-you-match__skills-item-subtitle",
      ".job-details-preferences-and-skills__pill",
      ".skills-section .chip",
      "span[class*='skill-chip']",
      "[class*='skill-badge']",
      "[class*='how-you-match'] span[class*='skill']",
    ];
    for (const sel of chipSelectors) {
      try {
        root.querySelectorAll(sel).forEach((el) => {
          const label = (el.getAttribute("aria-label") || "").trim();
          if (label && /skill/i.test(label)) add(label.replace(/skills?/ig, " ").trim());
          add(el.innerText || el.textContent || "");
        });
      } catch (_e) { }
    }
    return names.slice(0, 30);
  }

  function extractLocation(root) {
    const selectors = [
      '.job-details-jobs-unified-top-card__primary-description-container',
      '.jobs-unified-top-card__primary-description',
      '.topcard__flavor--bullet',
      '.jobLocationText',
      '[data-testid="inlineHeader-companyLocation"]',
      '[data-testid*="location"]',
      '[class*="job-location"]',
      '[class*="location"]',
      ".job-details-jobs-unified-top-card__bullet",
      ".jobs-unified-top-card__bullet",
      ".jobsearch-JobInfoHeader-subtitle > div:nth-child(2)",
    ];
    for (const selector of selectors) {
      const nodes = root.querySelectorAll(selector);
      for (const node of nodes) {
        const parts = textOf(node)
          .split(/\s*[·|•]\s*/)
          .map((part) => part.trim())
          .filter((part) => part && !/^(on-site|hybrid|remote|easy apply|apply)$/i.test(part));
        const locationText = parts.find((part) =>
          /\b(remote|work from home|india|united states|uk|canada|australia|bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|kozhikode|calicut|indore|new york|london)\b/i.test(part)
        );
        if (locationText && locationText.length < 160) return locationText;
        if(/primary-description|flavor--bullet|jobLocationText|companyLocation/.test(selector)){
          const candidate=parts.find(part=>part.length>2&&part.length<120&&!/applicant|ago|repost|promot|full.time|part.time|internship/i.test(part));
          if(candidate)return candidate;
        }
      }
    }
    const labeled = (root.innerText || "").match(/(?:location|based in|勤務地)\s*[:\-]\s*([^\n]{2,120})/i);
    return labeled ? labeled[1].trim() : "";
  }

  function meta(name) {
    const el =
      document.querySelector(`meta[property="${name}"]`) ||
      document.querySelector(`meta[name="${name}"]`);
    return el && el.content ? el.content.trim() : "";
  }

  function jsonLdJobs() {
    const jobs = [];
    document.querySelectorAll('script[type="application/ld+json"]').forEach((script) => {
      try {
        const value = JSON.parse(script.textContent || "");
        const items = Array.isArray(value) ? value : value?.["@graph"] || [value];
        items.filter((item) => item && (item["@type"] === "JobPosting" || item["@type"]?.includes?.("JobPosting"))).forEach((item) => jobs.push(item));
      } catch (_e) { }
    });
    return jobs;
  }

  function firstValue(values) {
    return values.find((value) => value && String(value).trim())?.toString().trim() || "";
  }

  function labeledValue(text, labels) {
    const labelPattern = labels.join("|");
    const match = (text || "").match(new RegExp(`(?:${labelPattern})\\s*[:\\-]\\s*([^\\n|]{2,160})`, "i"));
    return match ? match[1].trim() : "";
  }

  function jsonLdValue(job, key) {
    const value = job?.[key];
    if (!value) return "";
    if (typeof value === "string") return value.trim();
    if (typeof value === "number") return String(value);
    if (typeof value === "object") {
      return firstValue([value.name, value.value, value.minValue && `${value.minValue}-${value.maxValue || ""}`, value.currency && `${value.currency} ${value.value || ""}`]);
    }
    return "";
  }

  function looksLikeJob(text, url) {
    const blob = `${url} ${text}`.toLowerCase();
    return /job|career|hiring|vacancy|apply|must have|responsibilit|qualification|linkedin\.com\/jobs|naukri|indeed/.test(
      blob
    );
  }

  const url = pageUrl;
  let parsedUrl;
  try {
    parsedUrl = new URL(url);
  } catch (_e) {
    parsedUrl = null;
  }
  const isLinkedIn = !!parsedUrl && /(^|\.)linkedin\.com$/i.test(parsedUrl.hostname);
  const isLinkedInJobView =
    isLinkedIn && /^\/jobs\/view(?:\/|$)/i.test(parsedUrl.pathname);
  const jobId=parsedUrl?.searchParams.get('currentJobId')||parsedUrl?.pathname.match(/\/jobs\/view\/(\d+)/)?.[1];
  const jobs=jsonLdJobs();
  const matchingJobs=jobs.filter(job=>{
    const references=[job.url,job['@id'],job.identifier?.value].filter(Boolean).map(String);
    return references.some(value=>jobId?value===jobId||value.match(new RegExp('(?:/|=)'+jobId+'(?:[/?&#]|$)')):value.split(/[?#]/)[0]===url.split(/[?#]/)[0]);
  });
  const structuredJob=matchingJobs.length===1?matchingJobs[0]:(jobs.length===1&&![jobs[0].url,jobs[0]['@id'],jobs[0].identifier?.value].some(Boolean)?jobs[0]:{});
  const detailSelectors=['.jobs-search__job-details--container','.jobs-search__job-details','.scaffold-layout__detail','.jobsearch-JobComponent','#jobDetail','.job-details-page'];
  let root=null;
  for(const selector of detailSelectors){const candidate=document.querySelector(selector);if(candidate?.querySelector){root=candidate;break;}}
  // Generic sites may still expose an explicit job description or JobPosting.
  // Only dedicated description selectors are read even when the root is document.
  root=root||document;

  // LinkedIn search/list pages are NOT single job postings. If we extract from
  // them, the backend "guesses" skills from mixed listing text — exactly what
  // the user complained about ("Performance Optimization / Agile for everything").
  // Refuse such pages and ask for the full posting instead.
  const isFullPostingUrl =
    isLinkedInJobView ||
    /naukri\.com\/job-(?:details|description)/i.test(url) ||
    /indeed\.com\/viewjob/i.test(url) ||
    /glassdoor\..*\/j\/(view|detail)/i.test(url) ||
    /cutshort\.io\/jobs\/\d+/i.test(url) ||
    /foundit\.in\/job(?:search)?\/[^/]+\/job-/i.test(url) ||
    /instahyre\.com\/jobs\/[^/]+\/[^/]+/i.test(url);
  const isListingUrl =
    (isLinkedIn && /\/jobs\/search(?:-results)?(?:\/|$)/i.test(parsedUrl.pathname)) ||
    (isLinkedIn && /\/jobs\/search/i.test(parsedUrl.pathname) && !/jobDetails=/i.test(url)) ||
    (isLinkedIn && /\/jobs?$/i.test(parsedUrl.pathname) && parsedUrl.searchParams.has("currentJobId")) ||
    (/(naukri|indeed|glassdoor|cutshort|foundit|instahyre)\./.test(url) && !isFullPostingUrl);
  const hasLinkedInDetailPanel = !!(
    root.querySelector(".jobs-search__job-details--container") ||
    root.querySelector(".job-details-jobs-unified-top-card__container") ||
    root.querySelector("[class*='job-details']")
  );
  if (isListingUrl && !isFullPostingUrl && !hasLinkedInDetailPanel) {
    return {
      ok: false,
      reason: "not_a_single_job_posting",
      hint: "This is a LinkedIn job SEARCH page, not one job posting. Click the job title to open its FULL description panel/page, then press Re-analyze. We only extract skills from a single real job description.",
    };
  }

  let title = pickText(root, [
    "h1.job-details-jobs-unified-top-card__job-title",
    "h1.jobs-unified-top-card__job-title",
    ".jobs-search__job-details h1",
    ".scaffold-layout__detail h1",
    "h1.t-24",
    "h1.topcard__title",
    "h1.jd-header-title",
    ".jobsearch-JobInfoHeader-title",
    "h1",
  ]);
  if (!title) title = firstValue([structuredJob.title, meta("og:title"), document.title]).split("|")[0].split("-")[0].trim();

  let company = pickText(root, [
    ".job-details-jobs-unified-top-card__company-name a",
    ".jobs-unified-top-card__company-name a",
    ".job-details-jobs-unified-top-card__company-name",
    ".jobs-unified-top-card__company-name",
    ".topcard__org-name-link",
    ".jd-header-comp-name",
    "a[href*='/company/']",
  ]);
  if (!company) {
    const compLink = root.querySelector('a[href*="/company/"]');
    if (compLink && compLink.innerText) company = compLink.innerText.trim();
  }
  if (!company) {
    const og = meta("og:site_name");
    if (og && !/linkedin|naukri|indeed|google/i.test(og)) company = og;
  }
  if (!company) {
    company = firstValue([jsonLdValue(structuredJob, "hiringOrganization"), structuredJob.hiringOrganization?.name]);
  }
  if (company) {
    company = company
      .split("\n")[0]
      .split("·")[0]
      .split("—")[0]
      .replace(/Save|Actively reviewing|Easy Apply|Promoted by hirer|Over \d+ applicants/gi, "")
      .trim();
  }

  let jobLocation = extractLocation(root);

  let workMode = "";
  const headerText=pickText(root,['.job-details-jobs-unified-top-card__primary-description-container','.job-details-jobs-unified-top-card__tertiary-description-container','.jobs-unified-top-card__primary-description','.topcard__flavor--bullet']);
  const pageText = headerText+'\n'+(root===document ? stripMarkup(structuredJob.description) : (root.textContent || root.innerText || ""));
  const modeMatch = pageText.match(/\b(On-site|Hybrid|Remote|Work from home)\b/i);
  if (modeMatch) workMode = modeMatch[1];

  const structuredLocation = typeof structuredJob.jobLocation === "object"
    ? firstValue([structuredJob.jobLocation.address?.addressLocality, structuredJob.jobLocation.address?.addressRegion, structuredJob.jobLocation.name])
    : jsonLdValue(structuredJob, "jobLocation");
  jobLocation = firstValue([jobLocation, structuredLocation, labeledValue(pageText, ["location", "based in", "勤務地"])])
    .replace(/\s+/g, " ").trim();
  workMode = firstValue([workMode, structuredJob.jobLocationType, labeledValue(pageText, ["work mode", "workplace type"])])
    .replace(/^TELECOMMUTE$/i, "Remote");

  const salary = firstValue([
    jsonLdValue(structuredJob, "baseSalary"),
    jsonLdValue(structuredJob, "salary"),
    labeledValue(pageText, ["salary", "compensation", "pay range"]),
  ]);
  const experience = firstValue([
    labeledValue(pageText, ["experience", "years of experience", "experience required"]),
    jsonLdValue(structuredJob, "experienceRequirements"),
    pageText.match(/(?:minimum|at least)\s+(\d+(?:\.\d+)?)\s+years?\s+of\s+experience/i)?.[0],
  ]);
  const employmentType = firstValue([
    jsonLdValue(structuredJob, "employmentType"),
    labeledValue(pageText, ["employment type", "job type", "contract type"]),
    pageText.match(/\b(full[- ]time|part[- ]time|contract|internship|temporary)\b/i)?.[1],
  ]);

  function extractAboutCompany(root, structuredJob) {
    if (structuredJob && structuredJob.hiringOrganization && typeof structuredJob.hiringOrganization === "object") {
      const orgDesc = structuredJob.hiringOrganization.description;
      if (typeof orgDesc === "string" && orgDesc.trim().length >= 25) {
        return stripMarkup(orgDesc).slice(0, 3000);
      }
    }

    const selectors = [
      ".jobs-company__description",
      ".jobs-company-profile__description",
      ".jobs-company-profile",
      "[data-test-employer-short-description]",
      "[data-test-company-description]",
      ".jobs-company__box .jobs-box__html-content",
      ".jobs-company__box",
      ".org-about-us-organization-description__text",
      "[data-test-id='about-us__description']",
      ".about-company",
      ".comp-info-detail",
      "[class*='about-company']",
      "[class*='aboutCompany']",
      "[class*='company-about']",
      "[class*='company-description']",
      "[data-testid='company-description']",
      ".jobsearch-CompanyAvatar-description",
      ".employer-overview",
    ];

    for (const sel of selectors) {
      try {
        const el = root.querySelector(sel);
        if (el) {
          let t = stripMarkup(el.innerHTML) || (el.innerText || "").trim();
          t = t.replace(/^(?:About\s+(?:the\s+)?(?:company|us)|Company\s+Overview|Who\s+we\s+are)\s*[:\-]?\s*/i, "").trim();
          if (t.length >= 25) {
            return t.slice(0, 3000);
          }
        }
      } catch (_e) { }
    }

    const headings = root.querySelectorAll("h2, h3, h4, h5, strong, [class*='heading']");
    for (const h of headings) {
      const ht = (h.innerText || "").trim();
      if (/^(?:About\s+(?:the\s+)?(?:Company|Us|Org(?:anization)?)|Company\s+Overview|Who\s+We\s+Are|About\s+[A-Za-z0-9\s.]+)\b/i.test(ht) && ht.length < 80) {
        let sibling = h.nextElementSibling;
        let collected = "";
        while (sibling && collected.length < 1500) {
          if (/^H[1-6]$/i.test(sibling.tagName)) break;
          const st = (sibling.innerText || "").trim();
          if (st) collected += (collected ? "\n\n" : "") + st;
          sibling = sibling.nextElementSibling;
        }
        if (collected.length >= 30) {
          return collected.slice(0, 3000);
        }
        const parentText = (h.parentElement?.innerText || "").trim();
        if (parentText.length > ht.length + 30) {
          const cleaned = parentText.replace(ht, "").trim();
          if (cleaned.length >= 30) return cleaned.slice(0, 3000);
        }
      }
    }

    const fullText = root===document ? "" : (root.innerText || "");
    const match = fullText.match(/(?:About\s+(?:the\s+)?(?:Company|Us)|Company\s+Overview|Who\s+We\s+Are)\s*[:\-]?\s*\n+([^\n]+(?:\n+[^\n]+){1,6})/i);
    if (match && match[1] && match[1].trim().length >= 30) {
      return match[1].trim().slice(0, 3000);
    }

    return "";
  }

  function extractCompanyFollowers(root) {
    const selectors = [
      ".jobs-company__box", ".jobs-company-profile", ".topcard__org-info"
    ];

    for (const sel of selectors) {
      try {
        const nodes = root.querySelectorAll(sel);
        for (const node of nodes) {
          const text = (node.innerText || node.textContent || "").replace(/\s+/g, " ").trim();
          const m = text.match(/\b([\d,.]+\s*(?:[kKmMbB]|thousand|million)?\+?\s+followers?)\b/i);
          if (m && m[1]) {
            return m[1].trim();
          }
        }
      } catch (_e) { }
    }

    return "";
  }

  // Reveal only the active detail pane, never unrelated page sections.
  if(root!==document)expandCollapsibleSections(root);
  else for(const selector of ['.jobs-description','.jobs-description__container','#job-details','.description__text']){const description=document.querySelector(selector);if(description?.querySelectorAll)expandCollapsibleSections(description);}
  await new Promise(resolve => setTimeout(resolve, 150));
      let jd = extractDescription(root, structuredJob);
      // LinkedIn may render the description after its top card. Wait briefly
      // for that selected pane rather than widening extraction to suggestions.
      for(let retry=0;jd.length<80&&retry<8;retry++){
        await new Promise(resolve=>setTimeout(resolve,300));
        for(const selector of detailSelectors){const candidate=document.querySelector(selector);if(candidate?.querySelector){root=candidate;break;}}
        jd=extractDescription(root,structuredJob);
      }
      const pageSkills = collectPageSkills(root, structuredJob);
      const aboutCompany = extractAboutCompany(root, structuredJob);
      const companyFollowers = extractCompanyFollowers(root);
  return buildResult(jd, pageSkills, aboutCompany, companyFollowers);

  function buildResult(jd, pageSkills, aboutCompany, companyFollowers) {
    if (jd.length > 40000) jd = jd.slice(0, 40000);

    const hasJdMarkers = /must have skills|about the job|job description|key responsibilities|minimum qualifications|responsibilities|qualifications|requirements|skills/i.test(jd);
    const isJobListing = isLinkedIn || /linkedin\.com|naukri\.com|indeed\.com|glassdoor\..*job|foundit\.in|instahyre\.com/i.test(url);

    // On LinkedIn's split search layout the URL stays a /jobs/search URL while the
    // right panel shows ONE posting. Detect that via the dedicated detail-panel
    // containers and treat it as a valid single-job extraction.
    const hasDetailPanel = !!(
      root.querySelector(".jobs-search__job-details--container") ||
      root.querySelector("div[data-chakra-component='Main']") ||
      root.querySelector(".job-details-jobs-unified-top-card__container") ||
      root.querySelector(".jobs-unified-top-card") ||
      root.querySelector("#job-details") ||
      root.querySelector("[class*='job-details']") ||
      root.querySelector(".scaffold-layout__detail")
    );

    if (!isLinkedInJobView && !isJobListing && !hasJdMarkers && !hasDetailPanel) {
      return {
        ok: false,
        reason: "not_a_job_posting",
        hint: "This is not a job posting. Open a single job (e.g. linkedin.com/jobs/view/...) then Analyze.",
      };
    }

    if (jd.length < 50) {
      return {
        ok: false,
        reason: "description_not_found",
        hint: "Open the full details of one job and expand its description, then try again. Suggested jobs are not analysed.",
      };
    }

    console.log("[JOB EXTRACTOR]", {
      URL: url,
      TITLE: title || "Not found",
      COMPANY: company || "Not found",
      LOCATION: jobLocation || "Not found",
      WORK_MODE: workMode || "Not found",
      ABOUT_COMPANY_LENGTH: (aboutCompany || "").length,
      COMPANY_FOLLOWERS: companyFollowers || "Not found",
      JD_LENGTH: jd.length,
      SOURCE: "DOM",
    });

    return {
      ok: true,
      payload: {
        title: title || "",
        company: company || "",
        location: jobLocation || "",
        work_mode: workMode || "",
        salary: salary || "",
        experience: experience || "",
        employment_type: employmentType || "",
        about_company: aboutCompany || "",
        company_followers: companyFollowers || "",
        jd,
        page_skills: pageSkills || [],
        source: url,
        is_job_like: looksLikeJob(jd, url),
      },
    };
  }
})().catch(error => ({ok:false,reason:'extraction_failed',hint:'The job page could not be read: '+(error?.message || 'unknown extraction error')}));
