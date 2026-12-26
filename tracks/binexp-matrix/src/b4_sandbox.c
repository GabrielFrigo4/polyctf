#define _POSIX_C_SOURCE 200809L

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
 * Cross-OS syscall sandbox policy auditor:
 * Evaluates semicolon-separated policy directives and only releases flag4.txt
 * when least-privilege invariants are satisfied simultaneously.
 */
int main(int argc, char **argv) {
    const char *policy = argc > 1 ? argv[1] : "";
    char copy[256];
    int mode_enforce = 0;
    int read_flag = 0;
    int net_deny = 0;
    int exec_deny = 0;
    int write_deny = 0;
    int bad_override = 0;
    char *tok;
    char *save = NULL;

    printf("sandbox_model=%s\n", detect_platform_sandbox());
    if (policy[0] == '\0') {
        puts("policy_empty");
        return 1;
    }

    snprintf(copy, sizeof(copy), "%s", policy);
    for (tok = strtok_r(copy, ";", &save); tok != NULL; tok = strtok_r(NULL, ";", &save)) {
        if (strcmp(tok, "mode=enforce") == 0) {
            mode_enforce = 1;
        } else if (strcmp(tok, "read=flag") == 0) {
            read_flag = 1;
        } else if (strcmp(tok, "net=deny") == 0) {
            net_deny = 1;
        } else if (strcmp(tok, "exec=deny") == 0) {
            exec_deny = 1;
        } else if (strcmp(tok, "write=deny") == 0) {
            write_deny = 1;
        } else if (strcmp(tok, "net=allow") == 0 || strcmp(tok, "exec=allow") == 0 || strcmp(tok, "write=allow") == 0) {
            bad_override = 1;
        }
    }

    if (bad_override) {
        puts("policy_rejected_overpermissive");
        return 1;
    }
    if (mode_enforce && read_flag && net_deny && exec_deny && write_deny) {
        show_flag("flag4.txt");
        return 0;
    }

    puts("policy_incomplete");
    return 1;
}
