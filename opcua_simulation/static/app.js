// OPC UA Web SCADA JavaScript Client
let ws = null;
let chartCanvas = null;
let chartCtx = null;
const historyData = {
    speed: [],
    temp: [],
    press: [],
    vib: []
};
const MAX_HISTORY = 100;

document.addEventListener("DOMContentLoaded", () => {
    initChart();
    setupWebSocket();
    setupUIEventListeners();
});

// 1. WEBSOCKET SETUP & HANDLERS
function setupWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    console.log("Connecting to SCADA WebSocket:", wsUrl);
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log("WebSocket connected!");
        updateConnectionStatus(true);
        addLog("INFO", "SCADA Gateway", "Connected to WebSocket Telemetry Bridge");
    };

    ws.onclose = () => {
        console.log("WebSocket disconnected");
        updateConnectionStatus(false);
        addLog("ALARM", "SCADA Gateway", "Disconnected from WebSocket bridge. Retrying in 3s...");
        setTimeout(setupWebSocket, 3000);
    };

    ws.onerror = (err) => {
        console.error("WebSocket Error:", err);
    };

    ws.onmessage = (event) => {
        try {
            const msg = JSON.parse(event.data);
            if (msg.type === "telemetry") {
                updateTelemetryUI(msg.data);
            } else if (msg.type === "status") {
                updateConnectionStatus(msg.connected);
                if (msg.msg) addLog(msg.connected ? "INFO" : "ALARM", "OPC UA Client", msg.msg);
            } else if (msg.type === "response") {
                addLog(msg.success ? "INFO" : "ALARM", "OPC UA Method", `${msg.action.toUpperCase()}: ${msg.msg}`);
            }
        } catch (e) {
            console.error("Failed to parse WebSocket message:", e);
        }
    };
}

function updateConnectionStatus(isConnected) {
    const badge = document.getElementById("status-badge");
    const statusText = document.getElementById("status-text");

    if (isConnected) {
        badge.className = "status-badge status-online";
        statusText.innerText = "OPC UA Connected";
    } else {
        badge.className = "status-badge status-offline";
        statusText.innerText = "OPC UA Server Offline";
    }
}

// 2. TELEMETRY UI UPDATE
function updateTelemetryUI(data) {
    // 1. Gauges
    if (data.EngineSpeed !== undefined) {
        document.getElementById("val-speed").innerText = Math.round(data.EngineSpeed);
        updateGaugeArc("rpm-gauge-arc", data.EngineSpeed, 3600);
        pushChartPoint(historyData.speed, data.EngineSpeed);
    }

    if (data.TargetSpeed !== undefined) {
        document.getElementById("val-target-speed").innerText = Math.round(data.TargetSpeed);
    }

    if (data.CoolantTemp !== undefined) {
        document.getElementById("val-temp").innerText = data.CoolantTemp.toFixed(1);
        updateGaugeArc("temp-gauge-arc", Math.max(0, data.CoolantTemp - 20), 110);
        pushChartPoint(historyData.temp, data.CoolantTemp);
    }

    if (data.OilPressure !== undefined) {
        document.getElementById("val-press").innerText = data.OilPressure.toFixed(2);
        updateGaugeArc("press-gauge-arc", data.OilPressure, 6.0);
        pushChartPoint(historyData.press, data.OilPressure);
    }

    if (data.Vibration !== undefined) {
        document.getElementById("val-vib").innerText = data.Vibration.toFixed(2);
        pushChartPoint(historyData.vib, data.Vibration);
    }

    // 2. Metrics
    if (data.TotalHours !== undefined) {
        document.getElementById("val-hours").innerText = data.TotalHours.toFixed(4);
    }
    if (data.TripCounter !== undefined) {
        document.getElementById("val-trip").innerText = data.TripCounter.toFixed(1);
    }

    // 3. Operating State & Alarms
    if (data.IsRunning !== undefined || data.FaultCode !== undefined) {
        const isRunning = data.IsRunning;
        const faultCode = data.FaultCode || 0;
        const faultMsg = data.FaultMessage || "Normal Operation";

        const stateBadge = document.getElementById("val-state");
        const alarmBanner = document.getElementById("alarm-banner");
        const alarmTitle = document.getElementById("alarm-title");
        const alarmMsg = document.getElementById("alarm-msg");

        if (faultCode > 0) {
            stateBadge.innerText = "TRIPPED";
            stateBadge.className = "badge-state state-fault";
            alarmBanner.className = "alarm-banner trip";
            alarmTitle.innerText = "SYSTEM TRIP ALARM";
            alarmMsg.innerText = faultMsg;
        } else if (isRunning) {
            stateBadge.innerText = "RUNNING";
            stateBadge.className = "badge-state state-running";
            alarmBanner.className = "alarm-banner ok";
            alarmTitle.innerText = "NORMAL OPERATION";
            alarmMsg.innerText = `Engine running at setpoint speed.`;
        } else {
            stateBadge.innerText = "STOPPED";
            stateBadge.className = "badge-state state-stopped";
            alarmBanner.className = "alarm-banner ok";
            alarmTitle.innerText = "STANDBY";
            alarmMsg.innerText = "Engine stopped and ready for start command.";
        }
    }

    drawChart();
}

