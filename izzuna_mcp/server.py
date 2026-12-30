from pathlib import Path
import os
import json
import sqlite3
import uuid
from typing import Optional
from mcp.server import MCPServer
from mcp.server.apps import Apps, ResourceCsp
from mcp.server.transport_security import TransportSecuritySettings

APP_NAME = os.getenv("IZZUNA_APP_NAME", "Izzuna AI Labs")
PORT = int(os.getenv("PORT", "8000"))

apps = Apps()

mcp = MCPServer(
    APP_NAME,
    instructions=(
        "Izzuna AI Labs adalah AI Creative Production Studio dengan tepat 12 studio katalog resmi. Saat pengguna membuka plugin, meminta katalog, atau meminta pilihan studio, SELALU panggil show_studio_catalog agar kartu visual interaktif tampil. Jangan mengganti katalog dengan daftar teks, jangan memakai daftar studio lama, dan jangan menampilkan jumlah selain 12. "
        "Gunakan tools studio untuk membantu pengguna mengembangkan ide menjadi brief, "
        "storyboard, prompt gambar/video, arahan audio, dan quality control. "
        "Tools menghasilkan materi teks dan kerangka produksi; jangan mengklaim telah "
        "menghasilkan media jika belum ada integrasi generator."
    ),
    extensions=[apps],
)

STUDIO_CATALOG = json.loads((Path(__file__).parent / "studios.json").read_text(encoding="utf-8"))
STUDIOS = [(item["id"], item["name"], item["description"]) for item in STUDIO_CATALOG]
STUDIO_BY_ID = {item["id"]: item for item in STUDIO_CATALOG}

MASTER_DNA = """IZZUNA LABS ID — MASTER CREATIVE DNA
Use Bahasa Indonesia by default. Preserve approved character identity, face, age, proportions, wardrobe, accessories, personality, voice traits and relationships across scenes.
Preserve visual art direction, palette, lighting, materials, rendering style and aspect ratio.
Preserve locations, era, props, world rules, chronology, motivations and story facts.
Maintain coherent camera language, framing, movement and scene geography.
Preserve approved voice identity, accent, pace, ambience and sound motifs. Do not imitate a real person voice without authorization.
Before each scene, compare against approved project DNA and previous scenes. Do not change locked details unless explicitly requested.
Apply studio defaults first, project choices second, and user overrides third. An override changes only the named attribute.
When information is missing, select sensible studio-specific defaults and label them as automatic choices. Do not force users to invent prompts.
Produce creative brief, character/style bible, storyboard, image prompts, video prompts, audio direction and continuity checklist as appropriate.
Never claim media has been rendered unless a connected generator actually rendered it.
"""

STUDIO_DNA = {
 "01":{"default_style":"Clay Animation","defaults":{"story":"Dongeng petualangan keluarga","look":"Tekstur plastisin, karakter model-sheet konsisten, pencahayaan lembut"}},
 "02":{"default_style":"Realistic cinematic","defaults":{"camera":"Gerak kamera sinematik stabil","lighting":"Natural realistis","continuity":"Wajah, kostum, lokasi dan waktu konsisten"}},
 "03":{"default_style":"Premium product commercial","defaults":{"structure":"Hook, manfaat, demonstrasi, CTA","product_lock":"Bentuk, label, warna dan proporsi produk tidak berubah"}},
 "04":{"default_style":"Inspirational educational","defaults":{"tone":"Informatif, ramah, terpercaya","structure":"Pembuka, informasi utama, ajakan"}},
 "05":{"default_style":"C-drama cinematic","defaults":{"character_lock":"Wajah, kostum, relasi dan kepribadian tokoh konsisten","story":"Konflik emosional dan kesinambungan episode"}},
 "06":{"default_style":"Epic blockbuster","defaults":{"world":"Aturan dunia dan skala visual konsisten","action":"Aksi terbaca jelas dan kontinuitas gerak terjaga"}},
 "07":{"default_style":"Professional podcast","defaults":{"host_lock":"Identitas host, suara dan gaya bicara konsisten","audio":"Dialog jelas dan level audio seimbang"}},
 "08":{"default_style":"Nusantara cinematic animation","defaults":{"culture":"Konteks budaya dan periode sejarah dihormati","world":"Busana, arsitektur dan properti sesuai latar"}},
 "09":{"default_style":"Expressive 3D talking object","defaults":{"object_lock":"Bentuk dan warna objek konsisten","voice":"Suara sesuai kepribadian objek"}},
 "10":{"default_style":"Satisfying macro cinematic","defaults":{"detail":"Tekstur dan tahapan proses terlihat jelas","continuity":"Posisi objek dan progres proses tidak melompat"}},
 "11":{"default_style":"Atmospheric horror","defaults":{"mood":"Atmosfer dan palet horor konsisten","story":"Ketegangan meningkat dengan logika cerita terjaga"}},
 "12":{"default_style":"Authentic UGC product review","defaults":{"product_lock":"Detail produk dan klaim akurat","tone":"Natural, transparan, tanpa klaim palsu"}}
}

