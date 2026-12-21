import os
import asyncio
from config.config_loader import read_config, get_project_dir, load_config


default_config_file = "config.yaml"
config_file_valid = False


def check_config_file():
    global config_file_valid
    if config_file_valid:
        return
    """
    Simplified configuration check to indicate only the use of user profiles
    """
    custom_config_file = get_project_dir() + "data/." + default_config_file
    if not os.path.exists(custom_config_file):
        raise FileNotFoundError(
            "Not founddata/.config.yamlFile, please confirm if the profile exists by curriculum"
        )

    # Check if FromAPIRead Configuration
    config = asyncio.run(load_config())
    if config.get("read_config_from_api", False):
        print("FromAPIRead Configuration")
        old_config_origin = read_config(custom_config_file)
        if old_config_origin.get("selected_module") is not None:
            error_msg = "Your profile contains both the configuration of the Chile console and the local configuration:\n"
            error_msg += "\nIt is recommended that you:\n"
            error_msg += "1、Copy config_from_api.yaml to data and rename it to .config.yaml\n"
            error_msg += "2、Configure interface addresses and keys by tutorial\n"
            raise ValueError(error_msg)
    config_file_valid = True
