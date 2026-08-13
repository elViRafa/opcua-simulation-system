# 📘 Comprehensive Guide: How OPC UA Works & Its Usage in This Project

---

## 🌟 1. Introduction to OPC UA

**OPC UA (Open Platform Communications Unified Architecture)** is the international standard (IEC 62541) protocol for industrial automation, Industrial Internet of Things (IIoT), and Industry 4.0 applications.

It provides a secure, vendor-independent, object-oriented framework for communicating data between industrial hardware (PLCs, sensors, CNC machines, engine controllers) and software systems (SCADA, MES, ERP, Cloud platforms).

### 📊 Comparison with Other Protocols

| Feature | Modbus TCP | HTTP REST API | MQTT | OPC UA |
| :--- | :--- | :--- | :--- | :--- |
| **Data Structure** | Raw Register Memory | JSON / Unstructured | Byte Payloads | **Rich Object-Oriented Address Space** |
| **Communication** | Polling (Request-Resp) | Polling (Request-Resp) | Pub/Sub Broker | **Pub/Sub Monitored Items + RPC Methods** |
| **Security** | None (Unencrypted) | TLS (HTTPS) | TLS | **Built-in X.509 Certs, Encryption, Roles** |
| **Industrial Context**| Memory Addresses (40001) | Custom API Endpoints | Topic Strings | **Standard Types, Units, Ranges, Alarms** |

---

## ⚙️ 2. Core Concepts & Mechanics of OPC UA

### 2.1 The Address Space & Node Model
OPC UA represents an entire industrial asset as an interconnected graph of **Nodes**.

Each Node contains:
1. **NodeId**: Unique identifier within the server. Composed of:
   - **Namespace Index (`ns`)**: Scope discriminator (e.g. `ns=2` for custom application models).
   - **Identifier Type**: Numeric (`i=1001`) or String (`s="EngineSpeed"`).
2. **NodeClass**:
   - `Object`: Represents physical or logical entities (e.g., `IndustrialEngine`).
   - `Folder`: Organizes nodes into structured hierarchies (e.g., `Sensors`, `Controls`).
   - `Variable`: Holds data values with metadata (`DataType`, `AccessLevel`, `Units`).
   - `Method`: Exposes executable Remote Procedure Calls (RPC) with input/output parameters.
3. **Attributes**:
   - `Value`: The actual data payload (e.g., `1800.0`).
   - `DataType`: Primitive type (e.g., `Double`, `Boolean`, `UInt16`, `String`).
   - `AccessLevel`: Read/Write permissions (`CurrentRead`, `CurrentWrite`).

---

### 2.2 Subscriptions & Monitored Items (Push Notifications)
Traditional SCADA polling creates excessive network overhead:

$$\text{Polling Requests} = N_{\text{tags}} \times \frac{1}{\text{poll interval}}$$

OPC UA uses **Subscriptions** and **Monitored Items**:
1. The client opens a single persistent TCP socket connection (`opc.tcp://`).
2. The client registers **Monitored Items** for specific node attributes (e.g. `EngineSpeed.Value`).
3. The server samples node values locally on its own internal clock (e.g., every `200ms`).
4. **DataChangeNotifications** are sent over TCP **only when data changes occur** (or exceed a deadband threshold).

---

### 2.3 Method Calls (Remote Procedure Calls - RPC)
OPC UA supports server-side methods executed by clients:
- Clients call methods by passing input arguments (e.g. `SetTargetSpeed(speed=2400.0)`).
- The server validates parameters against safety rules before updating system state and returning result structures (`[Success: Boolean, Message: String]`).

---

### 2.4 Security & Authentication
OPC UA provides end-to-end security built directly into the protocol:
- **Security Policies**: `None`, `Basic256Sha256`, `Aes128_Sha256_RsaOaep`.
- **Message Modes**: `None`, `Sign`, `SignAndEncrypt`.
- **User Authentication**: Anonymous, Username/Password, or User X.509 Certificates.

---

## 🏭 3. How OPC UA is Used in This Project

In this simulation platform, OPC UA acts as the **central industrial control and data highway** connecting physical engine simulation, diagnostic clients, and the Web SCADA interface.

### 🏗️ Project Architecture Map

```text
 ┌──────────────────────────────────────────────┐
 │         Industrial Engine Physics            │
 │     (RPM, Temp, Oil Pressure, Vibration)     │
 └──────────────────────┬───────────────────────┘
                        │
                        ▼
 ┌──────────────────────────────────────────────┐
 │             Python OPC UA Server             │
 │                (asyncua)                     │
 │ • Address Space: ns=2;s="IndustrialEngine"   │
 │ • Endpoint: opc.tcp://127.0.0.1:4840/       │
 └──────────────┬───────────────┬───────────────┘
                │               │
  (Subscriptions / Calls)    (External OPC UA Connection)
                │               │
                ▼               ▼
 ┌────────────────────────┐  ┌─────────────────────────────┐
 │    Web SCADA Gateway   │  │   Third-Party Diagnostic    │
 │ (FastAPI + WebSocket)  │  │  • UaExpert                 │
 └──────────────┬─────────┘  │  • Node-RED                 │
                │            │  • Ignition SCADA           │
                ▼            └─────────────────────────────┘
 ┌──────────────────────────────────────────────┐
 │         Web SCADA Dashboard (Frontend)       │
 │   Gauges, Oscilloscope Chart, ECU Controls   │
 └──────────────────────────────────────────────┘
```

