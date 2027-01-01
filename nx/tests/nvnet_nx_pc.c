/* nvnet_nx_pc.c -- stands in for nvnet_nx.c when the PC build has the Switch's side of System Link (CMake's
 * H2NX_SWITCH_LINK): a console that is on a home network, at 192.168.1.23/24. */
#include "nvnet_nx.h"

int nvnx_start(void) { return 0; }
void nvnx_ipconfig(uint32_t *ip, uint32_t *mask) { *ip = 0xC0A80117u; *mask = 0xFFFFFF00u; }
int nvnx_poll(void) { return 0; }
void xbox_nx_thread_name(const char *name) { (void)name; }
