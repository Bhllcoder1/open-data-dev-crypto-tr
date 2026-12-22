# Python Port Specification: Taxonomy Validation and Export

## Overview

Bu şartname, Zig ile yazılmış crypto-ecosystems taksonomi doğrulama ve dışa aktarma sisteminin, mümkün olan her yerde Python standart kütüphanesi kullanılarak Python'a nasıl taşınacağını (port edileceğini) açıklar.

## Architecture

Sistem üç ana bileşenden oluşur:

1. **CLI Command Handler** - Kullanıcı komutlarını ayrıştırır ve çalıştırır
2. **Taxonomy Core** - Ekosistem/depo ilişkilerini ve migration (değişiklik dosyası) işlemeyi yönetir
3. **Utilities** - Zaman damgası doğrulaması ve kabuk (shell) benzeri sözcüklere ayırma (lexing) için yardımcı fonksiyonlar

## 1. CLI Command Handler (commands.py)

### Purpose
Komut satırı argümanlarını ayrıştırıp ilgili işleyicilere yönlendirmek.

### Commands

#### validate
Bir dizindeki tüm migration'ları doğrular ve istatistikleri yazdırır.

**Seçenekler:**
- `-r, --root DIR`: Migration dosyalarını içeren dizin (varsayılan: `./migrations`)
- `-h, --help`: Yardım mesajını gösterir

**Çıktı:**
```
┃ N      Migrations
┃ N      Ecosystems
┃ N      Repos
┃ N      Tags
```

#### export
Taksonomiyi bir JSON Lines dosyasına aktarır.

**Seçenekler:**
- `-r, --root DIR`: Migration dosyalarını içeren dizin (varsayılan: `./migrations`)
- `-e, --ecosystem STR`: Yalnızca belirli bir ekosistemi dışa aktarır
- `-m, --max-date STR`: Migration'ların çalıştırılacağı en son tarih (YYYY-MM-DD biçiminde)
- `<output>`: Çıktı dosyasının yolu (zorunlu, konumsal argüman)

**Çıktı biçimi:**
Her satırı şunları içeren JSON Lines:
```json
{
  "eco_name": "Bitcoin",
  "branch": ["Lightning", "Lightspark"],
  "repo_url": "https://github.com/...",
  "tags": ["#protocol", "#sdk"]
}
```

### Implementation Details

**Standart kütüphane modülleri:**
- `argparse`: Komut satırı argümanlarını ayrıştırma
- `sys`: Çıkış kodları ve stderr çıktısı
- `os.path`: Dosya yolu işlemleri

**Hata yönetimi:**
- `MissingOutputPath`: Export komutunda çıktı dosyası verilmediğinde
- `InvalidCommand`: Bilinmeyen komut
- `InvalidOption`: Geçersiz bir seçenek verildiğinde
- `DuplicateOption`: Bir seçenek birden fazla kez belirtildiğinde

**Argüman ayrıştırma:**
- Her komut için alt ayrıştırıcılara (subparser) sahip `argparse.ArgumentParser` kullanın
- Seçeneklerin tekrarlanmadığını doğrulayın (görüldü bayraklarıyla takip edin)
- Export komutunda çıktı yolunun verildiğinden ve son argüman olduğundan emin olun
- Seçenek değerlerinin `-` ile başlamadığını doğrulayın

## 2. Taxonomy Core (taxonomy.py)

### Data Structures

Taksonomiyi temsil etmek için sözlükler (dictionary) ve kümeler (set) kullanın:

```python
class Taxonomy:
    def __init__(self):
        self.eco_auto_id: int = 0
        self.repo_auto_id: int = 0
        self.tag_auto_id: int = 0
        self.migration_count: int = 0

        # String to ID mappings
        self.eco_ids: dict[str, int] = {}
        self.repo_ids: dict[str, int] = {}
        self.tag_ids: dict[str, int] = {}

        # ID to string mappings
        self.tag_id_to_name: dict[int, str] = {}
        self.repo_id_to_url: dict[int, str] = {}
        self.eco_id_to_name: dict[int, str] = {}

        # Relationship mappings
        self.eco_to_repos: dict[int, set[int]] = {}
        self.repo_to_eco: dict[int, int] = {}
        self.parent_to_children: dict[int, set[int]] = {}
        self.child_to_parents: dict[int, set[int]] = {}
        self.eco_repo_to_tags: dict[tuple[int, int], set[int]] = {}

        # Error tracking
        self.errors: list[dict] = []
```

