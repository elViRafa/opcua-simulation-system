import asyncio
import sys
import os
import time
import subprocess
from asyncua import Client

async def test_opcua_server_and_client():
    url = "opc.tcp://127.0.0.1:4840/freeopcua/server/"
    print(f"Connecting to OPC UA Server at {url}...")
    
    async with Client(url=url) as client:
        idx = await client.get_namespace_index("http://opcua.simulation.engine")
        assert idx > 0, "Namespace index should be greater than 0"
        print(f"[OK] Namespace index retrieved: {idx}")

        objects = client.nodes.objects
        engine_obj = await objects.get_child([f"{idx}:IndustrialEngine"])
        assert engine_obj is not None, "IndustrialEngine object node not found"
        print("[OK] Found IndustrialEngine node")

        sensors_folder = await engine_obj.get_child([f"{idx}:Sensors"])
        controls_folder = await engine_obj.get_child([f"{idx}:Controls"])

        speed_node = await sensors_folder.get_child([f"{idx}:EngineSpeed"])
        start_method = await controls_folder.get_child([f"{idx}:StartEngine"])
        stop_method = await controls_folder.get_child([f"{idx}:StopEngine"])
        speed_method = await controls_folder.get_child([f"{idx}:SetTargetSpeed"])

        # 1. Test StartEngine Method
        res = await controls_folder.call_method(start_method)
        print(f"[OK] Call StartEngine -> Success: {res[0]}, Msg: {res[1]}")
        assert res[0] is True

        # 2. Test SetTargetSpeed Method
        res_speed = await controls_folder.call_method(speed_method, 1200.0)
        print(f"[OK] Call SetTargetSpeed(1200) -> Success: {res_speed[0]}, Msg: {res_speed[1]}")
        assert res_speed[0] is True

        # Wait briefly for physics step
        await asyncio.sleep(1.5)
        current_speed = await speed_node.read_value()
        print(f"[OK] Current Engine Speed after ramp: {current_speed} RPM")
        assert current_speed > 0

        # 3. Test StopEngine Method
        res_stop = await controls_folder.call_method(stop_method)
        print(f"[OK] Call StopEngine -> Success: {res_stop[0]}, Msg: {res_stop[1]}")
        assert res_stop[0] is True

    print("==========================================")
    print(" ALL OPC UA SERVER & CLIENT TESTS PASSED! ")
    print("==========================================")

if __name__ == "__main__":
    asyncio.run(test_opcua_server_and_client())
