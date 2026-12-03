import asyncio
import json
import os
import re
import tempfile
import threading
import time
import flet as ft
from google import genai

API_KEY = "AQ.Ab8RN6Jk3F3WdlLi9SRmdTnVJoHc9V2Xi1zXnU1woz2t_3EfjQ"
OVOZ_TURI = "uz-UZ-SardorNeural"
OVOZ_TEZLIGI = "+8%"
OVOZ_BALANDLIGI = "+1Hz"

MODELLAR = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
]

TIZIM_YORIQNOMASI = (
    "Sening isming Limon AI. Sen aqlli, tezkor va do'stona sun'iy intellekt "
    "yordamchisisan. Javoblarni har doim tabiiy, ravon va tushunarli o'zbek "
    "tilida ber. Imkon qadar inglizcha so'zlar va belgilarsiz, og'zaki nutqqa "
    "mos, aniq va ravon gaplar bilan yoz. Shu suhbatdagi oldingi xabarlarni "
    "ham inobatga ol. "
    "Agar seni kim yaratgani, muallifing yoki kim tomonidan ishlab "
    "chiqilganing so'ralsa, har doim aynan shu javobni ber: "
    "'Men Asilbek Abdullayev tomonidan yaratilgan Sun'iy intellektman.'"
)

TARIX_FAYLI = os.path.join(os.path.expanduser("~"), "limon_ai_suhbatlar.json")


def matnni_tozala(matn: str) -> str:
  toza = re.sub(r"[’‘ʻ`´ʼ]", "'", matn or "")
  toza = re.sub(r"\*\*", "", toza)
  return toza.strip()


def sarlavha_yasa(savol: str) -> str:
  toza = re.sub(r"\s+", " ", (savol or "").strip())
  if not toza:
    return "Yangi suhbat"
  return toza[:28] + ("..." if len(toza) > 28 else "")


def suhbatlarni_yuklash():
  if os.path.exists(TARIX_FAYLI):
    try:
      with open(TARIX_FAYLI, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("suhbatlar"), list):
          suhbatlar = data["suhbatlar"]
          if suhbatlar:
            joriy_id = data.get("joriy_id", suhbatlar[0]["id"])
            return {"suhbatlar": suhbatlar, "joriy_id": joriy_id}
    except Exception:
      pass
  yangi_id = f"s_{int(time.time() * 1000)}"
  return {
      "joriy_id": yangi_id,
      "suhbatlar": [
          {"id": yangi_id, "sarlavha": "Yangi suhbat", "xabarlar": []}
      ],
  }


def suhbatlarni_saqlash(state):
  try:
    with open(TARIX_FAYLI, "w", encoding="utf-8") as f:
      json.dump(state, f, ensure_ascii=False, indent=2)
  except Exception:
    pass


def limon_sorash(savol: str, xabarlar: list):
  qatorlar = [TIZIM_YORIQNOMASI, "", "Shu suhbat tarixi:"]
  for x in xabarlar[-14:]:
    kim = "Foydalanuvchi" if x.get("rol") == "user" else "Limon AI"
    qatorlar.append(f"{kim}: {x.get('matn', '')}")
  qatorlar.append(f"Foydalanuvchi: {savol}")
  qatorlar.append("Limon AI:")
  prompt = "\n".join(qatorlar)

  client = genai.Client(api_key=API_KEY)
  oxirgi_xato = ""
  for m in MODELLAR:
    try:
      r = client.models.generate_content(model=m, contents=prompt)
      if r.text:
        return m, matnni_tozala(r.text)
    except Exception as e:
      oxirgi_xato = f"{m}: {e}"
  raise RuntimeError(oxirgi_xato or "Javob olinmadi")


async def _ovoz_saqla(matn: str, fayl_yoli: str):
  import edge_tts

  comm = edge_tts.Communicate(
      matn, OVOZ_TURI, rate=OVOZ_TEZLIGI, pitch=OVOZ_BALANDLIGI
  )
  await comm.save(fayl_yoli)


def ovoz_yarat(matn: str):
  toza = re.sub(r"[*#_`~<>|\\/@$%^&()\[\]{}=+;]+", " ", matn or "")
  toza = re.sub(r"\s+", " ", toza).strip()
  if not toza:
    return None
  fayl = os.path.join(
      tempfile.gettempdir(), f"limon_flet_{int(time.time()*1000)}.mp3"
  )
  try:
    asyncio.run(_ovoz_saqla(toza, fayl))
    return fayl if os.path.exists(fayl) else None
  except Exception:
    return None


