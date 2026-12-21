import time
import asyncio
import logging
import statistics
import base64
from typing import Dict
from tabulate import tabulate
from core.utils.vllm import create_instance
from config.settings import load_config

# Set the global log level to WARNING to suppress INFO-level logs.
logging.basicConfig(level=logging.WARNING)

description = "Vision-language model performance test"


class AsyncVisionPerformanceTester:
    def __init__(self, config):
        self.config = config

        self.test_images = [
            "../../docs/images/demo1.png",
            "../../docs/images/demo2.png",
        ]
        self.test_questions = [
            "这张图片里有什么？",
            "请描述一下图片内容。",
        ]

        # Load test pictures
        self.results = {"vllm": {}}

    async def _test_vllm(self, vllm_name: str, config: Dict) -> Dict:
        """Test the performance of a single vision-language model."""
        try:
            # Check whether the API key is configured.
            if "api_key" in config and any(
                x in config["api_key"] for x in ["你的", "placeholder", "sk-xxx"]
            ):
                print(f"⏭️  VLLM {vllm_name} has no configured api_key; skipping.")
                return {"name": vllm_name, "type": "vllm", "errors": 1}

            # Get the actual type (compatible with the old configuration)
            module_type = config.get("type", vllm_name)
            vllm = create_instance(module_type, config)

            print(f"🖼️ Test VLLM: {vllm_name}")

            # Create a test task for each question and image.
            test_tasks = []
            for question in self.test_questions:
                for image in self.test_images:
                    test_tasks.append(
                        self._test_single_vision(vllm_name, vllm, question, image)
                    )

            # Execute all test tasks.
            test_results = await asyncio.gather(*test_tasks)

            # Process the results.
            valid_results = [r for r in test_results if r is not None]
            if not valid_results:
                print(f"⚠️  {vllm_name} returned no valid results; check the configuration.")
                return {"name": vllm_name, "type": "vllm", "errors": 1}

            response_times = [r["response_time"] for r in valid_results]

            # Filter outliers.
            mean = statistics.mean(response_times)
            stdev = statistics.stdev(response_times) if len(response_times) > 1 else 0
            filtered_times = [t for t in response_times if t <= mean + 3 * stdev]

            if len(filtered_times) < len(test_tasks) * 0.5:
                print(f"⚠️  {vllm_name} has too few valid results; the network may be unstable.")
                return {"name": vllm_name, "type": "vllm", "errors": 1}

            return {
                "name": vllm_name,
                "type": "vllm",
                "avg_response": sum(response_times) / len(response_times),
                "std_response": (
                    statistics.stdev(response_times) if len(response_times) > 1 else 0
                ),
                "errors": 0,
            }

        except Exception as e:
            print(f"⚠️ VLLM {vllm_name} test failed: {str(e)}")
            return {"name": vllm_name, "type": "vllm", "errors": 1}

    async def _test_single_vision(
        self, vllm_name: str, vllm, question: str, image: str
    ) -> Dict:
        """Test a single image-and-question pair."""
        try:
            print(f"📝 {vllm_name} starting test: {question[:20]}...")
            start_time = time.time()

            # Read the image and encode it as Base64.
            with open(image, "rb") as image_file:
                image_data = image_file.read()
                image_base64 = base64.b64encode(image_data).decode("utf-8")

            # Request a response from the model.
            response = vllm.response(question, image_base64)
            response_time = time.time() - start_time
            print(f"✓ {vllm_name} response completed in {response_time:.3f}s")

            return {
                "name": vllm_name,
                "type": "vllm",
                "response_time": response_time,
            }
        except Exception as e:
            print(f"⚠️ {vllm_name} test failed: {str(e)}")
            return None

    def _print_results(self):
        """Print the test results."""
        vllm_table = []
        for name, data in self.results["vllm"].items():
            if data["errors"] == 0:
                stability = data["std_response"] / data["avg_response"]
                vllm_table.append(
                    [
                        name,
                        f"{data['avg_response']:.3f}sec",
                        f"{stability:.3f}",
                    ]
                )

        if vllm_table:
            print("\nVision-language model performance results:\n")
            print(
                tabulate(
                    vllm_table,
                    headers=["Model", "Average response time", "Stability"],
                    tablefmt="github",
                    colalign=("left", "right", "right"),
                    disable_numparse=True,
                )
            )
        else:
            print("\n⚠️ No vision-language models are available for testing.")

    async def run(self):
        """Run the full benchmark."""
        print("🔍 Checking available vision-language models...")

        if not self.test_images:
            print(f"\n⚠️  No image files were found under {self.image_root}; cannot run the test.")
            return

        # Create test tasks for configured models.
        all_tasks = []

        # Test each configured VLLM provider.
        if self.config.get("VLLM") is not None:
            for vllm_name, config in self.config.get("VLLM", {}).items():
                if "api_key" in config and any(
                    x in config["api_key"] for x in ["你的", "placeholder", "sk-xxx"]
                ):
                    print(f"⏭️  VLLM {vllm_name} has no configured api_key; skipping.")
                    continue
                print(f"🖼️ Added VLLM test task: {vllm_name}")
                all_tasks.append(self._test_vllm(vllm_name, config))

        print(f"\n✅ Found {len(all_tasks)} available vision-language models.")
        print(f"✅ Using {len(self.test_images)} test images.")
        print(f"✅ Using {len(self.test_questions)} test questions.")
        print("\n⏳ Starting concurrent tests for all models...\n")

        # Run all tests concurrently.
        all_results = await asyncio.gather(*all_tasks, return_exceptions=True)

        # Process the results.
        for result in all_results:
            if isinstance(result, dict) and result["errors"] == 0:
                self.results["vllm"][result["name"]] = result

        # Print the results.
        print("\n📊 Generating the test report...")
        self._print_results()


async def main():
    config = await load_config()
    tester = AsyncVisionPerformanceTester(config)
    await tester.run()


if __name__ == "__main__":
    asyncio.run(main())
