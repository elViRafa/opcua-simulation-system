# 🏗️ OPC UA Industrial Engine & SCADA Simulation Architecture

This document presents the detailed architectural design, data flows, node hierarchy, and component relationships of the **OPC UA Industrial Engine & SCADA Simulation Platform**.

---

## 📐 System Component Diagram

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

## 🔄 Real-Time Data & Control Flow Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as SCADA Operator
    participant UI as Web Dashboard (Browser)
    participant WS as WebSocket Gateway (/ws)
    participant Client as AsyncUA Client (app.py)
    participant OPCUA as OPC UA Server (opcua_server.py)
    participant Engine as Physics Engine (engine_physics.py)

    rect rgb(30, 41, 59)
        note over User,Engine: 1. Remote Execution: Method Call (RPC)
        User->>UI: Clicks "START ENGINE"
        UI->>WS: JSON {"action": "start"}
        WS->>Client: Call method node (ns=2;s="StartEngine")
        Client->>OPCUA: CallMethodRequest (NodeId ns=2;i=16)
        OPCUA->>Engine: engine.start()
        Engine-->>OPCUA: returns (Success=True, Msg="Started")
        OPCUA-->>Client: CallMethodResponse
        Client-->>WS: Broadcast command response
        WS-->>UI: Log event "START ENGINE: Accepted"
    end

    rect rgb(15, 23, 42)
        note over OPCUA,Engine: 2. Server Physics Loop (Every 200ms)
        loop Every 200ms
            OPCUA->>Engine: step(dt=0.2)
            Engine->>Engine: Accelerate RPM, compute Temp & Pressure
            OPCUA->>OPCUA: Write Variant values to Node Address Space
        end
    end

    rect rgb(30, 41, 59)
        note over UI,OPCUA: 3. Monitored Item Data Change Notification (Push)
        OPCUA-->>Client: DataChangeNotification (EngineSpeed = 840.0 RPM)
        Client->>Client: Update Telemetry Cache
        Client->>WS: Broadcast snapshot JSON to web clients
        WS-->>UI: Telemetry payload over WebSocket
        UI->>UI: Smoothly rotate SVG gauge needle & update trend canvas
    end
```

---

## 🌲 OPC UA Address Space Hierarchy

```mermaid
graph TD
    Root["Root (ns=0;i=84)"] --> Objects["Objects (ns=0;i=85)"]
    Objects --> Engine["2:IndustrialEngine (Object)"]
    
    Engine --> Status["2:Status (Folder)"]
    Status --> IsRunning["2:IsRunning (Variable, Boolean)"]
    Status --> FaultCode["2:FaultCode (Variable, UInt16)"]
    Status --> FaultMessage["2:FaultMessage (Variable, String)"]
    Status --> TotalHours["2:TotalHours (Variable, Double)"]
    Status --> TripCounter["2:TripCounter (Variable, Double)"]

    Engine --> Sensors["2:Sensors (Folder)"]
    Sensors --> EngineSpeed["2:EngineSpeed (Variable, Double, RPM)"]
    Sensors --> TargetSpeed["2:TargetSpeed (Variable, Double, RPM, Writable)"]
    Sensors --> CoolantTemp["2:CoolantTemp (Variable, Double, °C)"]
    Sensors --> OilPressure["2:OilPressure (Variable, Double, bar)"]
    Sensors --> Vibration["2:Vibration (Variable, Double, mm/s)"]

    Engine --> Controls["2:Controls (Folder)"]
    Controls --> StartEngine["2:StartEngine (Method)"]
    Controls --> StopEngine["2:StopEngine (Method)"]
    Controls --> SetTargetSpeed["2:SetTargetSpeed (Method)"]
    Controls --> ResetFault["2:ResetFault (Method)"]

    Engine --> Alarms["2:Alarms (Folder)"]
    Alarms --> InjectFault["2:InjectFault (Method)"]

    classDef objectNode fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef folderNode fill:#0f172a,stroke:#06b6d4,stroke-width:1px,color:#fff;
    classDef varNode fill:#064e3b,stroke:#10b981,stroke-width:1px,color:#fff;
    classDef methodNode fill:#78350f,stroke:#f59e0b,stroke-width:1px,color:#fff;

    class Engine objectNode;
    class Status,Sensors,Controls,Alarms folderNode;
    class IsRunning,FaultCode,FaultMessage,TotalHours,TripCounter,EngineSpeed,TargetSpeed,CoolantTemp,OilPressure,Vibration varNode;
    class StartEngine,StopEngine,SetTargetSpeed,ResetFault,InjectFault methodNode;
```

---

## 🛠️ Security & Network Layers

```text
 Layer                 Protocol & Technology                    Port / Endpoint
 ──────                ──────────────────────                   ───────────────
 Frontend UI           HTML5, SVG, Canvas, JS (ES6)             Browser Clients
   │
   ▼ (WebSocket / HTTP)
 Web SCADA Gateway     FastAPI + Uvicorn + WebSockets           http://localhost:8000
   │
   ▼ (OPC UA Binary TCP)
 OPC UA Server         AsyncUA (Python)                         opc.tcp://127.0.0.1:4840/freeopcua/server/
   │
   ▼ (In-Memory Physics)
 Engine Simulator      Mathematical Dynamic Model               In-Memory Python Instance
```
