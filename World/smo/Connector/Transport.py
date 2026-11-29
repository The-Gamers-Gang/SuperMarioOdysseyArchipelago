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
    if size < 0:
        raise ValueError(f"Invalid Odyssey packet body size: {size}")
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
