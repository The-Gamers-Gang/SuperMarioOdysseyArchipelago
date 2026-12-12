"""Stream framing and stage-aware delivery for the Odyssey game connection."""
import asyncio
from collections.abc import Iterator

from .Packets import Packet, PacketHeader, PacketType


async def read_game_packet(reader: asyncio.StreamReader) -> Packet | None:
    """Read a complete frame; return None only for EOF between packets."""
    try:
        header = await reader.readexactly(PacketHeader.SIZE)
    except asyncio.IncompleteReadError as exc:
        if not exc.partial:
            return None
        raise
    packet = Packet(guid=bytearray(), header_bytes=bytearray(header))
    size = packet.header.packet_size.value
    if size < 0 or size > 256:
        raise ValueError(f"Invalid Odyssey packet body size: {size}")
    if packet.header.packet_type == PacketType.Check and size != 80:
        raise ValueError("Invalid Odyssey Check size")
    packet.deserialize(bytearray(await reader.readexactly(size)))
    return packet


def take_sendable_packets(queue: list[Packet], stage_known: bool) -> Iterator[Packet]:
    """Leave stage-dependent items queued without blocking setup or status."""
    offset = 0
    # Process only the current batch; packets added during a write are next.
    for _ in range(len(queue)):
        if not stage_known and queue[offset].header.packet_type == PacketType.Check:
            offset += 1
            continue
        yield queue.pop(offset)


async def write_game_packets(ctx, endpoint, writer):
    """Single owner per endpoint. Reevaluate readiness after every drain."""
    while ctx.endpoint is endpoint:
        queue = ctx.proxy_msgs
        if not ctx.game_connected or not queue:
            await asyncio.sleep(0.02)
            continue
        packet = next((msg for msg in queue
                       if ctx.player_data.current_home_stage
                       or msg.header.packet_type != PacketType.Check
                       or msg.packet.index in (-4, -2)), None)
        if packet is None:
            await asyncio.sleep(0.02)
            continue
        try:
            frame = packet.serialize()
        except (ValueError, UnicodeError, TypeError, OverflowError):
            if packet.header.packet_type not in (PacketType.ArchipelagoChat, PacketType.ApInfo):
                raise
            # A presentation error must not disable delivery.
            queue.remove(packet)
            continue
        writer.write(frame)
        await writer.drain()
        if ctx.endpoint is not endpoint:
            break
        # A snapshot may have been superseded while drain yielded.
        if packet in queue:
            queue.remove(packet)
