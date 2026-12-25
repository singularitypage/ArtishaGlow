import asyncio

from artisha_glow.ble_backend import DeviceAgent, _Batch


class FakeClient:
    def __init__(self):
        self.is_connected = True
        self.writes = []

    async def write_gatt_char(self, uuid, data, response=False):
        self.writes.append(bytes(data))
        await asyncio.sleep(0)


def make_agent(events):
    agent = DeviceAgent("garland", lambda kind, **kw: events.append((kind, kw)))
    agent.frame_gap = 0.001
    agent.gap_after = 0.001
    return agent


def test_live_updates_are_coalesced_latest_wins_and_priority():
    async def run():
        events = []
        client = FakeClient()
        agent = make_agent(events)
        agent.attach(client)
        agent.put_live("color", _Batch("цвет c1", (b"c1",)))
        agent.put_live("color", _Batch("цвет c2", (b"c2",)))
        agent.put_live("brightness", _Batch("яркость", (b"b1", b"b2")))
        agent.start_writer(client)
        await asyncio.sleep(0.08)
        assert client.writes == [b"b1", b"b2", b"c2"]
        tx = [kw for kind, kw in events if kind == "tx"]
        assert [x["label"] for x in tx] == ["яркость", "цвет c2"]
        agent.request_stop()
        await asyncio.sleep(0.01)

    asyncio.run(run())


def test_clear_keys_drops_stale_color_before_command_and_power_off_clears_live():
    async def run():
        events = []
        client = FakeClient()
        agent = make_agent(events)
        agent.attach(client)
        agent.start_writer(client)
        agent.put_live("color", _Batch("цвет", (b"stale-color",)))
        agent.put_command(_Batch("эффект", (b"effect",)), clear_keys=("color",))
        await asyncio.sleep(0.05)
        assert client.writes == [b"effect"]
        agent.put_live("brightness", _Batch("яркость", (b"bright",)))
        agent.put_command(_Batch("выкл", (b"off",)), clear_live=True)
        await asyncio.sleep(0.05)
        assert b"bright" not in client.writes
        assert client.writes[-1] == b"off"
        agent.request_stop()
        await asyncio.sleep(0.01)

    asyncio.run(run())


def test_every_batch_goes_in_order_with_gap():
    async def run():
        events = []
        client = FakeClient()
        agent = make_agent(events)
        agent.attach(client)
        agent.start_writer(client)
        agent.put_command(_Batch("раз", (b"1", b"2")))
        agent.put_command(_Batch("два", (b"3",)))
        await asyncio.sleep(0.06)
        assert client.writes == [b"1", b"2", b"3"]
        labels = [kw["label"] for kind, kw in events if kind == "tx"]
        assert labels == ["раз", "два"]
        assert [kw["frames"] for kind, kw in events if kind == "tx"] == [["31", "32"], ["33"]]
        agent.request_stop()
        await asyncio.sleep(0.01)

    asyncio.run(run())
