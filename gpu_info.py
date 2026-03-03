import subprocess
import logging
import time
from typing import Dict, List

def get_gpu_temperature() -> int:
    """
    Retrieves the maximum GPU temperature across all available GPUs using nvidia-smi.
    Returns:
        int: The maximum GPU temperature in Celsius, or -1 if an error occurred.
    """
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader'],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Split output by lines and convert to integers, ignoring empty strings
        temps = [int(temp.strip()) for temp in result.stdout.split('\n') if temp.strip()]
        
        if temps:
            return max(temps)
        return -1
    except subprocess.CalledProcessError as e:
        logging.error(f"Error running nvidia-smi for temperature: {e}")
        return -1
    except Exception as e:
        logging.error(f"Failed to retrieve GPU temperature: {e}")
        return -1


def get_gpu_ram_usage() -> List[Dict[str, int]]:
    """
    Retrieves overall GPU RAM usage for all available GPUs.
    Returns:
        List[Dict[str, int]]: A list of dictionaries containing 'index', 'used_memory_mb', and 'total_memory_mb' for each GPU.
    """
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,memory.used,memory.total', '--format=csv,noheader,nounits'],
            capture_output=True,
            text=True,
            check=True
        )
        usage_info = []
        for line in result.stdout.strip().split('\n'):
            if line:
                parts = [p.strip() for p in line.split(',')]
                if len(parts) == 3:
                    usage_info.append({
                        "index": int(parts[0]),
                        "used_memory_mb": int(parts[1]),
                        "total_memory_mb": int(parts[2])
                    })
        return usage_info
    except subprocess.CalledProcessError as e:
        logging.error(f"Error running nvidia-smi for overall RAM usage: {e}")
        return []
    except Exception as e:
        logging.error(f"Failed to retrieve overall GPU RAM usage: {e}")
        return []


def get_gpu_ram_usage_by_pid(pid: int) -> int:
    """
    Retrieves the memory used by a specific process ID on the GPU.
    Args:
        pid (int): The process ID to query.
    Returns:
        int: The memory used by the process in MB, or -1 if the process is not found or an error occurred.
             If the process is running on multiple GPUs, returns the total memory used across all GPUs.
    """
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
            capture_output=True,
            text=True,
            check=True
        )
        total_used_mb = 0
        found = False
        for line in result.stdout.strip().split('\n'):
            if line:
                parts = [p.strip() for p in line.split(',')]
                if len(parts) == 2:
                    current_pid = int(parts[0])
                    if current_pid == pid:
                        total_used_mb += int(parts[1])
                        found = True
        return total_used_mb if found else -1
    except subprocess.CalledProcessError as e:
        logging.error(f"Error running nvidia-smi for PID RAM usage: {e}")
        return -1
    except Exception as e:
        return -1

_last_temp_log_time = 0

def cooldown_gpu(threshold=80, cooldown_time=120, log_interval=60):
    """
    Checks if the GPU temperature exceeds the given threshold. If it does, 
    it pauses execution to allow the GPU to cool down.
    
    Args:
        threshold (int): The temperature in Celsius above which execution pauses. Default is 80.
        cooldown_time (int): Time in seconds to pause execution. Default is 120 (2 minutes).
        log_interval (int): Time in seconds between normal temperature logs. Default is 60.
    """
    global _last_temp_log_time
    max_temp = get_gpu_temperature()
    
    if max_temp >= threshold:
        logging.warning(f"High GPU Temperature Warning: {max_temp}°C (Threshold: {threshold}°C)")
        logging.info(f"Cooling down GPU for {cooldown_time} seconds...")
        time.sleep(cooldown_time)
        logging.info("Resuming execution.")
    else:
        current_time = time.time()
        if current_time - _last_temp_log_time >= log_interval:
            logging.info(f"Current GPU Temperature: {max_temp}°C")
            _last_temp_log_time = current_time
