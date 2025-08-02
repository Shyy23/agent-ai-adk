import datetime
from zoneinfo import ZoneInfo
from google.adk.agents import Agent
import re
import requests
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# === DATABASE SEDERHANA UNTUK REFERENSI ===
TRUSTED_SOURCES = [
    "kompas.com", "detik.com", "antaranews.com", "cnnindonesia.com",
    "republika.co.id", "bbc.com", "reuters.com", "voaindonesia.com"
]

HOAX_SOURCES = [
    "hoaxnews.example", "viralhoax.id", "beritafiktif.com", "fakta-palsu.info"
]

CLICKBAIT_KEYWORDS = [
    "tidak akan percaya", "mengejutkan", "viral", "semua orang sedang membicarakan",
    "nomor [0-9]", "terungkap", "rahasia", "akhirnya terbongkar", "anda harus tahu",
    "ini yang terjadi", "luar biasa", "tak disangka", "dilarang luas"
]

MISLEADING_INDICATORS = [
    "penelitian menyebut", "ilmuwan ungkap", "studi temukan",
    "diklaim", "disebutkan", "tanpa disadari", "terbukti", "membuktikan"
]

HOAX_INDICATORS = [
    "konspirasi", "dihapus", "dibungkam", "mereka tidak ingin kamu tahu",
    "mengandung chip", "dirancang untuk", "palsu", "rekayasa", "dibuat buatan",
    "hanya akting", "bukan nyata", "dibuat di studio"
]


def preprocess_text(text: str) -> str:
    """Membersihkan dan menormalkan teks."""
    text = re.sub(r'http[s]?://\S+', '', text)  # hapus URL
    text = re.sub(r'\s+', ' ', text)  # spasi berlebih
    return text.strip().lower()


def scrape_article(url: str) -> str:
    """Mengambil judul dan isi dari URL (hingga 5 paragraf pertama)."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=8)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        # Ambil judul
        title = soup.find('title').get_text() if soup.find('title') else ""

        # Ambil paragraf penting
        paragraphs = soup.find_all('p')
        content = " ".join([p.get_text().strip() for p in paragraphs[:5]])

        return (title + " " + content).strip()
    except Exception as e:
        return f"scrape_error: {str(e)}"


def klasifikasi_berita(input_berita: str) -> dict:
    """
    Mengklasifikasikan berita berdasarkan input teks atau URL.

    Args:
        input_berita (str): Teks berita atau URL.

    Returns:
        dict: Hasil klasifikasi dengan status, kategori, dan penjelasan.
    """
    raw_input = input_berita.strip()
    if not raw_input:
        return {
            "status": "error",
            "error_message": "Input tidak boleh kosong."
        }

    # Normalisasi
    text = preprocess_text(raw_input)
    full_text = text
    source_domain = "teks langsung"
    is_url = "http://" in raw_input or "https://" in raw_input

    # Ekstrak domain jika URL
    if is_url:
        try:
            parsed = urlparse(raw_input)
            source_domain = parsed.netloc.lower()

            # Coba scrape konten
            scraped = scrape_article(raw_input)
            if not scraped.startswith("scrape_error"):
                full_text = preprocess_text(scraped)
        except Exception:
            source_domain = "domain_tidak_valid"

    # === ANALISIS KLASIFIKASI ===
    confidence = 0.5
    kategori = "perlu_verifikasi"
    alasan = "Tidak cukup data untuk klasifikasi pasti."

    # 1. Berdasarkan sumber
    if any(src in source_domain for src in TRUSTED_SOURCES):
        if any(kw in full_text for kw in CLICKBAIT_KEYWORDS):
            kategori = "clickbait"
            confidence = 0.85
            alasan = "Sumber terpercaya, tetapi konten mengandung judul jebakan klik."
        else:
            kategori = "valid"
            confidence = 0.95
            alasan = "Artikel dari media terpercaya tanpa indikator hoaks."

    elif any(src in source_domain for src in HOAX_SOURCES):
        kategori = "hoaks"
        confidence = 0.90
        alasan = "Situs ini dikenal menyebarkan informasi palsu."

    # 2. Deteksi isi
    elif any(indicator in full_text for indicator in HOAX_INDICATORS):
        kategori = "hoaks"
        confidence = 0.80
        alasan = "Mengandung klaim konspiratif dan ekstrem yang umum dalam hoaks."

    elif any(indicator in full_text for indicator in MISLEADING_INDICATORS) and len(full_text.split()) < 120:
        kategori = "misleading"
        confidence = 0.75
        alasan = "Mengutip 'penelitian' tanpa konteks dan isi sangat pendek — potensi menyesatkan."

    elif any(kw in full_text for kw in CLICKBAIT_KEYWORDS):
        kategori = "clickbait"
        confidence = 0.70
        alasan = "Menggunakan frasa provokatif untuk menarik klik tanpa substansi."

    else:
        # Tidak ada pola kuat
        kategori = "misleading"  # default hati-hati
        confidence = 0.55
        alasan = (
            "Konten ini tidak jelas sumbernya dan tidak cukup informasi. "
            "Disarankan verifikasi di turnbackhoax.id atau cekfakta.kominfo.go.id."
        )

    # Mapping akhir
    final_kategori = kategori

    return {
        "status": "success",
        "input": raw_input,
        "klasifikasi": final_kategori,
        "tingkat_kepercayaan": f"{int(confidence * 100)}%",
        "penjelasan": alasan,
        "sumber": source_domain,
        "analisis_tambahan": {
            "panjang_konten": len(full_text.split()),
            "dideteksi_sebagai_url": is_url,
            "mengandung_clickbait": any(kw in full_text for kw in CLICKBAIT_KEYWORDS),
            "mengandung_misleading": any(mi in full_text for mi in MISLEADING_INDICATORS),
            "mengandung_hoaks": any(ho in full_text for ho in HOAX_INDICATORS),
        }
    }


# === AGENT UTAMA (HANYA UNTUK KLARIFIKASI BERITA) ===
root_agent = Agent(
    name="klasifikasi_berita_agent",
    model="gemini-2.0-flash",
    description="Agen untuk mengklasifikasikan berita ke dalam hoaks, valid, menyesatkan, atau clickbait.",
    instruction=(
        "Anda adalah asisten cerdas yang membantu pengguna memverifikasi kebenaran informasi. "
        "Gunakan fungsi klasifikasi_berita untuk menganalisis teks atau URL yang diberikan. "
        "Jawab dengan jelas, sopan, dan berikan saran jika perlu verifikasi lebih lanjut."
    ),
    tools=[klasifikasi_berita],  # hanya satu tool
)