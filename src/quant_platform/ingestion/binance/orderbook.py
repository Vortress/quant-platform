import asyncio
import json

import requests
import websockets

URL_WSS = "wss://stream.binance.com:9443/ws/bnbbtc@depth"
URL_API = "https://api.binance.com/api/v3/depth"

PARAMS = {"symbol": "BNBBTC", "limit": 5000}


class WebsocketTreatment:
    def __init__(self, url: str):
        self.url: str = url
        self.buffer = asyncio.Queue()
        self.first_event_is_received = asyncio.Event()
        self.first_event = {}
        self.last_update_id = ""

    async def connect(self):
        async with websockets.connect(self.url) as ws:
            async for raw_msg in ws:
                try:
                    msg = json.loads(raw_msg)
                    await self.buffer.put(msg)
                    if not self.first_event_is_received.is_set():
                        self.first_event_is_received.set()
                        self.first_event = msg
                        self.last_update_id = msg["U"]
                except json.JSONDecodeError:
                    print("Wrong JSON format")


class RestApiCall:
    def __init__(self, url: str, params: dict):
        self.url = url
        self.params = params
        self.lastUpdateId = ""

    async def getSnapshot(self):
        response = await asyncio.to_thread(requests.get, self.url, params=self.params)
        response.raise_for_status()
        data = response.json()
        self.lastUpdateId = data["lastUpdateId"]
        return data


class SyncManager:
    def __init__(self, queue, lastUpdateId, initial_snapshot):
        self.queue = queue
        self.lastUpdateId = lastUpdateId
        self.first_valid_event = {}
        self.is_syncronyzed = False
        self.valid = []
        self.full_history = []
        self.snapshot_data = initial_snapshot

    async def run(self):
        while True:
            event = await self.queue.get()
            if event["u"] <= self.lastUpdateId:
                self.full_history.append(
                    {"event": event, "gap_detected": False, "status": "discarded"}
                )
                continue  # No hago nada, ya lo he sacado de la queue.
            if event["U"] <= self.lastUpdateId + 1 <= event["u"]:
                self.valid.append(event)
                self.full_history.append(
                    {"event": event, "gap_detected": False, "status": "applied"}
                )
                self.lastUpdateId = event["u"]
                self.is_syncronyzed = True
            elif event["U"] > self.lastUpdateId + 1:
                self.is_syncronyzed = False
                await self.resync(event)

    async def resync(self, event):
        is_valid = False
        while is_valid == False:
            apicall = RestApiCall(URL_API, PARAMS)
            self.snapshot_data = await apicall.getSnapshot()
            self.lastUpdateId = apicall.lastUpdateId
            if event["u"] <= self.lastUpdateId:
                self.valid = []
                is_valid = True
                self.full_history.append(
                    {"event": event, "gap_detected": True, "status": "discarded"}
                )
            elif event["U"] <= self.lastUpdateId + 1 <= event["u"]:
                self.valid = [event]
                self.full_history.append(
                    {"event": event, "gap_detected": True, "status": "applied"}
                )
                self.lastUpdateId = event["u"]
                is_valid = True
            elif event["U"] > self.lastUpdateId + 1:
                is_valid = False


async def main():
    websocket = WebsocketTreatment(URL_WSS)
    ws_connection = asyncio.create_task(websocket.connect())
    await websocket.first_event_is_received.wait()
    apicall = RestApiCall(URL_API, PARAMS)
    initial_snapshot = await apicall.getSnapshot()
    syncro = SyncManager(websocket.buffer, apicall.lastUpdateId, initial_snapshot)
    await syncro.run()


asyncio.run(main())
