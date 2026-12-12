#include "server/Delivery.hpp"
#include "server/SocketClient.hpp"
#include <cstdlib>
#include <cstring>
#include <basis/seadNew.h>

#include "SocketBase.hpp"
#include "al/async/FunctorV0M.hpp"
#include "logger.hpp"
#include "nn/result.h"
#include "nn/socket.h"
#include "packets/Packet.h"
#include "packets/UdpPacket.h"
#include "server/Client.hpp"
#include "thread/seadMessageQueue.h"
#include "types.h"

SocketClient::SocketClient(const char* name, sead::Heap* heap, Client* client) : mHeap(heap), SocketBase(name) {

    this->client = client;
#if EMU
    this->pollTime = 0;
#else
    this->pollTime = -1;
#endif

    mRecvThread = new al::AsyncFunctorThread("SocketRecvThread", al::FunctorV0M<SocketClient*, SocketThreadFunc>(this, &SocketClient::recvFunc), 0, 0x1000, {0});
    mSendThread = new al::AsyncFunctorThread("SocketSendThread", al::FunctorV0M<SocketClient*, SocketThreadFunc>(this, &SocketClient::sendFunc), 0, 0x1000, {0});
    
    mRecvQueue.allocate(maxBufSize, mHeap);
    mSendQueue.allocate(maxBufSize, mHeap);
	recvBuf = (char*)mHeap->alloc(MAXPACKSIZE+1);
};

nn::Result SocketClient::init(const char* ip, u16 port) {

    this->sock_ip = ip;
    this->port    = port;
    
    in_addr  hostAddress   = { 0 };
    sockaddr serverAddress = { 0 };
    sockaddr udpAddress    = { 0 };

    Logger::log("SocketClient::init: %s:%d sock %s\n", ip, port, getStateChar());

    nn::nifm::Initialize();
    nn::nifm::SubmitNetworkRequest();

    while (nn::nifm::IsNetworkRequestOnHold()) { }

    // emulators (ryujinx) make this return false always, so skip it during init
    #ifndef EMU
    if (!nn::nifm::IsNetworkAvailable()) {
        Logger::log("Network Unavailable.\n");
        this->socket_log_state = SOCKET_LOG_UNAVAILABLE;
        this->socket_errno = nn::socket::GetLastErrno();
        return -1;
    }
    #endif

    if ((this->socket_log_socket = nn::socket::Socket(2, 1, 6)) < 0) {
        Logger::log("Socket Unavailable.\n");
        this->socket_errno = nn::socket::GetLastErrno();
        this->socket_log_state = SOCKET_LOG_UNAVAILABLE;
        return -1;
    }

    if (! this->stringToIPAddress(this->sock_ip, &hostAddress)) {
        Logger::log("IP address is invalid or hostname not resolveable.\n");
        this->socket_errno = nn::socket::GetLastErrno();
        this->socket_log_state = SOCKET_LOG_UNAVAILABLE;
        return -1;
    }

    serverAddress.address = hostAddress;
    serverAddress.port = nn::socket::InetHtons(this->port);
    serverAddress.family = 2;

    int sockOptValue = true;

    nn::socket::SetSockOpt(this->socket_log_socket, 6, TCP_NODELAY, &sockOptValue, sizeof(sockOptValue));

    nn::Result result;
    
    if((result = nn::socket::Connect(this->socket_log_socket, &serverAddress, sizeof(serverAddress))).isFailure()) {
        Logger::log("Socket Connection Failed!\n");
        this->socket_errno = nn::socket::GetLastErrno();
        this->socket_log_state = SOCKET_LOG_UNAVAILABLE;
        return result;
    }

    if ((this->mUdpSocket = nn::socket::Socket(2, 2, 17)) < 0) {
        Logger::log("Udp Socket failed to create");
        this->socket_errno = nn::socket::GetLastErrno();
        this->socket_log_state = SOCKET_LOG_UNAVAILABLE;
        return -1;
    }

    udpAddress.address = hostAddress;
    udpAddress.port = 0;
    udpAddress.family = 2;
    this->mUdpAddress = udpAddress;
    this->mHasRecvUdp = false;
    this->mPacketQueueOpen = false;

    this->socket_log_state = SOCKET_LOG_CONNECTED;

    Logger::log("Socket fd: %d\n", socket_log_socket);


    // send init packet to server once we connect (an issue with the server prevents this from working properly, waiting for a fix to implement)
    
    static_assert(sizeof(PlayerConnect) - sizeof(Packet) == 38);
    static_assert(sizeof(PermitConnect) - sizeof(Packet) == 39);
    PermitConnect initPacket;
    // The AP connector ignores the player limit. Keep the 39-byte permit
    // handshake intact and use this value to advertise Moon victory recovery.
    initPacket.maxPlayerCount = USHRT_MAX - 1;
    initPacket.mUserID = Client::getClientId();
    // Preserve the v1 permit and victory handshake. Reserve the tail of the
    // null-padded name for optional AP check acknowledgements.
    strncpy(initPacket.clientName, Client::getUsername().cstr(), 27);
    memcpy(initPacket.clientName + 28, "AP1", 4);

    if (mIsFirstConnect) {
        initPacket.conType = ConnectionTypes::INIT;
        mIsFirstConnect = false;
    } else {
        initPacket.conType = ConnectionTypes::RECONNECT;
    }

    // Do not allow queued packets to precede the handshake on a reused socket.
    if (!send(&initPacket)) {
        closeSocket();
        reconnectRequested.store(false);
        return -1;
    }
    mPacketQueueOpen.store(true);
    startThreads();
    if (initPacket.conType == ConnectionTypes::INIT) {
        // empty TagInf
        TagInf tagInf;
        tagInf.mUserID = initPacket.mUserID;
        tagInf.isIt = false;
        tagInf.minutes = 0;
        tagInf.seconds = 0;
        tagInf.updateType = static_cast<TagUpdateType>(TagUpdateType::STATE | TagUpdateType::TIME);
        send(&tagInf);

        // empty CaptureInf
        CaptureInf capInf;
        capInf.mUserID = initPacket.mUserID;
        strcpy(capInf.hackName, "");
        send(&capInf);
    }

    return result;

}

