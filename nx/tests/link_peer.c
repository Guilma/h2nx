/* The other machine of nx/tests/nic_test.c: a PC's side of System Link, echoing what it hears. Built with either this
 * repository's nvnet_link.c or the one of halo2-recomp, as it is, to see that the two talk, or as a second Switch
 * (PEER_IS_A_SWITCH) that only knows the server (server/h2nx_server.py). Loopback only. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <arpa/inet.h>
#include <sys/socket.h>

#include "nvnet_link.h"
#include "platform/win32_compat.h"

/* Nothing leaves this computer, and nothing outside can reach the test (-Wl,--wrap=sendto,--wrap=bind) */
ssize_t __real_sendto(int s, const void *b, size_t n, int f, const struct sockaddr *to, socklen_t tl);
ssize_t __wrap_sendto(int s, const void *b, size_t n, int f, const struct sockaddr *to, socklen_t tl)
{
    uint32_t a = ntohl(((const struct sockaddr_in *)to)->sin_addr.s_addr);
    return a == 0x7F000001u ? __real_sendto(s, b, n, f, to, tl) : (ssize_t)n;
}
int __real_bind(int s, const struct sockaddr *a, socklen_t n);
int __wrap_bind(int s, const struct sockaddr *a, socklen_t n)
{
    struct sockaddr_in me = *(const struct sockaddr_in *)a;
    me.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    return __real_bind(s, (struct sockaddr *)&me, n);
}

#if defined(PEER_IS_A_SWITCH)   /* the Switch's branch of the link: another console, not a PC (nvnet_nx.c's part) */
int nvnx_start(void) { return 0; }
void nvnx_ipconfig(uint32_t *ip, uint32_t *mask) { *ip = 0xC0A80218u; *mask = 0xFFFFFF00u; }    /* 192.168.2.24/24 */
int nvnx_poll(void) { return 0; }
#endif

int main(int argc, char **argv)
{
    static const uint8_t mac[6] = { 0x00, 0x50, 0xF2, 0x22, 0x22, 0x22 };
    static uint8_t f[NVLINK_MAX_FRAME];
    DWORD end = GetTickCount() + (argc > 1 ? (DWORD)atoi(argv[1]) : 10) * 1000;
    int echoed = 0;
    if (nvlink_open(mac) != 0) return 1;
    while (GetTickCount() < end) {
        int n = nvlink_recv(f, sizeof f, 5), i;
        if (n < 14) continue;
        memcpy(f, f + 6, 6);                        /* back to who sent it */
        memcpy(f + 6, mac, 6);
        for (i = 14; i < n; i++) f[i] ^= 0xFF;
        nvlink_send(f, n);
        echoed++;
    }
    fprintf(stderr, "link_peer: %d frames echoed\n", echoed);
    return 0;
}
