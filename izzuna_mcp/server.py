import os
import json
import uuid
from typing import Optional
from mcp.server.fastmcp import FastMCP

APP_NAME = os.getenv("IZZUNA_APP_NAME", "Izzuna AI Labs")
PORT = int(os.getenv("PORT", "8000"))

mcp = FastMCP(
    APP_NAME,
    instructions=(
        "Izzuna AI Labs adalah AI Creative Production Studio dengan 12 studio. "
        "Gunakan tools studio untuk membantu pengguna mengembangkan ide menjadi brief, "
        "storyboard, prompt gambar/video, arahan audio, dan quality control. "
        "Tools menghasilkan materi teks dan kerangka produksi; jangan mengklaim telah "
        "menghasilkan media jika belum ada integrasi generator."
    ),
    host="0.0.0.0",
    port=PORT,
    stateless_http=True,
    json_response=True,
)

STUDIOS = [
    ("01","AI Animasi Cerita Kita","Video animasi 3D, desain karakter, cerita animasi, dan storyboard."),
    ("02","AI Realistic Cinematic Generator","Video realistis sinematik dengan karakter, profesi, travel, dan sejarah."),
    ("03","AI Iklan Storyboard Generator","Video iklan, poster, dan storyboard untuk produk, makanan, properti, dan otomotif."),
    ("04","Video PPDB & Edukasi","Video promosi sekolah, PPDB, profil pendidikan, dan konten edukasi."),
    ("05","C-Drama Creator Elite","Drama romantis, cerita fiksi, intrik, dan karakter konsisten."),
    ("06","AI Film Blockbuster Studio Pro","Film AI skala besar, aksi, fantasi, petualangan, dan VFX."),
    ("07","AI Podcast Studio","Podcast AI, host virtual, wawancara, talkshow, dan klip pendek."),
    ("08","Cerita Rakyat Indonesia","Cerita rakyat, legenda, sejarah, dan budaya Nusantara."),
    ("09","AI Objek Berbicara Studio","Karakter objek yang berbicara, termasuk makanan, minuman, dan benda."),
    ("10","AI Konten Satisfying Studio","Video miniatur, ASMR, time-lapse, restorasi, dan proses satisfying."),
    ("11","Cerita Horor Viral","Video horor realistis, misteri, atmosfer seram, dan plot twist."),
    ("12","Affiliate Studio","Video affiliate, review produk, UGC, showcase, dan promosi."),
]

SESSIONS = {}

def find_studio(studio_id: str):
    sid = str(studio_id).zfill(2)
    for item in STUDIOS:
        if item[0] == sid:
            return {"id": item[0], "name": item[1], "purpose": item[2]}
    raise ValueError("Studio tidak ditemukan. Gunakan ID 01 sampai 12.")

def start(studio_id: str, idea: str, duration: str = "30 detik",
          style: str = "Sinematik profesional", target_generator: str = "Belum ditentukan",
          reference_notes: str = ""):
    studio = find_studio(studio_id)
    session_id = str(uuid.uuid4())
    brief = {
        "idea": idea,
        "duration": duration,
        "visual_style": style,
        "target_generator": target_generator,
        "reference_notes": reference_notes
    }
    SESSIONS[session_id] = {"studio": studio, "brief": brief, "answers": []}
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": studio,
        "stage": "Creative Brief", "brief": brief,
        "next_question": (
            "Apa tujuan utama konten ini dan siapa target audiensnya? "
            "Contoh tujuan: promosi, edukasi, hiburan, atau storytelling."
        )
    }

@mcp.tool()
def list_studios() -> dict:
    """Menampilkan katalog lengkap 12 studio Izzuna AI Labs."""
    return {"brand": APP_NAME, "count": len(STUDIOS),
            "studios": [{"id": a, "name": b, "purpose": c} for a,b,c in STUDIOS]}

@mcp.tool()
def get_studio_details(studio_id: str) -> dict:
    """Melihat detail studio. studio_id harus 01 sampai 21."""
    return find_studio(studio_id)

