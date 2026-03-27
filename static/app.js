const SAMPLE_RESUME = `Priya Sharma
Aspiring AI/ML engineer with 2 years of experience building recommendation and NLP workflows.
Worked with Python, machine learning, NLP, SQL, Docker, AWS, and API design.
Built a semantic job matcher for students, deployed ranking APIs, and monitored model quality.
Completed coursework in PyTorch and created dashboards to explain match scores to recruiters.`;

const API_BASE = resolveApiBase();

const state = {
  dashboard: null,
};

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("resume-form");
  const sampleButton = document.getElementById("sample-button");

  sampleButton.addEventListener("click", loadSampleResume);
  form.addEventListener("submit", handleAnalysisSubmit);
  setupUploadField();

  updateBackendStatus("Checking backend", "backend-pending");
  setText("asset-status", "Stylesheet linked to index");
  checkBackendHealth();
  loadDashboard();
});

function resolveApiBase() {
  const { protocol, hostname, port, origin } = window.location;
  const isLocalPreviewHost = hostname === "127.0.0.1" || hostname === "localhost";
  const isPreviewPort = port && port !== "8000";

  if (protocol === "file:" || (isLocalPreviewHost && isPreviewPort)) {
    return "http://127.0.0.1:8000/api";
  }

  return `${origin}/api`;
}

async function loadDashboard() {
  try {
    const response = await fetch(apiUrl("/dashboard"));
    if (!response.ok) {
      throw new Error("Dashboard request failed.");
    }
    const payload = await readJsonResponse(response);
    state.dashboard = payload;
    renderDashboard(payload);
    updateBackendStatus("Backend connected", "backend-ok");
  } catch (error) {
    console.error("Failed to load dashboard", error);
    updateBackendStatus("Backend unavailable", "backend-error");
  }
}

function renderDashboard(payload) {
  const { summary, jobs, candidates } = payload;

  setText("metric-jobs", summary.total_jobs);
  setText("metric-candidates", summary.total_candidates);
  setText("metric-readiness", `${summary.placement_readiness}%`);
  setText("market-note", summary.market_note);

  renderTags("demand-tags", summary.top_demanded_skills.slice(0, 4));
  renderTags("top-demanded", summary.top_demanded_skills);
  renderTags("top-available", summary.top_available_skills);
  renderFeaturedMatches(summary.featured_matches);
  renderJobs(jobs);
  renderCandidateWall(candidates);
}

function renderFeaturedMatches(matches) {
  const container = document.getElementById("featured-matches");
  container.innerHTML = matches
    .map(
      (match) => `
        <article class="featured-item">
          <strong>${match.candidate_name}</strong>
          <p>${match.job_title} · ${match.company}</p>
          <div class="candidate-row">
            <span>${match.readiness_label}</span>
            <strong>${match.score}%</strong>
          </div>
        </article>
      `,
    )
    .join("");
}

