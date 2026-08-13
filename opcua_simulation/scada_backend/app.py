import asyncio
import json
import logging
from typing import List, Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from asyncua import Client, ua
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SCADA_Backend")

app = FastAPI(title="OPC UA Web SCADA Gateway")

# Path to static folder
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

OPCUA_ENDPOINT = "opc.tcp://127.0.0.1:4840/freeopcua/server/"

class ConnectionManager:
    """Manages active WebSocket browser connections."""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Remaining: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        payload = json.dumps(message)
        for connection in list(self.active_connections):
            try:
                await connection.send_text(payload)
            except Exception:
                self.disconnect(connection)

manager = ConnectionManager()

# Global state cache of OPC UA tag telemetry
telemetry_cache: Dict[str, Any] = {
    "IsRunning": False,
    "EngineSpeed": 0.0,
    "TargetSpeed": 0.0,
    "CoolantTemp": 25.0,
    "OilPressure": 0.0,
    "Vibration": 0.0,
    "FaultCode": 0,
    "FaultMessage": "Connecting to OPC UA Server...",
    "TotalHours": 0.0,
    "TripCounter": 0.0,
    "connected": False
}

class OPCUAGlobalHandler:
    """Handler for OPC UA Subscription notifications."""
    def __init__(self, node_id_to_tag: Dict[str, str], loop: asyncio.AbstractEventLoop):
        self.node_id_to_tag = node_id_to_tag
        self.loop = loop

    def datachange_notification(self, node, val, data):
        node_id_str = str(node.nodeid)
        tag_name = self.node_id_to_tag.get(node_id_str)
        if tag_name:
            telemetry_cache[tag_name] = val
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({
                    "type": "telemetry",
                    "data": {tag_name: val}
                }),
                self.loop
            )

# Global client reference for method execution
opcua_client: Client = None
node_cache: Dict[str, Any] = {}

async def opcua_client_loop():
    """Background task maintaining persistent OPC UA connection & subscriptions."""
    global opcua_client, node_cache
    loop = asyncio.get_running_loop()

    while True:
        try:
            logger.info(f"Attempting connection to OPC UA Server at {OPCUA_ENDPOINT}...")
            async with Client(url=OPCUA_ENDPOINT) as client:
                opcua_client = client
                telemetry_cache["connected"] = True
                await manager.broadcast({"type": "status", "connected": True, "msg": "Connected to OPC UA Server"})
                logger.info("Connected to OPC UA Server successfully.")

                idx = await client.get_namespace_index("http://opcua.simulation.engine")
                objects = client.nodes.objects
                engine_obj = await objects.get_child([f"{idx}:IndustrialEngine"])

                status_folder = await engine_obj.get_child([f"{idx}:Status"])
                sensors_folder = await engine_obj.get_child([f"{idx}:Sensors"])
                controls_folder = await engine_obj.get_child([f"{idx}:Controls"])
                alarms_folder = await engine_obj.get_child([f"{idx}:Alarms"])

                # Store method nodes for invocation
                node_cache["StartEngine"] = await controls_folder.get_child([f"{idx}:StartEngine"])
                node_cache["StopEngine"] = await controls_folder.get_child([f"{idx}:StopEngine"])
                node_cache["SetTargetSpeed"] = await controls_folder.get_child([f"{idx}:SetTargetSpeed"])
                node_cache["ResetFault"] = await controls_folder.get_child([f"{idx}:ResetFault"])
                node_cache["InjectFault"] = await alarms_folder.get_child([f"{idx}:InjectFault"])
                node_cache["TargetSpeedNode"] = await sensors_folder.get_child([f"{idx}:TargetSpeed"])
                node_cache["ControlsFolder"] = controls_folder
                node_cache["AlarmsFolder"] = alarms_folder

                tag_map = {
                    "IsRunning": await status_folder.get_child([f"{idx}:IsRunning"]),
                    "FaultCode": await status_folder.get_child([f"{idx}:FaultCode"]),
                    "FaultMessage": await status_folder.get_child([f"{idx}:FaultMessage"]),
                    "TotalHours": await status_folder.get_child([f"{idx}:TotalHours"]),
                    "TripCounter": await status_folder.get_child([f"{idx}:TripCounter"]),
                    "EngineSpeed": await sensors_folder.get_child([f"{idx}:EngineSpeed"]),
                    "TargetSpeed": await sensors_folder.get_child([f"{idx}:TargetSpeed"]),
                    "CoolantTemp": await sensors_folder.get_child([f"{idx}:CoolantTemp"]),
                    "OilPressure": await sensors_folder.get_child([f"{idx}:OilPressure"]),
                    "Vibration": await sensors_folder.get_child([f"{idx}:Vibration"]),
                }

                # Create OPC UA Subscriptions (Monitored Items)
                node_id_to_tag = {str(node.nodeid): tag_name for tag_name, node in tag_map.items()}
                sub_handler = OPCUAGlobalHandler(node_id_to_tag, loop)
                subscription = await client.create_subscription(200, handler=sub_handler)
                await subscription.subscribe_data_change(list(tag_map.values()))

                logger.info("Subscribed to all OPC UA variables.")

                # Keep connection alive & poll whole dictionary every 1 second as fallback
                while True:
                    await asyncio.sleep(1.0)
                    # Health check connection protocol
                    if not getattr(client.uaclient, "protocol", None):
                        raise ConnectionError("OPC UA Protocol socket connection lost")
                    # Broadcast full snapshot periodically
                    await manager.broadcast({"type": "telemetry", "data": telemetry_cache})

        except (ConnectionRefusedError, OSError, Exception) as e:
            telemetry_cache["connected"] = False
            await manager.broadcast({"type": "status", "connected": False, "msg": f"OPC UA Connection Lost: {str(e)}"})
            logger.warning(f"OPC UA Client error: {e}. Reconnecting in 3s...")
            await asyncio.sleep(3.0)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(opcua_client_loop())