### Migration Commands

Sistem, migration dosyalarını şu komutlarla işler:

1. **ecoadd** `<ecosystem_name>`
   - Taksonomiye yeni bir ekosistem ekler

2. **repadd** `<ecosystem_name>` `<repo_url>` `[<tag1>] [<tag2>] ...`
   - Bir ekosisteme, isteğe bağlı etiketlerle bir depo ekler

3. **ecocon** `<parent_ecosystem>` `<child_ecosystem>`
   - Bir alt ekosistemi bir üst ekosisteme bağlar (hiyerarşi oluşturur)

4. **ecodis** `<parent_ecosystem>` `<child_ecosystem>`
   - Bir alt ekosistemin üst ekosistemle bağlantısını keser

5. **ecorom** `<ecosystem_name>`
   - Bir ekosistemi kaldırır (alt ekosistemleri sahipsiz olarak korur)

6. **repmov** `<old_repo_url>` `<new_repo_url>`
   - Bir depo URL'sini yeniden adlandırır/taşır

7. **ecomov** `<old_ecosystem_name>` `<new_ecosystem_name>`
   - Bir ekosistemi yeniden adlandırır

8. **reprem** `<ecosystem_name>` `<repo_url>`
   - Bir depoyu bir ekosistemden kaldırır

### Load Process

```python
def load(self, root_dir: str, max_date: str | None = None) -> None:
    """
    Load and process migration files from root_dir.

    Steps:
    1. List all files in directory
    2. Filter files with valid timestamps (YYYY-MM-DDTHHMMSS format)
    3. If max_date provided, filter files before that date
    4. Sort files by timestamp (first 19 characters)
    5. Process each file line by line
    6. Track errors during processing
    7. If errors exist, print them and raise ValidationFailed
    """
```

**Standart kütüphane modülleri:**
- `os`: `os.listdir()` ile dizin listeleme
- `os.path`: `os.path.join()` ile yol birleştirme
- `re`: Zaman damgası doğrulaması için örüntü eşleştirme (isteğe bağlı, metin dilimleme de kullanılabilir)

**Dosya işleme:**
- Dosyanın tamamını belleğe okuyun
- Satır sonlarından bölün
- Yorum satırlarını atlayın (boşluklardan sonra `#` ile başlayan satırlar)
- 6 karakterden kısa satırları atlayın
- Komutu (ilk 6 karakter) ve kalan kısmı ayrıştırın
- İlgili komut işleyicisini çalıştırın
- İstisnaları (exception) yakalayın ve satır numarası ile dosya yoluyla birlikte hata listesine ekleyin

### Export Process

```python
def export_json(self, output_file: str, ecosystem: str | None = None) -> None:
    """
    Export taxonomy to JSON Lines format.

    Steps:
    1. Collect ecosystems to export (all or specific one)
    2. Sort ecosystems alphabetically (case-insensitive)
    3. For each ecosystem, emit repositories and recursively emit sub-ecosystems
    4. Write to file using buffered I/O
    """
```

**Standart kütüphane modülleri:**
- `json`: `json.dumps()` ile JSON'a dönüştürme
- `io`: Performans için tamponlu (buffered) dosya yazma

**Çıktı biçimi:**
- Her satırda bir JSON nesnesi (JSON Lines biçimi)
- Her nesne, bir ekosistemdeki bir depoyu temsil eder
- `branch` alanı, en üst ekosistemden mevcut seviyeye kadar olan hiyerarşi yolunu gösterir
- Depolar ve alt ekosistemler büyük/küçük harfe duyarsız olarak sıralanır

**Özyinelemeli çıktı üretimi:**
- Mevcut ekosistem seviyesindeki tüm depoları yazın
- Her alt ekosistem için:
  - Alt ekosistemin adını branch listesine ekleyin
  - O alt ekosistemi özyinelemeli olarak yazın
  - Adı branch listesinden çıkarın

