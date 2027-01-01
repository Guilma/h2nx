/* Tests for System Link's setting, list of servers and network identity (nx/src/h2nx_net.c). Nothing is sent: the
 * toolkit's side is the stand-in below.
 *
 * gcc -std=gnu11 -I nx/src nx/tests/net_test.c nx/src/h2nx_net.c nx/src/h2nx_settings.c -pthread -o net_test && ./net_test DIR */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "h2nx_net.h"
#include "h2nx_settings.h"

static int s_fail, s_pass;
#define CHECK(cond) do { if (cond) s_pass++; else { s_fail++; \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } } while (0)

static char s_peers[1024];
static int s_calls;
void nvlink_set_extra_peers(const char *peers) { snprintf(s_peers, sizeof s_peers, "%s", peers ? peers : ""); s_calls++; }

static void put(const char *path, const char *text)
{
    FILE *f = fopen(path, "w");
    fputs(text, f);
    fclose(f);
}

static void test_parse(void)
{
    static H2nxNetList l;
    static char big[8192];
    char out[1024], found[H2NX_NET_MAX][16] = { "" };
    int i;

    h2nx_net_parse("", &l);
    CHECK(l.n == 0 && l.bad == 0 && !l.kai[0]);
    h2nx_net_parse("\xEF\xBB\xBF# note\r\n\r\n  192.168.1.20  \r\nhalo.example.net:30741 # a friend\r\nkai 192.168.1.9\r\n", &l);
    CHECK(l.n == 2 && l.bad == 0);
    CHECK(!strcmp(l.host[0], "192.168.1.20") && l.port[0] == 0);
    CHECK(!strcmp(l.host[1], "halo.example.net") && l.port[1] == 30741);
    CHECK(!strcmp(l.kai, "192.168.1.9:34523"));
    h2nx_net_peers(&l, NULL, out, sizeof out);
    CHECK(!strcmp(out, "192.168.1.20:30740"));                      /* a name waits for its address */
    strcpy(found[1], "203.0.113.7");
    h2nx_net_peers(&l, (const char (*)[16])found, out, sizeof out);
    CHECK(!strcmp(out, "192.168.1.20:30740,203.0.113.7:30741"));
    h2nx_net_peers(&l, (const char (*)[16])found, out, 25);         /* no room: whole addresses only */
    CHECK(!strcmp(out, "192.168.1.20:30740"));

    h2nx_net_parse("KAI\nkai=10.0.0.2:40000", &l);
    CHECK(!strcmp(l.kai, "10.0.0.2:40000"));
    CHECK(l.n == 1);                                                /* "KAI": a computer's name, as good as any */
    h2nx_net_parse("kaiser.example.net", &l);
    CHECK(l.n == 1 && !l.kai[0]);

    /* mistakes: counted, never sent to */
    h2nx_net_parse("192.168.1\n300.1.1.1\n1.2.3.4:0\n1.2.3.4:99999\n1.2.3.4:\n1.2.3.4:80x\n:30740\na b\nhttp://x.y\nkai my-pc\n", &l);
    CHECK(l.n == 0 && l.bad == 10 && !l.kai[0]);

    big[0] = 0;
    for (i = 0; i < 20; i++) sprintf(big + strlen(big), "10.0.0.%d\n", i + 1);
    h2nx_net_parse(big, &l);
    CHECK(l.n == H2NX_NET_MAX && l.bad == 4);
    h2nx_net_peers(&l, NULL, out, sizeof out);
    CHECK(strstr(out, "10.0.0.16:30740") != NULL);
    memset(big, 'a', sizeof big - 1);                               /* one endless line */
    h2nx_net_parse(big, &l);
    CHECK(l.n == 0 && l.bad == 1);
}

