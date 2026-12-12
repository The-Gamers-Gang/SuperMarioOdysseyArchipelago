import asyncio
import functools
import typing
from copy import deepcopy
from hashlib import sha256

import Utils
from NetUtils import encode, NetworkPlayer, NetworkItem, JSONtoTextParser, JSONMessagePart, ClientStatus
from MultiServer import Endpoint
from CommonClient import get_base_parser, gui_enabled, logger, CommonContext, ClientCommandProcessor
from typing import List, Any
from .Packets import PacketType, Packet, ItemType
from .Transport import read_game_packet, write_game_packets
from ..KingdomOrder import (LAKE_PAINTING_SLOT_KEY, SLOT_KEY, SHORT_KEY, SHORT_KINGDOMS, PERMIT_KEY,
                           PERMIT_WORLDS, permit_bowser_quota)
from ..Items import moon_types
from ..Locations import LAKE_PAINTING_ID, LAKE_PAINTING_MOONS, PAINTING_MOON_IDS

from .Data import inverse_shop_items, shop_items, get_item_type, worlds, world_alias, valid_warps, inverse_worlds, \
    multi_moon_locations, world_prefixes
from .Player import SMOPlayer

MOON_VICTORY_LOCATION = 2499
VICTORY_CONFIRMED = 1 << 63


def victory_room_id(seed_name: str, team: int, slot: int) -> int:
    digest = sha256(f"{team}:{slot}:{seed_name}".encode()).digest()
    return (int.from_bytes(digest[:8], "little") & (VICTORY_CONFIRMED - 1)) or 1


message_types = [
    "ItemSend",
    "Hint",
    "Join",
    "Part",
    "Chat"
]

class SMOJSONToTextParser(JSONtoTextParser):
    def _handle_color(self, node: JSONMessagePart):
        return self._handle_text(node)  # No colors for the in-game text

# Add Debug Commands like send_to and shine, etc
class SMOCommandProcessor(ClientCommandProcessor):
    def _cmd_smo(self):
        """Check SMO Connection State"""
        if isinstance(self.ctx, SMOContext):
            logger.info(f"SMO Status: {self.ctx.get_smo_status()}")

    def _cmd_sync(self):
        """Attempt to resync received items"""
        if isinstance(self.ctx, SMOContext):
            logger.info(f"SMO Status: Syncing")
            self.ctx.player_data.item_index = 0
            self.ctx.server_msgs.append({"cmd" : "Sync"})
            # Add the sending locations part here if necessary.

    def _cmd_permits(self):
        """Show open kingdoms and progress toward Bowser in permit mode."""
        if not isinstance(self.ctx, SMOContext) or not self.ctx.slot_data.get(PERMIT_KEY):
            logger.info("This room does not use Kingdom Permits.")
            return
        mask, moons, quota = self.ctx.permit_progress()
        names = ["Cap", *(name for world, name in SHORT_KINGDOMS.items() if mask & (1 << world))]
        if moons >= quota:
            names.append("Bowser")
        logger.info("Open kingdoms: %s. Pooled moons to Bowser: %d/%d.", ", ".join(names), moons, quota)

    def _cmd_warp(self, kingdom : str, scenario : int = -1):
        """Warp Mario to another kingdom.
        Change kingdom scenario only if you know what you're doing as it can break the game."""
        if isinstance(self.ctx, SMOContext):
            while kingdom.lower() in world_alias:
                kingdom = world_alias[kingdom]
            if not kingdom in valid_warps:
                warps : str = ""
                for value in valid_warps.values():
                    warps += value + ", "
                warps = warps.removesuffix(", ")
                logger.info(f"{kingdom} is not a valid warp.\nValid warps: {warps}")
            else:
                logger.info(f"Sending Mario to {valid_warps[kingdom]}")
                self.ctx.player_data.add_message(f"Sending Mario to {valid_warps[kingdom]}")
                self.ctx.proxy_msgs.append(Packet(guid=self.ctx.proxy_guid, packet_type=PacketType.ChangeStage,
                                                 packet_data=[kingdom, scenario]))

    # def _cmd_unlock(self, kingdom : int, scenario : int = -1):
    #     if isinstance(self.ctx, SMOContext):
    #         logger.info(f"Unlocking Kingdom {kingdom}")
    #         self.ctx.player_data.add_message(f"Kingdom Unlocked")
    #         self.ctx.proxy_msgs.append(Packet(guid=self.ctx.proxy_guid, packet_type=PacketType.Progress,
    #                                       packet_data=[kingdom, scenario]))

