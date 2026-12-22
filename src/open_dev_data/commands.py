"""Command-line interface handler for crypto-ecosystems taxonomy."""

import argparse
import os
import sys
from pathlib import Path

from . import taxonomy
from .download import cmd_download
from .duckify import cmd_duckify
from .tui import cmd_tui


def default_migrations_path() -> str:
    """Get the default migrations directory path."""
    return os.path.realpath("migrations")


def print_usage() -> None:
    """Print usage information."""
    print("""Kullanım: ce [-h | --help] <komut> [<argümanlar>]

Komutlar:
  validate                 Tüm migration'ları doğrular
      -r, --root DIR       Migration dosyalarını içeren dizin (varsayılan ./migrations)

  export                   Taksonomiyi bir json dosyasına aktarır
      -r, --root DIR       Migration dosyalarını içeren dizin (varsayılan ./migrations)
      -e, --ecosystem STR  Yalnızca tek bir ekosistemi aktarmak istiyorsanız adı
      -m, --max-date STR   Migration'ların çalıştırılacağı en son tarih.
                           Bu parametreyle taksonominin geçmiş bir tarihteki durumu aktarılabilir.
      <çıktı>              Çıktı dosyası

  download                 Manifestteki parquet dosyalarını indirir
      -o, --output DIR     İndirilen dosyaların yazılacağı dizin (zorunlu)
      -w, --workers NUM    Eşzamanlı indirme sayısı (varsayılan: 4)
      --retry NUM          Dosya başına yeniden deneme sayısı (varsayılan: 5)
      --dry-run            İndirmeden önizleme yapar
      --resume             Zaten mevcut olan dosyaları atlar
      --force              Mevcut dosyaların üzerine yazar

  duckify                  Parquet dosyalarını DuckDB veritabanına aktarır
      -i, --input DIR      Parquet dosyalarını içeren girdi dizini (zorunlu)
      -o, --output FILE    Çıktı DuckDB veritabanı dosyasının yolu (zorunlu)
      --table-prefix STR   Tüm tablo adlarına eklenecek ön ek
      --overwrite          Veritabanı mevcutsa üzerine yazar
      --show-schema        Oluşturduktan sonra tablo şemalarını yazdırır

  tui                      Open Dev Data'yı incelemek için etkileşimli bir SQL arayüzü açar
      --lite               Hafif bir inceleme için yalnızca temel dosyaları indirir
      --refresh            Önbellekteki dosyaları yeniden indirmeye zorlar
      --clear-cache        Önbelleği temizleyip çıkar (TUI açılmaz)
      --db FILE            Doğrudan açılacak mevcut bir DuckDB dosyasının yolu

  help                     Bu yardım mesajını gösterir
  version                  Program sürümünü gösterir
""")


def print_version() -> None:
    """Print version information."""
    print("2.0")


def cmd_validate(args: argparse.Namespace) -> None:
    """Execute the validate command."""
    root = args.root if args.root else default_migrations_path()

    tax = taxonomy.Taxonomy()
    try:
        tax.load(root, None)
    except taxonomy.ValidationFailed:
        sys.exit(1)

    stats = tax.stats()

    # Print statistics with colored output
    magenta = "\x1b[35m"
    reset = "\x1b[0m"

    print(f"{magenta}┃{reset} {stats.migration_count:<6} Migration")
    print(f"{magenta}┃{reset} {stats.eco_count:<6} Ekosistem")
    print(f"{magenta}┃{reset} {stats.repo_count:<6} Depo")
    print(f"{magenta}┃{reset} {stats.tag_count:<6} Etiket")