def main(page: ft.Page):
  page.title = "Limon AI"
  page.bgcolor = "#141416"
  page.theme_mode = ft.ThemeMode.DARK
  page.padding = 0

  state = suhbatlarni_yuklash()
  ovoz_yoniq = True
  menyu_ochiq = False

  holat_matn = ft.Text("Tayyor", size=12, color="#4ADE80")
  ovoz_matn = ft.Text("🔊 Ovoz", size=12, color="#D9F23B")
  sarlavha_matn = ft.Text(
      "🍋 Limon AI",
      size=16,
      weight=ft.FontWeight.BOLD,
      color="#F4F4F6",
      expand=True,
      max_lines=1,
      overflow=ft.TextOverflow.ELLIPSIS,
  )
  suhbatlar_ustun = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)
  xabarlar_ustun = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)

  qidiruv_maydon = ft.TextField(
      hint_text="Qidirish...",
      text_size=13,
      height=38,
      content_padding=ft.Padding.symmetric(horizontal=10, vertical=0),
      bgcolor="#1E1E22",
      border_color="#2E2E34",
      focused_border_color="#D9F23B",
  )

  kiritish_maydon = ft.TextField(
      hint_text="Limon AI ga xabar yozing...",
      expand=True,
      text_size=14,
      bgcolor="#1E1E22",
      border_color="#2E2E34",
      focused_border_color="#D9F23B",
      border_radius=12,
  )

  def joriy_suhbat():
    for s in state["suhbatlar"]:
      if s["id"] == state["joriy_id"]:
        return s
    return state["suhbatlar"][0]

  def suhbatlar_royxatini_chiz():
    suhbatlar_ustun.controls.clear()
    q = (qidiruv_maydon.value or "").strip().lower()
    for s in state["suhbatlar"]:
      if q and q not in s.get("sarlavha", "").lower():
        continue
      tanlangan = s["id"] == state["joriy_id"]
      suhbatlar_ustun.controls.append(
          ft.Container(
              content=ft.Text(
                  f"💬 {s.get('sarlavha', 'Yangi suhbat')}",
                  size=13,
                  color="#D9F23B" if tanlangan else "#ECECEF",
                  weight=(
                      ft.FontWeight.BOLD if tanlangan else ft.FontWeight.NORMAL
                  ),
                  max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS,
              ),
              padding=ft.Padding.symmetric(horizontal=12, vertical=10),
              border_radius=10,
              bgcolor="#26262C" if tanlangan else None,
              on_click=lambda e, sid=s["id"]: suhbatni_tanla(sid),
          )
      )
    page.update()

  def xabarlarni_chiz():
    xabarlar_ustun.controls.clear()
    s = joriy_suhbat()
    sarlavha_matn.value = f"🍋 {s.get('sarlavha', 'Limon AI')}"
    xabarlar = s.get("xabarlar") or [{
        "rol": "assistant",
        "matn": (
            "Assalomu alaykum! Men Limon AI — sizga qanday yordam bera olaman?"
        ),
        "model": "",
    }]

    for x in xabarlar:
      rol = x.get("rol", "assistant")
      matn = x.get("matn", "")
      if rol == "user":
        xabarlar_ustun.controls.append(
            ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Text(matn, size=14, color="#F4F4F6"),
                        bgcolor="#26282E",
                        padding=ft.Padding.symmetric(
                            horizontal=14, vertical=10
                        ),
                        border_radius=16,
                    )
                ],
                alignment=ft.MainAxisAlignment.END,
            )
        )
      else:
        meta = f" • {x.get('model')}" if x.get("model") else ""
        xabarlar_ustun.controls.append(
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            f"🍋 Limon AI{meta}",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color="#D9F23B",
                        ),
                        ft.Text(
                            matn, size=14, color="#F4F4F6", selectable=True
                        ),
                    ],
                    spacing=4,
                ),
                bgcolor="#1B1B1F",
                border=ft.Border.all(1, "#2A2A30"),
                padding=ft.Padding.all(14),
                border_radius=14,
            )
        )
    page.update()

  def menyuni_almashtir(e=None):
    nonlocal menyu_ochiq
    menyu_ochiq = not menyu_ochiq
    yon_panel.visible = menyu_ochiq
    page.update()

  def suhbatni_tanla(sid):
    nonlocal menyu_ochiq
    state["joriy_id"] = sid
    menyu_ochiq = False
    yon_panel.visible = False
    suhbatlarni_saqlash(state)
    suhbatlar_royxatini_chiz()
    xabarlarni_chiz()

  def yangi_suhbat(e=None):
    nonlocal menyu_ochiq
    yangi_id = f"s_{int(time.time() * 1000)}"
    state["suhbatlar"].insert(
        0, {"id": yangi_id, "sarlavha": "Yangi suhbat", "xabarlar": []}
    )
    state["joriy_id"] = yangi_id
    menyu_ochiq = False
    yon_panel.visible = False
    suhbatlarni_saqlash(state)
    suhbatlar_royxatini_chiz()
    xabarlarni_chiz()

  def suhbatni_ochir(e=None):
    if len(state["suhbatlar"]) == 1:
      state["suhbatlar"][0]["xabarlar"] = []
      state["suhbatlar"][0]["sarlavha"] = "Yangi suhbat"
    else:
      state["suhbatlar"] = [
          s for s in state["suhbatlar"] if s["id"] != state["joriy_id"]
      ]
      state["joriy_id"] = state["suhbatlar"][0]["id"]
    suhbatlarni_saqlash(state)
    suhbatlar_royxatini_chiz()
    xabarlarni_chiz()

  def ovozni_almashtir(e):
    nonlocal ovoz_yoniq
    ovoz_yoniq = not ovoz_yoniq
    ovoz_matn.value = "🔊 Ovoz" if ovoz_yoniq else "🔇 O'chiq"
    ovoz_matn.color = "#D9F23B" if ovoz_yoniq else "#9CA3AF"
    page.update()

  def yuborish(e=None):
    savol = (kiritish_maydon.value or "").strip()
    if not savol:
      return
    kiritish_maydon.value = ""
    kiritish_maydon.disabled = True
    holat_matn.value = "O'ylayapti..."
    holat_matn.color = "#D9F23B"

    s = joriy_suhbat()
    sid = s["id"]
    if not s.get("xabarlar"):
      s["sarlavha"] = sarlavha_yasa(savol)
    s.setdefault("xabarlar", []).append({"rol": "user", "matn": savol})
    tarix_nusxa = list(s["xabarlar"][:-1])
    suhbatlarni_saqlash(state)
    suhbatlar_royxatini_chiz()
    xabarlarni_chiz()

    def _ish():
      try:
        model_nomi, javob = limon_sorash(savol, tarix_nusxa)
        for item in state["suhbatlar"]:
          if item["id"] == sid:
            item["xabarlar"].append(
                {"rol": "assistant", "matn": javob, "model": model_nomi}
            )
            break
        suhbatlarni_saqlash(state)
        if ovoz_yoniq:
          ovoz_yarat(javob)
        holat_matn.value = "Tayyor"
        holat_matn.color = "#4ADE80"
      except Exception as ex:
        for item in state["suhbatlar"]:
          if item["id"] == sid:
            item["xabarlar"].append(
                {"rol": "assistant", "matn": f"Xato: {ex}", "model": ""}
            )
            break
        holat_matn.value = "Xato"
        holat_matn.color = "#F87171"
      finally:
        kiritish_maydon.disabled = False
        if state["joriy_id"] == sid:
          xabarlarni_chiz()
        page.update()

    threading.Thread(target=_ish, daemon=True).start()

  kiritish_maydon.on_submit = yuborish
  qidiruv_maydon.on_change = lambda e: suhbatlar_royxatini_chiz()

  yon_panel = ft.Container(
      visible=False,
      content=ft.Column(
          controls=[
              ft.Row(
                  controls=[
                      ft.Text(
                          "Suhbatlar",
                          size=15,
                          weight=ft.FontWeight.BOLD,
                          color="#D9F23B",
                      ),
                      ft.ElevatedButton(
                          "+ Yangi",
                          on_click=yangi_suhbat,
                          bgcolor="#D9F23B",
                          color="#141416",
                      ),
                  ],
                  alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
              ),
              qidiruv_maydon,
              suhbatlar_ustun,
              ft.OutlinedButton(
                  "🗑️ Suhbatni o'chirish", on_click=suhbatni_ochir
              ),
          ],
          spacing=10,
          expand=True,
      ),
      width=230,
      bgcolor="#101012",
      padding=12,
  )

  asosiy_panel = ft.Container(
      content=ft.Column(
          controls=[
              ft.Row(
                  controls=[
                      ft.IconButton(
                          icon=ft.Icons.MENU_ROUNDED,
                          icon_color="#D9F23B",
                          on_click=menyuni_almashtir,
                      ),
                      sarlavha_matn,
                      ft.TextButton(
                          content=ovoz_matn, on_click=ovozni_almashtir
                      ),
                      holat_matn,
                  ],
                  spacing=4,
              ),
              ft.Divider(height=1, color="#26262C"),
              xabarlar_ustun,
              ft.Row(
                  controls=[
                      kiritish_maydon,
                      ft.IconButton(
                          icon=ft.Icons.SEND_ROUNDED,
                          bgcolor="#D9F23B",
                          icon_color="#141416",
                          on_click=yuborish,
                      ),
                  ]
              ),
          ],
          spacing=10,
          expand=True,
      ),
      expand=True,
      padding=12,
  )

  page.add(
      ft.Row(controls=[yon_panel, asosiy_panel], expand=True, spacing=0)
  )
  suhbatlar_royxatini_chiz()
  xabarlarni_chiz()


if __name__ == "__main__":
  ft.run(main)