# Change send message and related calls to send packet and serialize and deserialize using the packet of the respective packet type.
# Make sure to receive packets on the connection to send checks through to the AP Server from this client.

class SMOContext(CommonContext):
    command_processor = SMOCommandProcessor
    game = "Super Mario Odyssey"

    def __init__(self, server_address, password):
        super().__init__(server_address, password)
        self.proxy : asyncio.Server
        self.proxy_chat = None
        self.gamejsontotext = SMOJSONToTextParser(self)
        self.autoreconnect_task = None
        self.endpoint = None
        self.items_handling = 0b111
        self.room_info = None
        self.connected_msg = None
        self.game_connected : bool = False
        self.game_supports_permits = False
        self.game_supports_victory = False
        self.game_supports_delivery = False
        self.pending_by_room = {}
        self.before_login = []
        self.next_retry = 0.0
        self.victory_room = 0
        self.last_permit_mask = None
        self.full_inventory: List[Any] = []
        self.server_msgs: List[Any] = []
        self.server_comm_task = None
        self.proxy_msgs : List[Packet] = []
        self.proxy_guid : bytearray = bytearray()
        self.player_data : SMOPlayer = SMOPlayer()
        self.player = None
        self.slot_data : dict = {}
        #self.checked_locations : set
        self.ping_task = None
        self.awaiting_connection : bool = False
        self.disconnect_timer : int = 120
        self.logged_in : bool = False
        self.multi_moon_anim : bool = False
        self.death_link_enabled : bool = False

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super(SMOContext, self).server_auth(password_requested)

        await self.get_username()
        await self.send_connect()

    def get_smo_status(self) -> str:
        if not self.game_connected:
            return "Not connected to Super Mario Odyssey"

        return "Connected to Super Mario Odyssey"

    async def disconnect(self, allow_autoreconnect: bool = False):
        self.logged_in = False
        await super().disconnect(allow_autoreconnect)

    async def disconnect_proxy(self):
        if self.endpoint and not self.endpoint.socket.closed:
            await self.endpoint.socket.close()

    def is_connected(self) -> bool:
        return self.server and self.server.socket.open

    # Handle APChatMessage here
    def on_print_json(self, args: dict):
        text = self.gamejsontotext(deepcopy(args["data"]))
        if "type" in args and args["type"] in message_types:
            self.player_data.add_message(text)

        if self.ui:
            self.ui.print_json(args["data"])
        else:
            text = self.jsontotextparser(args["data"])
            logger.info(text)

    def bind_room(self, room):
        if self.victory_room and self.victory_room != room:
            # Old native clients cannot authenticate a changed slot in-process.
            self.before_login.clear()
            self.server_msgs.clear()
            self.proxy_msgs[:] = [p for p in self.proxy_msgs if p.header.packet_type == PacketType.Init]
            self.player_data = SMOPlayer()
            self.multi_moon_anim = False
            self.full_inventory.clear()
            self.last_permit_mask = None
            if self.game_connected and not self.game_supports_delivery:
                logger.warning("Reconnect the game to change Odyssey slots.")
                self.game_connected = False
        self.victory_room = room
        self.next_retry = 0.0

    def delivery_control(self, native, kind, index):
        if self.game_supports_delivery:
            self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                          packet_data=[native, kind, index, "AP1", f"{self.victory_room:016x}", 0]))

    def refresh_game(self):
        if not self.logged_in or not self.game_connected:
            return
        if self.slot_data.get(PERMIT_KEY) and not self.game_supports_permits:
            logger.error("This room requires a Kingdom Permits compatible Odyssey mod.")
            self.game_connected = False
            return
        self.proxy_msgs[:] = [p for p in self.proxy_msgs if p.header.packet_type == PacketType.Init]
        self.forward_victory_state()
        # The room binding must reach the native reader before any grants.
        self.delivery_control(0, ItemType.Moon, -4)
        self.forward_slot_data()
        if self.player_data.current_home_stage in world_prefixes:
            self.forward_shine_data()
        self.server_msgs.append({"cmd": "Sync"})

    def queue_location(self, location, native, kind):
        if self.room_has_lake_painting() and location in LAKE_PAINTING_MOONS:
            location = LAKE_PAINTING_ID
        if location not in self.server_locations or location in self.checked_locations:
            # Retire omitted encounters without publishing invalid AP locations.
            self.delivery_control(native, kind, -2)
            return
        pending = self.pending_by_room.setdefault(self.victory_room, {})
        if location not in pending:
            pending[location] = set()
            self.next_retry = 0.0
            if location in multi_moon_locations:
                self.multi_moon_anim = True
        pending[location].add((native, kind))

    def confirm_locations(self):
        pending = self.pending_by_room.get(self.victory_room, {})
        for location in pending.keys() & self.checked_locations:
            for native, kind in pending.pop(location):
                self.delivery_control(native, kind, -2)
            if self.player_data.check_goal(location):
                self.server_msgs.append({"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL,
                                         "smo_victory_room": self.victory_room})

    def game_check(self, check):
        if not self.logged_in or not self.victory_room:
            # The reliable native build journals these itself until binding.
            if not self.game_supports_delivery:
                self.before_login.append(check)
            return
        if self.game_supports_delivery:
            if (check.obj_id.rstrip("\x00") != "AP1"
                    or check.stage.rstrip("\x00") != f"{self.victory_room:016x}"):
                return
            if check.index == -5:
                logger.error("Odyssey save belongs to another AP slot. Load the matching save to resume.")
                return
            if check.index == -4:
                self.refresh_game()
                return
        native, kind = check.location_id, check.item_type
        if kind == ItemType.Moon:
            self.queue_location(native, native, kind)
        elif kind == ItemType.Capture:
            self.queue_location(native + 3701, native, kind)
        elif kind in (ItemType.Cap, ItemType.Clothes, ItemType.Sticker, ItemType.Souvenir):
            self.handle_shop_purchase(kind, native)

    def room_has_lake_painting(self) -> bool:
        return (self.slot_data.get(LAKE_PAINTING_SLOT_KEY) is True
                and LAKE_PAINTING_ID in self.server_locations)

    def messages_for_room(self):
        lake_painting = self.room_has_lake_painting()
        for message in self.server_msgs:
            if "smo_victory_room" in message:
                if message["smo_victory_room"] != self.victory_room:
                    continue
                message = {key: value for key, value in message.items() if key != "smo_victory_room"}
            if message.get("cmd") != "LocationChecks":
                yield message
                continue
            locations = []
            for location_id in message["locations"]:
                if location_id in PAINTING_MOON_IDS:
                    if lake_painting and location_id in LAKE_PAINTING_MOONS:
                        location_id = LAKE_PAINTING_ID
                if location_id in self.server_locations:
                    locations.append(location_id)
            if locations:
                yield {**message, "locations": locations}

    def forward_victory_state(self):
        if not self.game_supports_victory or not self.victory_room or not self.logged_in:
            return
        confirmed = (MOON_VICTORY_LOCATION in self.checked_locations
                     or MOON_VICTORY_LOCATION not in self.server_locations)
        state = self.victory_room | (VICTORY_CONFIRMED if confirmed else 0)
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.VictoryState,
                                      packet_data=[state]))

    def accept_victory(self, room: int):
        if (not self.game_supports_victory or not self.logged_in
                or not room or room != self.victory_room
                or MOON_VICTORY_LOCATION not in self.server_locations):
            return
        if MOON_VICTORY_LOCATION not in self.checked_locations:
            message = {"cmd": "LocationChecks", "locations": [MOON_VICTORY_LOCATION], "smo_victory_room": room}
            if message not in self.server_msgs:
                self.server_msgs.append(message)
        else:
            self.forward_victory_state()
        if self.player_data.check_goal(MOON_VICTORY_LOCATION):
            message = {"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL, "smo_victory_room": room}
            if message not in self.server_msgs:
                self.server_msgs.append(message)

    def handle_shop_purchase(self, item_type: ItemType, shop_index: int) -> None:
        if item_type == ItemType.Cap:
            offset = 2500 if shop_index < 39 else 2538
        else:
            offset = {ItemType.Clothes: 2538, ItemType.Souvenir: 2599, ItemType.Sticker: 2582}[item_type]
        location_id = shop_index + offset

        if location_id in self.slot_data.get("local_shop_items", ()) or location_id not in self.server_locations:
            # Grant the original purchase without consuming a server inventory index.
            self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                          packet_data=[shop_index, item_type, -1, "", "", 0]))
        else:
            self.queue_location(location_id, shop_index, item_type)

    def forward_slot_data(self):
        """
        Forwards Slot Data from Archipelago Lobby connection to SMO
        :return:
        """
        #print(self.slot_data)
        self.last_permit_mask = None
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.SlotData,
              packet_data=[self.slot_data["counts"]["cascade"],
                           self.slot_data["counts"]["sand"],
                           self.slot_data["counts"]["wooded"], self.slot_data["counts"]["lake"],
                           self.slot_data["counts"]["lost"], self.slot_data["counts"]["metro"],
                           self.slot_data["counts"]["seaside"],
                           self.slot_data["counts"]["snow"],
                           self.slot_data["counts"]["luncheon"],
                           self.slot_data["counts"]["ruined"],
                           self.slot_data["counts"]["bowser"], self.slot_data["counts"]["dark"],
                           self.slot_data["counts"]["darker"],
                           self.slot_data["regionals"], self.slot_data["capture_sanity"],
                           self.slot_data.get(SLOT_KEY, ()),
                           self.slot_data.get(SHORT_KEY, ()), self.slot_data.get(PERMIT_KEY, False)]))

        # Games
        for i in range(0, len(self.slot_data["shop_games"]), 3):
            if i + 3 < len(self.slot_data["shop_games"]):
        #        print(self.slot_data["shop_games"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[0, i, i+1, i+2, self.slot_data["shop_games"][i:i + 3]]))
            else:
        #        print(self.slot_data["shop_games"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[0, i, i+1, i+2, self.slot_data["shop_games"][
                                                              i:len(self.slot_data["shop_games"])]]))
        # Players
        for i in range(0, len(self.slot_data["shop_players"]), 3):
            if i + 3 < len(self.slot_data["shop_players"]):
                #print(self.slot_data["shop_players"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[1, i, i+1, i+2, self.slot_data["shop_players"][i:i + 3]]))
            else:
                #print(self.slot_data["shop_players"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[1, i, i+1, i+2, self.slot_data["shop_players"][
                                                              i:len(self.slot_data["shop_players"])]]))
        # Items
        for i in range(0, len(self.slot_data["shop_ap_items"]), 3):
            if i + 3 < len(self.slot_data["shop_ap_items"]):
                #print(self.slot_data["shop_ap_items"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[2, i, i+1, i+2, self.slot_data["shop_ap_items"][i:i + 3]]))
            else:
                #print(self.slot_data["shop_ap_items"][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                              packet_data=[2, i, i+1, i+2, self.slot_data["shop_ap_items"][
                                                              i:len(self.slot_data["shop_ap_items"])]]))

        items = []
        for i in range(2501, 2539):
            if str(i) in self.slot_data["shop_replace_data"]["caps"]:
                items.append(self.slot_data["shop_replace_data"]["caps"][str(i)])
            else:
                items.append([254,254,254,254])
        for i in range(2577, 2582):
            if str(i) in self.slot_data["shop_replace_data"]["caps"]:
                items.append(self.slot_data["shop_replace_data"]["caps"][str(i)])
            else:
                items.append([254,254,254,254])

        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShopReplace, packet_data=[0, items]))
        #print(len(items), items)

        items = []
        for i in range(2539, 2582):
            if str(i) in self.slot_data["shop_replace_data"]["clothes"]:
                items.append(self.slot_data["shop_replace_data"]["clothes"][str(i)])
            else:
                items.append([254,254,254,254])
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShopReplace, packet_data=[1, items]))
        #print(len(items), items)

        items = []
        for i in range(2582, 2599):
            if str(i) in self.slot_data["shop_replace_data"]["stickers"]:
                items.append(self.slot_data["shop_replace_data"]["stickers"][str(i)])
            else:
                items.append([254,254,254,254])
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShopReplace, packet_data=[2, items]))

        items = []
        for i in range(2599, 2625):
            if str(i) in self.slot_data["shop_replace_data"]["souvenirs"]:
                items.append(self.slot_data["shop_replace_data"]["souvenirs"][str(i)])
            else:
                items.append([254,254,254,254])
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShopReplace, packet_data=[3, items]))

        items = []
        # Native moonItemNames is a fixed array. Keep holes on short routes.
        for uid in (101, 138, 211, 230, 294, 360, 398, 430, 460, 565, 868, 933, 1157):
            items.append(self.slot_data["shop_replace_data"]["moons"].get(str(uid), [255] * 4))
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShopReplace, packet_data=[4, items]))

        # Colors
        data = [[]]
        for shine_uid in range(0, 1168):
            if len(data[-1]) == 51:
                data.append([])
            if shine_uid > 1167:
                break
            if str(shine_uid) in self.slot_data["shine_colors"]:
                data[-1].append([shine_uid, self.slot_data["shine_colors"][str(shine_uid)]])
        for i in data:
            self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShineColor,
                                          packet_data=[i]))
            #print(self.proxy_msgs[-1].packet.info)

        # Checked locations
        checked_shines = {location_id for location_id in self.checked_locations if 0 < location_id <= 1167}
        if self.room_has_lake_painting() and LAKE_PAINTING_ID in self.checked_locations:
            checked_shines.update(LAKE_PAINTING_MOONS)
        data = [[]]
        for loc in checked_shines:
            if len(data[-1]) == 100:
                data.append([])
            data[-1].append(loc)
        for i in data:
            self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShineChecks,
                                              packet_data=[i]))

    def permit_progress(self):
        route = self.slot_data[SHORT_KEY]
        moon_values = {}
        for world_id in route:
            name = SHORT_KINGDOMS[world_id]
            for suffix, weight in (("Power Moon", 1), ("Story Moon", 1), ("Multi-Moon", 3)):
                moon_type = moon_types.get(f"{name} {suffix}")
                if moon_type is not None:
                    moon_values[moon_type] = weight
        mask = 0
        for item in self.items_received:
            world_id = PERMIT_WORLDS.get(item.item)
            if world_id in route:
                mask |= 1 << world_id
        moons = sum(moon_values.get(item.item, 0) for item in self.items_received)
        quota = permit_bowser_quota(route, self.slot_data["counts"])
        return mask, moons, quota

    def forward_permit_state(self):
        mask, moons, quota = self.permit_progress()
        if moons >= quota:
            mask |= 1 << 12  # Bowser
        if mask == self.last_permit_mask:
            return
        self.last_permit_mask = mask
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.PermitState,
                                      packet_data=[mask]))

    def forward_shine_data(self):
        world_id = world_prefixes.index(self.player_data.current_home_stage)
        self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ShineReplace,
                                         packet_data=[self.slot_data["shine_replace_data"][str(world_id)]]))
        # Items
        #print(self.slot_data["shine_replace_data"][str(world_id)])
        for i in range(0, len(self.slot_data["shine_items"][str(world_id)]), 3):
            if i + 3 < len(self.slot_data["shine_items"][str(world_id)]):
                #print(self.slot_data["shine_items"][str(world_id)][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                             packet_data=[3, i, i + 1, i + 2,
                                                          self.slot_data["shine_items"][str(world_id)][
                                                          i:i + 3]]))
            else:
                #print(self.slot_data["shine_items"][str(world_id)][i:i + 3])
                self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.ApInfo,
                                             packet_data=[3, i, i + 1, i + 2,
                                                          self.slot_data["shine_items"][str(world_id)][
                                                          i:len(
                                                              self.slot_data["shine_items"][str(world_id)])]]))

    def on_deathlink(self, data: typing.Dict[str, typing.Any]) -> None:
        if self.death_link_enabled:
            super().on_deathlink(data)
            death_link_packet : Packet = Packet(guid=self.proxy_guid, packet_type=PacketType.DeathLink)
            self.proxy_msgs.append(death_link_packet)
            self.last_death_link = data["time"]

    # Handle sending packets to SMO here
    def on_package(self, cmd: str, args: dict):
        match cmd:
            case "Connected":
                json = dict(args)
                self.bind_room(victory_room_id(self.seed_name, args["team"], args["slot"]))
                me: NetworkPlayer
                if "slot_info" in json.keys():
                    json["slot_info"] = {}
                if "players" in json.keys():

                    for n in json["players"]:
                        if n.slot == json["slot"] and n.team == json["team"]:
                            me = n
                            break

                    # Only put our player info in there as we actually need it
                    json["players"] = [me]
                    self.slot_data = json["slot_data"]
                    #self.checked_locations = json["checked_locations"]
                self.player = me
                self.player_data.add_message(f"Connected to Archipelago as {me.name} playing Super Mario Odyssey")
                if self.slot_data.get(PERMIT_KEY):
                    logger.info("Kingdom Permits is on. Use /permits to see open kingdoms and moon progress.")
                self.player_data.reward_version = self.slot_data.get("moon_reward_version", 1)
                self.player_data.goal = self.slot_data["goal"]
                self.death_link_enabled = self.slot_data["death_link"]
                self.logged_in = True
                self.refresh_game()
                self.confirm_locations()
                for check in self.before_login:
                    self.game_check(check)
                self.before_login.clear()

                # A previous connection may have recorded the goal check before
                # the server processed the separate status update.
                if any(self.player_data.check_goal(location) for location in self.checked_locations):
                    self.server_msgs.append({"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL})

                if self.death_link_enabled:
                    self.server_msgs.append({"cmd" : "ConnectUpdate", "tags" : ["AP", "DeathLink"]})
                self.server_msgs.append({"cmd" : "Get", "keys" : [f"{self.player.name}_scenarios"]})
                # if DEBUG:
                #     print(json)
                self.connected_msg = encode([json])
            case "RoomUpdate":
                json = args
                self.confirm_locations()
                if MOON_VICTORY_LOCATION in json.get("checked_locations", ()):
                    self.forward_victory_state()

            case "ReceivedItems":
                if self.slot_data.get(PERMIT_KEY):
                    # CommonContext has already validated the AP index and updated the
                    # inventory. Permit state must also refresh during moon animations.
                    self.forward_permit_state()
                # Handle Sending various collect packets to SMO here
                if self.multi_moon_anim:
                    return


                start = args["index"]
                items = args["items"]
                if start == 0:
                    # A complete AP replay supersedes queued grants only. Keep
                    # local purchases and delivery acknowledgements in order.
                    self.proxy_msgs[:] = [msg for msg in self.proxy_msgs
                                          if msg.header.packet_type != PacketType.Check or msg.packet.index < 0]
                    self.full_inventory.clear()
                    # not sure if this is needed?
                    self.player_data.reset_moons()
                    self.player_data.item_index = 0
                    print("Accept full inventory.")

                if start != self.player_data.item_index:
                    print("Next index mismatch, syncing.")
                    self.server_msgs.append({"cmd" : "Sync"})
                    return

                for index, item in enumerate(items, start):
                    net_item = NetworkItem(*item)
                    if net_item.item in PERMIT_WORLDS:
                        self.full_inventory.append(net_item)
                        self.player_data.item_index = index + 1
                        continue  # PermitState replaces the full set, including on reconnect.
                    packet = None
                    item_type = get_item_type(net_item.item)
                    match item_type:
                        # Moons
                        case -1:
                            next_moon : int = self.player_data.get_next_moon(net_item.item)
                            if next_moon > -1:
                                packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                    packet_data=[next_moon, ItemType.Moon, index, "", "", 0])
                            else:
                                logger.error("No native moon for AP item %s at index %s. Check the APWorld "
                                             "version and use /sync after correcting the inventory.", net_item.item, index)
                                return
                        # Regional Coins
                        case 4:
                            pass
                        # Captures
                        case 5:
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                            packet_data=[net_item.item - 3701, ItemType.Capture, index, "", "", 0])
                        # Filler
                        case -2:
                            amount = self.slot_data["coin_values"].get(str(net_item.player), {}).get(str(net_item.location))
                            if amount is None:
                                # Pre-fix seeds lack the final host mapping after balancing.
                                # Use the minimum coin denomination and keep progression flowing.
                                logger.warning("Missing coin mapping for player %s at %s. Granting 50 coins.",
                                               net_item.player, net_item.location)
                                amount = 50
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                            packet_data=[net_item.item, ItemType.Coins, index, "", "", amount])
                        # Flag items
                        case -4:
                            pass

                        case 0:
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                packet_data=[net_item.item - 2538, ItemType.Clothes, index, "", "", 0])

                        case 1:
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                packet_data=[(net_item.item - 2500) if net_item.item < 2539 else (net_item.item - 2538), ItemType.Cap, index, "", "", 0])

                        case 2:
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                packet_data=[net_item.item - 2599, ItemType.Souvenir, index, "", "", 0])

                        case 3:
                            packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Check,
                                packet_data=[net_item.item - 2582, ItemType.Sticker, index, "", "", 0])

                        # case _:
                        #     internal_name = inverse_shop_items[net_item.item].removesuffix("Cap").removesuffix("Clothes")
                        #     print(inverse_shop_items[net_item.item])
                        #     print(internal_name)
                        #     print(get_item_type(net_item.item))
                        #     packet = Packet(guid=self.proxy_guid, packet_type=PacketType.Item,
                        #                     packet_data=[internal_name, get_item_type(net_item.item)])
                    if packet:
                        if packet.header.packet_type == PacketType.Check:
                            if packet.packet.location_id < 0:
                                logger.info("Invalid Location ID in packet.")
                            else:
                                self.proxy_msgs.append(packet)
                        else:
                            self.proxy_msgs.append(packet)

                    self.full_inventory.append(net_item)
                    self.player_data.item_index = index + 1

            case "RoomInfo":
                self.seed_name = args["seed_name"]
                self.room_info = args

            case "Retrieved":
                pass
                # if f"{self.player.name}_scenarios" in args["keys"] and args["keys"][f"{self.player.name}_scenarios"] is dict:
                #     for key in self.player_data.world_scenarios.keys():
                #         if self.player_data.world_scenarios[key] <= args["keys"][f"{self.player.name}_scenarios"][key]:
                #             self.player_data.world_scenarios[key] = args["keys"][f"{self.player.name}_scenarios"][key]
                #     #for world in self.player_data.world_scenarios.keys():
                #         #self.proxy_msgs.append(Packet(guid=self.proxy_guid, packet_type=PacketType.Progress,
                #         #                             packet_data=[inverse_worlds[world], self.player_data.world_scenarios[world]]))
                #         #pass
                #
                #     self.server_msgs.append({"cmd": "Set", "key": f"{self.player.name}_scenarios",
                #                              "operations": [
                #                                  {"operation": "replace", "value": self.player_data.world_scenarios}]})
                # else:
                #     self.server_msgs.append({"cmd" : "Set", "key" : f"{self.player.name}_scenarios",
                #                             "operations" : [{ "operation" : "replace", "value" : self.player_data.world_scenarios}]})

            case _:
                pass

    def run_gui(self):
        from kvui import GameManager

        class SMOManager(GameManager):
            logging_pairs = [
                ("Client", "Archipelago")
            ]
            base_title = "Archipelago Super Mario Odyssey Client"

        self.ui = SMOManager(self)
        self.ui_task = asyncio.create_task(self.ui.async_run(), name="UI")

