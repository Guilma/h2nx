/* The Switch's side of System Link on a PC: the network chip's registers through the page map's plain calls
 * (xbox_NvnetMmioAccess), its rings in guest memory, its interrupt, and the Switch branch of nvnet_link.c, against
 * another program on this computer (nx/tests/link_peer.c). The driver below does what the game's does, in short.
 * The Switch's own sockets (nvnet_nx.c) are the one part that is not here. Loopback only. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>

#include "kernel.h"
#include "guest_ptr.h"
#include "xbox_memory_layout.h"
#include "nvnet.h"
#include "nvnet_link.h"

static int s_fail, s_pass;
#define CHECK(cond) do { if (cond) s_pass++; else { s_fail++; \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } } while (0)

/* ---- loopback only, and the last socket, to close it as the system does when the console sleeps ---- */
static int s_last_socket = -1, s_outside;
static uint32_t s_outside_to;
ssize_t __real_sendto(int s, const void *b, size_t n, int f, const struct sockaddr *to, socklen_t tl);
ssize_t __wrap_sendto(int s, const void *b, size_t n, int f, const struct sockaddr *to, socklen_t tl)
{
    uint32_t a = ntohl(((const struct sockaddr_in *)to)->sin_addr.s_addr);
    if (a == 0x7F000001u) return __real_sendto(s, b, n, f, to, tl);
    s_outside++; s_outside_to = a;
    return (ssize_t)n;
}
int __real_bind(int s, const struct sockaddr *a, socklen_t n);
int __wrap_bind(int s, const struct sockaddr *a, socklen_t n)
{
    struct sockaddr_in me = *(const struct sockaddr_in *)a;
    me.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    s_last_socket = s;
    return __real_bind(s, (struct sockaddr *)&me, n);
}

/* ---- the Switch (nvnet_nx.c) ---- */
static volatile int s_net_changed;
int nvnx_start(void) { return 0; }
void nvnx_ipconfig(uint32_t *ip, uint32_t *mask) { *ip = 0xC0A80117u; *mask = 0xFFFFFF00u; }    /* 192.168.1.23/24 */
int nvnx_poll(void) { int c = s_net_changed; s_net_changed = 0; return c; }
void xbox_nx_thread_name(const char *name) { (void)name; }

/* ---- the kernel's parts the chip asks for ---- */
#define GUEST_MB 4
static uint8_t s_ram[GUEST_MB << 20] __attribute__((aligned(4096)));
xbox_pagemap_t g_xbox_pagemap[4096];
uint32_t g_xbox_image_lo, g_xbox_image_hi, g_xbox_stack_base = (GUEST_MB - 1) << 20;
typedef void (*recomp_func_t)(void);
__thread uint32_t g_eax, g_ecx, g_edx, g_esp, g_ebx, g_esi, g_edi, g_fs_base;
#define KINT 0x8000u
#define ISR_VA 0x3E0000u
static void isr(void);
ptrdiff_t xbox_GetMemoryOffset(void) { return 0; }
recomp_func_t recomp_lookup(uint32_t va) { return va == ISR_VA ? isr : NULL; }
int xbox_worker_stack_alloc(void) { return 0; }
void xbox_worker_stack_free(int slot) { (void)slot; }
uint32_t xbox_GetConnectedInterrupt(uint32_t v) { return v == 4 ? KINT : 0; }
uint32_t xbox_AllocThreadTib(void) { return 0x9000u; }
int xbox_PhysRamNamedAt(uint32_t pa) { (void)pa; return 1; }
uint32_t xbox_ContiguousAllocatedBytes(void) { return 0; }
size_t xbox_GetMappedSize(void) { return sizeof s_ram; }
int xbox_ConsoleHasEeprom(void) { return 0; }
const uint8_t *xbox_ConsoleEeprom(void) { return NULL; }
void xbox_IrqSetHandler(int line, void (*run)(void)) { (void)line; (void)run; }
int xbox_IrqSafePointsOn(void) { return 0; }
int xbox_IrqPost(int line) { (void)line; return XBOX_IRQ_GATED; }
void xbox_IrqNoteUngated(int line) { (void)line; }
int xbox_DispatchGateOn(void) { return 0; }
int xbox_DispatchGateTryEnter(void) { return 1; }
void xbox_DispatchGateLeave(void) {}
int xbox_IrqlBlocksInterrupts(void) { return 0; }
int xbox_IrqlEnterInterrupt(int level) { (void)level; return 0; }
void xbox_IrqlLeaveInterrupt(int saved) { (void)saved; }

