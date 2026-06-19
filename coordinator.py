import asyncio
import logging
import struct
import threading
import time

import websocket
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

WS_PATH = "/controler"


class KHKeeperCoordinator(DataUpdateCoordinator):

    def __init__(self, hass, host, device_id):

        super().__init__(
            hass,
            logger=_LOGGER,
            name="khkeeper",
            update_interval=None,
        )

        self.host = host
        self.device_id = device_id

        self.state = {
            "kh": None,
            "ph": None,
            "reagent": None,
            "progress": 0,
            "status": "idle",
            "connected": False,
        }

        self.ws = None
        self._ws_thread = None
        self._shutdown_requested = False

    async def async_start(self):
        """Start websocket in background thread with auto reconnect."""

        if self._ws_thread and self._ws_thread.is_alive():
            _LOGGER.debug("Websocket thread already running")
            return

        self._shutdown_requested = False

        def run_ws():

            while not self._shutdown_requested:

                try:
                    url = f"ws://{self.host}{WS_PATH}"

                    _LOGGER.warning(
                        "Connecting websocket to %s",
                        url
                    )

                    self.ws = websocket.WebSocketApp(
                        url,
                        on_open=self._on_open,
                        on_message=self._on_message,
                        on_error=self._on_error,
                        on_close=self._on_close,
                        subprotocols=["arduino"]
                    )

                    self.ws.run_forever(
                        ping_interval=30,
                        ping_timeout=10,
                    )

                except Exception as err:
                    _LOGGER.exception(
                        "Websocket thread exception: %s",
                        err
                    )

                if not self._shutdown_requested:
                    _LOGGER.warning(
                        "Websocket disconnected, retrying in 10 seconds"
                    )
                    time.sleep(10)

            _LOGGER.warning("Websocket thread exited cleanly")

        self._ws_thread = threading.Thread(
            target=run_ws,
            daemon=True,
            name="khkeeper_ws"
        )

        self._ws_thread.start()

    def disconnect(self):
        """Clean shutdown without reconnect."""

        _LOGGER.warning("Coordinator disconnect requested")

        self._shutdown_requested = True

        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass

        self.ws = None

    # --------------------------------------------------------
    # CONNECTION EVENTS
    # --------------------------------------------------------

    def _on_open(self, ws):

        _LOGGER.warning("Websocket connected")

        self.state["connected"] = True

        self.hass.loop.call_soon_threadsafe(
            self.async_set_updated_data,
            self.state.copy()
        )

        ws.send(f"{self.device_id}\x00khConnect\x00")

        ws.send(
            f"{self.device_id}\x00khRefresh\x00settings\x00"
        )

    def _on_message(self, ws, message):

        _LOGGER.debug("WS MESSAGE: %s", message)

        self._parse(message)

        # Thread-safe HA update
        self.hass.loop.call_soon_threadsafe(
            self.async_set_updated_data,
            self.state.copy()
        )

    def _on_error(self, ws, error):

        _LOGGER.warning("Websocket error: %s", error)

    def _on_close(self, ws, code, msg):

        self.state["connected"] = False

        self.hass.loop.call_soon_threadsafe(
            self.async_set_updated_data,
            self.state.copy()
        )

        if self._shutdown_requested:
            _LOGGER.warning("Websocket closed cleanly")
        else:
            _LOGGER.warning(
                "Websocket disconnected unexpectedly: "
                "code=%s msg=%s",
                code,
                msg
            )

    # --------------------------------------------------------
    # PAYLOAD PARSING
    # --------------------------------------------------------

    def _extract_latest_reading(self, blob):

        for i in range(len(blob) - 15):

            try:
                kh_raw = struct.unpack(">I", blob[i:i + 4])[0]
                ph_raw = struct.unpack(">I", blob[i + 4:i + 8])[0]

                kh = kh_raw / 10000.0
                ph = ph_raw / 10000.0

                if 4.0 <= kh <= 15.0 and 4.0 <= ph <= 9.0:
                    return kh, ph

            except Exception:
                pass

        return None, None

    # --------------------------------------------------------
    # MESSAGE PARSER
    # --------------------------------------------------------

    def _parse(self, msg):

        _LOGGER.debug("PARSE INPUT: %s", msg)
        _LOGGER.debug("STATE BEFORE: %s", self.state)

        if isinstance(msg, str):
            msg = msg.encode()

        parts = msg.split(b"\x00")

        if len(parts) < 3:
            return

        category = parts[1].decode(errors="ignore")
        subtype = parts[2].decode(errors="ignore")

        payload = b"\x00".join(parts[3:])

        # ----------------------------------------------------
        # KH
        # ----------------------------------------------------

        if category == "khRefresh" and subtype == "kh":

            if len(payload) >= 4:

                self.state["kh"] = (
                    int.from_bytes(payload[:4], "big") / 10000
                )

        # ----------------------------------------------------
        # PH
        # ----------------------------------------------------

        elif category == "khRefresh" and subtype == "pH":

            if len(payload) >= 4:

                self.state["ph"] = (
                    int.from_bytes(payload[-4:], "big") / 10000
                )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        elif category == "khRefresh" and subtype == "status":

            if len(payload) >= 3:

                self.state["status"] = (
                    "running"
                    if payload[1] != 0
                    else "idle"
                )

                self.state["progress"] = payload[2]

        # ----------------------------------------------------
        # SETTINGS
        # ----------------------------------------------------

        elif category == "khRefresh" and subtype == "settings":

            if len(payload) > 20:

                reagent = (
                    int.from_bytes(payload[12:16], "big")
                    / 10000
                )

                if reagent < 2000 and reagent > 50:

                    self.state["reagent"] = reagent

                    _LOGGER.debug(
                        "Reagent accepted: %s",
                        reagent
                    )

                else:

                    _LOGGER.warning(
                        "Ignoring invalid reagent value: %s",
                        reagent
                    )

            kh, ph = self._extract_latest_reading(payload)

            if kh is not None:
                self.state["kh"] = round(kh, 2)

            if ph is not None:
                self.state["ph"] = round(ph, 2)

        _LOGGER.debug("STATE AFTER: %s", self.state)

    # --------------------------------------------------------
    # COMMANDS
    # --------------------------------------------------------

    def start_test(self):

        if not self.ws:
            _LOGGER.warning(
                "Cannot start test - websocket not connected"
            )
            return

        ts_ms = str(int(time.time() * 1000))

        packet = (
            f"{self.device_id}"
            f"\x00khMeasurement"
            f"\x00takeNow"
            f"\x00{ts_ms}"
            f"\x00\x00"
        )

        try:

            self.ws.send(packet)

            _LOGGER.warning("Sent manual test trigger")

        except Exception as err:

            _LOGGER.exception(
                "Failed to send manual test trigger: %s",
                err
            )