async def ping_loop(ctx : SMOContext):
    while not ctx.exit_event.is_set():
        if ctx.endpoint:
            if ctx.disconnect_timer == 0:
                ctx.game_connected = False
            ctx.disconnect_timer = 1
        await asyncio.sleep(1.0)



async def proxy_chat(ctx : SMOContext):
    try:
        clear_msgs : bool = False
        while not ctx.exit_event.is_set():
            if (len(ctx.player_data.messages) > 0 or clear_msgs) and ctx.game_connected:
                msg_packet : Packet = Packet(guid=ctx.proxy_guid, packet_type=PacketType.ArchipelagoChat,
                                             packet_data=[ctx.player_data.next_messages()])
                ctx.proxy_msgs.append(msg_packet)
                if len(ctx.player_data.messages) == 0 and not clear_msgs:
                    clear_msgs = True
                else:
                    clear_msgs = False
            if ctx.multi_moon_anim:
                await asyncio.sleep(27.0)
                ctx.multi_moon_anim = False
                ctx.server_msgs.append({"cmd": "Sync"})


            else:
                await asyncio.sleep(5.0)
    except Exception as e:
        logger.exception(e)


async def handle_proxy(reader : asyncio.StreamReader, writer : asyncio.StreamWriter, ctx : SMOContext) -> None:
    endpoint = Endpoint(writer.transport.get_extra_info("socket"))
    ctx.endpoint = endpoint
    ctx.game_connected = False
    ctx.player_data.current_home_stage = ""
    ctx.awaiting_connection = True
    sender = asyncio.create_task(write_game_packets(ctx, endpoint, writer))
    sender.add_done_callback(lambda _: writer.close())
    try:
        while ctx.endpoint is endpoint:
            packet = await read_game_packet(reader)
            if packet is None or ctx.endpoint is not endpoint:
                break
            if len(ctx.proxy_guid) == 0:
                if len(packet.header.guid) != 0:
                    ctx.proxy_guid = packet.header.guid
                    if len(ctx.proxy_msgs) > 0:
                        for queued_packet in ctx.proxy_msgs:
                            if queued_packet.header.guid == "None":
                                queued_packet.header.guid = ctx.proxy_guid

            if packet.header.packet_type != PacketType.Unknown:
                ctx.disconnect_timer = 30
            if packet.header.packet_type == PacketType.Connect:
                ctx.game_supports_permits = packet.packet.supports_permits
                ctx.game_supports_victory = packet.packet.supports_victory
                ctx.game_supports_delivery = packet.packet.supports_delivery
            if ctx.slot_data.get(PERMIT_KEY) and not ctx.game_supports_permits:
                logger.error("This room uses Kingdom Permits. Install the matching Odyssey game mod.")
                break
            match packet.header.packet_type:
                case PacketType.Connect:
                    if ctx.proxy_guid != packet.header.guid:
                        ctx.proxy_guid = packet.header.guid
                    init_packet = Packet(guid=ctx.proxy_guid, packet_type=PacketType.Init)
                    # Insert init packet at 0 in queue so other packets added before aren't dropped.
                    ctx.proxy_msgs[:] = [init_packet]
                    # Only log initial connection
                    logger.info("SMO Connected")
                    if ctx.awaiting_connection:
                        ctx.awaiting_connection = False
                        ctx.game_connected = True
                    ctx.refresh_game()

                case PacketType.Disconnect:
                    ctx.game_connected = False
                    break

                case PacketType.ChangeStage:
                    prefix, marker, _ = packet.packet.stage.partition("World")
                    if marker and prefix in world_prefixes and prefix != ctx.player_data.current_home_stage:
                        ctx.player_data.current_home_stage = prefix
                        if ctx.logged_in and ctx.slot_data:
                            ctx.forward_shine_data()

                case PacketType.Check:
                    ctx.game_check(packet.packet)

                case PacketType.VictoryState:
                    ctx.accept_victory(packet.packet.state)

                case PacketType.DeathLink:
                    if ctx.death_link_enabled:
                        await ctx.send_death()

            if not ctx.game_connected and not ctx.awaiting_connection:
                break
    except (asyncio.IncompleteReadError, ConnectionError) as exc:
        logger.debug("Odyssey transport disconnected: %s", exc)
    except Exception:
        logger.exception("Odyssey transport error")
    finally:
        # An old socket finishing its close must not reset a newer session.
        if ctx.endpoint is endpoint:
            ctx.endpoint = None
            ctx.game_connected = False
            ctx.player_data.item_index = 0
            ctx.player_data.current_home_stage = ""
            ctx.awaiting_connection = True
        sender.cancel()
        try:
            await sender
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Odyssey writer stopped")
        writer.close()
        try:
            await writer.wait_closed()
        except ConnectionError:
            pass