def build_dna(studio, brief):
    profile = STUDIO_DNA.get(studio["id"], {"default_style": "Sinematik profesional", "defaults": {"workflow": studio.get("category", "Kreatif")}})
    return {"dna_version":"1.0","project_id":brief.get("project_id"),"studio":studio,
            "master_rules":MASTER_DNA,"studio_profile":profile,
            "approved_choices":{"idea":brief.get("idea"),"duration":brief.get("duration"),
            "visual_style":brief.get("visual_style") or profile["default_style"],
            "target_generator":brief.get("target_generator"),"reference_notes":brief.get("reference_notes")},
            "continuity_status":"DNA dibuat; detail yang belum dipilih memakai default studio sampai dikunci."}
SESSIONS = {}

# Hostless mounts the application directory read-only. Use its configured
# persistent volume when supplied; otherwise use writable temporary storage.
_CONFIGURED_DB_PATH = os.getenv("IZZUNA_DB_PATH")
DB_PATH = Path(_CONFIGURED_DB_PATH) if _CONFIGURED_DB_PATH else Path("/tmp/izzuna_data/izzuna.sqlite3")
try:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH, timeout=15) as _db_check:
        _db_check.execute("SELECT 1")
except (OSError, sqlite3.Error) as _db_error:
    if DB_PATH != Path("/tmp/izzuna_data/izzuna.sqlite3"):
        print(f"WARNING: IZZUNA_DB_PATH is not writable ({_db_error}); using temporary /tmp storage.")
        DB_PATH = Path("/tmp/izzuna_data/izzuna.sqlite3")
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    else:
        raise

def init_project_store():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS projects (session_id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
        rows = conn.execute('SELECT session_id, payload FROM projects').fetchall()
    for session_id, payload in rows:
        try:
            SESSIONS[session_id] = json.loads(payload)
        except (TypeError, json.JSONDecodeError):
            continue

def save_session(session_id):
    payload = json.dumps(SESSIONS[session_id], ensure_ascii=False)
    with sqlite3.connect(DB_PATH, timeout=15) as conn:
        conn.execute('INSERT INTO projects(session_id,payload,updated_at) VALUES(?,?,CURRENT_TIMESTAMP) ON CONFLICT(session_id) DO UPDATE SET payload=excluded.payload, updated_at=CURRENT_TIMESTAMP', (session_id, payload))
        conn.commit()

def delete_session(session_id):
    SESSIONS.pop(session_id, None)
    with sqlite3.connect(DB_PATH, timeout=15) as conn:
        conn.execute('DELETE FROM projects WHERE session_id=?', (session_id,))
        conn.commit()

init_project_store()

def find_studio(studio_id: str):
    sid = str(studio_id).zfill(2)
    for item in STUDIOS:
        if item[0] == sid:
            return {"id": item[0], "name": item[1], "purpose": item[2], **{k: v for k, v in STUDIO_BY_ID[item[0]].items() if k not in ("id", "name", "description")}}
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
    brief["project_id"] = session_id
    dna = build_dna(studio, brief)
    SESSIONS[session_id] = {"studio": studio, "brief": brief, "answers": [], "dna": dna}
    save_session(session_id)
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": studio,
        "stage": "Creative Brief", "brief": brief, "project_dna": dna,
        "next_question": (
            "Apa tujuan utama konten ini dan siapa target audiensnya? "
            "Contoh tujuan: promosi, edukasi, hiburan, atau storytelling."
        )
    }

@mcp.tool()
def list_studios() -> dict:
    """Menampilkan 12 katalog utama resmi IZZUNA LABS ID sesuai urutan konfigurasi permanen."""
    return {"brand": APP_NAME, "count": len(STUDIOS),
            "studios": [find_studio(a) for a, _, _ in STUDIOS]}

@mcp.tool()
def get_studio_details(studio_id: str) -> dict:
    """Melihat detail studio. studio_id harus 01 sampai 12."""
    return find_studio(studio_id)

@mcp.tool()
def open_studio(studio_id: str) -> dict:
    """Membuka ruang kerja studio dan menampilkan tahapan workflow sebelum proyek dimulai."""
    studio = find_studio(studio_id)
    return {"brand": APP_NAME, "studio": studio, "workflow": studio.get("workflow", {}), "instruction": "Gunakan pilihan yang tersedia. Studio berstatus scaffold belum selesai diimplementasikan."}

