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
    """Melihat detail studio. studio_id harus 01 sampai 12."""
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


# MCP App UI: katalog visual 12 studio di dalam ChatGPT.
CATALOG_URI = "ui://izzuna/catalog-v1.html"

@mcp.resource(
    CATALOG_URI,
    name="Katalog Visual Izzuna Labs",
    description="Katalog visual 12 studio kreatif dengan gambar dan tombol pilihan.",
    mime_type="text/html;profile=mcp-app",
    meta={
        "ui": {
            "prefersBorder": True,
            "csp": {"resourceDomains": ["https://images.unsplash.com"]},
        },
        "openai/widgetCSP": {
            "resource_domains": ["https://images.unsplash.com"],
        },
    },
)
def izzuna_catalog_ui() -> str:
    """UI katalog visual untuk ChatGPT."""
    return (Path(__file__).parent / "web" / "catalog.html").read_text(encoding="utf-8")

@mcp.tool(
    name="show_studio_catalog",
    title="Tampilkan Katalog Studio Izzuna",
    description="Menampilkan katalog visual 12 studio Izzuna Labs dengan gambar dan pilihan studio.",
    meta={
        "ui": {"resourceUri": CATALOG_URI, "visibility": ["model", "app"]},
        "openai/outputTemplate": CATALOG_URI,
        "openai/toolInvocation/invoking": "Menampilkan katalog 12 studio Izzuna",
        "openai/toolInvocation/invoked": "Katalog studio siap dipilih",
        "openai/widgetAccessible": True,
    },
)
def show_studio_catalog() -> dict:
    """Tampilkan katalog 12 studio kreatif dalam bentuk kartu visual."""
    return {
        "brand": APP_NAME,
        "title": "12 Studio Kreatif IZZUNA LABS ID",
        "studios": [
            {"id": sid, "name": name, "description": purpose}
            for sid, name, purpose in STUDIOS
        ],
        "instruction": "Pilih salah satu studio untuk memulai proyek kreatif."
    }

# Health endpoint untuk hosting checks; MCP endpoint otomatis berada di /mcp.
app = mcp.streamable_http_app()

# Lightweight health route for hosting health checks.
from starlette.responses import JSONResponse
from starlette.routing import Route
async def health_check(request):
    return JSONResponse({"status": "ok", "name": APP_NAME, "version": "1.0.0"})
app.routes.append(Route("/health", health_check, methods=["GET"]))

from pathlib import Path
from starlette.responses import FileResponse, HTMLResponse
from starlette.requests import Request

WEB_DIR = Path(__file__).parent / "web"

async def home_page(request):
    return FileResponse(WEB_DIR / "index.html")

async def studio_page(request):
    sid = request.path_params["studio_id"]
    try:
        studio = find_studio(sid)
    except ValueError:
        return HTMLResponse("<h1>Studio tidak ditemukan</h1><a href='/'>Kembali ke katalog</a>", status_code=404)
    page = """<!doctype html><html lang='id'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Studio Izzuna Labs</title>
    <style>body{font-family:system-ui;background:linear-gradient(145deg,#1b0936,#5420a0);padding:24px;color:#201536}.panel{max-width:680px;margin:35px auto;background:white;border-radius:24px;padding:26px;box-shadow:0 20px 60px #09001866}h1{color:#4b16a8}label{display:block;font-weight:700;margin:16px 0 6px}input,textarea,select{width:100%;padding:13px;border:1px solid #ddd3ef;border-radius:12px;font:inherit}button{margin-top:18px;background:linear-gradient(90deg,#5920c2,#914eff);color:white;border:0;border-radius:30px;padding:14px 24px;font-weight:800;font-size:16px;width:100%}a{color:#6d32c7}pre{white-space:pre-wrap;background:#f5f0ff;padding:14px;border-radius:12px}</style>
    <main class='panel'><a href='/'>← Kembali ke katalog</a><h1>"""+studio["name"]+"""</h1><p>Ruang kerja kreatif IZZUNA LABS ID. Isi ide proyekmu untuk memulai.</p>
    <form id='f'><label>Ide proyek</label><textarea name='idea' rows='4' placeholder='Ceritakan konten yang ingin kamu buat...' required></textarea><label>Durasi</label><select name='duration'><option>15 detik</option><option selected>30 detik</option><option>60 detik</option><option>90 detik</option></select><label>Gaya visual</label><input name='visual_style' value='Sinematik profesional'><label>Generator target (opsional)</label><input name='target_generator' placeholder='Contoh: generator pilihanmu'><label>Catatan referensi (opsional)</label><textarea name='reference_notes' rows='3'></textarea><button>Mulai Proyek</button></form><section id='result'></section></main>
    <script>document.getElementById('f').addEventListener('submit',async e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.target));data.studio_id='"""+studio["id"]+"""';const out=document.getElementById('result');out.innerHTML='<p>Menyiapkan brief...</p>';try{const r=await fetch('/api/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();out.innerHTML='<h2>Brief proyek berhasil dibuat</h2><pre>'+JSON.stringify(j,null,2)+'</pre>'}catch(err){out.textContent='Gagal memulai proyek: '+err.message}});</script></html>"""
    return HTMLResponse(page)

async def start_api(request: Request):
    data = await request.json()
    try:
        result = start(
            data.get("studio_id", ""),
            data.get("idea", ""),
            data.get("duration", "30 detik"),
            data.get("visual_style", "Sinematik profesional"),
            data.get("target_generator", "Belum ditentukan"),
            data.get("reference_notes", ""),
        )
        return JSONResponse(result)
    except (ValueError, AttributeError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)

app.routes.extend([
    Route("/", home_page, methods=["GET"]),
    Route("/studio/{studio_id}", studio_page, methods=["GET"]),
    Route("/api/start", start_api, methods=["POST"]),
])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
