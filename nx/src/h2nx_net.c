/*
 * h2nx_net.c -- System Link on h2nx (h2nx_net.h).
 *
 * The game's own network code runs over the toolkit's model of the Xbox's network chip (nvnet.c), whose frames travel in
 * UDP datagrams (nvnet_link.c, port 30740): to everyone on the local network, and to the addresses the player writes in
 * "h2nx servers.txt". That is the way halo2-recomp's PC, Steam Deck and Android games and its dedicated server talk, so
 * they all meet in the same System Link list.
 *
 * Off until the player turns it on, and then nothing is sent anywhere but there: no name or address is built in.
 *
 * Names in the list are looked up on a thread of their own: a lookup can take seconds, and the toolkit reads its
 * list on the game's thread.
 */
#include "h2nx_net.h"
#include "h2nx_settings.h"

#include <arpa/inet.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

void nvlink_set_extra_peers(const char *peers);     /* the toolkit's nvnet_link.c */
#if defined(__SWITCH__)
void randomGet(void *buf, size_t len);              /* libnx's */
#endif

#define GAME_PORT 30740
#define KAI_PORT 34523

static const char TEMPLATE[] =
    "# h2nx: System Link games outside your own network.\n"
    "# Games on your own network are found without this file.\n"
    "#\n"
    "# One server or friend a line: an address or a name, and :port if it is not 30740.\n"
    "# Take the # away to use a line.\n"
    "#\n"
    "#192.168.1.20\n"
    "#halo.example.net\n"
    "#203.0.113.7:30741\n"
    "#\n"
    "# XLink Kai, running on a computer on your network, with \"Allow Remote DDS\n"
    "# Connections\" on in its settings: the word kai and that computer's address.\n"
    "#\n"
    "#kai 192.168.1.20\n";

int h2nx_net_is_number(const char *host)
{
    struct in_addr a;
    return inet_pton(AF_INET, host, &a) == 1;
}

/* "host" or "host:port" (host: letters, digits, dots and dashes): 1, and its parts */
static int address(const char *s, char *host, size_t n, int *port)
{
    size_t len = strcspn(s, ":"), i;
    *port = 0;
    if (!len || len >= n)
        return 0;
    for (i = 0; i < len; i++)
        if (!((s[i] >= 'a' && s[i] <= 'z') || (s[i] >= 'A' && s[i] <= 'Z') || (s[i] >= '0' && s[i] <= '9') ||
              s[i] == '.' || s[i] == '-'))
            return 0;
    if (s[len] == ':') {
        char *end;
        long p = strtol(s + len + 1, &end, 10);
        if (*end || end == s + len + 1 || p < 1 || p > 65535)
            return 0;
        *port = (int)p;
    }
    memcpy(host, s, len);
    host[len] = 0;
    /* only digits and dots, but no address: a typing mistake, never a name */
    if (strspn(host, "0123456789.") == len && !h2nx_net_is_number(host))
        return 0;
    return 1;
}

void h2nx_net_parse(const char *text, H2nxNetList *out)
{
    memset(out, 0, sizeof *out);
    if (!strncmp(text, "\xEF\xBB\xBF", 3))          /* Windows' Notepad */
        text += 3;
    while (*text) {
        char line[256], *s = line, *e;
        size_t len = strcspn(text, "\n");
        int kai = 0, port;
        char host[128];
        snprintf(line, sizeof line, "%.*s", (int)(len < sizeof line ? len : sizeof line - 1), text);
        text += len;
        if (*text) text++;
        if ((e = strchr(line, '#')) != NULL) *e = 0;
        for (e = line + strlen(line); e > line && strchr(" \t\r", e[-1]); ) *--e = 0;
        while (*s == ' ' || *s == '\t') s++;
        if (!*s) continue;
        if (!strncmp(s, "kai", 3) && s[3] && strchr(" \t=:", s[3])) {
            kai = 1;
            for (s += 3; *s && strchr(" \t=:", *s); ) s++;
        }
        if (!address(s, host, sizeof host, &port)) { out->bad++; continue; }
        if (kai) {
            if (!h2nx_net_is_number(host)) { out->bad++; continue; }    /* a computer at home: no lookup for it */
            snprintf(out->kai, sizeof out->kai, "%.20s:%d", host, port ? port : KAI_PORT);
        } else if (out->n < H2NX_NET_MAX) {
            snprintf(out->host[out->n], sizeof out->host[0], "%s", host);
            out->port[out->n++] = port;
        } else
            out->bad++;
    }
}

void h2nx_net_peers(const H2nxNetList *l, const char found[][16], char *out, size_t n)
{
    size_t k = 0;
    int i;
    out[0] = 0;
    for (i = 0; i < l->n; i++) {
        const char *a = h2nx_net_is_number(l->host[i]) ? l->host[i] : found ? found[i] : "";
        int got;
        if (!*a) continue;
        got = snprintf(out + k, n - k, "%s%s:%d", k ? "," : "", a, l->port[i] ? l->port[i] : GAME_PORT);
        if (got < 0 || (size_t)got >= n - k) { out[k] = 0; return; }
        k += (size_t)got;
    }
}

