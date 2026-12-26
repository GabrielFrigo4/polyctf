#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct session_slot {
    unsigned int magic;
    unsigned int role;
    char label[24];
};

static const unsigned int SLOT_MAGIC = 0x50435446U;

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
 * Educational heap slot-lifecycle lab:
 * Models a stale reference after slot release followed by same-class reuse.
 * Operations are passed as a comma-separated sequence in argv[1]:
 *   alloc_guest   -> allocates a guest slot (role=0) and keeps active_ref
 *   free_guest    -> marks guest slot free WITHOUT clearing active_ref
 *   reuse:<text>  -> reclaims the freed slot and writes <text> from offset 0
 *   check         -> evaluates active_ref->role and active_ref->magic
 */
int main(int argc, char **argv) {
    const char *script = argc > 1 ? argv[1] : "";
    char copy[256];
    struct session_slot *pool = calloc(1, sizeof(*pool));
    struct session_slot *active_ref = NULL;
    int freed = 0;
    char *tok;
    char *save = NULL;

    if (!pool) {
        return 1;
    }
    if (script[0] == '\0') {
        puts("missing_ops");
        free(pool);
        return 1;
    }

    snprintf(copy, sizeof(copy), "%s", script);
    for (tok = strtok_r(copy, ",", &save); tok != NULL; tok = strtok_r(NULL, ",", &save)) {
        if (strcmp(tok, "alloc_guest") == 0) {
            pool->magic = SLOT_MAGIC;
            pool->role = 0U;
            snprintf(pool->label, sizeof(pool->label), "%s", "guest");
            active_ref = pool;
            freed = 0;
        } else if (strcmp(tok, "free_guest") == 0) {
            if (active_ref != NULL) {
                /* Stale pointer bug: active_ref is not cleared on free. */
                freed = 1;
            }
        } else if (strncmp(tok, "reuse:", 6) == 0) {
            const char *payload = tok + 6;
            if (!freed) {
                puts("reuse_denied_slot_in_use");
                free(pool);
                return 1;
            }
            memset(pool, 0, sizeof(*pool));
            if (strncmp(payload, "ADMIN", 5) == 0) {
                pool->magic = SLOT_MAGIC;
                pool->role = 1U;
                snprintf(pool->label, sizeof(pool->label), "%s", payload + 5);
            } else {
                pool->magic = SLOT_MAGIC;
                pool->role = 0U;
                snprintf(pool->label, sizeof(pool->label), "%s", payload);
            }
            freed = 0;
        } else if (strcmp(tok, "check") == 0) {
            if (active_ref != NULL && active_ref->magic == SLOT_MAGIC && active_ref->role == 1U) {
                printf("slot_role=%u label=%s\n", active_ref->role, active_ref->label);
                show_flag("flag2.txt");
                free(pool);
                return 0;
            }
            printf("slot_denied role=%u\n", active_ref ? active_ref->role : 0U);
            free(pool);
            return 1;
        } else {
            printf("unknown_op=%s\n", tok);
            free(pool);
            return 1;
        }
    }

    puts("no_check_op");
    free(pool);
    return 1;
}