function renderJobs(jobs) {
  const container = document.getElementById("job-grid");
  container.innerHTML = jobs
    .map((job) => {
      const candidateRows = job.top_candidates
        .map(
          (candidate) => `
            <div class="candidate-row">
              <div>
                <strong>${candidate.candidate_name}</strong>
                <div class="candidate-meta">${candidate.headline}</div>
                <div class="candidate-meta">${candidate.matched_skills.slice(0, 3).join(" · ") || "Emerging signals"}</div>
              </div>
              <div>
                <span class="badge">${candidate.readiness_label}</span>
                <div class="candidate-meta">${candidate.score}%</div>
              </div>
            </div>
          `,
        )
        .join("");

      return `
        <article class="job-card">
          <div class="job-head">
            <div>
              <h3>${job.title}</h3>
              <p class="job-meta">${job.company} · ${job.location} · ${job.work_mode}</p>
            </div>
            <span class="badge">${job.average_score}% avg</span>
          </div>
          <p>${job.summary}</p>
          <div class="job-insights">
            <div class="candidate-row">
              <div>
                <strong>${job.ready_now_count}</strong>
                <div class="candidate-meta">ready-now candidates</div>
              </div>
              <div>
                <strong>${job.salary_range}</strong>
                <div class="candidate-meta">${job.experience_years}+ years</div>
              </div>
            </div>
            <div>
              <div class="candidate-meta">Urgent gaps in pipeline</div>
              <div class="tag-row">
                ${job.urgent_skills.map((skill) => `<span class="skill-tag">${skill}</span>`).join("") || '<span class="skill-tag">Healthy coverage</span>'}
              </div>
            </div>
            <div>
              <div class="candidate-meta">Top ranked candidates</div>
              ${candidateRows}
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderCandidateWall(candidates) {
  const container = document.getElementById("candidate-wall");
  container.innerHTML = candidates
    .map(
      (candidate) => `
        <article class="candidate-item">
          <div class="candidate-wall-header">
            <strong>${candidate.name}</strong>
            <span class="badge">${candidate.best_match_score}%</span>
          </div>
          <p>${candidate.headline}</p>
          <div class="candidate-meta">${candidate.best_match_title} · ${candidate.best_match_company}</div>
          <div class="tag-row">
            ${candidate.skills.map((skill) => `<span class="skill-tag">${skill}</span>`).join("")}
          </div>
        </article>
      `,
    )
    .join("");
}

async function handleAnalysisSubmit(event) {
  event.preventDefault();
  const button = document.getElementById("analyze-button");
  button.disabled = true;
  button.textContent = "Analyzing...";

  const formData = new FormData(event.currentTarget);
  const resumeText = String(formData.get("resume_text") || "").trim();
  const uploadedFile = formData.get("resume_file");
  const hasFile = uploadedFile instanceof File && uploadedFile.size > 0;
  const saveProfile = formData.get("save_profile") === "on";

  if (!resumeText && !hasFile) {
    window.alert("Please upload a resume file or paste resume text before analyzing.");
    button.disabled = false;
    button.textContent = "Analyze fit";
    return;
  }

  formData.set("save_profile", saveProfile ? "true" : "false");

  try {
    const response = await fetch(apiUrl("/analyze"), {
      method: "POST",
      body: formData,
    });
    const result = await readJsonResponse(response);
    if (!response.ok) {
      throw new Error(result.error || "Analysis failed.");
    }
    renderAnalysis(result);
    if (saveProfile) {
      await loadDashboard();
    }
  } catch (error) {
    console.error("Analysis failed", error);
    window.alert(error.message || "The resume could not be analyzed.");
  } finally {
    button.disabled = false;
    button.textContent = "Analyze fit";
  }
}

async function readJsonResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const bodyText = await response.text();

  if (!contentType.includes("application/json")) {
    if (bodyText.trim().startsWith("<!DOCTYPE") || bodyText.trim().startsWith("<html")) {
      throw new Error(
        "The frontend is hitting an HTML page instead of the API. If you are using VS Code Live Preview, start the backend on http://127.0.0.1:8000 and keep the frontend on the preview port.",
      );
    }
    throw new Error("The server returned a non-JSON response.");
  }

  try {
    return JSON.parse(bodyText);
  } catch (error) {
    throw new Error("The API returned invalid JSON.");
  }
}

function renderAnalysis(result) {
  document.getElementById("analysis-empty").hidden = true;
  document.getElementById("analysis-results").hidden = false;

  setText("candidate-name", result.candidate.name);
  setText("candidate-summary", result.candidate.summary);
  const sourceParts = [result.candidate.source_note || "Analyzed from pasted profile text."];
  if (result.candidate.uploaded_filename) {
    sourceParts.push(`File: ${result.candidate.uploaded_filename}`);
  }
  setText("candidate-source", sourceParts.join(" "));
  setText("candidate-readiness", result.candidate.readiness_band);
  setText("candidate-average-score", `${result.summary.average_score}%`);

  renderTags("candidate-skills", result.candidate.skills);

  const matchGrid = document.getElementById("match-grid");
  matchGrid.innerHTML = result.matches
    .map(
      (match) => `
        <article class="match-card">
          <h4>${match.title}</h4>
          <p class="match-meta">${match.company} · ${match.location} · ${match.work_mode}</p>
          <div class="score-line">
            <div class="candidate-row">
              <span>${match.readiness_label}</span>
              <strong>${match.score}%</strong>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width: ${match.score}%"></div></div>
          </div>
          <div class="candidate-meta">Matched skills</div>
          <div class="tag-row">
            ${match.matched_skills.map((skill) => `<span class="skill-tag">${skill}</span>`).join("") || '<span class="skill-tag">No strong overlap yet</span>'}
          </div>
          <div class="candidate-meta">Main gaps</div>
          <div class="tag-row">
            ${match.missing_skills.slice(0, 3).map((skill) => `<span class="skill-tag">${skill}</span>`).join("") || '<span class="skill-tag">Role-ready</span>'}
          </div>
          <p>${match.reasons[0] || match.narrative}</p>
        </article>
      `,
    )
    .join("");

  const prioritySkills = document.getElementById("priority-skills");
  prioritySkills.innerHTML = result.gap_analysis.priority_skills
    .map((skill) => `<li>${skill}</li>`)
    .join("");

  const learningPath = document.getElementById("learning-path");
  learningPath.innerHTML = result.gap_analysis.learning_path
    .map(
      (item) => `
        <div class="stack-item">
          <strong>${item.skill}</strong>
          <p>${item.action}</p>
          <div class="candidate-meta">${item.timeframe}</div>
        </div>
      `,
    )
    .join("");

  setText("coach-note", result.gap_analysis.coach_note);

  const careerTracks = document.getElementById("career-tracks");
  careerTracks.innerHTML = result.gap_analysis.career_tracks
    .map(
      (track) => `
        <article class="track-item">
          <strong>${track.role}</strong>
          <div class="candidate-meta">${track.company}</div>
          <div class="candidate-meta">${track.readiness_label} · ${track.score}%</div>
          <p>${track.why}</p>
        </article>
      `,
    )
    .join("");
}

function renderTags(targetId, items) {
  const container = document.getElementById(targetId);
  container.innerHTML = items.map((item) => `<span class="skill-tag">${item}</span>`).join("");
}

function setText(targetId, value) {
  document.getElementById(targetId).textContent = value;
}

function apiUrl(path) {
  return `${API_BASE}${path}`;
}

async function checkBackendHealth() {
  try {
    const response = await fetch(apiUrl("/health"));
    if (!response.ok) {
      throw new Error("Health check failed.");
    }
    updateBackendStatus("Backend connected", "backend-ok");
  } catch (error) {
    console.error("Backend health check failed", error);
    updateBackendStatus("Start python3 server.py", "backend-error");
  }
}

function updateBackendStatus(text, variantClass) {
  const badge = document.getElementById("backend-status");
  badge.textContent = text;
  badge.className = `backend-badge ${variantClass}`;
}

function loadSampleResume() {
  const form = document.getElementById("resume-form");
  form.elements.name.value = "Priya Sharma";
  form.elements.headline.value = "Aspiring AI/ML engineer with NLP project experience";
  form.elements.location.value = "Bengaluru, India";
  form.elements.preferred_roles.value = "AI/ML Engineer, Talent Intelligence Analyst";
  form.elements.resume_text.value = SAMPLE_RESUME;
  form.elements.resume_file.value = "";
  setFileMeta();
}

function setupUploadField() {
  const fileInput = document.getElementById("resume-file");
  const uploadZone = document.getElementById("upload-zone");

  fileInput.addEventListener("change", () => {
    const file = fileInput.files && fileInput.files[0] ? fileInput.files[0] : null;
    setFileMeta(file);
  });

  ["dragenter", "dragover"].forEach((eventName) => {
    uploadZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      uploadZone.classList.add("dragover");
    });
  });

  ["dragleave", "dragend", "drop"].forEach((eventName) => {
    uploadZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      uploadZone.classList.remove("dragover");
    });
  });

  uploadZone.addEventListener("drop", (event) => {
    const files = event.dataTransfer?.files;
    if (!files || !files.length) {
      return;
    }
    fileInput.files = files;
    setFileMeta(files[0]);
  });
}

function setFileMeta(file = null) {
  const meta = document.getElementById("file-meta");
  if (!file) {
    meta.textContent = "Accepted: PDF, DOCX, TXT, MD, RTF, DOC, CSV, or JSON. Max 5MB.";
    return;
  }
  const fileSizeKb = Math.max(1, Math.round(file.size / 1024));
  meta.textContent = `${file.name} selected · ${fileSizeKb} KB`;
}