async def comm_loop(ctx : SMOContext):
    while not ctx.exit_event.is_set():
        if not ctx.is_connected():
            ctx.logged_in = False
        if ctx.logged_in:
            try:
                await send_pending(ctx, asyncio.get_running_loop().time())
            except Exception:
                logger.exception("Odyssey send failed, retaining pending checks")
                await asyncio.sleep(1)
        await asyncio.sleep(0.1)


async def send_pending(ctx, now):
    room = ctx.victory_room
    ctx.confirm_locations()
    batch = ctx.server_msgs[:]
    messages = list(ctx.messages_for_room())
    pending = ctx.pending_by_room.get(room, {})
    if pending and now >= ctx.next_retry:
        active = sorted(pending.keys() & ctx.server_locations)
        if active:
            messages.append({"cmd": "LocationChecks", "locations": active})
        ctx.next_retry = now + 2
    if messages:
        await ctx.send_msgs(messages)
    if room == ctx.victory_room and ctx.logged_in:
        # Reconnection may have appended messages while the socket yielded.
        for sent in batch:
            if ctx.server_msgs and ctx.server_msgs[0] is sent:
                ctx.server_msgs.pop(0)


def launch(*launch_args: str):
    async def main():
        parser = get_base_parser()
        args = parser.parse_args(launch_args)

        ctx = SMOContext(args.connect, args.password)
        logger.info("Starting Super Mario Odyssey proxy server")

        ctx.proxy = asyncio.start_server(functools.partial(handle_proxy, ctx=ctx), "0.0.0.0", 1027)
        ctx.proxy_chat = asyncio.create_task(proxy_chat(ctx) , name="ChatLoop")
        ctx.ping_task = asyncio.create_task(ping_loop(ctx), name="PingLoop")
        ctx.server_comm_task = asyncio.create_task(comm_loop(ctx), name="CommLoop")

        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()

        await ctx.proxy
        await ctx.proxy_chat
        await ctx.ping_task
        await ctx.server_comm_task
        # Make ping task wait 1-second intervals
        # Add counter member to ctx
        # if packet of any kind is read from stream,
        # reset counter to 5
        # if counter is 0 when ping task runs,
        # send ping packet to SMO reset counter, set awaiting_ping member of ctx true
        # when ping packet received, set awaiting_ping to false
        # if counter reaches 0 and awaiting_ping is true,
        # set game_connected to false.
        # test without ping packet to see if enough packets
        # saturate the stream to keep connection open with Mario idle
        # if not then implement the above.

        await ctx.exit_event.wait()


    Utils.init_logging("SMOClient")
    # options = Utils.get_options()

    import colorama
    colorama.just_fix_windows_console()
    asyncio.run(main())
    colorama.deinit()
