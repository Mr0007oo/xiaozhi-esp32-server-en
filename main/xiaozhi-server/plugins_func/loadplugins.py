import importlib
import pkgutil
from config.logger import setup_logging

TAG = __name__

logger = setup_logging()

def auto_import_modules(package_name):
    """
    Automatically import all modules in the specified package.

    Args:
        package_name (str): Name of the package, e.g. 'functions'.
    """
    # Path to fetch package
    package = importlib.import_module(package_name)
    package_path = package.__path__

    # All modules in the package
    for _, module_name, _ in pkgutil.iter_modules(package_path):
        # Import Module
        full_module_name = f"{package_name}.{module_name}"
        importlib.import_module(full_module_name)
        # logger.bind(tag=TAG).info(f"Modules '{full_module_name}' Loaded")