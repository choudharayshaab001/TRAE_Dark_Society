const API = "http://127.0.0.1:8000";

const state = {
  file: null,
};

const elements = {};

document.addEventListener("DOMContentLoaded", () => {
  elements.jobsStat = document.getElementById("jobsStat");
  elements.analysesStat = document.getElementById("analysesStat");
  elements.apiStatusText = document.getElementById("apiStatusText");
  elements.apiStatusBadge = document.getElementById("apiStatusBadge");
  elements.dropzone = document.getElementById("resumeDropzone");
  elements.resumeInput = document.getElementById("resumeInput");
  elements.selectedFile = document.getElementById("selectedFile");
  elements.skillsInput = document.getElementById("skillsInput");
  elements.analyzeBtn = document.getElementById("analyzeBtn");
  elements.clearBtn = document.getElementById("clearBtn");
  elements.demoFeedback = document.getElementById("demoFeedback");
  elements.resultsSection = document.getElementById("resultsSection");
  elements.resultSummary = document.getElementById("resultSummary");
  elements.skillsTags = document.getElementById("skillsTags");
  elements.matchesGrid = document.getElementById("matchesGrid");
  elements.gapsGrid = document.getElementById("gapsGrid");
  elements.careerTimeline = document.getElementById("careerTimeline");

  bindUI();
  checkAPI();
});

function bindUI() {
  elements.dropzone.addEventListener("dragover", (event) => {
    event.preventDefault();
    elements.dropzone.classList.add("is-active");
  });

  elements.dropzone.addEventListener("dragleave", () => {
    elements.dropzone.classList.remove("is-active");
  });

  elements.dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    elements.dropzone.classList.remove("is-active");
    const file = event.dataTransfer.files[0];
    if (file) {
      setSelectedFile(file);
    }
  });

  elements.resumeInput.addEventListener("change", (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
    }
  });

  elements.analyzeBtn.addEventListener("click", runAnalysis);
  elements.clearBtn.addEventListener("click", resetDemo);
}

async function checkAPI() {
  try {
    const response = await fetch(`${API}/api/stats`);
    if (!response.ok) {
      throw new Error("Backend unavailable");
    }

    const data = await readJsonResponse(response);
    elements.jobsStat.textContent = data.total_jobs;
    elements.analysesStat.textContent = data.total_analyses;
    elements.apiStatusText.textContent = "Online";
    elements.apiStatusBadge.textContent = "API Online";
    elements.apiStatusBadge.classList.remove("is-offline");
    elements.apiStatusBadge.classList.add("is-online");
  } catch (error) {
    elements.apiStatusText.textContent = "Offline";
    elements.apiStatusBadge.textContent = "API Offline";
    elements.apiStatusBadge.classList.remove("is-online");
    elements.apiStatusBadge.classList.add("is-offline");
  }
}

async function runAnalysis() {
  const inputText = elements.skillsInput.value.trim();
  const hasFile = Boolean(state.file);

  if (!hasFile && !inputText) {
    setFeedback("Upload a resume or paste your skills before running analysis.", true);
    return;
  }

  setBusy(true);
  setFeedback("Analyzing your profile and ranking the best-fit opportunities...", false);

  try {
    let response;

    if (hasFile) {
      const formData = new FormData();
      formData.append("file", state.file);
      response = await fetch(`${API}/api/analyze/resume`, {
        method: "POST",
        body: formData,
      });
    } else {
      response = await fetch(`${API}/api/analyze/text`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ skills: inputText }),
      });
    }

    const data = await readJsonResponse(response);
    if (!response.ok) {
      throw new Error(data.detail || "Analysis failed. Please try again.");
    }

    showResults(data);
    setFeedback("Analysis complete. Scroll down for your job matches and roadmap.", false);
    checkAPI();
  } catch (error) {
    setFeedback(error.message || "Unable to complete the analysis right now.", true);
  } finally {
    setBusy(false);
  }
}

