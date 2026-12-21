"""IoTEquipment support module providedIoTDevice Description and Status Processing"""

import asyncio
from config.logger import setup_logging
from .iot_descriptor import IotDescriptor
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()


async def handleIotDescriptors(conn: "ConnectionHandler", descriptors):
    """Network description of treatments"""
    wait_max_time = 5
    while (
        not hasattr(conn, "func_handler")
        or conn.func_handler is None
        or not conn.func_handler.finish_init
    ):
        await asyncio.sleep(1)
        wait_max_time -= 1
        if wait_max_time <= 0:
            logger.bind(tag=TAG).debug("peer function handler")
            return

    functions_changed = False

    for descriptor in descriptors:
        # IfdescriptorNothing.propertiesandmethods, Skip directly
        if "properties" not in descriptor and "methods" not in descriptor:
            continue

        # Process MissingpropertiesSituation
        if "properties" not in descriptor:
            descriptor["properties"] = {}
            # Frommethodsin which to extract all parameters asproperties
            if "methods" in descriptor:
                for method_name, method_info in descriptor["methods"].items():
                    if "parameters" in method_info:
                        for param_name, param_info in method_info["parameters"].items():
                            # Convert parameter information to attribute information
                            descriptor["properties"][param_name] = {
                                "description": param_info["description"],
                                "type": param_info["type"],
                            }

        # CreateIOTDevice Description
        iot_descriptor = IotDescriptor(
            descriptor["name"],
            descriptor["description"],
            descriptor["properties"],
            descriptor["methods"],
        )
        conn.iot_descriptors[descriptor["name"]] = iot_descriptor
        functions_changed = True

    # Update if a new function is registeredfunctionDescription List
    if functions_changed and hasattr(conn, "func_handler"):
        # RegistrationIoTTools to Unified Tool Processing Device
        await conn.func_handler.register_iot_tools(descriptors)

        conn.func_handler.current_support_functions()


async def handleIotStatus(conn: "ConnectionHandler", states):
    """Networking of processes"""
    for state in states:
        for key, value in conn.iot_descriptors.items():
            if key == state["name"]:
                for property_item in value.properties:
                    for k, v in state["state"].items():
                        if property_item["name"] == k:
                            if type(v) != type(property_item["value"]):
                                logger.bind(tag=TAG).error(
                                    f"Properties{property_item['name']}The type of value does not match"
                                )
                                break
                            else:
                                property_item["value"] = v
                                logger.bind(tag=TAG).info(
                                    f"Update on the Internet: {key} , {property_item['name']} = {v}"
                                )
                            break
                break
