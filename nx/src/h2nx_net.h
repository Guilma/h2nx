/* System Link on h2nx (h2nx_net.c): the "System Link" setting, this console's network identity and the player's list
 * of servers, handed to the toolkit's network (xboxrecomp-toolkit/src/kernel/nvnet*.c) before the game starts. */
#ifndef H2NX_NET_H
#define H2NX_NET_H
#include <stddef.h>

#define H2NX_NET_MAX 16                 /* addresses in the list */

typedef struct {
    char host[H2NX_NET_MAX][128];       /* "192.168.1.20", "halo.example.net" */
    int port[H2NX_NET_MAX];             /* 0: the game's own */
    int n;
    char kai[64];                       /* XLink Kai's engine: "192.168.1.20" or "192.168.1.20:34523"; "": none */
    int bad;                            /* lines that are neither */
} H2nxNetList;

/* Before the game starts, after h2nx_settings_start: nothing unless the System Link setting (or h2nx env.txt's
 * RECOMP_NET=1) is on. dir: the folder the .nro's files are in. */
void h2nx_net_start(const char *dir);

/* For the start menu's Multiplayer page (h2nx_start_nx.c), before h2nx_net_start; dir as above. */
int h2nx_net_is_on(const char *dir);                            /* the System Link setting */
int h2nx_net_is_fixed(void);                                    /* set by h2nx env.txt: the page can't change it */
int h2nx_net_turn(const char *dir, int on);                     /* 1: written */
/* The list's first server, as it is written ("halo.example.net:30741"); 0: none. */
int h2nx_net_server(const char *dir, char *out, size_t n);
/* That server becomes address, and the other lines stay; "" takes it away. 1: written, 0: not an address (with :port
 * or not), -1: the card can't be written. */
int h2nx_net_server_set(const char *dir, const char *address);

/* The parts, for the tests. */
void h2nx_net_parse(const char *text, H2nxNetList *out);
int h2nx_net_is_number(const char *host);                       /* an IPv4 address, no name to look up */
/* The list as the toolkit takes it, "address:port,..." with the names' addresses in found[] ("" : not known). */
void h2nx_net_peers(const H2nxNetList *l, const char found[][16], char *out, size_t n);
/* This console's Ethernet address, "00:50:F2:xx:xx:xx": the one in the file, else made from rnd and kept there. 1: made. */
int h2nx_net_mac(const char *path, const unsigned char rnd[3], char out[18]);

#endif
