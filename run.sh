#!/bin/bash

NEWLINE=$'\n'

print_usage() {
    echo "crypto-ecosystems 2.0"
    echo "Kripto açık kaynak depolarının taksonomisi${NEWLINE}"
    echo "KULLANIM:${NEWLINE}    $0 <command> [arguments...]${NEWLINE}"
    echo "ALT KOMUTLAR:"
    echo "    validate                   taksonomiyi migrations verileriyle doğrular"
    echo "    export <output_file>       taksonomiyi bir json dosyasına aktarır"
    echo "    test                       birim testlerini çalıştırır"
    exit 1
}

if [ $# -eq 0 ]; then
    print_usage
fi

# Check for uv
check_uv() {
    if ! command -v uv &> /dev/null; then
        echo "Hata: uv bu sistemde kurulu değil."
        echo ""
        echo "uv kurmak için şunu çalıştırın:"
        echo "    curl -LsSf https://astral.sh/uv/install.sh | sh"
        echo ""
        echo "Daha fazla bilgi için:"
        echo "    https://docs.astral.sh/uv/getting-started/installation/"
        echo ""
        exit 1
    fi
}

check_uv

run_cmd() {
    if [ -n "$VIRTUAL_ENV" ]; then
        "$@"
    else
        uv run "$@"
    fi
}

validate() {
    run_cmd open-dev-data validate "${@}"
}

export_taxonomy() {
    run_cmd open-dev-data export "${@}"
}

test() {
    run_cmd pytest
}

help() {
    run_cmd open-dev-data help
}

# Main script logic
case "$1" in
    "validate")
        shift
        validate "$@"
        ;;
    "export")
        shift
        export_taxonomy "$@"
        ;;
    "test")
        test
        ;;
    "help")
        help
        ;;
    *)
        echo "Bilinmeyen komut: $1"
        exit 1
esac