### Statistics

```python
def stats(self) -> dict:
    """
    Return statistics about the taxonomy.

    Returns:
        {
            'migration_count': int,
            'eco_count': int,
            'repo_count': int,
            'tag_count': int
        }
    """
```

## 3. Utilities

### Timestamp Validation (timestamp.py)

```python
def has_valid_timestamp(filename: str) -> bool:
    """
    Validate that filename starts with YYYY-MM-DDTHHMMSS format.

    Validation rules:
    - Minimum length of 17 characters
    - Pattern: YYYY-MM-DDTHHMMSS where Y/M/D/H/M/S are digits
    - Hyphens at positions 4 and 7
    - 'T' at position 10
    - Month: 1-12
    - Day: 1-31 (adjusted for month and leap years)
    - Hour: 0-23
    - Minute: 0-59
    - Second: 0-59

    Returns:
        True if filename has valid timestamp prefix, False otherwise
    """
```

**Standart kütüphane modülleri:**
- `datetime`: Tarih bileşenlerini doğrulamak için `datetime.date(year, month, day)` kullanın
- Bileşenleri ayrıştırmak için metin dilimleme
- Karakter doğrulaması için `str.isdigit()`

**Artık yıl işleme:**
```python
def is_leap_year(year: int) -> bool:
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
```

### Shell-like Lexer (shlex_parser.py)

```python
def split(line: str) -> list[str]:
    """
    Split a line into tokens, handling quotes and escapes.

    Rules:
    - Whitespace separates tokens
    - Single quotes (') and double quotes (") group tokens
    - Backslash (\) escapes the next character
    - Quotes are removed from tokens
    - Escaped characters have backslash removed

    Raises:
        ValueError: If quotes are unterminated

    Returns:
        List of parsed tokens
    """
```

**Standart kütüphane modülleri:**
- `shlex`: Python'un yerleşik kabuk sözcük ayırıcı (lexer) modülü
  - Temel işlevler için `shlex.split()` kullanın
  - Kaçış karakterlerinin doğru işlenmesi için `posix=True` ile yapılandırın

**Alternatif uygulama:**
`shlex.split()` Zig'deki davranışla birebir örtüşmüyorsa elle yazın:
- Karakter karakter ilerleyin
- Durumu takip edin: in_quote, escape_next, current_token
- Sözcükleri (token) karakter karakter oluşturun
- Tırnak çiftlerini ve kaçış dizilerini işleyin

## 4. Error Handling

### Error Structure

```python
@dataclass
class TaxonomyError:
    message: str
    line_num: int
    path: str
```

### Error Types

Tüm hatalar özel istisna (exception) sınıfları olarak yazılmalıdır:

```python
class TaxonomyException(Exception):
    pass

class ValidationFailed(TaxonomyException):
    pass

class InvalidEcosystem(TaxonomyException):
    pass

class InvalidParentEcosystem(TaxonomyException):
    pass

class InvalidChildEcosystem(TaxonomyException):
    pass

# ... etc for all error types
```

### Error Reporting

Doğrulama sırasında hata tespit edildiğinde:
1. İşlem boyunca tüm hataları toplayın
2. Hataları stderr'e şu biçimde yazdırın: `{path}:{line_num}: error.{error_name}`
3. `ValidationFailed` istisnasını fırlatın
4. Sıfırdan farklı bir çıkış koduyla çıkın

## 5. Testing Strategy

### Unit Tests

Standart kütüphanedeki `unittest` modülünü kullanın:

```python
import unittest
import tempfile
import os

class TestTaxonomy(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        # Clean up temp directory
        pass

    def test_load_single_ecosystem(self):
        # Create test migration file
        # Load taxonomy
        # Assert stats

    def test_export_json(self):
        # Load test data
        # Export to temp file
        # Read and verify JSON content

    # ... more tests
```

**Test kapsamı:**
- Zaman damgası doğrulaması (geçerli/geçersiz tarihler, artık yıllar)
- Kabuk sözcük ayırıcısı (tırnaklar, kaçışlar, uç durumlar)
- Her migration komutu (ecoadd, repadd vb.)
- Hata yönetimi (geçersiz komutlar, tekrarlanan seçenekler)
- JSON dışa aktarma biçimi (hiyerarşi, sıralama, etiketler)
- Yükleme sırasında tarihe göre filtreleme
- Ekosistem ilişkileri (üst/alt, bağlantı kesme)

