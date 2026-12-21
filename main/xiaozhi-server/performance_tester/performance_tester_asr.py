import asyncio
import logging
import os
import time
import concurrent.futures
from typing import Dict, Optional
import aiohttp
from tabulate import tabulate
from core.utils.asr import create_instance as create_stt_instance

# Set the global log level to WARNING to suppress INFO-level logs.
logging.basicConfig(level=logging.WARNING)

description = "Voice recognition model performance test"

class ASRPerformanceTester:
    def __init__(self):
        self.config = self._load_config_from_data_dir()
        self.test_wav_list = self._load_test_wav_files()
        self.results = {"stt": {}}
        
        # Debug logging
        print(f"[DEBUG] Loaded ASR configuration: {self.config.get('ASR', {})}")
        print(f"[DEBUG] Number of audio files: {len(self.test_wav_list)}")

    def _load_config_from_data_dir(self) -> Dict:
        """Load configuration from all .config.yaml files in the data directory."""
        config = {"ASR": {}}
        data_dir = os.path.join(os.getcwd(), "data")
        print(f"[DEBUG] Scanning configuration directory: {data_dir}")

        for root, _, files in os.walk(data_dir):
            for file in files:
                if file.endswith(".config.yaml"):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            import yaml
                            file_config = yaml.safe_load(f)
                            # Support both uppercase and lowercase ASR configuration keys.
                            asr_config = file_config.get("ASR") or file_config.get("asr")
                            if asr_config:
                                config["ASR"].update(asr_config)
                                print(f"[DEBUG] Successfully loaded ASR configuration from {file_path}")
                    except Exception as e:
                        print(f" Failed to load configuration file {file_path}: {str(e)}")
        return config

    def _load_test_wav_files(self) -> list:
        """Load test audio files and log their paths for debugging."""
        wav_root = os.path.join(os.getcwd(), "config", "assets")
        print(f"[DEBUG] Audio file directory: {wav_root}")
        test_wav_list = []
        
        if os.path.exists(wav_root):
            file_list = os.listdir(wav_root)
            print(f"[DEBUG] Found audio files: {file_list}")
            for file_name in file_list:
                file_path = os.path.join(wav_root, file_name)
                if os.path.getsize(file_path) > 300 * 1024:  # 300 KB
                    with open(file_path, "rb") as f:
                        test_wav_list.append(f.read())
        else:
            print(f" Directory does not exist: {wav_root}")
        return test_wav_list

    async def _test_single_audio(self, stt_name: str, stt, audio_data: bytes) -> Optional[float]:
        """Test the performance of a single audio file."""
        try:
            start_time = time.time()
            text, _ = await stt.speech_to_text_wrapper([audio_data], "1", stt.audio_format)
            if text is None:
                return None
            
            duration = time.time() - start_time
            
            # Treat durations below one millisecond as anomalous.
            if abs(duration) < 0.001:  # Less than 1 ms is considered abnormal.
                print(f"{stt_name} detected an abnormal duration: {duration:.6f}s (treated as an error)")
                return None
                
            return duration
        except Exception as e:
            error_msg = str(e).lower()
            if "502" in error_msg or "bad gateway" in error_msg:
                print(f"{stt_name} encountered a 502 error")
                return None
            return None

    async def _test_stt_with_timeout(self, stt_name: str, config: Dict) -> Dict:
        """Test one STT provider asynchronously with timeout control."""
        try:
            # Check whether the configuration is valid.
            token_fields = ["access_token", "api_key", "token"]
            if any(
                field in config
                and str(config[field]).lower() in ["你的", "placeholder", "none", "null", ""]
                for field in token_fields
            ):
                print(f"  STT {stt_name} has no valid access_token/api_key; skipped")
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Configuration error"
                }

            module_type = config.get("type", stt_name)
            stt = create_stt_instance(module_type, config, delete_audio_file=True)
            if stt is None:
                print(f"  STT {stt_name} could not be loaded (insufficient available memory); skipped")
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Insufficient memory"
                }
            stt.audio_format = "pcm"

            print(f" Testing STT: {stt_name}")

            # Use a thread pool and enforce a timeout.
            loop = asyncio.get_event_loop()
            
            # Test the first audio file to check connectivity.
            try:
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(
                        lambda: asyncio.run(self._test_single_audio(stt_name, stt, self.test_wav_list[0]))
                    )
                    first_result = await asyncio.wait_for(
                        asyncio.wrap_future(future), timeout=10.0
                    )
                    
                    if first_result is None:
                        print(f" {stt_name} connection failed")
                        return {
                            "name": stt_name,
                            "type": "stt",
                            "errors": 1,
                            "error_type": "Network error"
                        }
            except asyncio.TimeoutError:
                print(f" {stt_name} connection timed out (10 seconds); skipped")
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Connection timeout"
                }
            except Exception as e:
                error_msg = str(e).lower()
                if "502" in error_msg or "bad gateway" in error_msg:
                    print(f" {stt_name} encountered a 502 error; skipped")
                    return {
                        "name": stt_name,
                        "type": "stt",
                        "errors": 1,
                        "error_type": "502 network error"
                    }
                print(f" {stt_name} connection error: {str(e)}")
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Network error"
                }

            # Run the full test with timeout control.
            total_time = 0
            valid_tests = 0
            test_count = len(self.test_wav_list)
            
            for i, audio_data in enumerate(self.test_wav_list, 1):
                try:
                    with concurrent.futures.ThreadPoolExecutor() as executor:
                        future = executor.submit(
                            lambda: asyncio.run(self._test_single_audio(stt_name, stt, audio_data))
                        )
                        duration = await asyncio.wait_for(
                            asyncio.wrap_future(future), timeout=10.0
                        )
                        
                        if duration is not None and duration > 0.001:  
                            total_time += duration
                            valid_tests += 1
                            print(f" {stt_name} [{i}/{test_count}] duration: {duration:.2f}s")
                        else:
                            print(f" {stt_name} [{i}/{test_count}] test failed (including an anomalous 0.000s duration)")
                            
                except asyncio.TimeoutError:
                    print(f" {stt_name} [{i}/{test_count}] timed out (10 seconds); skipped")
                    continue
                except Exception as e:
                    error_msg = str(e).lower()
                    if "502" in error_msg or "bad gateway" in error_msg:
                        print(f" {stt_name} [{i}/{test_count}] 502 error; skipped")
                        return {
                            "name": stt_name,
                            "type": "stt",
                            "errors": 1,
                            "error_type": "502 network error"
                        }
                    print(f" {stt_name} [{i}/{test_count}] error: {str(e)}")
                    continue
            # Check the number of successful tests.
            if valid_tests < test_count * 0.3:  # Require at least a 30% success rate.
                print(f" {stt_name} too few successful tests ({valid_tests}/{test_count}); the network may be unstable")
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Network error"
                }

            if valid_tests == 0:
                return {
                    "name": stt_name,
                    "type": "stt",
                    "errors": 1,
                    "error_type": "Network error"
                }

            avg_time = total_time / valid_tests
            return {
                "name": stt_name,
                "type": "stt",
                "avg_time": avg_time,
                "success_rate": f"{valid_tests}/{test_count}",
                "errors": 0,
            }

        except Exception as e:
            error_msg = str(e).lower()
            if "502" in error_msg or "bad gateway" in error_msg:
                error_type = "502 network error"
            elif "timeout" in error_msg:
                error_type = "Connection timeout"
            else:
                error_type = "Network error"
            print(f"⚠️ {stt_name} test failed: {str(e)}")
            return {
                "name": stt_name,
                "type": "stt",
                "errors": 1,
                "error_type": error_type
            }

    def _print_results(self):
        """Print test results sorted by response time."""
        print("\n" + "=" * 50)
        print("ASR performance test results")
        print("=" * 50)

        if not self.results.get("stt"):
            print("No test results available")
            return

        headers = ["Model Name", "Average time (s)", "Success rate", "Status"]
        table_data = []

        # Collect and categorize all results.
        valid_results = []
        error_results = []

        for name, data in self.results["stt"].items():
            if data["errors"] == 0:
                # Successful results
                avg_time = f"{data['avg_time']:.3f}"
                success_rate = data.get("success_rate", "N/A")
                status = "✅ Normal"
                
                # Save the value used for sorting.
                sort_key = data["avg_time"]
                
                valid_results.append({
                    "name": name,
                    "avg_time": avg_time,
                    "success_rate": success_rate,
                    "status": status,
                    "sort_key": sort_key,
                })
            else:
                # Failed results
                avg_time = "-"
                success_rate = "0/N"
                
                # Get the specific error type.
                error_type = data.get("error_type", "Network error")
                status = f"❌ {error_type}"
                
                error_results.append([name, avg_time, success_rate, status])

        # Sort successful results from fastest to slowest.
        valid_results.sort(key=lambda x: x["sort_key"])

        # Convert the sorted successful results to table rows.
        for result in valid_results:
            table_data.append([
                result["name"],
                result["avg_time"],
                result["success_rate"],
                result["status"],
            ])

        # Append failed results to the end of the table.
        table_data.extend(error_results)

        print(tabulate(table_data, headers=headers, tablefmt="grid"))
        print("\nTest notes:")
        print("- Timeout control: a single audio request waits for up to 10 seconds.")
        print("- Error handling: models with 502 errors, timeouts, or network errors are skipped.")
        print("- Success rate: successfully recognized audio files divided by total test audio files.")
        print("- Sorting: models are sorted by average time from fastest to slowest; failed models appear last.")
        print("\nTest complete!")

    async def run(self):
        """Run the full asynchronous test."""
        print("Finding available ASR modules...")
        if not self.config.get("ASR"):
            print("No ASR modules found in the configuration")
            return

        all_tasks = []
        for stt_name, config in self.config["ASR"].items():
            # Check whether the configuration is valid.
            token_fields = ["access_token", "api_key", "token"]
            if any(
                field in config
                and str(config[field]).lower() in ["你的", "placeholder", "none", "null", ""]
                for field in token_fields
            ):
                print(f"ASR {stt_name} has no valid access_token/api_key; skipped")
                continue
            
            print(f"Added ASR test task: {stt_name}")
            all_tasks.append(self._test_stt_with_timeout(stt_name, config))

        if not all_tasks:
            print("No available ASR module can be tested.")
            return

        print(f"\nFound {len(all_tasks)} available ASR modules")
        print("\nStarting tests for all ASR modules...")
        all_results = await asyncio.gather(*all_tasks, return_exceptions=True)

        # Process the results.
        for result in all_results:
            if isinstance(result, dict) and result.get("type") == "stt":
                self.results["stt"][result["name"]] = result

        # Print the results.
        self._print_results()


async def main():
    tester = ASRPerformanceTester()
    await tester.run()


if __name__ == "__main__":
    asyncio.run(main())