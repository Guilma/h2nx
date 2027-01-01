/*
 * nvnet_nx.c -- the Nintendo Switch's side of the System Link transport (nvnet_nx.h).
 *
 * The sockets are the system's BSD service (bsd:u). Its memory comes out of the program's, so the buffers are small:
 * System Link is a few hundred small datagrams a second and one or two UDP sockets, and TCP is not used.
 *
 * The address comes from the network interface manager (nifm): newlib has no getifaddrs. It only answers with one while
 * the console is on a network; nothing here asks the system to join one.
 */
#if defined(__SWITCH__)
#include <switch.h>
#include <arpa/inet.h>
#include <stdatomic.h>
#include <stdio.h>

#include "nvnet_nx.h"

static _Atomic uint64_t s_cfg;          /* address << 32 | mask, host byte order */
static u64 s_asked;
static int s_started, s_nifm;

static uint64_t ask(void)
{
    u32 ip = 0, mask = 0, gw = 0, d1 = 0, d2 = 0;
    if (!s_nifm || R_FAILED(nifmGetCurrentIpConfigInfo(&ip, &mask, &gw, &d1, &d2)) || !ip)
        return 0;
    return (uint64_t)ntohl(ip) << 32 | ntohl(mask);
}

int nvnx_start(void)
{
    /* nxlink's log has started the sockets already (nx_switch.c): the service is there, and a second start is refused
     * with AlreadyInitialized */
    static const SocketInitConfig cfg = {
        .tcp_tx_buf_size = 0x2000, .tcp_rx_buf_size = 0x2000,
        .tcp_tx_buf_max_size = 0x4000, .tcp_rx_buf_max_size = 0x4000,
        .udp_tx_buf_size = 0x10000, .udp_rx_buf_size = 0x20000,
        .sb_efficiency = 2,
        .num_bsd_sessions = 3,          /* the receive thread waits in one, the game's threads send in the others */
        .bsd_service_type = BsdServiceType_User,
    };
    Result rc;
    if (s_started)
        return 0;
    rc = socketInitialize(&cfg);
    if (R_FAILED(rc) && rc != MAKERESULT(Module_Libnx, LibnxError_AlreadyInitialized)) {
        fprintf(stderr, "  [NVNET] the Switch's sockets did not start: 0x%X (%04u-%04u)\n", rc, 2000 + R_MODULE(rc),
                R_DESCRIPTION(rc));
        return -1;
    }
    rc = nifmInitialize(NifmServiceType_User);
    s_nifm = R_SUCCEEDED(rc);
    if (!s_nifm)
        fprintf(stderr, "  [NVNET] the Switch does not say its address: 0x%X\n", rc);
    s_started = 1;
    atomic_store(&s_cfg, ask());
    s_asked = armGetSystemTick();
    fprintf(stderr, "  [NVNET] the Switch is %s\n", atomic_load(&s_cfg) ? "on a network"
            : "not on a network (airplane mode, or no Wi-Fi): looked at again while the game runs");
    return 0;
}

void nvnx_ipconfig(uint32_t *ip, uint32_t *mask)
{
    uint64_t c = atomic_load(&s_cfg);
    *ip = (uint32_t)(c >> 32);
    *mask = (uint32_t)c;
}

int nvnx_poll(void)
{
    u64 now = armGetSystemTick();
    uint64_t c;
    if (!s_started || armTicksToNs(now - s_asked) < 3000000000ull)
        return 0;
    s_asked = now;
    c = ask();
    if (c == atomic_load(&s_cfg))
        return 0;
    atomic_store(&s_cfg, c);
    fprintf(stderr, "  [NVNET] the Switch is now %s\n", c ? "on a network" : "off the network");
    return 1;
}
#endif