int h2nx_net_mac(const char *path, const unsigned char rnd[3], char out[18])
{
    unsigned v[6];
    char line[64] = "";
    FILE *f = fopen(path, "r");
    if (f) {
        if (!fgets(line, sizeof line, f)) line[0] = 0;
        fclose(f);
    }
    if (sscanf(line, "%2x:%2x:%2x:%2x:%2x:%2x", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5]) == 6 && !(v[0] & 1)) {
        snprintf(out, 18, "%02X:%02X:%02X:%02X:%02X:%02X", v[0] & 255, v[1] & 255, v[2] & 255, v[3] & 255, v[4] & 255, v[5] & 255);
        return 0;
    }
    snprintf(out, 18, "00:50:F2:%02X:%02X:%02X", rnd[0], rnd[1], rnd[2]);      /* an Xbox's maker prefix */
    if ((f = fopen(path, "w")) != NULL) {
        fprintf(f, "%s\n", out);
        fclose(f);
    }
    return 1;
}

/* ---- the start menu's Multiplayer page ---- */
int h2nx_net_is_fixed(void) { return getenv("RECOMP_NET") || getenv("H2NX_NET"); }

static int setting(const char *dir, char *path, size_t n)       /* the row, the file read */
{
    const char *own = getenv("H2NX_SETTINGS_FILE");             /* as h2nx_settings_start finds it */
    int r;
    snprintf(path, n, "%s%s", own && *own ? own : dir, own && *own ? "" : "/h2nx settings.txt");
    h2nx_settings_load(path);
    for (r = 0; r < h2nx_settings_count() && strcmp(h2nx_settings_key(r), "H2NX_NET"); r++) {}
    return r;
}

int h2nx_net_is_on(const char *dir)
{
    const char *env = getenv("RECOMP_NET"), *on;
    char path[640];
    setting(dir, path, sizeof path);
    on = h2nx_settings_switch("H2NX_NET");
    return env ? *env == '1' : on && *on == '1';
}

int h2nx_net_turn(const char *dir, int on)
{
    char path[640];
    int row = setting(dir, path, sizeof path);
    const char *now = h2nx_settings_switch("H2NX_NET");
    if (h2nx_net_is_fixed()) return 0;
    if ((now && *now == '1') == !!on) return 1;
    h2nx_settings_step(row, 1);                                 /* two values: the other one */
    return h2nx_settings_save(path) == 0;
}

/* A line of the list without its note and the spaces around: a server's, not Kai's or a mistake. */
static int server_line(const char *line, size_t len, char *out, size_t n)
{
    static H2nxNetList l;
    char one[256];
    snprintf(one, sizeof one, "%.*s", (int)(len < sizeof one ? len : sizeof one - 1), line);
    h2nx_net_parse(one, &l);
    if (l.n != 1) return 0;
    if (l.port[0]) snprintf(out, n, "%s:%d", l.host[0], l.port[0]);
    else           snprintf(out, n, "%s", l.host[0]);
    return 1;
}

static char *list_text(const char *path)                        /* malloc'd; NULL: no file */
{
    FILE *f = fopen(path, "r");
    char *text = f ? calloc(1, 16384) : NULL;
    if (text && fread(text, 1, 16383, f) == 0) text[0] = 0;
    if (f) fclose(f);
    return text;
}

/* the first server's line in text: where, and how long without its end */
static const char *first_server(const char *text, size_t *len, char *out, size_t n)
{
    for (; *text; text += *len + (text[*len] == '\n')) {
        *len = strcspn(text, "\n");
        if (server_line(text, *len, out, n)) return text;
    }
    return NULL;
}

int h2nx_net_server(const char *dir, char *out, size_t n)
{
    char path[640], *text;
    size_t len;
    int ok;
    snprintf(path, sizeof path, "%s/h2nx servers.txt", dir);
    text = list_text(path);
    ok = text && first_server(text, &len, out, n);
    if (!ok) out[0] = 0;
    free(text);
    return ok;
}

int h2nx_net_server_set(const char *dir, const char *address)
{
    char path[640], tmp[648], line[160] = "", was[160], *text;
    const char *at, *all;
    size_t len = 0, before;
    FILE *f;
    int bad;
    while (*address == ' ') address++;
    if (*address && !server_line(address, strcspn(address, "#\n"), line, sizeof line)) return 0;
    snprintf(path, sizeof path, "%s/h2nx servers.txt", dir);
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    text = list_text(path);
    all = text ? text : TEMPLATE;
    at = first_server(all, &len, was, sizeof was);
    before = at ? (size_t)(at - all) : strlen(all);
    if (!(f = fopen(tmp, "w"))) { free(text); return -1; }
    fwrite(all, 1, before, f);
    if (!at && before && all[before - 1] != '\n') fputc('\n', f);
    if (*line) fprintf(f, "%s\n", line);
    if (at) {
        at += len;
        fputs(*at == '\n' ? at + 1 : at, f);
    }
    bad = ferror(f);
    free(text);
    if (fclose(f) || bad) { remove(tmp); return -1; }
    remove(path);                                               /* the Switch's file system will not rename over a file */
    return rename(tmp, path) ? -1 : 1;
}

