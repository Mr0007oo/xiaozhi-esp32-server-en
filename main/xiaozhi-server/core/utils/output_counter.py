import datetime
from typing import Dict, Tuple

# Global Dictionary to store the daily output of each device
_device_daily_output: Dict[Tuple[str, datetime.date], int] = {}
# Record date of last check
_last_check_date: datetime.date = None


def reset_device_output():
    """
    Reset the daily output of all devices
    Chile0Click on this function
    """
    _device_daily_output.clear()


def get_device_output(device_id: str) -> int:
    """
    Output number of words on the day the device is acquired
    """
    current_date = datetime.datetime.now().date()
    return _device_daily_output.get((device_id, current_date), 0)


def add_device_output(device_id: str, char_count: int):
    """
    Increase number of output words for devices
    """
    current_date = datetime.datetime.now().date()
    global _last_check_date

    # If the first call or date changes, empty the counter
    if _last_check_date is None or _last_check_date != current_date:
        _device_daily_output.clear()
        _last_check_date = current_date

    current_count = _device_daily_output.get((device_id, current_date), 0)
    _device_daily_output[(device_id, current_date)] = current_count + char_count


def check_device_output_limit(device_id: str, max_output_size: int) -> bool:
    """
    Check if the device exceeds the output limit
    :return: True If the limit is exceeded,False If not exceeded
    """
    if not device_id:
        return False
    current_output = get_device_output(device_id)
    return current_output >= max_output_size
