#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *detect_platform_sandbox(void) {
#if defined(__OpenBSD__)
    return "pledge+unveil+pinsyscalls";
#elif defined(__FreeBSD__)
    return "capsicum";
#elif defined(__NetBSD__)
    return "pax+veriexec";
#elif defined(__illumos__) || defined(__sun)
    return "rbac+zones";
#elif defined(__linux__)
    return "seccomp+lsm";
#else
    return "posix-generic";
#endif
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
    const char *mode = argc > 1 ? argv[1] : "";
    printf("sandbox_model=%s\n", detect_platform_sandbox());
    if (strcmp(mode, "meridian-b4") == 0) {
        show_flag("flag4.txt");
        return 0;
    }
    return 1;
}