static H2nxNetList s_list;

/* The names' addresses: every 20 s until all are known, then every 10 minutes (a home's address changes). */
static void *names(void *unused)
{
    static char found[H2NX_NET_MAX][16];
    static char last[1024], now[1024];
    (void)unused;
    for (;;) {
        int i, missing = 0;
        struct timespec t = { 0, 0 };
        for (i = 0; i < s_list.n; i++) {
            struct addrinfo hints, *res = NULL;
            if (h2nx_net_is_number(s_list.host[i])) continue;
            memset(&hints, 0, sizeof hints);
            hints.ai_family = AF_INET;
            hints.ai_socktype = SOCK_DGRAM;
            if (getaddrinfo(s_list.host[i], NULL, &hints, &res) == 0 && res)
                inet_ntop(AF_INET, &((struct sockaddr_in *)res->ai_addr)->sin_addr, found[i], sizeof found[i]);
            else if (!found[i][0])
                missing++;
            if (res) freeaddrinfo(res);
        }
        h2nx_net_peers(&s_list, (const char (*)[16])found, now, sizeof now);
        if (strcmp(now, last)) {
            strcpy(last, now);
            nvlink_set_extra_peers(now);
            fprintf(stderr, "[NET] names in the server list: %d not found yet\n", missing);
        }
        t.tv_sec = missing ? 20 : 600;
        nanosleep(&t, NULL);
    }
    return NULL;
}

static void random3(unsigned char r[3])
{
#if defined(__SWITCH__)
    randomGet(r, 3);
#else
    FILE *u = fopen("/dev/urandom", "rb");
    memset(r, 0x5A, 3);
    if (u) { if (fread(r, 1, 3, u) != 3) r[0] ^= 1; fclose(u); }
#endif
}

void h2nx_net_start(const char *dir)
{
    const char *on = h2nx_settings_switch("H2NX_NET"), *env = getenv("RECOMP_NET");
    char path[640], mac[18], peers[1024], *text = NULL;
    unsigned char rnd[3];
    FILE *f;
    int made = 0, i, named = 0;
    if (env ? *env != '1' : !(on && *on == '1')) {
        fprintf(stderr, "[NET] System Link is off (h2nx Settings)\n");
        return;
    }
    setenv("RECOMP_NET", "1", 1);
    if (!getenv("RECOMP_XBOX_MAC")) {
        /* two consoles with one address would each take the other's frames for their own coming back */
        snprintf(path, sizeof path, "%s/h2nx mac.txt", dir);
        random3(rnd);
        made = h2nx_net_mac(path, rnd, mac);
        setenv("RECOMP_XBOX_MAC", mac, 1);
    }
    snprintf(path, sizeof path, "%s/h2nx servers.txt", dir);
    if ((f = fopen(path, "r")) != NULL) {
        text = calloc(1, 16384);
        if (text && fread(text, 1, 16383, f) == 0) text[0] = 0;
        fclose(f);
    } else if ((f = fopen(path, "w")) != NULL) {
        fputs(TEMPLATE, f);
        fclose(f);
    }
    h2nx_net_parse(text ? text : "", &s_list);
    free(text);
    for (i = 0; i < s_list.n; i++) named += !h2nx_net_is_number(s_list.host[i]);
    h2nx_net_peers(&s_list, NULL, peers, sizeof peers);
    if (peers[0]) nvlink_set_extra_peers(peers);
    if (!getenv("RECOMP_NET_KAI")) setenv("RECOMP_NET_KAI", s_list.kai[0] ? s_list.kai : "0", 1);
    if (!getenv("RECOMP_NET_KAI_APP")) setenv("RECOMP_NET_KAI_APP", "h2nx;1", 1);
    /* never the addresses: logs are sent with problem reports */
    fprintf(stderr, "[NET] System Link is on%s; h2nx servers.txt: %d server(s), %d by name, XLink Kai %s%s\n",
            made ? ", with a new network identity for this console" : "", s_list.n, named, s_list.kai[0] ? "on another computer" : "off",
            s_list.bad ? "; some lines are not an address" : "");
    if (named) {
        pthread_t th;
        pthread_attr_t at;
        pthread_attr_init(&at);
        pthread_attr_setstacksize(&at, 256 << 10);
        if (pthread_create(&th, &at, names, NULL) == 0) pthread_detach(th);
        pthread_attr_destroy(&at);
    }
}
