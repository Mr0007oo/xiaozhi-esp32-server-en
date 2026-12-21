import os
import base64
import asyncio
import functools
import threading
import traceback
from typing import Optional, Dict

import httpx

TAG = __name__

#_retry_wait The fraction particle size:safe_close Back ~100ms It's a close-up.
_RETRY_WAIT_SLICE = 0.1


class DeviceNotFoundException(Exception):
    pass


class DeviceBindException(Exception):
    def __init__(self, bind_code):
        self.bind_code = bind_code
        super().__init__(f"Device binding error; code: {bind_code}")


class ManageApiShutdownError(Exception):
    """safe_close The end of the trial is an anomaly.__cause__ Keep the last reason for failure."""


class ManageApiClient:
    _instance = None
    _instance_lock = threading.Lock()  #Protection _instance with _closed to read and write
    _secret = None
    _closed = False  # Once safe_close() sets this to True, do not create another connection.

    def __new__(cls, config):
        """Single case model to ensure only global example and to support input configuration parameters"""
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._init_client(config)
            return cls._instance

    @classmethod
    def _init_client(cls, config):
        """Initialize configuration (delay to create client)"""
        cls.config = config.get("manager-api")

        if not cls.config:
            raise Exception("manager-apiConfiguration error")

        if not cls.config.get("url") or not cls.config.get("secret"):
            raise Exception("manager-apiYes.urlorsecretConfiguration error")

        if "你" in cls.config.get("secret"):
            raise Exception("Please configure firstmanager-apiYes.secret")

        cls._secret = cls.config.get("secret")
        cls.max_retries = cls.config.get("max_retries", 6)  #Maximum number of retries
        cls.retry_delay = cls.config.get("retry_delay", 10)  #Initial retry delay(sec)
        # Do not create the AsyncClient here; create it lazily when first needed.
        cls._closed = False

    @classmethod
    def _build_client(cls) -> httpx.AsyncClient:
        """Create an AsyncClient dedicated to a single business request (including retries).

        Constraints: By Caller ``async with`` Same. loop Internal closes and prohibits cross-request caches; constructs to perform outside the lock to avoid and request blocking of event cycles.
        """
        with cls._instance_lock:
            if cls._closed:
                raise Exception("ManageApiClientClosed, no newHTTPClient")
            base_url = cls.config.get("url")
            secret = cls._secret
            timeout = cls.config.get("timeout", 30)
        return httpx.AsyncClient(
            base_url=base_url,
            headers={
                "User-Agent": f"PythonClient/2.0 (PID:{os.getpid()})",
                "Accept": "application/json",
                "Authorization": "Bearer " + secret,
            },
            timeout=timeout,
            # This connection is used only for this request; set keepalive_expiry longer than retry_delay.
            # Prevents the end of the intra-pool connection during the waiting period for retesting.
            limits=httpx.Limits(
                max_keepalive_connections=1,
                keepalive_expiry=max(30, cls.retry_delay + 5),
            ),
            trust_env=False,
            # verify=True is passed through to httpcore for TLS certificate validation.
            # context（Unlocked), share single cases and shake hands with competition.
            verify=True,
        )

    @classmethod
    async def _async_request(
        cls, client: httpx.AsyncClient, method: str, endpoint: str, **kwargs
    ) -> Dict:
        """I'm on it. client Execute a single request; respond to read-and-read and release back to the connect pool."""
        endpoint = endpoint.lstrip("/")
        response = None
        try:
            response = await client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 10041:
                raise DeviceNotFoundException(result.get("msg"))
            elif result.get("code") == 10042:
                raise DeviceBindException(result.get("msg"))
            elif result.get("code") != 0:
                raise Exception(f"APIReturn error: {result.get('msg', 'Unknown error')}")
            return result.get("data")
        finally:
            if response is not None:
                try:
                    await response.aclose()
                except Exception:
                    # Constraints: Release abnormalities must be swallowed and business abnormalities avoided, disruptions to retesting
                    pass

    @classmethod
    def _should_retry(cls, exception: Exception) -> bool:
        """Let's try it again."""
        # Network connection-related error
        if isinstance(
            exception, (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError)
        ):
            return True

        # RPE Only"without sending a response"（The response was not started, the body weight test was safe;
        # The request for a cut-off variant may be duplicated and degraded to non-retest when the case is changed.
        if isinstance(exception, httpx.RemoteProtocolError):
            return "without sending a response" in str(exception)

        # HTTPStatus Code Error
        if isinstance(exception, httpx.HTTPStatusError):
            status_code = exception.response.status_code
            return status_code in [408, 429, 500, 502, 503, 504]

        return False

    @classmethod
    async def _retry_wait(cls):
        """Wait for the retry delay, allowing safe_close() to interrupt it (checking _closed every 100 ms).

        Do not always wait for the full retry_delay; after shutdown, the remaining delay must not hold up the retry loop.
        """
        remaining = cls.retry_delay
        while remaining > 0 and not cls._closed:
            step = min(_RETRY_WAIT_SLICE, remaining)
            await asyncio.sleep(step)
            remaining -= step

    @classmethod
    async def _execute_async_request(cls, method: str, endpoint: str, **kwargs) -> Dict:
        """Operational Request Executor with Retest Mechanism.

        The client is created once for the full retry process and closed by ``async with``. safe_close does not cancel an in-flight request; it only interrupts the retry wait. See ManageApiShutdownError.
        """
        client = cls._build_client()
        async with client:
            retry_count = 0

            while retry_count <= cls.max_retries:
                try:
                    # Send the request.
                    return await cls._async_request(client, method, endpoint, **kwargs)
                except Exception as e:
                    # Retry the request.
                    if retry_count < cls.max_retries and cls._should_retry(e):
                        retry_count += 1
                        print(
                            f"{method} {endpoint} request failed; retrying in {cls.retry_delay:.1f} seconds ({retry_count})"
                        )
                        await cls._retry_wait()
                        if cls._closed:
                            # Keep the shutdown exception separate so it is not mistaken for a request failure.
                            # Network error.
                            raise ManageApiShutdownError(
                                f"safe_close Interrupted retry waiting: {e}") from e
                        continue
                    else:
                        # Raise the error if no retries remain.
                        raise

    @classmethod
    def _get_instance(cls) -> Optional["ManageApiClient"]:
        """Line secures a single case reference.

        Constraints: The caller must hold a partial reference for return, and reread after emptiness is prohibited _instance（TOCTOU window).
        """
        with cls._instance_lock:
            return cls._instance

    @classmethod
    def safe_close(cls):
        """Close the requested entry; en route requests the release of the client in the respective event cycle.

        Started requests are not cancelled; shutdown interrupts pending retries and skips the remaining attempts (see _retry_wait).
        """
        with cls._instance_lock:
            cls._closed = True
            cls._instance = None