def cmd_export(args: argparse.Namespace) -> None:
    """Execute the export command."""
    if not args.output:
        print("Lütfen dışa aktarma için bir çıktı yolu belirtin\n", file=sys.stderr)
        print_usage()
        sys.exit(1)

    root = args.root if args.root else default_migrations_path()

    tax = taxonomy.Taxonomy()
    try:
        tax.load(root, args.max_date)
    except taxonomy.ValidationFailed:
        sys.exit(1)

    try:
        tax.export_json(args.output, args.ecosystem)
    except taxonomy.InvalidEcosystem as e:
        print(f"Hata: {e}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    """Main entry point for the CLI."""
    # Turkish letters are missing from some Windows console code pages
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Crypto Ecosystems Taksonomi Aracı", add_help=False
    )

    # Add global help
    parser.add_argument("-h", "--help", action="store_true", help="Yardım mesajını göster")

    # Add subparsers for commands
    subparsers = parser.add_subparsers(dest="command", help="Kullanılabilir komutlar")

    # Validate command
    validate_parser = subparsers.add_parser("validate", add_help=False)
    validate_parser.add_argument(
        "-h", "--help", action="store_true", help="validate için yardımı göster"
    )
    validate_parser.add_argument(
        "-r", "--root", type=str, help="Migration'ları içeren dizin"
    )

    # Export command
    export_parser = subparsers.add_parser("export", add_help=False)
    export_parser.add_argument(
        "-h", "--help", action="store_true", help="export için yardımı göster"
    )
    export_parser.add_argument(
        "-r", "--root", type=str, help="Migration'ları içeren dizin"
    )
    export_parser.add_argument(
        "-e", "--ecosystem", type=str, help="Yalnızca bu ekosistemi aktar"
    )
    export_parser.add_argument(
        "-m",
        "--max-date",
        type=str,
        dest="max_date",
        help="Migration'lar için en son tarih",
    )
    export_parser.add_argument("output", nargs="?", help="Çıktı dosyasının yolu")

    # Help command
    subparsers.add_parser("help", add_help=False)

    # Version command
    subparsers.add_parser("version", add_help=False)

    # Download command
    download_parser = subparsers.add_parser("download", add_help=False)
    download_parser.add_argument(
        "-h", "--help", action="store_true", help="download için yardımı göster"
    )
    download_parser.add_argument(
        "-o",
        "--output",
        type=str,
        required=False,
        help="İndirilen dosyalar için çıktı dizini",
    )
    download_parser.add_argument(
        "-w",
        "--workers",
        type=int,
        default=4,
        help="Eşzamanlı indirme sayısı (varsayılan: 4)",
    )
    download_parser.add_argument(
        "--retry",
        type=int,
        default=5,
        help="Dosya başına yeniden deneme sayısı (varsayılan: 5)",
    )
    download_parser.add_argument(
        "--dry-run", action="store_true", help="İndirmeden önizleme yap"
    )
    download_parser.add_argument(
        "--resume", action="store_true", help="Zaten mevcut olan dosyaları atla"
    )
    download_parser.add_argument(
        "--force", action="store_true", help="Mevcut dosyaların üzerine yaz"
    )

    # Duckify command
    duckify_parser = subparsers.add_parser("duckify", add_help=False)
    duckify_parser.add_argument(
        "-h", "--help", action="store_true", help="duckify için yardımı göster"
    )
    duckify_parser.add_argument(
        "-i",
        "--input-dir",
        type=str,
        required=False,
        dest="input_dir",
        help="Parquet dosyalarını içeren girdi dizini",
    )
    duckify_parser.add_argument(
        "-o",
        "--output",
        type=str,
        required=False,
        help="Çıktı DuckDB veritabanı dosyasının yolu",
    )
    duckify_parser.add_argument(
        "--table-prefix", type=str, default="", help="Tüm tablo adlarına eklenecek ön ek"
    )
    duckify_parser.add_argument(
        "--overwrite", action="store_true", help="Veritabanı mevcutsa üzerine yaz"
    )
    duckify_parser.add_argument(
        "--show-schema", action="store_true", help="Oluşturduktan sonra tablo şemalarını yazdır"
    )

    # TUI command
    tui_parser = subparsers.add_parser("tui", add_help=False)
    tui_parser.add_argument(
        "-h", "--help", action="store_true", help="tui için yardımı göster"
    )
    tui_parser.add_argument(
        "--lite",
        action="store_true",
        help="Hafif bir inceleme için yalnızca temel dosyaları indir",
    )
    tui_parser.add_argument(
        "--refresh", action="store_true", help="Önbellekteki dosyaları yeniden indirmeye zorla"
    )
    tui_parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Önbelleği temizleyip çık (TUI açılmaz)",
    )
    tui_parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Doğrudan açılacak mevcut bir DuckDB dosyasının yolu",
    )

    # Parse arguments
    if len(sys.argv) < 2:
        print_usage()
        return

    args = parser.parse_args()

    # Handle global help
    if args.help or args.command == "help":
        print_usage()
        return

    # Handle version
    if args.command == "version":
        print_version()
        return

    # Handle command-specific help
    if hasattr(args, "help") and args.help:
        print_usage()
        return

    # Execute commands
    if args.command == "validate":
        cmd_validate(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "download":
        cmd_download(args)
    elif args.command == "duckify":
        cmd_duckify(args)
    elif args.command == "tui":
        cmd_tui(args)
    else:
        print_usage()