function updateGaugeArc(elementId, value, maxVal) {
    const arc = document.getElementById(elementId);
    if (!arc) return;
    const maxDash = 251.2; // Full semi-circle length
    const ratio = Math.min(1.0, Math.max(0.0, value / maxVal));
    const offset = maxDash - (ratio * maxDash);
    arc.style.strokeDashoffset = offset;
}

// 3. REALTIME CHART
function initChart() {
    chartCanvas = document.getElementById("telemetry-chart");
    if (!chartCanvas) return;
    chartCtx = chartCanvas.getContext("2d");
}

function pushChartPoint(arr, val) {
    arr.push(val);
    if (arr.length > MAX_HISTORY) arr.shift();
}

function drawChart() {
    if (!chartCtx) return;
    const width = chartCanvas.width;
    const height = chartCanvas.height;

    chartCtx.clearRect(0, 0, width, height);

    // Draw Grid Lines
    chartCtx.strokeStyle = "rgba(255, 255, 255, 0.05)";
    chartCtx.lineWidth = 1;

    for (let y = 0; y <= height; y += 40) {
        chartCtx.beginPath();
        chartCtx.moveTo(0, y);
        chartCtx.lineTo(width, y);
        chartCtx.stroke();
    }

    // Draw series
    drawLineSeries(historyData.speed, "#3b82f6", (v) => height - (v / 3600) * (height - 20) - 10);
    drawLineSeries(historyData.temp, "#10b981", (v) => height - (v / 140) * (height - 20) - 10);
    drawLineSeries(historyData.press, "#06b6d4", (v) => height - (v / 6.0) * (height - 20) - 10);
    drawLineSeries(historyData.vib, "#f59e0b", (v) => height - (v / 20.0) * (height - 20) - 10);
}

function drawLineSeries(arr, color, mapYFunc) {
    if (arr.length < 2) return;
    const width = chartCanvas.width;
    const stepX = width / (MAX_HISTORY - 1);

    chartCtx.strokeStyle = color;
    chartCtx.lineWidth = 2;
    chartCtx.beginPath();

    for (let i = 0; i < arr.length; i++) {
        const x = i * stepX;
        const y = mapYFunc(arr[i]);
        if (i === 0) chartCtx.moveTo(x, y);
        else chartCtx.lineTo(x, y);
    }
    chartCtx.stroke();
}

