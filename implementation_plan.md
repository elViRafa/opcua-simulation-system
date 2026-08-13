# OPC UA Industrial Engine & SCADA Simulation Environment

This proposal outlines the creation of an **interactive OPC UA Industrial Engine Simulation & Web SCADA System**. It is designed to provide hands-on experience with core OPC UA concepts (Address Space, Monitored Items/Subscriptions, Methods, Alarms/Events, and Security) using both custom software and industry-standard tools like UaExpert.

---

## 🏗️ Architecture Overview

```
 ┌─────────────────────────────────────────────────────────┐
 │               Industrial Engine Physics                 │
 │            (RPM, Temp, Pressure, Faults)                │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │               Python OPC UA Server                      │
 │                  (opcua-asyncua)                        │
 │  • Address Space (Objects, Variables, Methods, Events) │
 │  • Endpoint: opc.tcp://0.0.0.0:4840/freeopcua/server/    │
 └──────────────┬───────────────────────────┬──────────────┘
                │                           │
  (OPC UA Subscription/Calls)     (External OPC UA Connection)
                │                           │
                ▼                           ▼
 ┌─────────────────────────────┐   ┌──────────────────────────┐
 │    Web SCADA Backend        │   │    External Tools        │
 │  FastAPI + AsyncUA Client   │   │  • UaExpert (Diagnostic) │
 │     + WebSockets Bridge     │   │  • Node-RED              │
 └──────────────┬──────────────┘   │  • Ignition SCADA        │
                │                  └──────────────────────────┘
                ▼
 ┌─────────────────────────────────────────────────────────┐
 │             Web SCADA Dashboard (Frontend)              │
 │  • Real-Time Gauge Instruments (RPM, Temp, Bar)         │
 │  • Live Oscilloscope Trend Chart                        │
 │  • Machine Control Panel (Start/Stop, Speed slider)     │
 │  • Alarm & Event Notification Log                       │
 │  • Interactive OPC UA Address Space Tree Browser        │
 └─────────────────────────────────────────────────────────┘
```

---

## 🎯 Key Learning Objectives Covered

1. **OPC UA Address Space Architecture**:
   - Nodes, Node IDs (`ns=2;s="Engine.RPM"`), Attributes (Value, AccessLevel, DataType).
   - Organizing hierarchy with Folders, Objects, Variables, and Methods.
2. **Subscriptions & Monitored Items**:
   - Understanding data change notifications vs inefficient HTTP polling.
   - Configuring publishing intervals and sampling rates.
3. **OPC UA Method Calls (RPC)**:
   - Defining and invoking methods over OPC UA (`StartEngine`, `StopEngine`, `ResetFault`, `SetSpeed`).
4. **Security & Authentication**:
   - Testing Anonymous access vs Username/Password authentication.
   - Understanding Security Policies (`None`, `Sign & Encrypt`).
5. **Standard Interoperability**:
   - Connecting commercial clients like **Unified Automation UaExpert** or **Node-RED** to our simulated engine.

---

## 🛠️ User Review Required

> [!IMPORTANT]
> **Dependencies**: The simulator will use Python packages (`asyncua`, `fastapi`, `uvicorn`, `websockets`). They will be installed in a dedicated environment or workspace.

> [!TIP]
> **Third-Party Client Testing**: While our solution includes a built-in Web SCADA Dashboard, we highly recommend downloading **UaExpert** (free tool by Unified Automation) during or after setup to practice using industrial diagnostic tools against our OPC UA server.

---

## ❓ Open Questions

1. **Preset Scenarios**: Would you like the engine simulation to include automated fault scenarios (e.g., random overheating, oil pressure drop after 2 minutes) for practicing alarm handling in SCADA?
2. **Security Focus**: Do you want us to set up self-signed X.509 certificates for testing encrypted OPC UA connections (`Basic256Sha256`) in addition to standard unencrypted endpoints?

---

## 📋 Proposed Changes

### Component 1: OPC UA Industrial Engine Server (`server/`)

#### [NEW] `server/engine_simulator.py`
- Implements the mathematical physics engine for an industrial engine:
  - Throttle response dynamics, heat accumulation, cooling rate, oil pressure curves based on RPM, vibration harmonics, and fault condition triggers.

#### [NEW] `server/opcua_server.py`
- Builds the OPC UA Server using `asyncua`:
  - Registers namespace `http://opcua.simulation.engine`.
  - Creates Node Tree: `Objects -> IndustrialEngine -> [Variables, Methods, Events]`.
  - Configures variables with proper Units (RPM, °C, bar, mm/s) and permissions.
  - Implements OPC UA methods (`StartEngine`, `StopEngine`, `ResetFault`, `SetSpeed`).
  - Emits OPC UA Event Notifications on Overheating / Low Oil Pressure.

---

### Component 2: SCADA Backend & Web Bridge (`scada_backend/`)

#### [NEW] `scada_backend/main.py`
- FastAPI web server running an async OPC UA Client.
- Subscribes to Monitored Items on the OPC UA Server.
- Bridges OPC UA tag changes and events to the Web SCADA interface in real time via WebSockets.
- REST API endpoints for querying OPC UA address space structure.

---

### Component 3: Modern Web SCADA Interface (`frontend/`)

#### [NEW] `frontend/index.html`
- Responsive industrial SCADA dashboard featuring:
  - Dark glassmorphism industrial theme.
  - Circular SVG gauges for RPM, Temperature, and Oil Pressure.
  - Real-time HTML5 Canvas trend plot (Oscilloscope / Multi-pen chart).
  - Control push-buttons (Start, Stop, Fault Reset, Emergency Stop).
  - Speed setpoint slider.
  - Live Alarm Banner & Historical Event Table.
  - Interactive OPC UA Node Inspector (browse any node, view NodeId, DataType, AccessLevel, and live Value).

---

### Component 4: Documentation & Guide (`docs/`)

#### [NEW] `docs/OPC_UA_LEARNING_GUIDE.md`
- Step-by-step tutorial explaining OPC UA fundamentals.
- How to connect **UaExpert** to `opc.tcp://localhost:4840/freeopcua/server/`.
- How to inspect nodes, write values, monitor tags, and execute methods in UaExpert.

---

## 🧪 Verification Plan

### Automated Tests
- Server startup verification script ensuring the OPC UA TCP endpoint `opc.tcp://127.0.0.1:4840` is listening and responding.
- Async UA Client test verifying method calls, variable reads/writes, and subscription callbacks.

### Manual Verification
1. Launch the OPC UA Engine Server and Web SCADA app.
2. Verify live gauge movements when starting the engine and adjusting speed setpoints.
3. Trigger a high-temperature fault scenario and confirm real-time alarm display.
4. Verify connection using external client (e.g., UaExpert or Python test client script).