u16 SocketClient::getLocalUdpPort() {
    sockaddr udpAddress = { 0 };
    u32 size = sizeof(udpAddress);

    nn::Result result;
    if((result = nn::socket::GetSockName(this->mUdpSocket, &udpAddress, &size)).isFailure()) {
        this->socket_errno = nn::socket::GetLastErrno();
        return 0;
    }

    return nn::socket::InetNtohs(udpAddress.port);
}


s32 SocketClient::setPeerUdpPort(u16 port) {
    u16 net_port = nn::socket::InetHtons(port);
    this->mUdpAddress.port = net_port;

    nn::Result result;
    if((result = nn::socket::Connect(this->mUdpSocket, &this->mUdpAddress, sizeof(this->mUdpAddress))).isFailure()) {
        Logger::log("Udp socket connection failed to connect to port %d!\n", port);
        this->socket_errno = nn::socket::GetLastErrno();
        return -1;
    }

    return 0;

}

const char* SocketClient::getUdpStateChar() {
    if (this->mUdpAddress.port == 0) {
        return "Waiting for handshake";
    }

    if (!this->mHasRecvUdp) {
        return "Waiting for holepunch";
    }

    return "Utilizing UDP";
}
bool SocketClient::send(Packet *packet) {

    if (this->socket_log_state != SOCKET_LOG_CONNECTED || !packet
            || (!mPacketQueueOpen.load() && packet->mType != PLAYERCON))
        return false;

    char* buffer = reinterpret_cast<char*>(packet);

    int fd = -1;
    if ((packet->mType != PLAYERINF && packet->mType != HACKCAPINF && packet->mType != HOLEPUNCH)
        || (!this->mHasRecvUdp && packet->mType != HOLEPUNCH)
        || this->mUdpAddress.port == 0) {

        if (packet->mType != PLAYERINF && packet->mType != HACKCAPINF) {
            Logger::log("Sending packet: %s\n", packetNames[packet->mType]);
        }

        fd = this->socket_log_socket;
    } else {

        fd = this->mUdpSocket;
    }


    const int bytes = packet->mPacketSize + sizeof(Packet);
    if (fd == mUdpSocket) return nn::socket::Send(fd, buffer, bytes, 0) == bytes;

    // Direct handshake sends and queued sends must never interleave frames.
    while (writing.test_and_set(std::memory_order_acquire)) nn::os::YieldThread();
    const bool ok = fd == socket_log_socket && !reconnectRequested.load()
        && Delivery::transferAll(bytes, [&](int offset, int remaining) {
            return nn::socket::Send(fd, buffer + offset, remaining, 0);
        });
    if (!ok && fd == socket_log_socket) reconnectRequested.store(true);
    writing.clear(std::memory_order_release);
    return ok;
}

