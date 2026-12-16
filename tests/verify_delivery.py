"""Run with python -B tests/verify_delivery.py <clean AP 0.6.8 source checkout>."""
import os
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


root = Path(__file__).resolve().parents[1]
scratch = tempfile.TemporaryDirectory()
here = Path(scratch.name)
ap = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ap))
os.environ.update(SKIP_REQUIREMENTS_UPDATE="1", APCONFIG_NO_GUI="1")
from Utils import local_path, user_path
local_path.cached_path = str(ap)
user_path.cached_path = str(here)
import settings
settings.skip_autosave = True
package = here / "worlds" / "smo.apworld"
package.parent.mkdir()
with ZipFile(package, "w", ZIP_DEFLATED) as archive:
    for file in (root / "World" / "smo").rglob("*"):
        if file.is_file() and "__pycache__" not in file.parts:
            archive.write(file, file.relative_to(root / "World"))

from worlds.smo import SMOWorld
import asyncio
from unittest.mock import AsyncMock
from worlds.smo.Connector.Client import SMOContext, handle_proxy, send_pending, victory_room_id
from worlds.smo.Connector.Packets import Packet, PacketType, ItemType
from worlds.smo.Connector.Transport import read_game_packet
from NetUtils import NetworkItem, NetworkPlayer


async def test_permit_quota():
    ctx = SMOContext(None, None)
    ctx.slot_data = dict(kingdom_permits=True, short_kingdom_route=[1, 9], reachability_version=4,
                         counts=SMOWorld.moon_counts, coin_values={})
    ctx.proxy_guid = bytes(16)

    def receive(*names):
        index = len(ctx.items_received)
        # CommonContext updates the inventory before calling on_package. Use remote rewards.
        items = [NetworkItem(SMOWorld.item_name_to_id[name], index + i, 2, 1) for i, name in enumerate(names)]
        ctx.items_received.extend(items)
        ctx.on_package("ReceivedItems", dict(index=index, items=items))

    def masks():
        return [msg.packet.mask for msg in ctx.proxy_msgs if msg.header.packet_type == PacketType.PermitState]

    try:
        receive("Cascade Kingdom Permit", "Sand Kingdom Permit", "Frog", *(["Cascade Power Moon"] * 8),
                "Snow Power Moon", "Sand Multi-Moon", "Sand Story Moon", "Power Star")
        assert ctx.permit_progress() == (1 << 1, 14, 15)
        assert masks() == [1 << 1]
        receive("Bowser Power Moon")
        assert ctx.player_data.item_index == len(ctx.items_received)
        assert ctx.permit_progress() == (1 << 1, 15, 15)
        assert masks() == [1 << 1, (1 << 1) | (1 << 12)]
        ctx.forward_permit_state()
        assert len(masks()) == 2
        for version in (3, 2, 1, None):
            if version is None:
                del ctx.slot_data["reachability_version"]
            else:
                ctx.slot_data["reachability_version"] = version
            assert ctx.permit_progress() == (1 << 1, 9, 15)
    finally:
        await ctx.shutdown()


