import asyncio
import importlib
from pathlib import Path
import sys
import types
import unittest

# Import the real packet and transport modules without the AP world registry.
root = Path(__file__).resolve().parents[1] / "World" / "smo"
for name, path in (("_smo_transport", root), ("_smo_transport.Connector", root / "Connector")):
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package
packets = importlib.import_module("_smo_transport.Connector.Packets")
transport = importlib.import_module("_smo_transport.Connector.Transport")
data = importlib.import_module("_smo_transport.Connector.Data")
Packet, Kind = packets.Packet, packets.PacketType
guid = bytes(range(16))


def slot():
    return Packet(guid, packet_type=Kind.SlotData,
                  packet_data=[5, 16, 16, 8, 10, 20, 10, 10, 18, 3, 8, 250, 500,
                               False, False, (), (9, 1, 8, 7)])


def item(location):
    return Packet(guid, packet_type=Kind.Check,
                  packet_data=[location, packets.ItemType.Moon, 1, "", "", 0])


class ConnectorGoalTest(unittest.TestCase):
    def test_completion_reward_is_a_flag(self):
        self.assertEqual(data.inverse_flag_items[39], "Beat the Game")
        self.assertEqual(data.get_item_type(39), -4)

    def test_every_current_goal_uses_its_apworld_location(self):
        from test_tracker_regen import _load_world

        world = _load_world()
        player_module = importlib.import_module(f"{world.__name__}.Connector.Player")
        options = importlib.import_module(f"{world.__name__}.Options")
        player = player_module.SMOPlayer()
        self.assertFalse(player.check_goal(2499))
        expected = {"sand": 560, "lake": 424, "metro": 95, "luncheon": 290,
                    "moon": 2499, "dark": 1055, "darker": 1061}
        for goal, location in expected.items():
            with self.subTest(goal=goal):
                player.goal = options.Goal.from_any(goal).value
                self.assertTrue(player.check_goal(location))
                self.assertFalse(player.check_goal(22))


