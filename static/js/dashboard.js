async function loadDashboard() {
  try {
    const [skillGaps, recommendations, progress, roadmapRes] =
      await Promise.all([
        apiCall("/api/skill-gaps").catch(() => ({ skill_gaps: [] })),
        apiCall("/api/recommendations").catch(() => ({ recommendations: [] })),
        apiCall("/api/progress").catch(() => ({ completed: [], feedback: [] })),
        apiCall("/api/roadmap", "POST").catch(() => ({
          career_goal: "N/A",
          current_phase: 1,
          total_phases: 1,
          coverage_percentage: 0,
        })),
      ]);

    renderSkillBars(skillGaps.skill_gaps || []);
    renderGapList(skillGaps.skill_gaps || []);
    renderTopRecommendation(recommendations.recommendations || []);
    renderRecentFeedback(progress.feedback || []);
    renderPhaseInfo(roadmapRes, progress.completed || []);
  } catch (err) {
    console.error("Dashboard load error:", err);
    showToast("Failed to load dashboard data");
  }
}

function renderSkillBars(skills) {
  const container = document.getElementById("skill-bars");
  if (!container) return;
  if (!skills.length) {
    container.innerHTML =
      '<p style="color:#94a3b8;">No skill data yet. Complete some activities first.</p>';
    return;
  }
  container.innerHTML = skills
    .map((s) => {
      const pct = Math.round(s.current_level || 0);
      let color = "#ef4444";
      if (pct > 80) color = "#22c55e";
      else if (pct > 40) color = "#eab308";
      return `
        <div style="margin-bottom:14px;">
          <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
            <span style="font-size:14px;color:#e2e8f0;">${s.name}</span>
            <span style="font-size:13px;color:#94a3b8;">${pct}%</span>
          </div>
          <div style="background:#1e293b;border-radius:6px;height:8px;overflow:hidden;">
            <div style="width:${pct}%;background:${color};height:100%;border-radius:6px;transition:width .5s;"></div>
          </div>
        </div>`;
    })
    .join("");
}

function renderGapList(skills) {
  const container = document.getElementById("gap-list");
  if (!container) return;
  const gaps = skills.filter((s) => (s.gap || 0) > 0);
  if (!gaps.length) {
    container.innerHTML =
      '<p style="color:#94a3b8;">No skill gaps identified yet.</p>';
    return;
  }
  container.innerHTML = gaps
    .sort((a, b) => (b.gap || 0) - (a.gap || 0))
    .map((g) => {
      const severity = g.gap > 40 ? "HIGH" : g.gap > 15 ? "MEDIUM" : "LOW";
      const tagColor =
        severity === "HIGH"
          ? "#ef4444"
          : severity === "MEDIUM"
          ? "#f59e0b"
          : "#3b82f6";
      return `
        <div style="display:flex;align-items:center;justify-content:space-between;padding:10px 14px;background:#1e293b;border-radius:8px;margin-bottom:8px;">
          <span style="font-size:14px;color:#e2e8f0;">${g.name}</span>
          <span style="font-size:12px;font-weight:600;padding:3px 10px;border-radius:20px;background:${tagColor}22;color:${tagColor};">${severity}</span>
        </div>`;
    })
    .join("");
}

function renderTopRecommendation(recs) {
  const container = document.getElementById("top-rec");
  if (!container) return;
  if (!recs.length) {
    container.innerHTML =
      '<p style="color:#94a3b8;">No recommendations available yet.</p>';
    return;
  }
  const top = recs[0];
  container.innerHTML = `
    <div style="background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:12px;padding:20px;">
      <h3 style="font-size:16px;color:#f1f5f9;margin-bottom:12px;">${top.title || "Recommended"}</h3>
      <div style="display:flex;gap:16px;flex-wrap:wrap;">
        <span style="font-size:13px;color:#22c55e;">Score: ${Math.round((top.score || 0) * 100)}%</span>
        <span style="font-size:13px;color:#eab308;">Difficulty: ${top.difficulty || "N/A"}</span>
        <span style="font-size:13px;color:#3b82f6;">Match: ${Math.round((top.match || 0) * 100)}%</span>
      </div>
      ${top.description ? `<p style="font-size:13px;color:#94a3b8;margin-top:10px;">${truncate(top.description, 150)}</p>` : ""}
    </div>`;
}

function renderRecentFeedback(feedbackList) {
  const container = document.getElementById("recent-feedback");
  if (!container) return;
  const recent = (feedbackList || []).slice(-5).reverse();
  if (!recent.length) {
    container.innerHTML =
      '<p style="color:#94a3b8;">No feedback recorded yet.</p>';
    return;
  }
  container.innerHTML = recent
    .map((f) => {
      const actionColor =
        f.action === "completed"
          ? "#22c55e"
          : f.action === "interested"
          ? "#3b82f6"
          : f.action === "too_difficult"
          ? "#ef4444"
          : "#94a3b8";
      return `
        <div style="padding:10px 14px;background:#1e293b;border-radius:8px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:13px;color:#e2e8f0;">${f.item_name || "Item"}</span>
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:12px;padding:3px 10px;border-radius:20px;background:${actionColor}22;color:${actionColor};text-transform:capitalize;">${f.action}</span>
            <span style="font-size:12px;color:#64748b;">${formatDate(f.timestamp)}</span>
          </div>
        </div>`;
    })
    .join("");
}

function renderPhaseInfo(roadmap, completed) {
  const goal = document.getElementById("career-goal");
  const phase = document.getElementById("current-phase");
  const phaseSub = document.getElementById("phase-sub");
  const coveragePct = document.getElementById("coverage-pct");
  const coverageSub = document.getElementById("coverage-sub");
  const completedCount = document.getElementById("completed-count");
  const completedSub = document.getElementById("completed-sub");

  if (goal) goal.textContent = roadmap.career_goal || "N/A";
  if (phase) phase.textContent = `Phase ${roadmap.current_phase || 1} of ${roadmap.total_phases || 1}`;
  if (phaseSub) phaseSub.textContent = `Current learning phase`;
  if (coveragePct)
    coveragePct.textContent = `${Math.round(roadmap.coverage_percentage || 0)}%`;
  if (coverageSub) coverageSub.textContent = `Estimated coverage`;
  if (completedCount) completedCount.textContent = completed.length;
  if (completedSub) completedSub.textContent = `Courses completed`;
}

document.addEventListener("DOMContentLoaded", loadDashboard);