static void test_mac(const char *dir)
{
    static const unsigned char r[3] = { 0x0A, 0xBC, 0x01 }, other[3] = { 1, 2, 3 };
    char path[600], mac[18];
    snprintf(path, sizeof path, "%s/mac test.txt", dir);
    unlink(path);
    CHECK(h2nx_net_mac(path, r, mac) == 1 && !strcmp(mac, "00:50:F2:0A:BC:01"));
    CHECK(h2nx_net_mac(path, other, mac) == 0 && !strcmp(mac, "00:50:F2:0A:BC:01"));    /* kept */
    put(path, "not an address\n");
    CHECK(h2nx_net_mac(path, other, mac) == 1 && !strcmp(mac, "00:50:F2:01:02:03"));
    put(path, "01:00:5e:00:00:01\n");                               /* a group's address is no console's */
    CHECK(h2nx_net_mac(path, other, mac) == 1 && !strcmp(mac, "00:50:F2:01:02:03"));
    CHECK(h2nx_net_mac("/nonexistent/mac.txt", r, mac) == 1 && !strcmp(mac, "00:50:F2:0A:BC:01"));
}

static void clean(void)
{
    unsetenv("RECOMP_NET"); unsetenv("RECOMP_XBOX_MAC"); unsetenv("RECOMP_NET_KAI"); unsetenv("RECOMP_NET_KAI_APP");
    unsetenv("H2NX_NET");
    s_calls = 0; s_peers[0] = 0;
}

static void test_start(const char *dir)
{
    char set[600], list[600], mac[600], first[18];
    snprintf(set, sizeof set, "%s/h2nx settings.txt", dir);
    snprintf(list, sizeof list, "%s/h2nx servers.txt", dir);
    snprintf(mac, sizeof mac, "%s/h2nx mac.txt", dir);
    unlink(set); unlink(list); unlink(mac);

    /* as installed: off, and nothing is written or asked for */
    clean();
    h2nx_settings_reset();
    h2nx_settings_load(set);
    h2nx_net_start(dir);
    CHECK(getenv("RECOMP_NET") == NULL && s_calls == 0);
    CHECK(access(list, F_OK) != 0 && access(mac, F_OK) != 0);

    /* on: the local network only, a list to fill in, Kai off */
    put(set, "H2NX_NET=1\n");
    h2nx_settings_reset();
    h2nx_settings_load(set);
    h2nx_net_start(dir);
    CHECK(getenv("RECOMP_NET") && !strcmp(getenv("RECOMP_NET"), "1"));
    CHECK(getenv("RECOMP_NET_KAI") && !strcmp(getenv("RECOMP_NET_KAI"), "0"));
    CHECK(s_calls == 0);
    CHECK(access(list, F_OK) == 0 && access(mac, F_OK) == 0);
    CHECK(getenv("RECOMP_XBOX_MAC") && strlen(getenv("RECOMP_XBOX_MAC")) == 17);
    snprintf(first, sizeof first, "%s", getenv("RECOMP_XBOX_MAC"));

    /* again: the template it wrote names nobody, and the console keeps its identity */
    clean();
    h2nx_net_start(dir);
    CHECK(s_calls == 0 && !strcmp(getenv("RECOMP_NET_KAI"), "0"));
    CHECK(!strcmp(getenv("RECOMP_XBOX_MAC"), first));

    clean();
    put(list, "192.168.1.20\n10.1.1.1:30750\nkai 192.168.1.5\n");
    h2nx_net_start(dir);
    CHECK(s_calls == 1 && !strcmp(s_peers, "192.168.1.20:30740,10.1.1.1:30750"));
    CHECK(!strcmp(getenv("RECOMP_NET_KAI"), "192.168.1.5:34523"));

    /* h2nx env.txt's word is the last one */
    clean();
    setenv("RECOMP_NET", "0", 1);
    h2nx_net_start(dir);
    CHECK(s_calls == 0 && !strcmp(getenv("RECOMP_NET"), "0"));

    /* a name of this computer's own: no question leaves it */
    clean();
    put(list, "localhost:30760\n");
    h2nx_net_start(dir);
    { int i; for (i = 0; i < 50 && !s_calls; i++) usleep(100000); }
    CHECK(s_calls == 1 && !strcmp(s_peers, "127.0.0.1:30760"));
    clean();
}