// 4. UI COMMAND HANDLERS
function setupUIEventListeners() {
    document.getElementById("btn-start").addEventListener("click", () => {
        sendWsAction({ action: "start" });
    });

    document.getElementById("btn-stop").addEventListener("click", () => {
        sendWsAction({ action: "stop" });
    });

    document.getElementById("btn-reset").addEventListener("click", () => {
        sendWsAction({ action: "reset_fault" });
    });

    const speedSlider = document.getElementById("speed-slider");
    const sliderDisplay = document.getElementById("slider-val-display");

    speedSlider.addEventListener("input", (e) => {
        sliderDisplay.innerText = `${e.target.value} RPM`;
    });

    speedSlider.addEventListener("change", (e) => {
        sendWsAction({ action: "set_speed", speed: parseFloat(e.target.value) });
    });

    document.querySelectorAll(".btn-preset").forEach(btn => {
        btn.addEventListener("click", (e) => {
            const speed = parseFloat(e.target.getAttribute("data-speed"));
            speedSlider.value = speed;
            sliderDisplay.innerText = `${speed} RPM`;
            sendWsAction({ action: "set_speed", speed: speed });
        });
    });

    document.getElementById("btn-write-node").addEventListener("click", () => {
        const speed = parseFloat(speedSlider.value);
        sendWsAction({ action: "write_target_speed_variable", speed: speed });
    });

    document.getElementById("btn-inject-fault").addEventListener("click", () => {
        const code = parseInt(document.getElementById("fault-select").value);
        sendWsAction({ action: "inject_fault", code: code });
    });

    document.getElementById("btn-fetch-tree").addEventListener("click", fetchNodeTree);

    document.getElementById("btn-clear-log").addEventListener("click", () => {
        document.getElementById("log-tbody").innerHTML = "";
    });
}

function sendWsAction(payload) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(payload));
    } else {
        alert("WebSocket connection is not open!");
    }
}

// 5. OPC UA ADDRESS SPACE TREE INSPECTOR
async function fetchNodeTree() {
    const container = document.getElementById("tree-container");
    container.innerHTML = `<div class="tree-placeholder">Reading OPC UA Address Space via client...</div>`;

    try {
        const response = await fetch("/api/tree");
        const data = await response.json();
        
        if (data.error) {
            container.innerHTML = `<div class="tree-placeholder" style="color: var(--accent-red)">Error: ${data.error}</div>`;
            return;
        }

        container.innerHTML = renderTreeNode(data);
    } catch (err) {
        container.innerHTML = `<div class="tree-placeholder" style="color: var(--accent-red)">Failed to fetch node tree: ${err}</div>`;
    }
}

function renderTreeNode(node) {
    let html = `<div class="tree-item">`;
    html += `<span class="tree-node-name">📁 ${node.name}</span>`;
    html += `<span class="tree-node-id">(${node.node_id})</span>`;
    html += `<span class="tree-node-type">[Class: ${node.node_class}]</span>`;

    if (node.value !== undefined) {
        html += `<span class="tree-node-val">= ${JSON.stringify(node.value)}</span>`;
    }

    if (node.children && node.children.length > 0) {
        html += `<div class="tree-children">`;
        for (const child of node.children) {
            html += renderTreeNode(child);
        }
        html += `</div>`;
    }

    html += `</div>`;
    return html;
}

// 6. EVENT LOG
function addLog(severity, source, message) {
    const tbody = document.getElementById("log-tbody");
    const tr = document.createElement("tr");
    tr.className = `log-row log-${severity.toLowerCase()}`;

    const now = new Date();
    const timeStr = now.toTimeString().split(" ")[0];

    const tagClass = severity === "ALARM" ? "tag-alarm" : (severity === "WARN" ? "tag-warn" : "tag-info");

    tr.innerHTML = `
        <td>${timeStr}</td>
        <td><span class="log-tag ${tagClass}">${severity}</span></td>
        <td>${source}</td>
        <td>${message}</td>
    `;

    tbody.prepend(tr);

    // Keep log table to max 50 rows
    while (tbody.children.length > 50) {
        tbody.removeChild(tbody.lastChild);
    }
}
