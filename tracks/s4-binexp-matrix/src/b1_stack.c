#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int check_token(const char *input) {
    char frame[32];
    size_t n = strlen(input);
    if (n >= sizeof(frame)) {
        return -1;
    }
    memcpy(frame, input, n + 1);
    return strcmp(frame, "meridian-b1") == 0 ? 1 : 0;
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
    const char *input = argc > 1 ? argv[1] : "";
    int rc = check_token(input);
    if (rc < 0) {
        puts("input_exceeds_stack_frame");
        return 1;
    }
    if (rc == 1) {
        show_flag("flag1.txt");
        return 0;
    }
    puts("token_mismatch");
    return 1;
}