def api_guard(error_msg: str = None, raise_when_closed: bool = False):
    """Decorators: Unique access to single cases, emptied and abnormal pockets Bottom

    - Pass. _get_instance() A local reference to the one-time acquisition of the example, inserted into the decorative function
      First parameter, eliminate safe_close() Between TOCTOU Competing windows;
    - When instance is not initialized or closed:raise_when_closed=True Throw clear anomaly
      （to start the path function), otherwise return silently None（(a) For the preservation of the path;
    - If error_msg is not None, log the request error and return None.
      Yes None when the anomaly is thrown out and is handled by the caller.
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            instance = ManageApiClient._get_instance()
            if instance is None:
                if raise_when_closed:
                    raise Exception("ManageApiClientNot initialized or closed")
                return None
            if error_msg is None:
                return await func(instance, *args, **kwargs)
            try:
                return await func(instance, *args, **kwargs)
            except Exception as e:
                # Chain httpx and parsing errors; report only the business-level error.
                # Use the following message.
                if isinstance(e, (httpx.HTTPError, ValueError)):
                    print(f"{error_msg}: {e}\n{traceback.format_exc()}")
                else:
                    print(f"{error_msg}: {e}")
                return None

        return wrapper

    return decorator


@api_guard(raise_when_closed=True)
async def get_server_config(instance) -> Optional[Dict]:
    """Get Server Basic Configuration"""
    return await instance._execute_async_request("POST", "/config/server-base")


@api_guard(raise_when_closed=True)
async def get_agent_models(
    instance, mac_address: str, client_id: str, selected_module: Dict
) -> Optional[Dict]:
    """Fetch proxy model configuration"""
    return await instance._execute_async_request(
        "POST",
        "/config/agent-models",
        json={
            "macAddress": mac_address,
            "clientId": client_id,
            "selectedModule": selected_module,
        },
    )


@api_guard("Failed to get replacement word")
async def get_correct_words(instance, mac_address: str) -> Optional[Dict]:
    """Get Smart Replace Words"""
    return await instance._execute_async_request(
        "POST", "/config/correct-words",
        json={"macAddress": mac_address}
    )


@api_guard("Failed to generate and save chat record summary")
async def generate_and_save_chat_summary(instance, session_id: str) -> Optional[Dict]:
    """Generates and saves the chat record summary (calls during the daemon and returns silently when service is closed None）"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-summary/{session_id}/save",
    )


@api_guard("Failed to generate and save chat titles")
async def generate_and_save_chat_title(instance, session_id: str) -> Optional[Dict]:
    """Generates and saves chat titles (calls during the daemon, returns silently when service is closed) None）"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-title/{session_id}/generate",
    )


@api_guard("TTSFailed to report")
async def report(
    instance, mac_address: str, session_id: str, chat_type: int, content: str, audio, report_time
) -> Optional[Dict]:
    """We're gonna need a walk-in."""
    if not content:
        return None
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-history/report",
        json={
            "macAddress": mac_address,
            "sessionId": session_id,
            "chatType": chat_type,
            "content": content,
            "reportTime": report_time,
            "audioBase64": (
                base64.b64encode(audio).decode("utf-8") if audio else None
            ),
        },
    )


@api_guard("Address Book Search Failed")
async def lookup_address_book(instance, caller_mac: str, nickname: str) -> Optional[Dict]:
    """Find Target Device by Nick"""
    return await instance._execute_async_request(
        "GET",
        f"/device/address-book/lookup?callerMac={caller_mac}&nickname={nickname}",
    )


def init_service(config):
    ManageApiClient(config)


def manage_api_http_safe_close():
    ManageApiClient.safe_close()
