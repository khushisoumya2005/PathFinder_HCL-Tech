async function generateRoadmap() {
  const btn = document.getElementById("generate-btn");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Generating...";
  }
  try {
    const roadmap = await apiCall("/api/roadmap", "POST");
    renderRoadmap(roadmap);
    showToast("Roadmap generated successfully");
  } catch (err) {
    console.error("Roadmap generation error:", err);
    showToast("Failed to generate roadmap");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Generate Roadmap";
    }
  }
}

async function loadRoadmap() {
  try {
    const roadmap = await apiCall("/api/roadmap", "POST");
    renderRoadmap(roadmap);
  } catch (err) {
    console.error("Roadmap load error:", err);
    showToast("Failed to load roadmap");
  }
}

function renderRoadmap(roadmap) {
  const container = document.getElementById("roadmap-container");
  if (!container) return;

  const phases = roadmap.phases || [];
  let totalCompleted = 0;
  let totalItems = 0;
  let totalHours = 0;

  phases.forEach((p) => {
    (p.items || []).forEach((item) => {
      totalItems++;
      if (item.status === "completed") totalCompleted++;
      totalHours += item.estimated_hours || 0;
    });
  });

  const progressPct = totalItems ? Math.round((totalCompleted / totalItems) * 100) : 0;

  const rmProgress = document.getElementById("rm-progress");
  const rmCompleted = document.getElementById("rm-completed");
  const rmHours = document.getElementById("rm-hours");
  if (rmProgress) rmProgress.textContent = `${progressPct}%`;
  if (rmCompleted) rmCompleted.textContent = `${totalCompleted}/${totalItems}`;
  if (rmHours) rmHours.textContent = `${totalHours}h`;

  if (!phases.length) {
    container.innerHTML = `
      <div style="text-align:center;padding:60px 20px;color:#94a3b8;">
        <p style="font-size:18px;margin-bottom:8px;">No roadmap yet</p>
        <p>Click "Generate Roadmap" to create your personalized learning path.</p>
      </div>`;
    return;
  }

  container.innerHTML = phases
    .map((phase, idx) => {
      const items = phase.items || [];
      const completed = items.filter((i) => i.status === "completed").length;
      const phasePct = items.length
        ? Math.round((completed / items.length) * 100)
        : 0;
      const phaseHours = items.reduce((a, i) => a + (i.estimated_hours || 0), 0);

      const itemsHtml = items
        .map((item) => {
          let icon = "○";
          let iconColor = "#64748b";
          if (item.status === "completed") {
            icon = "✓";
            iconColor = "#22c55e";
          } else if (item.status === "in_progress") {
            icon = "→";
            iconColor = "#3b82f6";
          } else if (item.status === "skipped") {
            icon = "—";
            iconColor = "#94a3b8";
          } else if (item.status === "needs_prerequisite") {
            icon = "⚠";
            iconColor = "#f59e0b";
          }

          return `
          <div style="display:flex;align-items:flex-start;gap:14px;padding:14px 16px;background:#0f172a;border:1px solid #1e293b;border-radius:10px;margin-bottom:10px;transition:border-color .2s;" onmouseover="this.style.borderColor='#334155'" onmouseout="this.style.borderColor='#1e293b'">
            <span style="font-size:18px;color:${iconColor};min-width:24px;text-align:center;line-height:1;">${icon}</span>
            <div style="flex:1;">
              <div style="font-size:14px;font-weight:500;color:#e2e8f0;margin-bottom:4px;">${item.name || "Untitled"}</div>
              ${item.description ? `<p style="font-size:12px;color:#94a3b8;margin:0 0 8px 0;">${truncate(item.description, 120)}</p>` : ""}
              <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;">
                <button onclick="submitFeedback('${item.id}', 'completed')" style="font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid #22c55e44;background:#22c55e11;color:#22c55e;cursor:pointer;transition:background .2s;" onmouseover="this.style.background='#22c55e22'" onmouseout="this.style.background='#22c55e11'">Complete</button>
                <button onclick="submitFeedback('${item.id}', 'skip')" style="font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid #94a3b844;background:#94a3b811;color:#94a3b8;cursor:pointer;transition:background .2s;" onmouseover="this.style.background='#94a3b822'" onmouseout="this.style.background='#94a3b811'">Skip</button>
                <button onclick="submitFeedback('${item.id}', 'too_difficult')" style="font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid #ef444444;background:#ef444411;color:#ef4444;cursor:pointer;transition:background .2s;" onmouseover="this.style.background='#ef444422'" onmouseout="this.style.background='#ef444411'">Too Difficult</button>
                <button onclick="submitFeedback('${item.id}', 'interested')" style="font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid #3b82f644;background:#3b82f611;color:#3b82f6;cursor:pointer;transition:background .2s;" onmouseover="this.style.background='#3b82f622'" onmouseout="this.style.background='#3b82f611'">Interested</button>
              </div>
            </div>
          </div>`;
        })
        .join("");

      return `
      <div style="margin-bottom:32px;">
        <div style="background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:12px;padding:20px;margin-bottom:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <h3 style="font-size:16px;color:#f1f5f9;margin:0;">Phase ${idx + 1}: ${phase.title || "Untitled Phase"}</h3>
            <span style="font-size:13px;color:#94a3b8;">${phaseHours}h estimated</span>
          </div>
          <div style="display:flex;align-items:center;gap:12px;">
            <div style="flex:1;background:#0f172a;border-radius:6px;height:8px;overflow:hidden;">
              <div style="width:${phasePct}%;background:${phasePct === 100 ? "#22c55e" : "#3b82f6"};height:100%;border-radius:6px;transition:width .5s;"></div>
            </div>
            <span style="font-size:13px;color:#94a3b8;min-width:40px;">${completed}/${items.length}</span>
          </div>
        </div>
        <div style="padding-left:20px;">
          ${itemsHtml}
        </div>
      </div>`;
    })
    .join("");
}

async function submitFeedback(itemId, action) {
  try {
    await apiCall("/api/feedback", "POST", { item_id: itemId, action });
    showToast(`Marked as ${action}`);
    const roadmap = await apiCall("/api/roadmap", "POST");
    renderRoadmap(roadmap);
  } catch (err) {
    console.error("Feedback error:", err);
    showToast("Failed to submit feedback");
  }
}

document.addEventListener("DOMContentLoaded", loadRoadmap);
