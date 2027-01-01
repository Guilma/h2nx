/* Tests for the kernel's ciphers the game's network code uses (xboxrecomp-toolkit/src/kernel/kernel_crypto.c): DES and
 * triple DES against the values of FIPS 81 and NIST SP 800-67, and the key exchange two machines make when a player
 * joins, with the 768-bit prime of RFC 2409. System Link's packets go through these.
 *
 * gcc -std=gnu11 -I xboxrecomp-toolkit/src/kernel nx/tests/crypto_test.c xboxrecomp-toolkit/src/kernel/kernel_crypto.c \
 *     -ffunction-sections -Wl,--gc-sections -pthread -o crypto_test && ./crypto_test */
#include <stdio.h>
#include <string.h>
#include <pthread.h>

#include "kernel.h"

static int s_fail, s_pass;
#define CHECK(cond) do { if (cond) s_pass++; else { s_fail++; \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } } while (0)

static void hex(const char *s, unsigned char *out)
{
    unsigned v;
    for (; *s; s += 2) { sscanf(s, "%2x", &v); *out++ = (unsigned char)v; }
}

static void single(const char *key, const char *plain, const char *cipher)
{
    unsigned char k[8], p[8], c[8], table[512], out[8];
    hex(key, k); hex(plain, p); hex(cipher, c);
    memset(table, 0xEE, sizeof table);
    xbox_XcKeyTable(0, table, k);
    xbox_XcBlockCrypt(0, out, p, table, 1);
    CHECK(!memcmp(out, c, 8));
    xbox_XcBlockCrypt(0, out, c, table, 0);
    CHECK(!memcmp(out, p, 8));
}

static const char KEY3[] = "0123456789ABCDEF23456789ABCDEF01456789ABCDEF0123";

static void triple(void)
{
    unsigned char k[24], p[24], c[24], table[512], out[24];
    int i;
    hex(KEY3, k);
    hex("5468652071756663" "6B2062726F776E20" "666F78206A756D70", p);
    hex("A826FD8CE53B855F" "CCE21C8112256FE6" "68D5C05DD9B6B900", c);
    xbox_XcKeyTable(1, table, k);
    for (i = 0; i < 24; i += 8) xbox_XcBlockCrypt(1, out + i, p + i, table, 1);
    CHECK(!memcmp(out, c, 24));
    for (i = 0; i < 24; i += 8) xbox_XcBlockCrypt(1, out + i, c + i, table, 0);
    CHECK(!memcmp(out, p, 24));
}

/* FIPS 81's example: "Now is the time for all " */
static void cbc(void)
{
    unsigned char k[8], iv[8], p[24], c[24], table[512], out[24], feed[8];
    hex("0123456789ABCDEF", k); hex("1234567890ABCDEF", iv);
    memcpy(p, "Now is the time for all ", 24);
    hex("E5C7CDDE872BF27C" "43E934008C389C0F" "683788499A7C05F6", c);
    xbox_XcKeyTable(0, table, k);
    memcpy(feed, iv, 8);
    xbox_XcBlockCryptCBC(0, 24, out, p, table, 1, feed);
    CHECK(!memcmp(out, c, 24));
    CHECK(!memcmp(feed, c + 16, 8));                /* the next call goes on from the last block */
    memcpy(feed, iv, 8);
    xbox_XcBlockCryptCBC(0, 24, out, c, table, 0, feed);
    CHECK(!memcmp(out, p, 24));
    /* in place, and in two calls: what the network code does */
    memcpy(out, p, 24);
    memcpy(feed, iv, 8);
    xbox_XcBlockCryptCBC(0, 8, out, out, table, 1, feed);
    xbox_XcBlockCryptCBC(0, 16, out + 8, out + 8, table, 1, feed);
    CHECK(!memcmp(out, c, 24));
    memcpy(feed, iv, 8);
    xbox_XcBlockCryptCBC(0, 24, out, out, table, 0, feed);
    CHECK(!memcmp(out, p, 24));
}