function showResults(data) {
  const topMatch = data.matches[0];
  const summary = topMatch
    ? `Top match: ${topMatch.title} at ${topMatch.company} with a ${Math.round(topMatch.match_percentage)}% fit score.`
    : "Analysis complete.";

  elements.resultSummary.textContent = summary;
  renderExtractedSkills(data.extracted_skills);
  renderMatches(data.matches);
  renderGaps(data.gaps);
  renderCareerPath(data.career_path);
  elements.resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderExtractedSkills(skills) {
  if (!skills.length) {
    elements.skillsTags.innerHTML = '<span class="empty-state-pill">No skills were extracted.</span>';
    return;
  }

  elements.skillsTags.innerHTML = skills
    .map((skill) => `<span class="skill-tag">${escapeHtml(skill)}</span>`)
    .join("");
}

function renderMatches(matches) {
  if (!matches.length) {
    elements.matchesGrid.innerHTML = `
      <div class="empty-state-card">
        <strong>No job matches returned</strong>
        <p>Try adding more role-specific skills to improve matching quality.</p>
      </div>
    `;
    return;
  }

  elements.matchesGrid.innerHTML = matches
    .map((match) => {
      const matchedSkills = match.matched_skills.slice(0, 5).map((skill) => (
        `<span class="match-tag">${escapeHtml(skill)}</span>`
      )).join("");

      const missingSkills = match.missing_skills.slice(0, 3).map((skill) => (
        `<span class="match-tag match-tag-missing">${escapeHtml(skill)}</span>`
      )).join("");

      return `
        <article class="match-card">
          <div class="match-top">
            <div>
              <strong>${escapeHtml(match.title)}</strong>
              <div class="match-meta">${escapeHtml(match.company)} • ${escapeHtml(match.location)}</div>
            </div>
            <div class="match-score">${Math.round(match.match_percentage)}%</div>
          </div>
          <p>${escapeHtml(match.summary)}</p>
          <div class="match-tags">${matchedSkills || '<span class="match-tag">No matched skills found</span>'}</div>
          <div class="match-tags">${missingSkills || '<span class="match-tag">No major gaps</span>'}</div>
        </article>
      `;
    })
    .join("");
}

function renderGaps(gaps) {
  if (!gaps.length) {
    elements.gapsGrid.innerHTML = `
      <div class="empty-state-card">
        <strong>No major gaps detected</strong>
        <p>Your top matches already align strongly with the extracted skill profile.</p>
      </div>
    `;
    return;
  }

  elements.gapsGrid.innerHTML = gaps
    .map((gap) => {
      const course = gap.course
        ? `
          <div class="course-block">
            <strong>${escapeHtml(gap.course.title)}</strong>
            <p>${escapeHtml(gap.course.provider)} • ${escapeHtml(gap.course.level)}</p>
            <a class="course-link" href="${escapeAttribute(gap.course.url)}" target="_blank" rel="noreferrer">Explore course</a>
          </div>
        `
        : "<p>No mapped course recommendation available yet.</p>";

      return `
        <article class="gap-card">
          <div class="gap-meta">
            <span class="gap-pill" data-category="${escapeAttribute(gap.category)}">${escapeHtml(capitalize(gap.category))}</span>
            <span class="match-tag">${escapeHtml(gap.skill)}</span>
          </div>
          <h3>${escapeHtml(gap.skill)}</h3>
          <p>${escapeHtml(gap.reason)}</p>
          ${course}
        </article>
      `;
    })
    .join("");
}

function renderCareerPath(careerPath) {
  if (!careerPath.length) {
    elements.careerTimeline.innerHTML = `
      <div class="empty-state-card">
        <strong>No path available</strong>
        <p>Career path recommendations will appear after analysis.</p>
      </div>
    `;
    return;
  }

  elements.careerTimeline.innerHTML = careerPath
    .map((step) => `
      <article class="timeline-card">
        <span class="timeline-stage">${escapeHtml(step.stage)}</span>
        <h3>${escapeHtml(step.title)}</h3>
        <p>${escapeHtml(step.focus)}</p>
        <ul>
          ${step.milestones.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
        <p><strong>${escapeHtml(step.outcome)}</strong></p>
      </article>
    `)
    .join("");
}

function setSelectedFile(file) {
  const allowedExtensions = [".pdf", ".docx", ".txt"];
  const lowerName = file.name.toLowerCase();
  const isAllowed = allowedExtensions.some((extension) => lowerName.endsWith(extension));

  if (!isAllowed) {
    setFeedback("Unsupported file type. Please upload a PDF, DOCX, or TXT file.", true);
    return;
  }

  state.file = file;
  elements.selectedFile.textContent = `${file.name} • ${(file.size / 1024).toFixed(1)} KB`;
  setFeedback("Resume ready. You can analyze the file directly or keep the skills text for extra context.", false);
}

function resetDemo() {
  state.file = null;
  elements.resumeInput.value = "";
  elements.skillsInput.value = "";
  elements.selectedFile.textContent = "No file selected";
  setFeedback("Upload a resume or paste skills to begin.", false);
}

function setFeedback(message, isError) {
  elements.demoFeedback.textContent = message;
  elements.demoFeedback.classList.toggle("is-error", Boolean(isError));
}

function setBusy(isBusy) {
  elements.analyzeBtn.disabled = isBusy;
  elements.clearBtn.disabled = isBusy;
  elements.analyzeBtn.textContent = isBusy ? "Analyzing..." : "Analyze Career Fit";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function escapeAttribute(value) {
  return escapeHtml(value);
}

function capitalize(value) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

async function readJsonResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const bodyText = await response.text();

  if (!contentType.includes("application/json")) {
    if (bodyText.trim().startsWith("<!DOCTYPE") || bodyText.trim().startsWith("<html")) {
      throw new Error(
        "The frontend received an HTML page instead of the API response. Make sure the FastAPI backend is running on http://127.0.0.1:8000.",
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