#define RING 0x10000u
#define TXR (RING)                      /* the two rings, 16 descriptors of 8 bytes each */
#define RXR (RING + 0x100u)
#define TXB(i) (0x20000u + (uint32_t)(i) * 0x800u)
#define RXB(i) (0x40000u + (uint32_t)(i) * 0x800u)
#define N 16
static volatile int s_isr_calls;

static uint32_t rd(uint32_t off)
{
    uint64_t v = 0;
    CHECK(xbox_NvnetMmioAccess(0xFEF00000u + off, 0, &v, 4) == 1);
    return (uint32_t)v;
}
static void wr(uint32_t off, uint32_t v)
{
    uint64_t x = v;
    CHECK(xbox_NvnetMmioAccess(0xFEF00000u + off, 1, &x, 4) == 1);
}
static void isr(void)
{
    uint64_t st = 0;
    xbox_NvnetMmioAccess(0xFEF00000u, 0, &st, 4);
    xbox_NvnetMmioAccess(0xFEF00000u, 1, &st, 4);       /* write 1 to clear */
    s_isr_calls++;
    g_esp += 4 + 8;
    g_eax = 1;
}

static uint16_t *w16(uint32_t va) { return (uint16_t *)XBOX_HOST(va); }
static uint32_t *w32(uint32_t va) { return (uint32_t *)XBOX_HOST(va); }
static int s_tx, s_rx;

static void driver_start(const uint8_t mac[6])
{
    int i;
    for (i = 0; i < N; i++) {
        *w32(RXR + i * 8) = RXB(i); *w16(RXR + i * 8 + 4) = 0x600 - 1; *w16(RXR + i * 8 + 6) = 0x8000;
        *w32(TXR + i * 8) = TXB(i); *w16(TXR + i * 8 + 4) = 0; *w16(TXR + i * 8 + 6) = 0;
    }
    wr(0x0A8, (uint32_t)mac[0] | (uint32_t)mac[1] << 8 | (uint32_t)mac[2] << 16 | (uint32_t)mac[3] << 24);
    wr(0x0AC, (uint32_t)mac[4] | (uint32_t)mac[5] << 8);
    wr(0x08C, 0x007F0020u);
    wr(0x108, (N - 1) | (N - 1) << 16);
    wr(0x100, TXR); wr(0x104, RXR);
    wr(0x004, 0x17);
    wr(0x084, 1); wr(0x094, 1);
    wr(0x144, 2);
}
static void driver_send(const uint8_t *f, int len)
{
    uint32_t d = TXR + (uint32_t)s_tx * 8;
    memcpy(XBOX_HOST(TXB(s_tx)), f, (size_t)len);
    *w16(d + 4) = (uint16_t)(len - 1);
    *w16(d + 6) = 0x8101;
    wr(0x144, 1);
    CHECK(!(*w16(d + 6) & 0x8000));                     /* the chip took it */
    s_tx = (s_tx + 1) % N;
}
static int driver_recv(uint8_t *f, int ms)
{
    uint32_t d = RXR + (uint32_t)s_rx * 8;
    for (; ms > 0; ms -= 1, usleep(1000)) {
        uint16_t fl = __atomic_load_n(w16(d + 6), __ATOMIC_ACQUIRE);
        int n;
        if (fl & 0x8000) continue;
        n = *w16(d + 4);
        CHECK((fl & 1) && !(fl & 0x4000));
        memcpy(f, XBOX_HOST(RXB(s_rx)), (size_t)n);
        *w16(d + 4) = 0x600 - 1;
        __atomic_store_n(w16(d + 6), 0x8000, __ATOMIC_RELEASE);
        s_rx = (s_rx + 1) % N;
        return n;
    }
    return 0;
}

static int echo_of(const uint8_t *sent, int len, const uint8_t *got, int n)
{
    int i;
    if (n != len || memcmp(got, sent + 6, 6)) return 0;
    for (i = 14; i < len; i++) if (got[i] != (uint8_t)(sent[i] ^ 0xFF)) return 0;
    return 1;
}
static void frame(uint8_t *f, int len, const uint8_t *to, const uint8_t *from, int seed)
{
    int i;
    for (i = 14; i < len; i++) f[i] = (uint8_t)(i * 7 + seed);
    memcpy(f, to, 6); memcpy(f + 6, from, 6);
    f[12] = 0x88; f[13] = 0xB5;                         /* the Ethernet type for experiments */
}

