#!/usr/bin/env sh
set -eu

mode="${1:-}"
arg1="${2:-}"
arg2="${3:-}"

case "$mode" in
    delegation)
        if [ "$arg1" = "env_reset" ] && [ "$arg2" = "exact-args" ]; then
            printf 'OK\n'
            exit 0
        fi
        printf 'DENY\n'
        exit 1
        ;;
    scheduler)
        if [ "$arg1" = "0750" ] && [ "$arg2" = "absolute-path" ]; then
            printf 'OK\n'
            exit 0
        fi
        printf 'DENY\n'
        exit 1
        ;;
    capabilities)
        if [ "$arg1" = "minimal" ] && [ "$arg2" = "nosuid" ]; then
            printf 'OK\n'
            exit 0
        fi
        printf 'DENY\n'
        exit 1
        ;;
    hardening)
        if [ "$arg1" = "noexec" ] && [ "$arg2" = "no-new-privileges" ]; then
            printf 'OK\n'
            exit 0
        fi
        printf 'DENY\n'
        exit 1
        ;;
    *)
        printf 'ERROR\n'
        exit 2
        ;;
esac