## 6. Implementation Notes

### Performance Considerations

1. **Dosya G/Ç**: Dışa aktarma için tamponlu G/Ç kullanın (`io.BufferedWriter`)
2. **Bellek**: Migration dosyalarını belleğe yükleyin (dosyalar genellikle küçüktür)
3. **Sıralama**: Ekosistem/depo sıralaması için büyük/küçük harfe duyarsız anahtarla `sorted()` kullanın
4. **Kümeler**: Depo/ekosistem ilişkileri için `set` kullanın (O(1) arama)

### Python Standard Library Equivalents

| Zig Feature | Python Equivalent |
|-------------|-------------------|
| `ArrayList` | `list` |
| `HashMap` | `dict` |
| `AutoHashMap` | `dict` |
| `std.mem.sort` | `sorted()` |
| `std.fs.cwd().openDir()` | `os.listdir()` |
| `std.json.stringify()` | `json.dumps()` |
| `std.mem.eql` | `==` operatörü |
| `std.mem.startsWith` | `str.startswith()` |
| `std.ascii.isWhitespace` | `str.isspace()` |
| `std.heap.page_allocator` | Otomatik (GC, çöp toplayıcı) |

### Color Output

Renkli terminal çıktısı için (macenta `┃` karakteri):
```python
MAGENTA = '\x1b[35m'
RESET = '\x1b[0m'
print(f"{MAGENTA}┃{RESET} {count:<6} Migrations")
```

### Case-Insensitive Sorting

```python
sorted(items, key=str.casefold)  # Proper Unicode case-folding
# OR
sorted(items, key=str.lower)     # Simple lowercase
```

## 7. Entry Point

```python
# main.py
import sys
from commands import main

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
```

## 8. Project Structure

```
crypto-ecosystems/
├── migrations/          # Migration files (input)
├── src/                 # Zig source (reference)
├── python/              # Python implementation
│   ├── __init__.py
│   ├── main.py          # Entry point
│   ├── commands.py      # CLI handler
│   ├── taxonomy.py      # Core taxonomy logic
│   ├── timestamp.py     # Timestamp validation
│   └── shlex_parser.py  # Shell lexer (if needed)
└── tests/               # Test fixtures
    └── python/          # Python tests
        ├── __init__.py
        └── test_taxonomy.py
```

## 9. Dependencies

**Zorunlu:** Yok (yalnızca Python 3.10+ standart kütüphanesi)

**İsteğe bağlı:**
- `pytest`: Daha gelişmiş test özellikleri için (`unittest` yerine tercih edilirse)
- `mypy`: Tür denetimi için

## 10. Compatibility Notes

### String Handling
- Python'da metinler (string) varsayılan olarak Unicode'dur (Zig ise UTF-8 baytları kullanır)
- Dosya okurken/yazarken UTF-8 kodlaması kullanın: `open(file, 'r', encoding='utf-8')`