/* the start menu's page: the setting and the first server, whatever else the files say */
static char *slurp(const char *path)
{
    static char b[16384];
    FILE *f = fopen(path, "r");
    size_t n = f ? fread(b, 1, sizeof b - 1, f) : 0;
    b[n] = 0;
    if (f) fclose(f);
    return b;
}
static void test_page(const char *dir)
{
    char set[600], list[600], a[160];
    static H2nxNetList l;
    snprintf(set, sizeof set, "%s/h2nx settings.txt", dir);
    snprintf(list, sizeof list, "%s/h2nx servers.txt", dir);
    unlink(set); unlink(list);
    clean();
    CHECK(!h2nx_net_is_on(dir) && !h2nx_net_is_fixed() && !h2nx_net_server(dir, a, sizeof a) && !*a);
    CHECK(h2nx_net_turn(dir, 0) == 1 && !h2nx_net_is_on(dir));
    put(set, "H2NX_DOCK_60=0\nH2NX_CRT=1\n");
    CHECK(h2nx_net_turn(dir, 1) == 1 && h2nx_net_is_on(dir));
    CHECK(strstr(slurp(set), "H2NX_DOCK_60=0") && strstr(slurp(set), "H2NX_CRT=1"));      /* the others as they were */
    CHECK(h2nx_net_turn(dir, 1) == 1 && h2nx_net_is_on(dir));
    CHECK(getenv("H2NX_NET") == NULL && getenv("RECOMP_NET") == NULL);      /* else the game would take them for env.txt's */
    CHECK(h2nx_net_turn(dir, 0) == 1 && !h2nx_net_is_on(dir));
    setenv("H2NX_NET", "1", 1);
    CHECK(h2nx_net_is_fixed() && h2nx_net_is_on(dir) && !h2nx_net_turn(dir, 0));
    clean();

    CHECK(h2nx_net_server_set(dir, "halo.example.net") == 1);               /* no file yet: the explained one */
    CHECK(h2nx_net_server(dir, a, sizeof a) && !strcmp(a, "halo.example.net"));
    CHECK(strstr(slurp(list), "#kai 192.168.1.20\nhalo.example.net\n") != NULL);
    put(list, "# mine\r\nkai 192.168.1.5\n 10.0.0.1 # Bob\n10.0.0.2:30741\n#10.0.0.3");
    CHECK(h2nx_net_server(dir, a, sizeof a) && !strcmp(a, "10.0.0.1"));
    CHECK(h2nx_net_server_set(dir, " 203.0.113.7:30750 ") == 1);
    CHECK(!strcmp(slurp(list), "# mine\r\nkai 192.168.1.5\n203.0.113.7:30750\n10.0.0.2:30741\n#10.0.0.3"));
    CHECK(h2nx_net_server_set(dir, "") == 1);
    CHECK(h2nx_net_server(dir, a, sizeof a) && !strcmp(a, "10.0.0.2:30741"));
    CHECK(h2nx_net_server_set(dir, "") == 1 && h2nx_net_server_set(dir, "") == 1 && !h2nx_net_server(dir, a, sizeof a));
    CHECK(h2nx_net_server_set(dir, "10.0.0.9") == 1);                       /* after a last line with no end */
    CHECK(!strcmp(slurp(list), "# mine\r\nkai 192.168.1.5\n#10.0.0.3\n10.0.0.9\n"));
    /* what the keyboard may give: refused, and the file stays */
    CHECK(h2nx_net_server_set(dir, "my house") == 0 && h2nx_net_server_set(dir, "1.2.3") == 0);
    CHECK(h2nx_net_server_set(dir, "1.2.3.4:0") == 0 && h2nx_net_server_set(dir, "kai 1.2.3.4") == 0);
    CHECK(h2nx_net_server_set(dir, "http://1.2.3.4") == 0 && h2nx_net_server_set(dir, "#") == 0);
    h2nx_net_parse(slurp(list), &l);
    CHECK(l.n == 1 && l.bad == 0 && !strcmp(l.kai, "192.168.1.5:34523"));
    CHECK(h2nx_net_server_set("/nonexistent", "1.2.3.4") == -1);
}

int main(int argc, char **argv)
{
    const char *dir = argc > 1 ? argv[1] : ".";
    test_parse();
    test_mac(dir);
    test_start(dir);
    test_page(dir);
    printf("net_test: %d passed, %d failed\n", s_pass, s_fail);
    return s_fail != 0;
}