bool SocketClient::recv() {
    // Only the receiver opens a replacement connection.
    if (reconnectRequested.exchange(false) || socket_log_state != SOCKET_LOG_CONNECTED)
        return tryReconnect();

    const int fd_count = 2;
    struct pollfd pfds[fd_count] = {{0}, {0}};

    // TCP Connection
    pfds[0].fd = this->socket_log_socket;
    pfds[0].events = 1;
    pfds[0].revents = 0;

    // UDP Connection
    pfds[1].fd = this->mUdpSocket;
    pfds[1].events = 1;
    pfds[1].revents = 0;


    int result = nn::socket::Poll(pfds, fd_count, this->pollTime);

    if (result == 0) {
        return true;
    } else if (result < 0) {
        Logger::log("Error occurred when polling for packets\n");
        this->socket_errno = nn::socket::GetLastErrno();
        return this->tryReconnect();
    }

    s32 index = -1;
    for (int i = 0; i < fd_count; i++){
        if (pfds[i].revents & 1) {
            index = i;
            break;
        }
    }

    switch (index) {
    case 0:
        return recvTcp();
    case 1:
        return recvUdp();
    default:
        return tryReconnect();
    }
}

namespace {
// These sizes are the fixed bodies serialized by the AP connector.
static_assert(sizeof(Check) - sizeof(Packet) == 80);
static_assert(sizeof(ShineChecks) - sizeof(Packet) == 200);
static_assert(sizeof(ShineReplacePacket) - sizeof(Packet) == 200);
static_assert(sizeof(ShineColor) - sizeof(Packet) == 153);
static_assert(sizeof(ShopReplacePacket) - sizeof(Packet) == 177);
static_assert(sizeof(ApInfo) - sizeof(Packet) == 128);
static_assert(sizeof(ArchipelagoChatMessage) - sizeof(Packet) == 225);
bool validFrame(const Packet& header) {
    const auto bytes = header.mPacketSize + sizeof(Packet);
    if (header.mPacketSize < 0 || bytes > MAXPACKSIZE) return false;
    switch (header.mType) {
    case CLIENTINIT: return bytes == sizeof(InitPacket);
    case PLAYERINF: return bytes == sizeof(PlayerInf);
    case HACKCAPINF: return bytes == sizeof(HackCapInf);
    case GAMEINF: return bytes == sizeof(GameInf);
    case TAGINF: return bytes == sizeof(TagInf);
    case PLAYERCON: return bytes == sizeof(PlayerConnect) || bytes == sizeof(PermitConnect);
    case PLAYERDC: return bytes == sizeof(PlayerDC);
    case COSTUMEINF: return bytes == sizeof(CostumeInf);
    case CHECK: return bytes == sizeof(Check);
    case CAPTUREINF: return bytes == sizeof(CaptureInf);
    case CHANGESTAGE: return bytes == sizeof(ChangeStagePacket);
    case APCHATMESSAGE: return bytes == sizeof(ArchipelagoChatMessage);
    case SLOTDATA: return bytes >= sizeof(SlotData) && bytes <= sizeof(SlotData) + 16;
    case UNLOCKWORLD: return bytes == sizeof(UnlockWorld);
    case DEATHLINK: return bytes == sizeof(Deathlink);
    case SHINECHECKS: return bytes == sizeof(ShineChecks);
    case APINFO: return bytes == sizeof(ApInfo);
    case SHOPREPLACE: return bytes == sizeof(ShopReplacePacket);
    case SHINEREPLACE: return bytes == sizeof(ShineReplacePacket);
    case SHINECOLOR: return bytes == sizeof(ShineColor);
    case UDPINIT: return bytes == sizeof(UdpInit);
    case HOLEPUNCH: return bytes == sizeof(HolePunch);
    case PERMITSTATE: return bytes == sizeof(PermitState);
    case VICTORYSTATE: return bytes == sizeof(VictoryState);
    default: return false;
    }
}
}