@mcp.tool()
def start_project(studio_id: str, idea: str, duration: str = "30 detik",
                  visual_style: str = "Sinematik profesional",
                  target_generator: str = "Belum ditentukan",
                  reference_notes: str = "") -> dict:
    """Memulai proyek dengan profil produksi khusus katalog resmi 01-12."""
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
    save_session(session_id)
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": state["studio"],
        "answers_recorded": len(state["answers"]), "latest_answer": answer,
        "next_step": "Tentukan konsep kreatif, karakter/produk, lokasi, format, dan gaya visual yang belum ada dalam brief.",
        "instruction": "Tanyakan satu detail penting pada satu waktu; jangan ulangi informasi yang sudah diberikan."
    }


@mcp.tool()
def get_workflow_step(session_id: str) -> dict:
    """Mengambil tahap workflow dan status penyelesaian proyek."""
    state = SESSIONS.get(session_id)
    if not state: return {"error": "Sesi tidak ditemukan."}
    studio = state["studio"]
    steps = studio.get("workflow", {}).get("stages", [])
    progress = state.setdefault("workflow_progress", {"index": 0, "choices": {}, "completed": False})
    index = min(progress.get("index", 0), max(0, len(steps)-1))
    return {"session_id": session_id, "studio": studio["name"], "step_index": index,
            "step": steps[index] if steps else "Paket output", "steps": steps,
            "saved_choices": progress.get("choices", {}),
            "production_modules": studio.get("production_modules", []),
            "can_go_back": index > 0, "can_build_package": bool(progress.get("completed")),
            "completed": bool(progress.get("completed"))}

@mcp.tool()
def save_workflow_choice(session_id: str, step_name: str, choice: str) -> dict:
    """Menyimpan pilihan tahap aktif dan menandai workflow selesai pada tahap terakhir."""
    state = SESSIONS.get(session_id)
    if not state: return {"error": "Sesi tidak ditemukan."}
    steps = state["studio"].get("workflow", {}).get("stages", [])
    progress = state.setdefault("workflow_progress", {"index": 0, "choices": {}, "completed": False})
    if not steps or step_name not in steps: return {"error": "Tahap tidak valid.", "available_steps": steps}
    index = min(progress.get("index", 0), len(steps)-1)
    if step_name != steps[index]: return {"error": "Pilihan harus disimpan pada tahap aktif.", "current_step": steps[index]}
    progress.setdefault("choices", {})[step_name] = choice
    progress["completed"] = index == len(steps)-1
    if not progress["completed"]: progress["index"] = index + 1
    state["answers"].append({"step": step_name, "choice": choice})
    save_session(session_id)
    next_index = progress["index"]
    return {"saved": True, "session_id": session_id, "saved_choices": progress["choices"],
            "next_step": steps[next_index], "step_index": next_index,
            "completed": progress["completed"], "can_build_package": progress["completed"]}

@mcp.tool()
def go_to_previous_step(session_id: str) -> dict:
    """Kembali satu tahap tanpa menghapus pilihan yang telah tersimpan."""
    state = SESSIONS.get(session_id)
    if not state: return {"error": "Sesi tidak ditemukan."}
    progress = state.setdefault("workflow_progress", {"index": 0, "choices": {}, "completed": False})
    steps = state["studio"].get("workflow", {}).get("stages", [])
    if progress.get("completed"): progress["completed"] = False
    else: progress["index"] = max(0, progress.get("index", 0)-1)
    save_session(session_id)
    index = min(progress.get("index", 0), max(0, len(steps)-1))
    return {"session_id": session_id, "step_index": index,
            "step": steps[index] if steps else "Paket output",
            "saved_choices": progress.get("choices", {}), "completed": False}

@mcp.tool()
def list_saved_projects() -> dict:
    """Menampilkan daftar proyek yang tersimpan permanen."""
    return {"count": len(SESSIONS), "projects": [{"session_id": sid, "studio": state.get("studio"), "idea": state.get("brief", {}).get("idea")} for sid, state in SESSIONS.items()]}

@mcp.tool()
def delete_saved_project(session_id: str) -> dict:
    """Menghapus proyek tersimpan."""
    if session_id not in SESSIONS: return {"error": "Proyek tidak ditemukan."}
    delete_session(session_id)
    return {"deleted": True, "session_id": session_id}
@mcp.tool()
def get_project_dna(session_id: str) -> dict:
    """Mengambil DNA karakter, visual, cerita, dan kontinuitas proyek."""
    state = SESSIONS.get(session_id)
    if not state:
        return {"error": "Sesi tidak ditemukan. Mulai proyek baru dengan start_project."}
    return {"session_id": session_id, "project_dna": state.get("dna"), "answers": state["answers"]}

