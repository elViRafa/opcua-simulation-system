# ⚡ OPC UA Industrial Engine Simulation & Web SCADA System - Master Documentation

---

## 📑 Table of Contents
1. [Overview & Project Objectives](#1-overview--project-objectives)
2. [Architecture & System Design](#2-architecture--system-design)
3. [How OPC UA Works](#3-how-opc-ua-works)
4. [OPC UA Usage in This Simulation](#4-opc-ua-usage-in-this-simulation)
5. [Implementation Details](#5-implementation-details)
6. [Testing & Verification](#6-testing--verification)
7. [Hands-On Exercises with Third-Party Tools (UaExpert)](#7-hands-on-exercises-with-third-party-tools-uaexpert)
8. [How to Run](#8-how-to-run)

---

## 1. Overview & Project Objectives

This platform is a complete, interactive **OPC UA Industrial Engine & Web SCADA Simulation System**. It is designed to provide hands-on experience with core industrial automation standards (OPC UA Address Space, Subscriptions/Monitored Items, Remote Procedure Calls, Alarms, and Web SCADA Gateways).

Key capabilities:
- **Real-Time Engine Physics Engine**: Simulates RPM dynamics, coolant temperature heat dissipation, hydrodynamic oil pressure, shaft vibration, runtime hour tracking, and trip conditions.
- **Python OPC UA Server**: Implements `asyncua` listening on `opc.tcp://127.0.0.1:4840/freeopcua/server/`.
- **FastAPI SCADA Gateway**: Connects via persistent OPC UA binary protocol and streams telemetry to browser clients via WebSockets (`/ws`).
- **Modern Web SCADA Dashboard**: Features circular SVG instrumentation gauges, real-time multi-pen HTML5 Canvas oscilloscope, ECU controls, alarm log, and interactive OPC UA Address Space browser.

---

## 2. Architecture & System Design

### 📐 Component Flowchart

```mermaid
flowchart TB
    subgraph EnginePhysics ["Engine Physics Core (server/engine_physics.py)"]
        RPM["RPM Dynamics (0-3600 RPM)"]
        TEMP["Thermodynamics (Coolant °C)"]
        PRESS["Hydrodynamics (Oil Bar)"]
        VIB["Vibration Harmonics (mm/s)"]
        TRIP["Trip & Safety Logic"]
    end

    subgraph OPCUAServer ["Python OPC UA Server (server/opcua_server.py)"]
        TCP["opc.tcp://127.0.0.1:4840/freeopcua/server/"]
        NS["Namespace: http://opcua.simulation.engine (ns=2)"]
        AS["OPC UA Address Space Graph"]
        SUBS["Subscription & Monitored Items Publisher"]
        RPC["RPC Method Handlers"]
    end

    subgraph SCADAGateway ["Web SCADA Gateway Backend (scada_backend/app.py)"]
        FAPI["FastAPI Web Server (port 8000)"]
        UACLIENT["AsyncUA Persistent OPC Client"]
        CACHE["Telemetry State Cache"]
        WSB["WebSocket Telemetry Bridge (/ws)"]
        REST["REST API (/api/telemetry, /api/tree)"]
    end

    subgraph Dashboard ["Web SCADA Frontend (static/)"]
        GAUGES["SVG Instruments (RPM, Temp, Bar)"]
        CHART["HTML5 Canvas Oscilloscope Chart"]
        ECU["Engine Control Unit (ECU)"]
        TREE["Interactive Address Space Browser"]
        LOG["Timestamped Alarm Event Log"]
    end

    subgraph ExternalClients ["External Diagnostic & Industrial Clients"]
        UAEXP["Unified Automation UaExpert"]
        NODERED["Node-RED IoT Flows"]
        IGNITION["Ignition SCADA"]
    end

    %% Connections
    EnginePhysics -->|State Updates (200ms)| OPCUAServer
    OPCUAServer -->|RPC Method Responses| EnginePhysics
    
    OPCUAServer <-->|OPC UA Binary TCP Connection| UACLIENT
    OPCUAServer <-->|External OPC UA Connections| ExternalClients
    
    UACLIENT -->|DataChange Callbacks| CACHE
    CACHE -->|Broadcast Snapshot| WSB
    REST -->|Fetch Tree / Telemetry| FAPI
    
    WSB <-->|WebSocket Connection| Dashboard
    REST <-->|HTTP GET| Dashboard
```

---

## 3. How OPC UA Works

**OPC UA (Open Platform Communications Unified Architecture)** is the international standard (IEC 62541) protocol for machine-to-machine industrial automation.

### Key Concepts

1. **Address Space & Node Model**:
   - Everything in an industrial device is represented as a **Node** in a graph.
   - **NodeId**: `ns=2;s="EngineSpeed"` (`ns` = Namespace Index, `s` = String identifier).
   - **NodeClass**: `Object`, `Folder`, `Variable`, `Method`.
   - **Attributes**: `Value`, `DataType` (`Double`, `Boolean`, `UInt16`, `String`), `AccessLevel` (`CurrentRead`, `CurrentWrite`).

2. **Subscriptions & Monitored Items**:
   - Replaces high-overhead HTTP polling.
   - The server samples data locally and pushes **DataChangeNotifications** over TCP **only when values change**.

3. **RPC Method Execution**:
   - Clients call methods remotely (e.g. `StartEngine()`, `SetTargetSpeed(speed)`).
   - Server logic evaluates safety rules before updating system state and returning result structures (`[Success: bool, Message: string]`).

---

## 4. OPC UA Usage in This Simulation

### Address Space Node Tree (`ns=2`)

```text
Root
└── Objects
    └── 2:IndustrialEngine (Object)
        ├── 2:Status (Folder)
        │   ├── 2:IsRunning (Variable, Boolean)
        │   ├── 2:FaultCode (Variable, UInt16)
        │   ├── 2:FaultMessage (Variable, String)
        │   ├── 2:TotalHours (Variable, Double)
        │   └── 2:TripCounter (Variable, Double)
        ├── 2:Sensors (Folder)
        │   ├── 2:EngineSpeed (Variable, Double, RPM)
        │   ├── 2:TargetSpeed (Variable, Double, RPM, Writable)
        │   ├── 2:CoolantTemp (Variable, Double, °C)
        │   ├── 2:OilPressure (Variable, Double, bar)
        │   └── 2:Vibration (Variable, Double, mm/s)
        ├── 2:Controls (Folder)
        │   ├── 2:StartEngine (Method)
        │   ├── 2:StopEngine (Method)
        │   ├── 2:SetTargetSpeed (Method)
        │   └── 2:ResetFault (Method)
        └── 2:Alarms (Folder)
            └── 2:InjectFault (Method)
```

---

## 5. Implementation Details

- **Physics Simulator**: [`server/engine_physics.py`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/server/engine_physics.py)
- **OPC UA Server**: [`server/opcua_server.py`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/server/opcua_server.py)
- **Web SCADA Gateway**: [`scada_backend/app.py`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/scada_backend/app.py)
- **Web SCADA Dashboard**: [`static/index.html`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/static/index.html)

---

## 6. Testing & Verification

Automated test scripts verify OPC UA TCP connectivity, node browsing, RPC method calls, and HTTP API responses:
- Server & Client Test: [`tests/test_opcua_simulation.py`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/tests/test_opcua_simulation.py)
- Web SCADA Gateway Test: [`tests/test_scada_gateway.py`](file:///c:/Users/rafael/Projetos/agy-customizations/opcua_simulation/tests/test_scada_gateway.py)

---

## 7. Hands-On Exercises with Third-Party Tools (UaExpert)

1. Download **UaExpert** (Unified Automation).
2. Add Server -> Endpoint: `opc.tcp://127.0.0.1:4840/freeopcua/server/`.
3. Security: `None - None (opc.tcp)` -> Connect as `Anonymous`.
4. Drag `Objects/IndustrialEngine/Sensors/EngineSpeed` into **Data Access View**.
5. Right click `Objects/IndustrialEngine/Controls/StartEngine` -> Click **Call Method**.

---

## 8. How to Run

Launch the entire platform with one command:
```bash
python opcua_simulation/run_all.py
```

- **Web SCADA Dashboard**: [http://localhost:8000](http://localhost:8000)
- **OPC UA TCP Endpoint**: `opc.tcp://127.0.0.1:4840/freeopcua/server/`