bool SocketClient::recvTcp() {
    const auto fd = socket_log_socket;
    auto read = [&](char* data, int size) {
        return Delivery::transferAll(size, [&](int offset, int left) -> int {
            for (int stall = 0; stall < 5000 && !reconnectRequested.load(); ++stall) {
                const int n = nn::socket::Recv(fd, data + offset, left, sock_flags);
                if (n >= 0 || nn::socket::GetLastErrno() != 11) return n;
                nn::os::SleepThread(nn::TimeSpan::FromNanoSeconds(1000000));
            }
            return -1;
        });
    };
    Packet header;
    if (!read(reinterpret_cast<char*>(&header), sizeof(header)) || !validFrame(header))
        return tryReconnect();
    auto* frame = static_cast<char*>(mHeap->alloc(sizeof(header) + header.mPacketSize));
    if (!frame) return tryReconnect();
    memcpy(frame, &header, sizeof(header));
    if (!read(frame + sizeof(header), header.mPacketSize)) {
        mHeap->free(frame);
        return tryReconnect();
    }
    // Backpressure the stream while the game thread is loading a scene.
    while (mPacketQueueOpen.load() && !reconnectRequested.load()) {
        if (mRecvQueue.push((s64)frame, sead::MessageQueue::BlockType::NonBlocking)) return true;
        nn::os::SleepThread(nn::TimeSpan::FromNanoSeconds(1000000));
    }
    mHeap->free(frame);
    return true;
}

bool SocketClient::recvUdp() {
    int headerSize = sizeof(Packet);
    s32 fd = this->mUdpSocket;

    int valread = nn::socket::Recv(fd, recvBuf, MAXPACKSIZE, this->sock_flags);

    if (valread == 0) {
        Logger::log("Udp connection valread was zero. Disconnecting.\n");
        return this->tryReconnect();
    }

    if (valread < headerSize){
        return true;
    }

    Packet* header = reinterpret_cast<Packet*>(recvBuf);
    int fullSize = header->mPacketSize + sizeof(Packet);
    // Verify packet size is appropriate
    if (valread < fullSize || valread > MAXPACKSIZE || fullSize > MAXPACKSIZE){
        return true;
    }

    // Verify type of packet
    if (!(header->mType > PacketType::UNKNOWN && header->mType < PacketType::End)) {
        Logger::log("Failed to acquire valid packet type! Packet Type: %d Full Packet Size %d valread size: %d\n", header->mType, fullSize, valread);
        return true;
    }

    this->mHasRecvUdp = true;

    char* packetBuf = (char*)mHeap->alloc(fullSize);
    if (!packetBuf) {
        return true;
    }

    memcpy(packetBuf, recvBuf, fullSize);


    Packet *packet = reinterpret_cast<Packet*>(packetBuf);

    if(!mRecvQueue.isFull()) {
        mRecvQueue.push((s64)packet, sead::MessageQueue::BlockType::NonBlocking);
    } else {
        mHeap->free(packetBuf);
    }

    return true;
}

// prints packet to debug logger
void SocketClient::printPacket(Packet *packet) {
    packet->mUserID.print();
    Logger::log("Type: %s\n", packetNames[packet->mType]);

    switch (packet->mType)
    {
    case PacketType::PLAYERINF:
        Logger::log("Pos X: %f Pos Y: %f Pos Z: %f\n", ((PlayerInf*)packet)->playerPos.x, ((PlayerInf*)packet)->playerPos.y, ((PlayerInf*)packet)->playerPos.z);
        Logger::log("Rot X: %f Rot Y: %f Rot Z: %f\nRot W: %f\n", ((PlayerInf*)packet)->playerRot.x, ((PlayerInf*)packet)->playerRot.y, ((PlayerInf*)packet)->playerRot.z, ((PlayerInf*)packet)->playerRot.w);
        break;
    default:
        break;
    }
}

bool SocketClient::tryReconnect() {
    reconnectRequested.store(false);

    Logger::log("Attempting to Reconnect.\n");

    if (closeSocket()) {
        clearMessageQueues();
        nn::os::SleepThread(nn::TimeSpan::FromNanoSeconds(250000000));
        if (init(sock_ip, port).isSuccess()) { // call init again
            Logger::log("Reconnect Successful.\n");
            return true;
        }
    }

    return false;
}

