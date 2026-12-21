#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int has_format_specifier(const char *s) {
    return strchr(s, '%') != NULL;
}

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
    const char *msg = argc > 1 ? argv[1] : "";
    if (has_format_specifier(msg)) {
        puts("format_specifier_rejected");
        return 1;
    }
    printf("echo: %s\n", msg);
    if (strcmp(msg, "meridian-b3") == 0) {
        show_flag("flag3.txt");
        return 0;
    }
    return 1;
}
