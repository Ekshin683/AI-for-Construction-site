async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

function riskClass(risk) {
  const normalized = String(risk || "").toLowerCase();
  if (normalized.includes("high")) return "risk-high";
  if (normalized.includes("medium")) return "risk-medium";
  if (normalized.includes("low")) return "risk-low";
  return "risk-none";
}

function renderRestrictionLog(cameras) {
  const log = document.getElementById("restriction-log");
  if (!log) {
    return;
  }

  const alerts = cameras.flatMap((camera) => (camera.alerts || []).map((alert) => ({ ...alert, camera_name: camera.name, camera_id: camera.camera_id })));

  if (!alerts.length) {
    log.innerHTML = `
      <article class="restriction-item restriction-clear restriction-empty">
        <div class="restriction-item-top">
          <span class="restriction-badge safe">CONTINUE</span>
          <span class="restriction-camera">All cameras clear</span>
        </div>
        <div class="restriction-title">No active violations detected</div>
        <div class="restriction-message">Continue monitoring the CCTV feeds.</div>
      </article>
    `;
    return;
  }

  log.innerHTML = alerts
    .slice(0, 8)
    .map((alert) => `
      <article class="restriction-item restriction-violation">
        <div class="restriction-item-top">
          <span class="restriction-badge danger">VIOLATION</span>
          <span class="restriction-camera">Camera ${alert.camera_id}</span>
        </div>
        <div class="restriction-title">${alert.rule.replaceAll("_", " ")}</div>
        <div class="restriction-message">${alert.message} on ${alert.camera_name}</div>
      </article>
    `)
    .join("");
}

function renderCameras(cameras) {
  const grid = document.getElementById("camera-grid");
  if (!grid) {
    return;
  }

  grid.innerHTML = cameras
    .map((camera) => {
      const feed = camera.available
        ? `<img class="camera-feed" data-camera-id="${camera.camera_id}" src="${camera.stream_url}" alt="${camera.name} live feed">`
        : `<img class="camera-feed camera-feed-blank" src="${camera.placeholder_url}" alt="${camera.name} no signal">`;
      const signalText = camera.available ? "Signal: Live" : "Signal: No signal";
      const statusText = camera.available ? "Camera connected" : "Camera unavailable";
      return `
        <article class="camera-card ${camera.available ? "camera-online" : "camera-offline"}">
          <div class="camera-topline">
            <div>
              <p class="camera-label">CCTV ${camera.camera_id}</p>
              <h2>${camera.name}</h2>
            </div>
            <div class="camera-status ${camera.available ? "status-live" : "status-off"}">${camera.available ? "LIVE" : "NO SIGNAL"}</div>
          </div>
          <div class="camera-frame ${camera.available ? "" : "frame-empty"}">
            ${feed}
            <div class="camera-overlay">
              <span>${signalText}</span>
              <strong class="${riskClass(camera.risk)}">Risk: ${camera.risk}</strong>
            </div>
          </div>
          <div class="camera-footnote">${statusText}</div>
        </article>
      `;
    })
    .join("");

  grid.querySelectorAll("img[data-camera-id]").forEach((stream) => {
    stream.addEventListener("error", () => {
      const cameraId = stream.getAttribute("data-camera-id");
      stream.src = `/api/cameras/${cameraId}/placeholder?ts=${Date.now()}`;
    });
  });
}

async function refreshDashboard() {
  try {
    const cameras = await fetchJson("/api/cameras");
    renderCameras(cameras);
    renderRestrictionLog(cameras);
  } catch (error) {
    console.error(error);
  }
}

refreshDashboard();
setInterval(refreshDashboard, 6000);