class ConnectorTransportTest(unittest.IsolatedAsyncioTestCase):
    def test_long_text_makes_progress_and_terminates_utf8_fields(self):
        Player = importlib.import_module("_smo_transport.Connector.Player").SMOPlayer
        for word in ("x" * 64, "x" * 65, "x" * 66, "x" * 67, "\u96ea" * 26):
            player = Player()
            player.add_message("a " + word)
            self.assertEqual("".join(player.messages), "a " + word)
            self.assertTrue(all(len(part.encode()) <= 66 for part in player.messages))
        labels = packets.ApInfoPacket(2, 0, 1, 2, ["x", "\u96ea" * 26, "\xe9" * 21]).serialize()
        self.assertEqual(len(labels), 128)
        for i in (8, 48, 88):
            self.assertEqual(labels[i+39], 0)
            labels[i:i+40].decode("utf8")
        chat = packets.ChatMessagePacket(messages=["\u96ea" * 26] * 3).serialize()
        self.assertEqual(len(chat), 225)
        self.assertEqual(chat[74::75], bytes(3))

    async def test_single_writer_handles_superseded_snapshot(self):
        from types import SimpleNamespace
        sent = []
        endpoint = object()
        ctx = SimpleNamespace(endpoint=endpoint, proxy_msgs=[item(1), item(2)], game_connected=True,
                              player_data=SimpleNamespace(current_home_stage="Snow"))

        async def drain():
            if len(sent) == 1:
                ctx.proxy_msgs[:] = [ctx.proxy_msgs[0], ctx.proxy_msgs[1], item(3)]
            elif len(sent) == 3:
                ctx.endpoint = None
            await asyncio.sleep(0)

        writer = SimpleNamespace(write=sent.append, drain=drain)
        await asyncio.wait_for(transport.write_game_packets(ctx, endpoint, writer), 1)
        self.assertEqual(sent, [item(i).serialize() for i in (1, 2, 3)])

    async def test_fragmented_header_body_and_adjacent_frame(self):
        reader = asyncio.StreamReader()
        route = slot().serialize()
        check = item(22).serialize()
        pending = asyncio.create_task(transport.read_game_packet(reader))
        reader.feed_data(route[:7])
        await asyncio.sleep(0)
        self.assertFalse(pending.done())
        reader.feed_data(route[7:23])
        await asyncio.sleep(0)
        self.assertFalse(pending.done())
        reader.feed_data(route[23:] + check)
        decoded = await pending
        self.assertEqual(decoded.packet.short_route, (9, 1, 8, 7))
        self.assertEqual((await transport.read_game_packet(reader)).packet.location_id, 22)

    async def test_eof_between_packets_vs_mid_frame(self):
        reader = asyncio.StreamReader()
        reader.feed_eof()
        self.assertIsNone(await transport.read_game_packet(reader))
        data = slot().serialize()
        for partial in (data[:7], data[:22], data[:20]):
            reader = asyncio.StreamReader()
            reader.feed_data(partial)
            reader.feed_eof()
            with self.assertRaises(asyncio.IncompleteReadError):
                await transport.read_game_packet(reader)

    async def test_negative_size_is_not_consumed(self):
        reader = asyncio.StreamReader()
        saved = slot().serialize()
        reader.feed_data(saved[:18] + b"\xff\xff" + saved)
        with self.assertRaises(ValueError):
            await transport.read_game_packet(reader)
        self.assertEqual((await transport.read_game_packet(reader)).packet.short_route, (9, 1, 8, 7))

    def test_slot_and_init_bypass_held_items(self):
        first, second, route = item(22), item(17), slot()
        init = Packet(guid, packet_type=Kind.Init)
        queue = [first, init, second, route]
        self.assertEqual(list(transport.take_sendable_packets(queue, False)), [init, route])
        self.assertEqual(queue, [first, second])
        self.assertEqual(list(transport.take_sendable_packets(queue, True)), [first, second])
        self.assertEqual(queue, [])

    async def test_permit_snapshot_can_arrive_before_the_stage_is_known(self):
        mask = (1 << 4) | (1 << 9) | (1 << 12)
        packet = Packet(guid, packet_type=Kind.PermitState, packet_data=[mask])
        held = item(22)
        queue = [held, packet]
        reader = asyncio.StreamReader()
        for outgoing in transport.take_sendable_packets(queue, False):
            reader.feed_data(outgoing.serialize())
        self.assertEqual((await transport.read_game_packet(reader)).packet.mask, mask)
        self.assertEqual(queue, [held])

    def test_mod_capability_is_in_the_connect_extension(self):
        self.assertFalse(packets.ConnectPacket(packet_bytes=bytes(38)).supports_permits)
        self.assertTrue(packets.ConnectPacket(packet_bytes=bytes(38) + b"\x01").supports_permits)
        self.assertFalse(packets.ConnectPacket(packet_bytes=bytes(38) + b"\x02").supports_permits)

    def test_victory_capability_preserves_the_permit_handshake(self):
        legacy = bytearray(38) + b"\x01"
        legacy[4:6] = b"\xff\xff"
        updated = legacy.copy()
        updated[4:6] = b"\xfe\xff"
        self.assertEqual(legacy[38:], updated[38:])
        self.assertFalse(packets.ConnectPacket(packet_bytes=legacy).supports_victory)
        peer = packets.ConnectPacket(packet_bytes=updated)
        self.assertTrue(peer.supports_permits)
        self.assertTrue(peer.supports_victory)

    def test_victory_state_preserves_room_and_confirmation_bit(self):
        state = (1 << 63) | 0x123456789
        wire = Packet(guid, packet_type=Kind.VictoryState, packet_data=[state]).serialize()
        frame = Packet(bytearray(), header_bytes=wire[:packets.PacketHeader.SIZE])
        frame.deserialize(wire[packets.PacketHeader.SIZE:])
        self.assertEqual(frame.packet.state, state)
        with self.assertRaises(ValueError):
            frame.deserialize(wire[packets.PacketHeader.SIZE:-1])

    def test_newly_queued_packets_remain_for_the_next_batch(self):
        first, route = item(22), slot()
        queue = [first]
        batch = transport.take_sendable_packets(queue, True)
        self.assertIs(next(batch), first)
        queue.append(route)
        self.assertEqual(list(batch), [])
        self.assertEqual(queue, [route])