@mcp.tool()
def build_production_package(session_id: str) -> dict:
    """Menyusun kerangka production package dari sesi yang sudah dibuat."""
    state = SESSIONS.get(session_id)
    if not state:
        return {"error": "Sesi tidak ditemukan. Mulai proyek baru dengan start_project."}
    return {
        "brand": APP_NAME, "session_id": session_id, "studio": state["studio"],
        "brief": state["brief"], "answers": state["answers"],
        "project_dna": state.get("dna", build_dna(state["studio"], state["brief"])),
        "master_dna_prompt": MASTER_DNA,
        "workflow_progress": state.get("workflow_progress", {}),
        "studio_module_checklist": [{"id": m.get("id"), "label": m.get("label"), "required": m.get("required", True), "status": "siap_dikerjakan"} for m in state["studio"].get("production_modules", [])],
        "studio_modules": state["studio"].get("production_modules", []),
        "deliverables": {
            "creative_direction": "Konsep, tujuan, audiens, hook, dan arahan kreatif khusus studio.",
            "storyline": "Premis, struktur cerita/script, konflik, beat, dan penutup sesuai jenis studio.",
            "storyboard": "Scene-by-scene: durasi, visual, aksi, ekspresi, lokasi, kamera, transisi, dialog, dan audio.",
            "image_prompts": "Buat prompt per scene: subjek, identitas, lokasi, komposisi, kamera, cahaya, gaya, dan detail kontinuitas.",
            "video_prompts": "Buat prompt per scene: starting frame, gerak subjek, kamera, lingkungan, durasi, ending frame, dan batasan.",
            "audio_direction": "Dialog/narasi, karakter suara, intonasi, musik original/berlisensi, ambience, dan efek suara.",
            "editing_direction": "Urutan edit, transisi, pacing, subtitle, color grading, musik, CTA, dan format platform.",
            "publication_assets": "Caption, judul, hook alternatif, thumbnail brief, dan checklist publikasi.",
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
        """Memulai workflow khusus katalog utama dengan profil produksi dan DNA studio."""
        return start(studio_id, idea, duration, visual_style, target_generator, reference_notes)
    studio_tool.__name__ = f"studio_{studio_id}_{studio_name.lower().replace(' ', '_').replace('&','and').replace('-','_')}"
    studio_tool.__doc__ = f"Memulai workflow {studio_name}. {purpose} Berikan ide, durasi, gaya visual, generator target, dan catatan referensi."
    return studio_tool

# Daftarkan 12 tool khusus agar setiap katalog utama memiliki entry point tersendiri.
for sid, name, purpose in STUDIOS:
    mcp.tool()(make_studio_tool(sid, name, purpose))


# MCP App UI: katalog visual 12 studio di dalam ChatGPT.
CATALOG_URI = "ui://izzuna/catalog-v1.html"
WEB_DIR = Path(__file__).parent / "web"

CATALOG_HTML = (WEB_DIR / "catalog.html").read_text(encoding="utf-8").replace("__IZZUNA_STUDIOS_JSON__", json.dumps(STUDIO_CATALOG, ensure_ascii=False))

apps.add_html_resource(
    CATALOG_URI,
    CATALOG_HTML,
    name="Katalog Visual Izzuna Labs",
    title="12 Katalog Utama IZZUNA LABS ID",
    description="Katalog visual 12 katalog utama resmi dengan gambar, subkategori, dan workflow.",
    csp=ResourceCsp(resource_domains=['https://images.unsplash.com', 'https://esm.sh'], connect_domains=['https://esm.sh']),
    prefers_border=True,
)

@apps.tool(
    resource_uri=CATALOG_URI,
    visibility=["model", "app"],
    name="show_studio_catalog",
    title="Tampilkan Katalog Studio Izzuna",
    description="WAJIB dipanggil setiap kali pengguna membuka IZZUNA LABS, meminta katalog, atau ingin memilih studio. Tampilkan kartu visual interaktif ber-thumbnail untuk tepat 12 studio resmi. Jangan mengganti komponen ini dengan daftar teks atau katalog lain.",
)
def show_studio_catalog() -> dict:
    """Tampilkan 12 katalog utama resmi dalam bentuk kartu visual."""
    return {
        "brand": APP_NAME,
        "title": "12 Katalog Utama IZZUNA LABS ID",
        "studios": [find_studio(sid) for sid, _, _ in STUDIOS],
        "instruction": "Katalog resmi selalu tepat 12 kartu bergambar. Pengguna menekan kartu studio untuk membuka detail dan workflow. Jangan membuat atau menampilkan katalog alternatif."
    }

# Health endpoint untuk hosting checks; MCP endpoint otomatis berada di /mcp.
# Allow the public Hostless hostname; otherwise the SDK rejects deployed requests with HTTP 421 before MCP initialization.
transport_security = TransportSecuritySettings(allowed_hosts=["izzuna-ai-labs-mcp.hostless.app", "izzuna-ai-labs-mcp.hostless.app:*"])
app = mcp.streamable_http_app(transport_security=transport_security)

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
    return FileResponse(WEB_DIR / "catalog.html")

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
