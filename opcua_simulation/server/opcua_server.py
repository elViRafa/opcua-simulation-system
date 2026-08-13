import asyncio
import logging
from asyncua import Server, uamethod, ua
from engine_physics import EnginePhysics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OPCUA_Server")

class OPCUAEngineServer:
    def __init__(self, endpoint="opc.tcp://0.0.0.0:4840/freeopcua/server/", name="Industrial Engine OPC UA Simulator"):
        self.endpoint = endpoint
        self.name = name
        self.engine = EnginePhysics()
        self.server = Server()
        self.idx = 0
        self.nodes = {}
        self._running = False

    async def setup(self):
        await self.server.init()
        self.server.set_endpoint(self.endpoint)
        self.server.set_server_name(self.name)

        # Set up security policy
        self.server.set_security_policy([
            ua.SecurityPolicyType.NoSecurity,
        ])
        
        # Register custom namespace
        uri = "http://opcua.simulation.engine"
        self.idx = await self.server.register_namespace(uri)
        logger.info(f"Registered OPC UA Namespace '{uri}' with index {self.idx}")

        # Root Objects folder reference
        objects = self.server.nodes.objects

        # Create Main Device Object: IndustrialEngine
        engine_obj = await objects.add_object(self.idx, "IndustrialEngine")

        # Organise into functional sub-folders
        status_folder = await engine_obj.add_folder(self.idx, "Status")
        sensors_folder = await engine_obj.add_folder(self.idx, "Sensors")
        controls_folder = await engine_obj.add_folder(self.idx, "Controls")
        alarms_folder = await engine_obj.add_folder(self.idx, "Alarms")

        # -------------------------------------------------------------
        # 1. STATUS VARIABLES
        # -------------------------------------------------------------
        self.nodes["IsRunning"] = await status_folder.add_variable(
            self.idx, "IsRunning", False, ua.VariantType.Boolean
        )
        self.nodes["FaultCode"] = await status_folder.add_variable(
            self.idx, "FaultCode", 0, ua.VariantType.UInt16
        )
        self.nodes["FaultMessage"] = await status_folder.add_variable(
            self.idx, "FaultMessage", "Normal Operation", ua.VariantType.String
        )
        self.nodes["TotalHours"] = await status_folder.add_variable(
            self.idx, "TotalHours", self.engine.total_hours, ua.VariantType.Double
        )
        self.nodes["TripCounter"] = await status_folder.add_variable(
            self.idx, "TripCounter", 0.0, ua.VariantType.Double
        )

        # -------------------------------------------------------------
        # 2. SENSOR VARIABLES
        # -------------------------------------------------------------
        self.nodes["EngineSpeed"] = await sensors_folder.add_variable(
            self.idx, "EngineSpeed", 0.0, ua.VariantType.Double
        )
        self.nodes["TargetSpeed"] = await sensors_folder.add_variable(
            self.idx, "TargetSpeed", 0.0, ua.VariantType.Double
        )
        self.nodes["CoolantTemp"] = await sensors_folder.add_variable(
            self.idx, "CoolantTemp", 25.0, ua.VariantType.Double
        )
        self.nodes["OilPressure"] = await sensors_folder.add_variable(
            self.idx, "OilPressure", 0.0, ua.VariantType.Double
        )
        self.nodes["Vibration"] = await sensors_folder.add_variable(
            self.idx, "Vibration", 0.0, ua.VariantType.Double
        )

        # Make TargetSpeed & EngineSpeed writable
        await self.nodes["TargetSpeed"].set_writable()
        await self.nodes["EngineSpeed"].set_writable()

        # -------------------------------------------------------------
        # 3. OPC UA METHODS (RPC Calls)
        # -------------------------------------------------------------
        out_args = [
            ua.Argument(Name="Success", DataType=ua.NodeId(ua.ObjectIds.Boolean), ValueRank=-1, Description="Operation success status"),
            ua.Argument(Name="Message", DataType=ua.NodeId(ua.ObjectIds.String), ValueRank=-1, Description="Status message")
        ]
        
        # Method handlers bound to physics engine
        @uamethod
        def start_engine_handler(parent):
            success, msg = self.engine.start()
            logger.info(f"OPC UA Method 'StartEngine' called -> Success: {success}, Msg: {msg}")
            return [success, msg]

        @uamethod
        def stop_engine_handler(parent):
            success, msg = self.engine.stop()
            logger.info(f"OPC UA Method 'StopEngine' called -> Success: {success}, Msg: {msg}")
            return [success, msg]

        @uamethod
        def set_speed_handler(parent, speed: float):
            success, msg = self.engine.set_target_speed(speed)
            logger.info(f"OPC UA Method 'SetTargetSpeed({speed})' called -> Success: {success}, Msg: {msg}")
            return [success, msg]

        @uamethod
        def reset_fault_handler(parent):
            success, msg = self.engine.reset_fault()
            logger.info(f"OPC UA Method 'ResetFault' called -> Success: {success}, Msg: {msg}")
            return [success, msg]

        @uamethod
        def inject_fault_handler(parent, fault_code: int):
            success, msg = self.engine.inject_fault(fault_code)
            logger.info(f"OPC UA Method 'InjectFault({fault_code})' called -> Success: {success}, Msg: {msg}")
            return [success, msg]

        # Add methods to Controls folder
        await controls_folder.add_method(self.idx, "StartEngine", start_engine_handler, [], out_args)
        await controls_folder.add_method(self.idx, "StopEngine", stop_engine_handler, [], out_args)
        
        speed_in_arg = [ua.Argument(Name="TargetSpeedRPM", DataType=ua.NodeId(ua.ObjectIds.Double), ValueRank=-1, Description="Speed in RPM (0 - 3600)")]
        await controls_folder.add_method(self.idx, "SetTargetSpeed", set_speed_handler, speed_in_arg, out_args)
        
        await controls_folder.add_method(self.idx, "ResetFault", reset_fault_handler, [], out_args)

        fault_in_arg = [ua.Argument(Name="FaultCode", DataType=ua.NodeId(ua.ObjectIds.UInt16), ValueRank=-1, Description="1:Overheat, 2:LowOil, 3:HighVib, 4:E-Stop")]
        await alarms_folder.add_method(self.idx, "InjectFault", inject_fault_handler, fault_in_arg, out_args)

        logger.info("OPC UA Address space populated successfully!")

    async def run(self):
        await self.setup()
        self._running = True
        self.last_target_speed = 0.0
        logger.info(f"Starting OPC UA Server listening on {self.endpoint}...")
        
        async with self.server:
            while self._running:
                # 1. Physics Step
                dt = 0.2
                self.engine.step(dt)

                # 2. Check if an external client modified TargetSpeed node directly via write
                try:
                    node_val = await self.nodes["TargetSpeed"].get_value()
                    if abs(node_val - self.last_target_speed) > 0.1:
                        self.engine.set_target_speed(node_val)
                except Exception:
                    pass

                # 3. Update OPC UA Variable Values with explicit Variant wrappers
                await self.nodes["IsRunning"].write_value(ua.Variant(self.engine.is_running, ua.VariantType.Boolean))
                await self.nodes["EngineSpeed"].write_value(ua.Variant(round(self.engine.current_speed, 1), ua.VariantType.Double))
                await self.nodes["TargetSpeed"].write_value(ua.Variant(round(self.engine.target_speed, 1), ua.VariantType.Double))
                self.last_target_speed = round(self.engine.target_speed, 1)
                await self.nodes["CoolantTemp"].write_value(ua.Variant(round(self.engine.temperature, 2), ua.VariantType.Double))
                await self.nodes["OilPressure"].write_value(ua.Variant(round(self.engine.oil_pressure, 2), ua.VariantType.Double))
                await self.nodes["Vibration"].write_value(ua.Variant(round(self.engine.vibration, 2), ua.VariantType.Double))
                await self.nodes["FaultCode"].write_value(ua.Variant(int(self.engine.fault_code), ua.VariantType.UInt16))
                await self.nodes["FaultMessage"].write_value(ua.Variant(str(self.engine.fault_message), ua.VariantType.String))
                await self.nodes["TotalHours"].write_value(ua.Variant(round(self.engine.total_hours, 4), ua.VariantType.Double))
                await self.nodes["TripCounter"].write_value(ua.Variant(round(self.engine.trip_counter, 1), ua.VariantType.Double))

                await asyncio.sleep(dt)

if __name__ == "__main__":
    server = OPCUAEngineServer()
    asyncio.run(server.run())