@app.get("/")
async def serve_index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    return FileResponse(index_path)

@app.get("/api/telemetry")
async def get_telemetry():
    return telemetry_cache

@app.get("/api/tree")
async def get_address_space_tree():
    """Browse OPC UA Address Space Tree for learning node structures."""
    if not opcua_client or not telemetry_cache.get("connected"):
        return {"error": "OPC UA Server not connected"}
    
    try:
        idx = await opcua_client.get_namespace_index("http://opcua.simulation.engine")
        objects = opcua_client.nodes.objects
        engine_obj = await objects.get_child([f"{idx}:IndustrialEngine"])

        async def browse_children(node):
            children = await node.get_children()
            result = []
            for child in children:
                browse_name = await child.read_browse_name()
                node_class = await child.read_node_class()
                node_id = str(child.nodeid)
                
                item = {
                    "name": browse_name.Name,
                    "node_id": node_id,
                    "node_class": node_class.name,
                    "children": []
                }
                
                if node_class == ua.NodeClass.Variable:
                    val = await child.read_value()
                    data_type = await child.read_data_type_as_variant_type()
                    item["value"] = val
                    item["data_type"] = data_type.name if data_type else "Unknown"
                elif node_class == ua.NodeClass.Object:
                    item["children"] = await browse_children(child)

                result.append(item)
            return result

        tree = {
            "name": "IndustrialEngine",
            "node_id": str(engine_obj.nodeid),
            "node_class": "Object",
            "children": await browse_children(engine_obj)
        }
        return tree
    except Exception as e:
        return {"error": str(e)}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    # Send initial state immediately
    await websocket.send_text(json.dumps({"type": "telemetry", "data": telemetry_cache}))
    try:
        while True:
            data_text = await websocket.receive_text()
            cmd = json.loads(data_text)
            action = cmd.get("action")

            if not opcua_client or not telemetry_cache.get("connected"):
                await websocket.send_text(json.dumps({"type": "response", "success": False, "msg": "OPC UA Server Offline"}))
                continue

            # Execute OPC UA Method Calls
            res_msg = "Command executed"
            res_success = True

            try:
                if action == "start":
                    method_node = node_cache.get("StartEngine")
                    parent_node = node_cache.get("ControlsFolder")
                    res = await parent_node.call_method(method_node)
                    res_success, res_msg = res[0], res[1]

                elif action == "stop":
                    method_node = node_cache.get("StopEngine")
                    parent_node = node_cache.get("ControlsFolder")
                    res = await parent_node.call_method(method_node)
                    res_success, res_msg = res[0], res[1]

                elif action == "set_speed":
                    speed = float(cmd.get("speed", 0))
                    method_node = node_cache.get("SetTargetSpeed")
                    parent_node = node_cache.get("ControlsFolder")
                    res = await parent_node.call_method(method_node, speed)
                    res_success, res_msg = res[0], res[1]

                elif action == "reset_fault":
                    method_node = node_cache.get("ResetFault")
                    parent_node = node_cache.get("ControlsFolder")
                    res = await parent_node.call_method(method_node)
                    res_success, res_msg = res[0], res[1]

                elif action == "inject_fault":
                    code = int(cmd.get("code", 1))
                    method_node = node_cache.get("InjectFault")
                    parent_node = node_cache.get("AlarmsFolder")
                    res = await parent_node.call_method(method_node, code)
                    res_success, res_msg = res[0], res[1]

                elif action == "write_target_speed_variable":
                    # Demonstrates writing directly to an OPC UA Variable Node
                    speed = float(cmd.get("speed", 0))
                    target_node = node_cache.get("TargetSpeedNode")
                    await target_node.write_value(ua.Variant(speed, ua.VariantType.Double))
                    res_success = True
                    res_msg = f"Wrote {speed} RPM directly to OPC UA Variable Node!"

                await websocket.send_text(json.dumps({
                    "type": "response",
                    "action": action,
                    "success": res_success,
                    "msg": res_msg
                }))

            except Exception as ex:
                logger.error(f"Error handling WebSocket action '{action}': {ex}")
                await websocket.send_text(json.dumps({
                    "type": "response",
                    "action": action,
                    "success": False,
                    "msg": f"OPC UA Call Failed: {str(ex)}"
                }))

    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000)