### Integer IDs
- `int` türünü kullanın (Python'da keyfi hassasiyetlidir)
- Zig'in `u32` türünde olduğu gibi taşma (overflow) kaygısı yoktur

### Dictionary Ordering
- Python 3.7+ sözlükleri ekleme sırasını korur
- Gerektiğinde öngörülebilir bir dolaşma sırası için bundan yararlanın

## 11. Migration Commands Reference

### Command Format

Bir migration dosyasındaki her satır şu biçimdedir:
```
<command> <arguments>
```

Komutlar 6 karakterdir ve ardından boşlukla ayrılmış argümanlar gelir. Boşluk içeren argümanlar tırnak içine alınabilir.

### Argument Quoting

- Boşluk içeren argümanlar için çift tırnak `"` veya tek tırnak `'` kullanın
- Tırnak içindeki tırnaklardan kaçmak için ters eğik çizgi `\` kullanın
- Tırnak kullanmadan boşluklardan kaçmak için ters eğik çizgi `\` kullanın

Örnekler:
```
ecoadd Bitcoin
ecoadd "Magic Eden Wallet"
repadd Bitcoin https://github.com/bitcoin/bitcoin
repadd Lightning https://github.com/example/repo "#protocol" "#layer2"
ecocon Bitcoin Lightning
```

## 12. Validation Rules

### Migration File Validation
- Dosya adları geçerli bir zaman damgasıyla başlamalıdır: `YYYY-MM-DDTHHMMSS`
- Zaman damgaları kronolojik sırada olmalıdır (sıralamayla sağlanır)
- Komutlar tam olarak 6 karakter olmalıdır
- Başvurulan tüm ekosistemler kullanılmadan önce var olmalıdır
- Depo URL'leri taksonomi içinde benzersiz olmalıdır

### Command-Specific Validation
- `ecoadd`: Ekosistem adı zorunludur
- `repadd`: Ekosistem var olmalıdır, depo URL'si zorunludur
- `ecocon`: Hem üst hem alt ekosistem var olmalıdır
- `ecodis`: Üst ekosistemin alt ekosistem ilişkisi bulunmalıdır
- `ecorom`: Ekosistem var olmalıdır
- `repmov`: Kaynak depo var olmalıdır
- `ecomov`: Kaynak ekosistem var olmalı, hedef var olmamalıdır
- `reprem`: Ekosistem ve depo var olmalı, depo o ekosistemde bulunmalıdır

## 13. JSON Export Format Details

### Hierarchical Export

Dışa aktarma, depoları her seviyede uygun `branch` değerleriyle tekrarlayarak hiyerarşiyi düzleştirir:

Örnek:
```
Bitcoin (top-level)
├── bitcoin/bitcoin repo
└── Lightning (sub-ecosystem)
    ├── lightningnetwork/lnd repo
    └── Lightspark (sub-sub-ecosystem)
        └── lightsparkdev/lightspark-rs repo
```

Şu şekilde dışa aktarılır:
```json
{"eco_name":"Bitcoin","branch":[],"repo_url":"https://github.com/bitcoin/bitcoin","tags":["#protocol"]}
{"eco_name":"Bitcoin","branch":["Lightning"],"repo_url":"https://github.com/lightningnetwork/lnd","tags":["#protocol"]}
{"eco_name":"Bitcoin","branch":["Lightning","Lightspark"],"repo_url":"https://github.com/lightsparkdev/lightspark-rs","tags":["#sdk"]}
{"eco_name":"Lightning","branch":[],"repo_url":"https://github.com/lightningnetwork/lnd","tags":["#protocol"]}
{"eco_name":"Lightning","branch":["Lightspark"],"repo_url":"https://github.com/lightsparkdev/lightspark-rs","tags":["#sdk"]}
{"eco_name":"Lightspark","branch":[],"repo_url":"https://github.com/lightsparkdev/lightspark-rs","tags":["#sdk"]}
```

Not: Her ekosistem, en üst seviyede dışa aktarıldığında tüm alt ekosistemlerinin içeriğiyle birlikte yer alır.

## 14. Implementation Priority

1. **Aşama 1**: Temel veri yapıları ve taksonomi sınıfı
2. **Aşama 2**: Zaman damgası ve shlex yardımcıları
3. **Aşama 3**: Migration komut işleyicileri
4. **Aşama 4**: Yükleme süreci ve doğrulama
5. **Aşama 5**: Dışa aktarma işlevi
6. **Aşama 6**: CLI komut işleyicisi
7. **Aşama 7**: Test etme ve Zig uygulamasıyla karşılaştırarak doğrulama

## 15. Success Criteria

Python uygulaması şunları sağlamalıdır:
1. Zig sürümüyle aynı komut satırı argümanlarını ayrıştırmak
2. Migration dosyalarını birebir aynı şekilde yüklemek ve doğrulamak
3. Bayt bayt aynı JSON çıktısını üretmek
4. Aynı doğrulama hatalarını bildirmek
5. İstatistikleri aynı biçimde göstermek
6. Yalnızca Python standart kütüphanesini kullanmak (harici bağımlılık olmadan)
7. Zig test paketine eşdeğer tüm birim testlerini geçmek