@mcp.tool()
def start_project(studio_id: str, idea: str, duration: str = "30 detik",
                  visual_style: str = "Sinematik profesional",
                  target_generator: str = "Belum ditentukan",
                  reference_notes: str = "") -> dict:
    """Memulai proyek. Isi studio_id 01-12 dan jelaskan ide proyek."""
    if len(idea.strip()) < 3:
        raise ValueError("Jelaskan ide proyek minimal 3 karakter.")
    return start(studio_id, idea, duration, visual_style, target_generator, reference_notes)

@mcp.tool()
def continue_project(session_id: str, answer: str) -> dict:
    """Menyimpan jawaban pengguna ke sesi proyek dan memberikan tahap berikutnya."""
    state = SESSIONS.get(session_id)
    if not state:
        return {"error": "Sesi tidak ditemukan. Mulai proyek baru dengan start_project."}
    state["answers"].append(answer)
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": state["studio"],
        "answers_recorded": len(state["answers"]), "latest_answer": answer,
        "next_step": "Tentukan konsep kreatif, karakter/produk, lokasi, format, dan gaya visual yang belum ada dalam brief.",
        "instruction": "Tanyakan satu detail penting pada satu waktu; jangan ulangi informasi yang sudah diberikan."
    }

@mcp.tool()
def build_production_package(session_id: str) -> dict:
    """Menyusun kerangka production package dari sesi yang sudah dibuat."""
    state = SESSIONS.get(session_id)
    if not state:
        return {"error": "Sesi tidak ditemukan. Mulai proyek baru dengan start_project."}
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": state["studio"],
        "brief": state["brief"], "answers": state["answers"],
        "deliverables": {
            "creative_direction": "Pilih konsep terkuat yang sesuai tujuan dan audiens.",
            "storyline": "Buat pembuka, pengembangan, dan penutup sesuai durasi.",
            "storyboard": "Susun scene, durasi, visual, aksi, kamera, dan audio.",
            "image_prompts": "Buat prompt per scene: subjek, identitas, lokasi, komposisi, kamera, cahaya, gaya, dan detail kontinuitas.",
            "video_prompts": "Buat prompt per scene: starting frame, gerak subjek, kamera, lingkungan, durasi, ending frame, dan batasan.",
            "audio_direction": "Tentukan dialog/narasi, karakter suara, musik original/berlisensi, dan efek suara.",
            "quality_control": [
                "Konsistensi karakter, produk, pakaian, lokasi, dan pencahayaan.",
                "Kesesuaian durasi, kontinuitas antar-scene, ejaan, dan format platform.",
                "Hak penggunaan musik, gambar, wajah, merek, dan aset."
            ]
        },
        "note": "Ini kerangka produksi teks. Generator gambar/video/audio harus diintegrasikan terpisah."
    }

def make_studio_tool(studio_id, studio_name, purpose):
    def studio_tool(idea: str, duration: str = "30 detik",
                    visual_style: str = "Sinematik profesional",
                    target_generator: str = "Belum ditentukan",
                    reference_notes: str = "") -> dict:
        """Memulai workflow khusus studio ini."""
        return start(studio_id, idea, duration, visual_style, target_generator, reference_notes)
    studio_tool.__name__ = f"studio_{studio_id}_{studio_name.lower().replace(' ', '_').replace('&','and').replace('-','_')}"
    studio_tool.__doc__ = f"Memulai workflow {studio_name}. {purpose} Berikan ide, durasi, gaya visual, generator target, dan catatan referensi."
    return studio_tool

# Daftarkan 12 tool khusus agar studio dapat dipilih langsung dari daftar tools.
for sid, name, purpose in STUDIOS:
    mcp.tool()(make_studio_tool(sid, name, purpose))

# Health endpoint untuk hosting checks; MCP endpoint otomatis berada di /mcp.
app = mcp.streamable_http_app()

# Lightweight health route for hosting health checks.
from starlette.responses import JSONResponse
from starlette.routing import Route
async def health_check(request):
    return JSONResponse({"status": "ok", "name": APP_NAME, "version": "1.0.0"})
app.routes.append(Route("/health", health_check, methods=["GET"]))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
