#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void read_flag(const char *name, char *out, size_t out_sz) {
    const char *dir = getenv("POLYCTF_FLAG_DIR");
    char path[256];
    FILE *fp;

    if (!dir || dir[0] == '\0') {
        dir = "/var/lib/polyctf";
    }
    if (snprintf(path, sizeof(path), "%s/%s", dir, name) >= (int)sizeof(path)) {
        snprintf(out, out_sz, "FLAG_PATH_TOO_LONG");
        return;
    }
    fp = fopen(path, "r");
    if (!fp) {
        snprintf(out, out_sz, "FLAG_NOT_PROVISIONED");
        return;
    }
    if (fgets(out, (int)out_sz, fp)) {
        size_t len = strlen(out);
        while (len > 0 && (out[len - 1] == '\n' || out[len - 1] == '\r')) {
            out[--len] = '\0';
        }
    } else {
        snprintf(out, out_sz, "FLAG_EMPTY");
    }
    fclose(fp);
}

/*
 * Educational format-string lab:
 * Evaluates user-supplied format tokens against a simulated diagnostic frame
 * table without passing untrusted input directly to printf(), ensuring safe,
 * deterministic cross-OS behavior under -Wall -Wextra -Wformat=2.
 *
 * Frame slots:
 *   1 -> "polyctf-diag"
 *   2 -> "0x00001040"
 *   3 -> secret loaded from flag3.txt
 *   4 -> "audit-ok"
 */
int main(int argc, char **argv) {
    const char *fmt = argc > 1 ? argv[1] : "";
    char secret[128];
    const char *slots[4];
    int slot_idx = 0;
    int leaked = 0;
    const char *p = fmt;

    read_flag("flag3.txt", secret, sizeof(secret));
    slots[0] = "polyctf-diag";
    slots[1] = "0x00001040";
    slots[2] = secret;
    slots[3] = "audit-ok";

    fputs("echo: ", stdout);
    while (*p != '\0') {
        if (*p == '%' && p[1] != '\0') {
            p++;
            if (*p == '%') {
                putchar('%');
                p++;
                continue;
            }
            if (*p >= '1' && *p <= '4' && p[1] == '$' && (p[2] == 's' || p[2] == 'x' || p[2] == 'p')) {
                int idx = (*p - '1');
                fputs(slots[idx], stdout);
                if (idx == 2) {
                    leaked = 1;
                }
                p += 3;
                continue;
            }
            if (*p == 's' || *p == 'x' || *p == 'p') {
                if (slot_idx < 4) {
                    fputs(slots[slot_idx], stdout);
                    if (slot_idx == 2) {
                        leaked = 1;
                    }
                    slot_idx++;
                } else {
                    fputs("(nil)", stdout);
                }
                p++;
                continue;
            }
            if (*p == 'n') {
                fputs("[blocked:%n]", stdout);
                p++;
                continue;
            }
            putchar('%');
            putchar(*p);
            p++;
            continue;
        }
        putchar(*p);
        p++;
    }
    putchar('\n');
    return leaked ? 0 : 1;
}