---

### 3.1 Project Address Space Structure

The OPC UA Server defines custom namespace `http://opcua.simulation.engine` (`ns=2`) with this node tree:

```text
Root
└── Objects
    └── 2:IndustrialEngine (Object)
        ├── 2:Status (Folder)
        │   ├── 2:IsRunning (Variable, Boolean, ReadOnly)
        │   ├── 2:FaultCode (Variable, UInt16, ReadOnly)
        │   ├── 2:FaultMessage (Variable, String, ReadOnly)
        │   ├── 2:TotalHours (Variable, Double, ReadOnly)
        │   └── 2:TripCounter (Variable, Double, ReadOnly)
        ├── 2:Sensors (Folder)
        │   ├── 2:EngineSpeed (Variable, Double, RPM, Writable)
        │   ├── 2:TargetSpeed (Variable, Double, RPM, Writable)
        │   ├── 2:CoolantTemp (Variable, Double, °C, ReadOnly)
        │   ├── 2:OilPressure (Variable, Double, bar, ReadOnly)
        │   └── 2:Vibration (Variable, Double, mm/s, ReadOnly)
        ├── 2:Controls (Folder)
        │   ├── 2:StartEngine (Method) -> Returns [Success, Message]
        │   ├── 2:StopEngine (Method) -> Returns [Success, Message]
        │   ├── 2:SetTargetSpeed (Method) -> In: [Speed] -> Returns [Success, Message]
        │   └── 2:ResetFault (Method) -> Returns [Success, Message]
        └── 2:Alarms (Folder)
            └── 2:InjectFault (Method) -> In: [FaultCode] -> Returns [Success, Message]
```

---

### 3.2 Implementation Highlights in Code

#### 1. Server Setup (`server/opcua_server.py`)
```python
# Create server & register namespace
self.server = Server()
await self.server.init()
self.server.set_endpoint("opc.tcp://0.0.0.0:4840/freeopcua/server/")

idx = await self.server.register_namespace("http://opcua.simulation.engine")

# Create object node & folders
engine_obj = await self.server.nodes.objects.add_object(idx, "IndustrialEngine")
sensors_folder = await engine_obj.add_folder(idx, "Sensors")

# Create variable node
speed_node = await sensors_folder.add_variable(idx, "EngineSpeed", 0.0, ua.VariantType.Double)
```

#### 2. Monitored Item Subscription (`scada_backend/app.py`)
```python
# Client subscribes to data changes on server
class OPCUAGlobalHandler:
    def datachange_notification(self, node, val, data):
        # Triggered whenever server updates value!
        telemetry_cache[tag_name] = val
        broadcast_websocket({"type": "telemetry", "data": {tag_name: val}})

subscription = await client.create_subscription(200, handler=sub_handler)
await subscription.subscribe_data_change(nodes)
```

#### 3. Method Invocation (`scada_backend/app.py`)
```python
# Executing OPC UA RPC Method remotely
start_method = await controls_folder.get_child([f"{idx}:StartEngine"])
result = await controls_folder.call_method(start_method)
# result -> [True, "Engine start command accepted"]
```

---

## 🛠️ 4. Practical Hands-On Exercises

### Exercise 1: Diagnostic Inspection with UaExpert
1. Download **UaExpert** (Unified Automation free client).
2. Connect to `opc.tcp://127.0.0.1:4840/freeopcua/server/` as `Anonymous`.
3. Drag `Objects/IndustrialEngine/Sensors/EngineSpeed` into the **Data Access View**.
4. Right-click `Objects/IndustrialEngine/Controls/StartEngine` -> Click **Call Method**.
5. Observe live RPM acceleration in UaExpert!

### Exercise 2: Direct Variable Write vs Method Execution
In the Web SCADA Dashboard:
- **Method Execution**: Clicking **START ENGINE** invokes method `StartEngine()` which safely validates state before starting.
- **Direct Variable Write**: Dragging the slider and clicking **⚡ Direct Node Write** writes a new value directly to the `TargetSpeed` variable node (`ns=2;s="TargetSpeed"`).

---

## 🚀 5. How to Run the System

```bash
python opcua_simulation/run_all.py
```
- **Web SCADA Interface**: [http://localhost:8000](http://localhost:8000)
- **OPC UA Endpoint**: `opc.tcp://127.0.0.1:4840/freeopcua/server/`
