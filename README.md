<h3 align="center">
<img width="442" height="143" alt="open_dev_data" src="https://github.com/user-attachments/assets/a0f386d3-eee5-4125-853b-59c50730e917" />
</h3>

# Open Data Dev Crypto TR

**Türkçe sürümü hazırlayan:** [Bhllcoder1](https://github.com/Bhllcoder1). Çeviride Claude'dan yararlanıldı.

> Unofficial Turkish edition of Open Dev Data by Electric Capital, for people who cannot find resources in Turkish. Not prepared or approved by Electric Capital.
>
> Verileri değiştiren katkılarınızı https://github.com/electric-capital/open-dev-data adresine gönderin.

Open Dev Data; açık kaynaklı blockchain, web3, kripto para ve merkeziyetsiz ekosistemler ile bunların kod depolarından (repository) oluşan bir taksonomidir, yani bir sınıflandırmadır.  Bu veri seti tamamlanmış değildir ve umarız hiçbir zaman da tamamlanmaz, çünkü her gün yeni ekosistemler ve depolar oluşturuluyor.

## How to use this taxonomy
Taksonomiyi kullanarak belirli bir andaki kripto ekosistemlerini, bunlara karşılık gelen alt ekosistemleri ve depoları üretebilirsiniz.
### 🖼️ GUI Mode
Taksonomi görüntüleyicisini [Open Dev Data](https://opendevdata.org) adresinde kullanabilirsiniz.  Burada ekosistemleri ve depoları sorgulayabilir, ayrıca belirli ekosistemlere ait tüm depoları dışa aktarabilirsiniz.
<div align="center">
<img width="800" alt="image" src="https://github.com/user-attachments/assets/8003fa92-6874-42d8-a398-7b1741964498" />
</div>

### 💻 CLI Mode

## Installation

CLI (komut satırı) araçlarını kullanmanın en kolay yolu `uvx` kullanmaktır (kurulum gerekmez):

```bash
# Run directly with uvx (downloads and runs the latest version)
uvx --from git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr open-dev-data --help
```

Ya da `uv` ile kurun:

```bash
# Install with uv
uv tool install git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr

# Run after installation
open-dev-data --help
```

Alternatif olarak kaynak koddan kurabilirsiniz:

```bash
# Clone the repository
git clone https://github.com/Bhllcoder1/open-data-dev-crypto-tr.git
cd open-data-dev-crypto-tr

# Install with uv
uv sync

# Run commands
uv run open-dev-data --help
```

## Available Commands

### Taxonomy Commands

#### Validate
Taksonomideki tüm migration'ları (değişiklik dosyalarını) doğrulayın:
```bash
open-dev-data validate
open-dev-data validate -r ./migrations  # Specify custom migrations directory
```

#### Export
Taksonomiyi JSON biçiminde dışa aktarın:
```bash
# Export all ecosystems
open-dev-data export output.jsonl

# Export a single ecosystem
open-dev-data export -e Bitcoin bitcoin.jsonl

# Export with custom migrations directory
open-dev-data export -r ./migrations output.jsonl

# Export taxonomy state at a specific date
open-dev-data export -m 2023-12-31 output.jsonl
```

Dışa aktarma biçiminde, aşağıdaki gibi her satırda bir JSON kaydı bulunur:
```json
{"eco_name":"Bitcoin","branch":["Lightning"],"repo_url":"https://github.com/alexbosworth/balanceofsatoshis","tags":["#developer-tool"]}
{"eco_name":"Bitcoin","branch":["Lightning"],"repo_url":"https://github.com/bottlepay/lnd","tags":[]}
```
`branch` özniteliğine bakarak belirli depoların üst ekosisteme nasıl atfedildiğini görebilirsiniz.

### Data Commands

#### Download
Open Dev Data manifest dosyasında listelenen parquet dosyalarını indirin:
```bash
# Download all files to a directory (creates version-specific subfolder)
open-dev-data download -o ./data

# Download with 8 concurrent workers
open-dev-data download -o ./data -w 8

# Resume interrupted download (skips existing files with matching checksums)
open-dev-data download -o ./data --resume
```

İndirilen dosyalar sürüme göre klasörlenir (ör. `./data/20251119T124952/`) ve blake3 sağlama toplamlarıyla (checksum) doğrulanır.

#### Duckify
Parquet dosyalarını bir DuckDB veritabanına aktarın:
```bash
# Import all parquet files from a directory
open-dev-data duckify -i ./data/20251119T124952 -o odd.duckdb
```

DuckDB, yerel analiz için harika bir veritabanı ürünüdür.  Hem parquet dosyalarıyla hem de DuckDB ile çalışmak için lütfen yaklaşık 100GB yer ayırın.

#### TUI (Interactive SQL Interface)
Harlequin tabanlı etkileşimli bir SQL arayüzü başlatın:
```bash
# Download lite dataset and open interactive SQL interface
open-dev-data tui --lite

# Force refresh cached data
open-dev-data tui --lite --refresh

# Open existing DuckDB file
open-dev-data tui --db ./database.duckdb

# Clear cached data
open-dev-data tui --clear-cache
```

TUI (terminal arayüzü), verileri keşfetmeniz için şunları içeren etkileşimli bir arayüz sunar:
- Söz dizimi vurgulamalı SQL sorgu düzenleyicisi
- Sıralama ve filtreleme özellikli sonuç görüntüleyici
- Şema tarayıcısı
- Sorgu geçmişi

## Quick Start Example

Verileri indirip incelemek için eksiksiz bir iş akışı:

```bash
# 1. Download the lite dataset and launch interactive SQL interface
uvx --from git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr open-dev-data tui --lite

# Or, for full control:

# 2. Download all parquet files
uvx --from git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr open-dev-data download -o ./data --resume

# 3. Import into DuckDB
uvx --from git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr open-dev-data duckify -i ./data/20251119T124952 -o ecosystem.duckdb --show-schema

# 4. Open in interactive SQL interface
uvx --from git+https://github.com/Bhllcoder1/open-data-dev-crypto-tr open-dev-data tui --db ecosystem.duckdb
```

## How to update the taxonomy
Taksonomide değişiklik yapabilen anahtar sözcükleri içeren, alana özgü bir dil (DSL) vardır.  Migration'ları şu biçimdeki dosyalarla tanımlarsınız:
```bash
migrations/YYYY-MM-DDThhmmss_description_of_your_migration
```

Tarih-saat biçimi, gevşek anlamda ISO8601'dir; ancak dosya adları Windows'ta da geçerli olsun diye ':' karakterleri kullanılmaz.

Örnek migration dosya adları şunlar olabilir:
```bash
migrations/2009-01-03T181500_add_bitcoin
migrations/2015-07-30T152613_add_ethereum
```

Yeni migration dosyanızı oluşturun ve aşağıda anlatılan anahtar sözcüklerle taksonomiye değişikliklerinizi ekleyin.

## Data Format

### Example: Adding an ecosystem and connecting it.
```lua
-- Add ecosystems with the ecoadd keyword.  You can start a line with -- to denote a comment.
ecoadd Lightning
-- Add repos to ecosystems using the repadd keyword
repadd Lightning https://github.com/lightningnetwork/lnd #protocol
-- Connect ecosystems using the ecocon keyword.
-- The following connects Lighting as a sub ecosystem of Bitcoin.
ecocon Bitcoin Lighting
```
  
## License and Attribution

### Dual Licensing

**Open Dev Data**, farklı içerik türlerini kapsamak için ikili lisanslama kullanır:

#### Code - MIT License
Bu projedeki tüm yazılım kodu [MIT License](LICENSE-MIT.md) ile lisanslanmıştır.

Buna şunlar dahildir:
- Tüm kaynak kod dosyaları (.py, .js vb.)
- Betikler ve derleme yapılandırmaları
- Yazılım kütüphaneleri ve modülleri

#### Data and Documentation - CC BY 4.0
Bu projedeki tüm veriler, dokümantasyon ve yaratıcı eserler [Creative Commons Attribution 4.0 International License (CC BY 4.0)](LICENSE-CC-BY.md) ile lisanslanmıştır.

Buna şunlar dahildir:
- Ekosistem taksonomisi verileri ve parquet dosyaları
- Dokümantasyon dosyaları
- Örnekler ve öğretici içerikler

Tüm ayrıntılar ve sorumluluk reddi beyanları için [LICENSE.md](LICENSE.md) dosyasının tamamına bakın.

### How to Give Attribution for Open Dev Data

**Open Dev Data**'yı projenizde kullanırken:

**Kod kullanımı için (MIT License):**
- MIT License'ın bir kopyasını ekleyin
- Electric Capital'e atıfta bulunun

**Veri kullanımı için (CC BY 4.0):**

Atıfta 3 bileşen bulunmalıdır:

1. **Source**: "Open Dev Data by Electric Capital"
2. **Link**: https://github.com/electric-capital/open-dev-data
3. **License**: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)

**İsteğe bağlı ama teşvik edilir:**
Kripto ekosistemindeki herkes bu depoya yapılan eklemelerden yararlanır.
Atfınızın yanına bir katkı çağrısı eklemeniz herkese yardımcı olur.

Örnek çağrı metni: "Açık kaynak kripto alanında çalışıyorsanız, sayıma dahil edilmesi için deponuzu buraya gönderin."