/* more keys than are kept ready, a table moved or rewritten in place, and several threads at once */
static void *keys(void *seed)
{
    unsigned char k[24], table[24][512], p[8] = { 1, 2, 3, 4, 5, 6, 7, 8 }, c[24][8], out[8];
    int i, j, round;
    long bad = 0;
    for (i = 0; i < 24; i++) {
        for (j = 0; j < 24; j++) k[j] = (unsigned char)(i * 37 + j * 11 + (int)(size_t)seed * 3);
        xbox_XcKeyTable(1, table[i], k);
        xbox_XcBlockCrypt(1, c[i], p, table[i], 1);
    }
    for (round = 0; round < 200; round++)
        for (i = 0; i < 24; i++) {
            int t = (i * 7 + round) % 24;
            xbox_XcBlockCrypt(1, out, c[t], table[t], 0);
            bad += memcmp(out, p, 8) != 0;
        }
    for (i = 1; i < 24; i++) {                      /* the same memory, another key */
        memcpy(table[0], table[i], 512);
        xbox_XcBlockCrypt(1, out, c[i], table[0], 0);
        bad += memcmp(out, p, 8) != 0;
    }
    return (void *)bad;
}

/* the key exchange: each side raises what the other sent, and both get the same number */
static void big(const char *h, unsigned *out, int words)
{
    int i;
    for (i = 0; i < words; i++) sscanf(h + 8 * (words - 1 - i), "%8x", &out[i]);
}
static void exchange(void)
{
    static const char PRIME[] = "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74"
                                "020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F1437"
                                "4FE1356D6D51C245E485B576625E7EC6F44C42E9A63A3620FFFFFFFFFFFFFFFF";
    static const char KNOWN[] = "A058C584AE0E79569E71B59C687BDDFA902E6E582432343C62ED6CA9F188A4ED"
                             "EE4A888DB89EEBA06D453CF9C971AD4CD2C219C14ABAA7A9BFE5BBEA085757F7"
                             "703C20B044322A87C9AC1276E0566289975F23109D57C8230E6211537E9C537D";        /* 2^x mod p, x below, from Python */
    unsigned p[24], g[24] = { 2 }, x[24], y[24], gx[24], gy[24], a[24], b[24], want[24], even[2] = { 1000, 0 }, r[2];
    unsigned seven[2] = { 7, 0 }, five[2] = { 5, 0 };
    int i;
    big(PRIME, p, 24); big(KNOWN, want, 24);
    for (i = 0; i < 96; i++) { ((unsigned char *)x)[i] = (unsigned char)(i * 37 + 11); ((unsigned char *)y)[i] = (unsigned char)(i * 91 + 5); }
    CHECK(xbox_XcModExp((PULONG)gx, (PULONG)g, (PULONG)x, (PULONG)p, 24) == 1);
    CHECK(!memcmp(gx, want, sizeof gx));
    xbox_XcModExp((PULONG)gy, (PULONG)g, (PULONG)y, (PULONG)p, 24);
    xbox_XcModExp((PULONG)a, (PULONG)gy, (PULONG)x, (PULONG)p, 24);
    xbox_XcModExp((PULONG)b, (PULONG)gx, (PULONG)y, (PULONG)p, 24);
    CHECK(!memcmp(a, b, sizeof a) && memcmp(a, gx, sizeof a));
    CHECK(xbox_XcModExp((PULONG)r, (PULONG)seven, (PULONG)five, (PULONG)even, 2) == 1 && r[0] == 807 && !r[1]);    /* not odd */
}

int main(void)
{
    pthread_t th[4];
    int i;
    single("133457799BBCDFF1", "0123456789ABCDEF", "85E813540F0AB405");
    single("0123456789ABCDEF", "4E6F772069732074", "3FA40E8A984D4815");
    single("8001010101010101", "0000000000000000", "95A8D72813DAA94D");
    single("0101010101010101", "8000000000000000", "95F8A5E5DD31D900");
    triple();
    cbc();
    exchange();
    for (i = 0; i < 4; i++) pthread_create(&th[i], NULL, keys, (void *)(size_t)i);
    for (i = 0; i < 4; i++) { void *bad; pthread_join(th[i], &bad); CHECK(bad == NULL); }
    printf("crypto_test: %d passed, %d failed\n", s_pass, s_fail);
    return s_fail != 0;
}
