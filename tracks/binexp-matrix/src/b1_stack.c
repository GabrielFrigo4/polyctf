#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct auth_frame {
    char ticket[32];
    int privilege;
};

static void show_flag(const char *name) {
    const char *dir = getenv("POLYCTF_FLAG_DIR");
    char path[256];
    char buf[128];
    FILE *fp;

    if (!dir || dir[0] == '\0') {
        dir = "/var/lib/polyctf";
    }
    if (snprintf(path, sizeof(path), "%s/%s", dir, name) >= (int)sizeof(path)) {
        return;
    }
    fp = fopen(path, "r");
    if (!fp) {
        puts("FLAG_NOT_PROVISIONED");
        return;
    }
    if (fgets(buf, sizeof(buf), fp)) {
        fputs(buf, stdout);
    }
    fclose(fp);
}

/*
 * Educational intra-struct stack-frame bounds bug:
 * The length guard checks sizeof(frame) instead of sizeof(frame.ticket),
 * allowing a crafted ticket of 33..36 bytes to overwrite the adjacent
 * privilege field without smashing the return address or stack canary.
 */
int main(int argc, char **argv) {
    const char *input = argc > 1 ? argv[1] : "";
    struct auth_frame frame;
    size_t n = strlen(input);

    memset(&frame, 0, sizeof(frame));
    if (n > sizeof(frame)) {
        puts("input_rejected_too_long");
        return 1;
    }
    if (n == 0) {
        puts("empty_ticket");
        return 1;
    }

    /* Intentional bounds flaw: uses sizeof(frame) rather than sizeof(frame.ticket). */
    memcpy(frame.ticket, input, n);

    if (frame.privilege != 0) {
        printf("granted: privilege=%d\n", frame.privilege);
        show_flag("flag1.txt");
        return 0;
    }

    printf("denied: privilege=%d\n", frame.privilege);
    return 1;
}