async def test_delivery():
    ctx = SMOContext(None, None)
    room = victory_room_id("test", 0, 1)
    ctx.seed_name = "test"
    ctx.server_locations = {22, 1167, 2499, 3600}
    ctx.checked_locations = {1167}
    slot = dict(counts={k: 10 for k in SMOWorld.moon_counts}, goal=13, death_link=False,
                regionals=False, capture_sanity=True, shop_games=[], shop_players=[], shop_ap_items=[],
                shop_replace_data={k: {} for k in ("caps", "clothes", "souvenirs", "stickers", "moons")},
                shine_items={"9": []}, shine_replace_data={"9": {}}, shine_colors={}, lake_painting=True)
    ctx.on_package("Connected", dict(slot=1, team=0, slot_data=slot, checked_locations=[1167],
                                     players=[NetworkPlayer(0, 1, "test", "test")]))
    ctx.send_msgs = AsyncMock()
    server = await asyncio.start_server(lambda r, w: handle_proxy(r, w, ctx), "127.0.0.1", 0)

    async def connect():
        reader, writer = await asyncio.open_connection("127.0.0.1", server.sockets[0].getsockname()[1])
        hello = bytearray(Packet(bytes(16), packet_type=PacketType.Connect).serialize())
        hello[18:20] = (39).to_bytes(2, "little")
        hello.extend(b"\xfe\xff" + bytes(28) + b"AP1\0\x01")
        writer.write(hello[:8])
        await writer.drain()
        writer.write(hello[8:])
        await writer.drain()
        received = []
        while True:
            p = await asyncio.wait_for(read_game_packet(reader), 2)
            assert p
            received.append(p.header.packet_type)
            if p.header.packet_type == PacketType.Check:
                assert p.packet.index == -4 and p.packet.stage.rstrip("\0") == f"{room:016x}"
            if p.header.packet_type == PacketType.ShineChecks:
                break
        assert received[:4] == [PacketType.Init, PacketType.VictoryState, PacketType.Check, PacketType.SlotData]
        return reader, writer

    def check(uid, kind=ItemType.Moon, token=room):
        return Packet(bytes(16), packet_type=PacketType.Check,
                      packet_data=[uid, kind, -1, "AP1", f"{token:016x}", 0]).serialize()

    async def next_check(reader):
        while True:
            frame = await asyncio.wait_for(read_game_packet(reader), 2)
            assert frame
            if frame.header.packet_type == PacketType.Check:
                return frame.packet

    try:
        for attempt in range(2):
            reader, writer = await connect()
            ctx.on_package("ReceivedItems", dict(index=0, items=[(3701, 12, 1, 1)]))
            assert not ctx.player_data.current_home_stage
            writer.write(Packet(bytes(16), packet_type=PacketType.ChangeStage,
                                packet_data=["SnowWorldHomeStage", 1]).serialize())
            await writer.drain()
            grant = await next_check(reader)
            assert grant.index == 0 and grant.item_type == ItemType.Capture and grant.location_id == 0
            if attempt == 0:
                writer.write(check(22) + check(22) + check(524) + check(22, ItemType.Capture)
                             + check(23, token=room + 1))
                await writer.drain()
                ack = await next_check(reader)
                assert ack.index == -2 and ack.item_type == ItemType.Capture
                assert set(ctx.pending_by_room[room]) == {22, 3600}
                ctx.send_msgs.side_effect = ConnectionError()
                try:
                    await send_pending(ctx, 10)
                except ConnectionError:
                    pass
                else:
                    raise AssertionError("send failure was not exercised")
                ctx.send_msgs.side_effect = None
                await send_pending(ctx, 13)
                assert {"cmd": "LocationChecks", "locations": [22, 3600]} in ctx.send_msgs.call_args.args[0]
                assert set(ctx.pending_by_room[room]) == {22, 3600}
            else:
                ctx.checked_locations.update((22, 3600))
                ctx.on_package("RoomUpdate", {"checked_locations": [22, 3600]})
                acks = [await next_check(reader) for _ in range(2)]
                assert {a.location_id for a in acks if a.index == -2} == {22, 524}
                assert not ctx.pending_by_room[room]
                writer.write(check(2, ItemType.Cap))
                await writer.drain()
                local = await next_check(reader)
                assert local.item_type == ItemType.Cap and local.index == -1
            writer.close()
            await writer.wait_closed()
            await asyncio.sleep(0.06)
        ctx.pending_by_room[room][22] = set()
        ctx.server_msgs.append({"cmd": "StatusUpdate", "status": 30})
        ctx.bind_room(room + 1)
        assert not ctx.server_msgs and not ctx.proxy_msgs and not ctx.pending_by_room.get(room + 1)
        ctx.bind_room(room)
        assert set(ctx.pending_by_room[room]) == {22}
    finally:
        server.close()
        await server.wait_closed()
        await ctx.shutdown()
    print("Loopback handshake, stage replay, send failure, acknowledgements, purchase and room isolation passed.")


asyncio.run(test_permit_quota())
asyncio.run(test_delivery())
