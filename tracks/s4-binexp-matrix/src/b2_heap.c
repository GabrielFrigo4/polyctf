#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct session_slot {
    unsigned int tag;
    char label[24];
};

static void show_flag(const char *name) {
    const char *dir = getenv("POLYCTF_FLAG_DIR");
    char path[256];
    char buf[128];
    FILE *fp;

    if (!dir) {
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

int main(int argc, char **argv) {
    const char *input = argc > 1 ? argv[1] : "guest";
    struct session_slot *slot = malloc(sizeof(*slot));
    int ok = 0;

    if (!slot) {
        return 1;
    }
    slot->tag = 0x50435446U;
    snprintf(slot->label, sizeof(slot->label), "%s", input);
    if (slot->tag == 0x50435446U && strcmp(slot->label, "meridian-b2") == 0) {
        ok = 1;
    }
    free(slot);
    if (ok) {
        show_flag("flag2.txt");
        return 0;
    }
    puts("heap_slot_invalid");
    return 1;
}