int main(void)
{
    static const uint8_t all[6] = { 255, 255, 255, 255, 255, 255 }, peer[6] = { 0x00, 0x50, 0xF2, 0x22, 0x22, 0x22 };
    static const uint8_t other[6] = { 0x00, 0x50, 0xF2, 0x33, 0x33, 0x33 };
    uint8_t mac[6], f[1600], g[1600];
    char who[2048];
    uint64_t v = 0;
    int i, n, good, tries;
    for (i = 0; i < GUEST_MB; i++) g_xbox_pagemap[i] = (xbox_pagemap_t)(uintptr_t)s_ram;
    *w32(KINT) = ISR_VA;

    /* without the setting the registers are nobody's, as before */
    CHECK(xbox_NvnetMmioAccess(0xFEF00000u, 0, &v, 4) == 0);

    setenv("RECOMP_NET", "1", 1);
    setenv("RECOMP_XBOX_MAC", "00:50:F2:11:11:11", 1);
    {   /* who to talk to: the other program, or the server between the two; then two that are no address */
        const char *to = getenv("NIC_TEST_PEER");
        static char peers[128];
        snprintf(peers, sizeof peers, "%s,halo.example.net:30740,1.2.3:4", to ? to : "127.0.0.1:30741");
        nvlink_set_extra_peers(peers);
    }
    xbox_NvnetInit();
    xbox_ConsoleMac(mac);
    CHECK(mac[3] == 0x11 && mac[5] == 0x11);
    CHECK(rd(0x188) & 4);                               /* the cable is in */
    CHECK(xbox_NvnetMmioAccess(0xFEEFFFFCu, 0, &v, 4) == 0 && xbox_NvnetMmioAccess(0xFEF01000u, 0, &v, 4) == 0);
    wr(0x190, 1u << 5 | 1);                             /* ask the line chip for its state */
    CHECK(rd(0x194) == 0x782D);
    driver_start(mac);

    /* a broadcast, as the System Link list asks; the other program may still be starting */
    frame(f, 200, all, mac, 1);
    for (n = tries = 0; !n && tries < 50; tries++) { driver_send(f, 200); n = driver_recv(g, 100); }
    CHECK(echo_of(f, 200, g, n) && !memcmp(g + 6, peer, 6));
    CHECK(s_outside > 0 && s_outside_to == 0xC0A801FFu);    /* and it went to the home network's broadcast address */
    while (driver_recv(g, 100) > 0) {}

    /* a match's worth: small and full-size packets, rings going round many times */
    for (good = i = 0; i < 400; i++) {
        int len = i % 5 == 0 ? 1514 : 60 + i;
        frame(f, len, peer, mac, i);
        driver_send(f, len);
        n = driver_recv(g, 500);
        good += echo_of(f, len, g, n);
    }
    fprintf(stderr, "nic_test: %d of 400 packets came back whole\n", good);
    CHECK(good == 400);
    CHECK(s_isr_calls > 100);
    CHECK(nvlink_peers(who, sizeof who) == 1);

    /* the chip passes on only what is for this console */
    frame(f, 100, peer, other, 9);                      /* the answer will be for "other" */
    driver_send(f, 100);
    CHECK(driver_recv(g, 200) == 0);

    /* sleep: the system closes the socket under the game; the link comes back by itself */
    n = s_last_socket;
    close(n);
    /* (never the same bytes twice: the link drops a copy heard within 2 s, as from a second path) */
    for (n = tries = 0; !n && tries < 40; tries++) { frame(f, 300, peer, mac, 77 + tries); driver_send(f, 300); n = driver_recv(g, 100); }
    fprintf(stderr, "nic_test: back after %d ms\n", tries * 100);
    CHECK(echo_of(f, 300, g, n));
    s_net_changed = 1;                                  /* another network: the destinations are worked out again */
    while (driver_recv(g, 100) > 0) {}
    frame(f, 300, peer, mac, 200);
    driver_send(f, 300);
    CHECK(echo_of(f, 300, g, driver_recv(g, 500)));

    nvlink_close();
    xbox_NvnetReport();
    printf("nic_test: %d passed, %d failed\n", s_pass, s_fail);
    return s_fail != 0;
}