bool SocketClient::closeSocket() {

    Logger::log("Closing Socket.\n");

    mHasRecvUdp = false;
    mUdpAddress.port = 0;
    mPacketQueueOpen = false;
    if (socket_log_state == SOCKET_LOG_CONNECTED && mUdpSocket >= 0) {
        nn::socket::Close(mUdpSocket);
        mUdpSocket = -1;
    }

    bool result = false;

    if (!(result = SocketBase::closeSocket())) {
        Logger::log("Failed to close socket!\n");
    }

    return result;
}

bool SocketClient::stringToIPAddress(const char* str, in_addr* out) {
    // string to IPv4
    if (nn::socket::InetAton(str, out)) {
        return true;
    }

    // get IPs via DNS
    struct hostent *he = nn::socket::GetHostByName(str);
    if (! he) { return false; }

    // might give us multiple IP addresses, so pick the first one
    struct in_addr **addr_list = (struct in_addr **) he->h_addr_list;
    for (int i = 0 ; addr_list[i] != NULL ; i++) {
        *out = *addr_list[i];
        return true;
    }

    return false;
}

/**
 * @brief starts client read thread
 * 
 * @return true if read thread was successfully started
 * @return false if read thread was unable to start, or thread was already started.
 */
bool SocketClient::startThreads() {

    Logger::log("Recv Thread isDone: %s\n", BTOC(this->mRecvThread->isDone()));
    Logger::log("Send Thread isDone: %s\n", BTOC(this->mSendThread->isDone()));

    if(this->mRecvThread->isDone() && this->mSendThread->isDone()) {
        this->mRecvThread->start();
        this->mSendThread->start();
        Logger::log("Socket threads succesfully started.\n");
        return true;
    }else {
        Logger::log("Socket threads failed to start.\n");
        return false;
    }
}

void SocketClient::endThreads() {
    mRecvThread->mDelegateThread->destroy();
    mSendThread->mDelegateThread->destroy();
}

void SocketClient::waitForThreads() {
    while (!mRecvThread->isDone()){}
    while (!mSendThread->isDone()){}
}

void SocketClient::sendFunc() {

    Logger::log("Starting Send Thread.\n");

    // A temporarily closed socket during reconnect must not terminate this
    // worker. Only the receiver's shutdown sentinel ends the send loop.
    while (trySendQueue()) {}

    Logger::log("Sending packet failed!\n");
    Logger::log("Ending Send Thread.\n");
}

void SocketClient::recvFunc() {

    nn::socket::Recv(this->socket_log_socket, nullptr, 0, 0);

    Logger::log("Starting Recv Thread.\n");

    while (recv() || socket_log_state != SOCKET_LOG_DISCONNECTED) {}

    // Free up all blocked threads
    mSendQueue.push(0, sead::MessageQueue::BlockType::NonBlocking);
    mRecvQueue.push(0, sead::MessageQueue::BlockType::NonBlocking);

    Logger::log("Receiving Packet Failed!\n");
    Logger::log("Ending Recv Thread.\n");
}

bool SocketClient::queuePacket(Packet* packet) {
    if (socket_log_state == SOCKET_LOG_CONNECTED && mPacketQueueOpen) {
        if (mSendQueue.push((s64)packet, sead::MessageQueue::BlockType::NonBlocking))
            return true;
    }
    mHeap->free(packet);
    return false;
}

bool SocketClient::trySendQueue() {

    Packet* curPacket = (Packet*)mSendQueue.pop(sead::MessageQueue::BlockType::Blocking);

    if (!curPacket) return false;
    send(curPacket);
    mHeap->free(curPacket);
    return true;
}

Packet* SocketClient::tryGetPacket(sead::MessageQueue::BlockType blockType) {
    return socket_log_state == SOCKET_LOG_CONNECTED ? (Packet*)mRecvQueue.pop(blockType) : nullptr;
}

void SocketClient::clearMessageQueues() {
    bool prevQueueOpenness = this->mPacketQueueOpen;
    this->mPacketQueueOpen = false;

    // Another consumer may remove the last entry between getCount and pop.
    for (auto* queue : {&mSendQueue, &mRecvQueue}) {
        while (auto value = queue->pop(sead::MessageQueue::BlockType::NonBlocking))
            mHeap->free(reinterpret_cast<Packet*>(value));
    }

    this->mPacketQueueOpen = prevQueueOpenness;
}
