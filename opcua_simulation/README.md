# ⚡ OPC UA Industrial Engine Simulator & SCADA Learning Platform

Welcome to the **OPC UA Industrial Engine & SCADA Simulation Platform**! This project provides a full-featured, hands-on environment to learn, inspect, and experiment with **OPC UA (Open Platform Communications Unified Architecture)**.

---

## 🌟 Features Included

1. **OPC UA Server (`opc.tcp://127.0.0.1:4840/freeopcua/server/`)**:
   - Built with Python `asyncua`.
   - Real-time physics engine simulating an **Industrial Engine / Generator Set**:
     - Dynamics for RPM acceleration, coolant heat dissipation, hydrodynamic oil pressure, shaft vibration, trip conditions, and operating hour accumulation.
   - Standard OPC UA Address Space with Folders (`Status`, `Sensors`, `Controls`, `Alarms`), Variables, RPC Methods, and Event Notifications.
2. **Web SCADA Dashboard (`http://localhost:8000`)**:
   - Modern dark glassmorphism industrial UI.
   - Real-time circular SVG gauges for **Engine Speed**, **Coolant Temperature**, and **Oil Pressure**.
   - Multi-pen HTML5 Canvas oscilloscope telemetry chart.
   - Engine Control Unit (ECU): Start, Stop, Speed slider, Reset Fault, and Fault Injector buttons.
   - Interactive **OPC UA Address Space Browser** to inspect NodeIds, Data Types, Access Levels, and live Values.
   - Timestamped Alarm & Event Log.

---

## 🚀 How to Run the Simulator

### 1. Requirements
Ensure Python 3.10+ is installed and dependencies are present:
```bash
pip install asyncua fastapi uvicorn websockets
```

### 2. Start the Complete Environment
Run the unified launcher from your terminal:
```bash
python opcua_simulation/run_all.py
```

Output:
```text
===================================================================
 🚀 STARTING OPC UA INDUSTRIAL SIMULATION & SCADA ENVIRONMENT
===================================================================
 1. OPC UA Server Endpoint: opc.tcp://127.0.0.1:4840/freeopcua/server/
 2. Web SCADA Dashboard:     http://localhost:8000
===================================================================
```

Open your browser at **[http://localhost:8000](http://localhost:8000)**.

---

## 📚 Core OPC UA Concepts Learned in this Project

### 1. Address Space & Node Model
OPC UA represents everything in an industrial device as a graph of **Nodes**.
- **Root Node**: `Objects/IndustrialEngine`
- **Node Identifier (NodeId)**: Every node has a unique identifier, e.g.:
  - `ns=2;s="EngineSpeed"` (Namespace Index 2, String identifier)
- **Node Attributes**:
  - `NodeClass`: Object, Variable, Method, Folder
  - `DataType`: Double, Boolean, UInt16, String
  - `AccessLevel`: CurrentRead, CurrentWrite

### 2. Subscriptions & Monitored Items
Traditional SCADA systems poll servers every second (high network overhead). OPC UA uses **Subscriptions**:
- The client tells the server: *"Notify me only when `EngineSpeed` or `CoolantTemp` changes by more than 0.1"*.
- In our SCADA gateway (`app.py`), we create Monitored Items that receive async callback events instantly when values change.

### 3. OPC UA Method Calls (RPC)
OPC UA allows clients to invoke Remote Procedure Calls (RPC) on the device:
- `StartEngine()` -> Returns `[Success: bool, Message: string]`
- `StopEngine()` -> Returns `[Success: bool, Message: string]`
- `SetTargetSpeed(speed: Double)` -> Updates speed setpoint safely.
- `ResetFault()` -> Clears active alarm trip.

### 4. Direct Variable Write vs Method Call
In OPC UA, you can alter a device's behavior in two ways:
1. **Method Call**: Calling `SetTargetSpeed(1800)` passes arguments through server logic.
2. **Direct Variable Write**: Writing a value directly to `TargetSpeed` variable node (`ns=2;s="TargetSpeed"`).
The SCADA dashboard includes a **⚡ Direct Node Write** button so you can test and observe both approaches!

---

## 🛠️ Connecting Third-Party Industrial Tools

### Option A: Unified Automation UaExpert (Recommended Diagnostic Client)
**UaExpert** is the industry standard free GUI tool used by automation engineers to diagnose OPC UA servers.

1. Download & install **UaExpert** (Free download from [Unified Automation](https://www.unified-automation.com/products/development-tools/uaexpert.html)).
2. Open UaExpert -> Click `Server` -> `Add...`
3. Expand `Custom Discovery` -> Double click `<Double click to add server...>`
4. Enter Endpoint URL: `opc.tcp://127.0.0.1:4840/freeopcua/server/`
5. Select `None - None (opc.tcp)` security policy and connect as `Anonymous`.
6. **Browse Address Space**:
   - In the **Address Space** panel, expand `Objects` -> `IndustrialEngine`.
   - Drag `Sensors/EngineSpeed` and `Sensors/CoolantTemp` into the **Data Access View** window to watch live values!
7. **Call Methods**:
   - Right click `Controls/StartEngine` -> Click `Call...` -> Click `Call` to start the engine directly from UaExpert!

### Option B: Node-RED (Low-Code Industrial IoT)
1. Install `node-red-contrib-opcua` in Node-RED.
2. Add an `OpcUa-Item` node with NodeId `ns=2;s=EngineSpeed`.
3. Connect an `OpcUa-Client` node pointing to `opc.tcp://127.0.0.1:4840/freeopcua/server/`.
4. Connect to a `debug` or `dashboard gauge` node to visualize live engine speed!

---

## 🧪 Testing Scenarios in the Web SCADA

Try these active scenarios to understand industrial SCADA alarm handling:
1. **Normal Start & Speed Ramp**:
   - Click **START ENGINE**. Observe RPM ramp up to 1800 RPM.
   - Watch coolant temperature gradually rise as the engine runs under load.
2. **Speed Adjustment**:
   - Move the slider to **3000 RPM** or click **3000 RPM (Max)**.
   - Observe how higher RPM causes faster heat generation and increased vibration.
3. **Simulated Fault Overheat**:
   - Select **High Temperature Overheat (>105°C)** in the fault dropdown and click **TRIP ENGINE**.
   - Watch the engine state switch to **TRIPPED**, the alarm banner flash RED, and the engine automatically shut down.
   - Try clicking **START ENGINE** while the engine is hot — notice how the OPC UA method rejects the start command until temperature drops or fault is reset!
