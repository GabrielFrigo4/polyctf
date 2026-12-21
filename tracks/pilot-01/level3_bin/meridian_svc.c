#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *detect_os_profile(void) {
#if defined(__OpenBSD__)
    return "openbsd (W^X, KARL, RETGUARD, mimmutable, pinsyscalls)";
#elif defined(__FreeBSD__)
    return "freebsd (jemalloc, ASLR)";
#elif defined(__linux__)
    return "linux (glibc, PIE/ASLR)";
#else
    return "posix-generic";
#endif
}

static uint32_t token_checksum(const char *text) {
    uint32_t acc = 0x504F4C59u;
    size_t i = 0;
    for (i = 0; text[i] != '\0'; ++i) {
        acc = (acc * 33u) ^ (uint8_t)text[i];
    }
    return acc;
}

static void print_flag(void) {
    const char *dir = getenv("POLYCTF_FLAG_DIR");
    char path[256];
    char buf[128];
    FILE *fp = NULL;

    if (dir == NULL || dir[0] == '\0') {
        dir = "/var/lib/polyctf";
    }
    snprintf(path, sizeof(path), "%s/flag3.txt", dir);
    fp = fopen(path, "r");
    if (fp == NULL) {
        puts("FLAG_NOT_PROVISIONED");
        return;
    }
    if (fgets(buf, sizeof(buf), fp) != NULL) {
        printf("%s", buf);
    }
    fclose(fp);
}

int main(int argc, char **argv) {
    const uint32_t expected = token_checksum("MERIDIAN-AUDIT-2026");
    if (argc >= 2 && strcmp(argv[1], "--profile") == 0) {
        printf("profile=%s\n", detect_os_profile());
        return 0;
    }
    if (argc < 2) {
        fprintf(stderr, "Usage: %s [--profile | <audit-token>]\n", argv[0]);
        return 1;
    }
    if (token_checksum(argv[1]) == expected) {
        print_flag();
        return 0;
    }
    puts("INVALID_TOKEN");
    return 1;
}
