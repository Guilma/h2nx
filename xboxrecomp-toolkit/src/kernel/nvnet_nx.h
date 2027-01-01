/* nvnet_nx.h -- the Nintendo Switch's side of the System Link transport (nvnet_link.c): libnx's socket service and
 * this console's address. Apart from nvnet_link.c because <switch.h> and win32_compat.h name some things alike. */
#ifndef NVNET_NX_H
#define NVNET_NX_H
#include <stdint.h>

/* Starts the system's network and socket services, once. 0: the sockets can be used (with or without a network now). */
int  nvnx_start(void);
/* This console's IPv4 address and subnet mask, host byte order, as nvnx_poll last saw them; 0 and 0: no network. */
void nvnx_ipconfig(uint32_t *ip, uint32_t *mask);
/* Asks the system again, at most every 3 s. 1: the address or the mask changed. The receive thread's. */
int  nvnx_poll(void);

#endif
