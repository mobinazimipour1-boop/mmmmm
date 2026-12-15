# JARVIS MOBIN azimi pour - Version 12.0
# Windows 10 desktop assistant with local Wi-Fi Android companion integration.
# The companion exposes a strict safe-command allowlist and never reads personal files.

import json
import queue
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import urllib.request
import urllib.error

try:
    import sounddevice as sd
    import speech_recognition as sr
    VOICE_INPUT_AVAILABLE = True
except Exception:
    VOICE_INPUT_AVAILABLE = False

try:
    import pyttsx3
    TTS_AVAILABLE = True
except Exception:
    TTS_AVAILABLE = False

BLUETOOTH_TOOLS_AVAILABLE = bool(shutil.which("powershell.exe") or shutil.which("powershell"))


APP_NAME = "JARVIS MOBIN azimi pour"
VERSION = "12.0"
BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "jarvis_memory.json"

BG = "#050B16"
PANEL = "#0A1728"
PANEL2 = "#10243A"
BLUE = "#29C8FF"
CYAN = "#65E8FF"
WHITE = "#EAF8FF"
MUTED = "#819CB2"
GREEN = "#4BE3A2"
YELLOW = "#FFD166"
RED = "#FF7777"

ui_queue = queue.Queue()
phone_api = {"base_url": None, "token": None}
clap_stop = threading.Event()
clap_thread = None
clap_enabled = True
clap_lock = threading.Lock()


def load_memory():
    try:
        if MEMORY_FILE.exists():
            data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("notes", [])
                return data
    except Exception:
        pass
    return {"notes": []}


memory = load_memory()


def save_memory():
    try:
        MEMORY_FILE.write_text(
            json.dumps(memory, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        return True
    except Exception:
        return False


def get_response(message):
    text = message.strip()
    low = text.lower()

    if not text:
        return "پیامی دریافت نکردم."
    if any(w in low for w in ("اسکن بلوتوث", "جستجوی بلوتوث", "دستگاه‌های بلوتوث", "دستگاه های بلوتوث", "فهرست بلوتوث", "لیست بلوتوث", "bluetooth scan", "scan bluetooth", "bluetooth devices")):
        return "در حال بررسی فهرست دستگاه‌های بلوتوث ثبت‌شده در ویندوز هستم."
    if any(w in low for w in ("تنظیمات بلوتوث", "باز کردن بلوتوث", "bluetooth settings", "open bluetooth")):
        return "در حال باز کردن تنظیمات بلوتوث ویندوز هستم."
    if any(w in low for w in ("سلام", "درود", "hello", "hi", "hey")):
        return f"سلام! من {APP_NAME} هستم. آماده دریافت فرمانم."
    if any(w in low for w in ("ساعت", "time")):
        return "ساعت فعلی: " + datetime.now().strftime("%H:%M:%S")
    if any(w in low for w in ("تاریخ", "امروز", "date", "today")):
        return "تاریخ سیستم: " + datetime.now().strftime("%Y-%m-%d")
    if any(w in low for w in ("اسمت", "اسم تو", "who are you", "your name")):
        return f"من {APP_NAME}، دستیار شخصی نسخه ۱۲.۰ هستم."
    if any(w in low for w in ("خوبی", "حالت چطوره", "how are you")):
        return "همه سیستم‌های اصلی آماده‌اند. منتظر فرمان بعدی هستم."
    if low.startswith("یادداشت ") or low.startswith("remember "):
        note = text.split(" ", 1)[1].strip()
        if note:
            memory.setdefault("notes", []).append({
                "text": note,
                "created": datetime.now().isoformat(timespec="seconds")
            })
            return ("ذخیره شد: " + note) if save_memory() else "ذخیره یادداشت ناموفق بود."
    if any(w in low for w in ("یادداشت‌ها", "یادداشت ها", "show notes", "my notes")):
        notes = memory.get("notes", [])
        if not notes:
            return "هنوز یادداشتی ذخیره نشده است."
        return "یادداشت‌های ذخیره‌شده:\n" + "\n".join(
            f"• {item.get('text', '')}" for item in notes[-10:]
        )
    if any(w in low for w in ("پاک کردن یادداشت", "clear notes", "delete notes")):
        if messagebox.askyesno("تأیید", "همه یادداشت‌های محلی پاک شوند؟"):
            memory["notes"] = []
            return "یادداشت‌های محلی پاک شدند." if save_memory() else "پاک‌کردن ناموفق بود."
        return "عملیات لغو شد."
    if low in ("exit", "quit", "خروج", "بستن"):
        return "برای بستن برنامه از دکمه EXIT استفاده کن."
    return (
        "پیامت را دریافت کردم. مغز گفت‌وگوی آنلاین هنوز متصل نیست؛ "
        "فعلاً فرمان‌های پایه، ساعت، تاریخ و حافظه محلی فعال‌اند."
    )


def speak_text(text, language):
    if not TTS_AVAILABLE:
        return
    try:
        engine = pyttsx3.init()
        wanted = "fa" if language == "فارسی" else "en"
        for voice in engine.getProperty("voices"):
            details = (str(getattr(voice, "id", "")) + " " +
                       str(getattr(voice, "name", ""))).lower()
            if wanted in details:
                engine.setProperty("voice", voice.id)
                break
        engine.setProperty("rate", 175)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception:
        pass


def http_json_request(base_url, path, payload, token=None, timeout=6):
    """Send one authenticated JSON request to the local JARVIS Mobile companion."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        base_url.rstrip("/") + path, data=body, headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(64 * 1024)
        result = json.loads(raw.decode("utf-8"))
        if not isinstance(result, dict):
            return None, "پاسخ برنامهٔ گوشی معتبر نیست."
        if not result.get("ok", False):
            return None, str(result.get("error") or "درخواست توسط گوشی رد شد.")
        return result, None
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read(4096).decode("utf-8", errors="replace")
            parsed = json.loads(detail) if detail else {}
            message = parsed.get("error") if isinstance(parsed, dict) else detail
        except Exception:
            message = str(exc)
        return None, f"HTTP {exc.code}: {message or exc.reason}"
    except urllib.error.URLError as exc:
        return None, f"اتصال Wi-Fi برقرار نشد: {exc.reason}"
    except TimeoutError:
        return None, "زمان پاسخ گوشی تمام شد. برنامهٔ JARVIS Mobile را باز نگه دار."
    except Exception as exc:
        return None, str(exc)


def read_phone_status():
    if not phone_api.get("base_url") or not phone_api.get("token"):
        return {"connected": False, "message": "ابتدا از دکمهٔ WI-FI PHONE متصل شو."}
    result, error = http_json_request(
        phone_api["base_url"], "/command", {"command": "get_status"}, phone_api["token"]
    )
    if error:
        return {"error": error}
    return {"connected": True, **result}


def send_phone_command(command, **params):
    """Run only the allow-listed actions implemented by the Android companion."""
    if not phone_api.get("base_url") or not phone_api.get("token"):
        add_message("JARVIS", "گوشی متصل نیست. ابتدا دکمهٔ WI-FI PHONE را بزن.", "jarvis")
        return

    def worker():
        payload = {"command": command}
        payload.update(params)
        result, error = http_json_request(
            phone_api["base_url"], "/command", payload, phone_api["token"]
        )
        ui_queue.put(("phone_action_result", (command, result, error)))

    threading.Thread(target=worker, daemon=True).start()


root = tk.Tk()
root.title(f"{APP_NAME}  |  V{VERSION}")
root.geometry("1180x760")
root.minsize(900, 620)
root.configure(bg=BG)

# ---------- UI helpers ----------
def panel(parent, **kwargs):
    return tk.Frame(parent, bg=PANEL, highlightbackground="#173B55",
                    highlightthickness=1, **kwargs)


def label(parent, text, size=10, color=WHITE, bold=False, **kwargs):
    return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                    font=("Segoe UI", size, "bold" if bold else "normal"),
                    **kwargs)


def add_message(sender, message, tag="jarvis"):
    chat.configure(state="normal")
    chat.insert("end", sender + "\n", tag)
    chat.insert("end", message + "\n\n", "body")
    chat.see("end")
    chat.configure(state="disabled")


def set_status(text, color=GREEN):
    status_label.config(text="● " + text, fg=color)


def process_message(message, source="YOU"):
    if not message.strip():
        return
    low = message.strip().lower()
    wants_bluetooth_scan = any(
        word in low for word in (
            "اسکن بلوتوث", "جستجوی بلوتوث", "دستگاه‌های بلوتوث",
            "دستگاه های بلوتوث", "فهرست بلوتوث", "لیست بلوتوث",
            "bluetooth scan", "scan bluetooth", "bluetooth devices"
        )
    )
    wants_bluetooth_settings = any(
        word in low for word in (
            "تنظیمات بلوتوث", "باز کردن بلوتوث",
            "bluetooth settings", "open bluetooth"
        )
    )
    add_message(source, message, "user")
    phone_action = None
    if any(term in low for term in ("فضای خالی گوشی", "حافظه خالی گوشی", "حافظه گوشی", "free phone storage")):
        phone_action = ("get_storage", {})
    elif any(term in low for term in ("وضعیت گوشی", "مشخصات گوشی", "phone status")):
        phone_action = ("get_status", {})
    elif any(term in low for term in ("صدای گوشی زیاد", "بلندتر کردن صدای گوشی", "phone volume up")):
        phone_action = ("volume_up", {})
    elif any(term in low for term in ("صدای گوشی کم", "کمتر کردن صدای گوشی", "phone volume down")):
        phone_action = ("volume_down", {})
    elif low.startswith("باز کردن برنامه "):
        package_name = message[len("باز کردن برنامه "):].strip()
        phone_action = ("open_app", {"package": package_name}) if package_name else None
    elif low.startswith("open app "):
        package_name = message[len("open app "):].strip()
        phone_action = ("open_app", {"package": package_name}) if package_name else None

    answer = "درخواست امن به گوشی ارسال شد." if phone_action else get_response(message)
    add_message("JARVIS", answer, "jarvis")
    if phone_action:
        send_phone_command(phone_action[0], **phone_action[1])
    if wants_bluetooth_scan:
        root.after(150, scan_bluetooth)
    elif wants_bluetooth_settings:
        root.after(150, open_bluetooth_settings)
    if speak_var.get():
        stop_clap_listener()
        def speak_and_resume():
            speak_text(answer, language_var.get())
            if clap_enabled:
                ui_queue.put(("resume_clap", None))
        threading.Thread(target=speak_and_resume, daemon=True).start()


def send_message(event=None):
    message = entry.get().strip()
    if message:
        entry.delete(0, "end")
        process_message(message)
    return "break"


def voice_error(message):
    add_message("JARVIS", message, "jarvis")
    set_status("SYSTEM ONLINE", GREEN)
    mic_button.config(state="normal")
    if clap_enabled:
        root.after(500, start_clap_listener)


def voice_result(text):
    process_message(text, "YOU (VOICE)")
    set_status("SYSTEM ONLINE", GREEN)
    mic_button.config(state="normal")
    if clap_enabled:
        root.after(500, start_clap_listener)


def stop_clap_listener():
    """Ask the background clap detector to release the microphone."""
    global clap_thread
    clap_stop.set()
    current = clap_thread
    if current and current.is_alive() and current is not threading.current_thread():
        current.join(timeout=1.2)


def start_clap_listener():
    """Detect two short loud transients locally; audio is never saved or uploaded."""
    global clap_thread
    if not VOICE_INPUT_AVAILABLE or not clap_enabled or clap_stop.is_set() is False and clap_thread and clap_thread.is_alive():
        return
    clap_stop.clear()

    def listen():
        import time
        import numpy as np
        clap_times = []
        last_clap = 0.0

        def callback(indata, frames, time_info, status):
            nonlocal last_clap, clap_times
            if clap_stop.is_set():
                raise sd.CallbackStop
            samples = indata[:, 0]
            peak = float(np.max(np.abs(samples)))
            rms = float(np.sqrt(np.mean(samples * samples)))
            now = time.monotonic()
            # Thresholds are adjustable for different microphones and room noise.
            if peak >= 0.58 and rms >= 0.045 and now - last_clap >= 0.16:
                last_clap = now
                clap_times = [t for t in clap_times if now - t <= 1.35]
                clap_times.append(now)
                if len(clap_times) >= 2:
                    clap_times = []
                    ui_queue.put(("double_clap", None))
                    raise sd.CallbackStop

        try:
            with sd.InputStream(samplerate=16000, channels=1, dtype="float32",
                                blocksize=512, callback=callback):
                while not clap_stop.wait(0.08):
                    pass
        except sd.CallbackStop:
            pass
        except Exception as exc:
            ui_queue.put(("clap_error", str(exc)))
        finally:
            clap_stop.set()

    clap_stop.clear()
    clap_thread = threading.Thread(target=listen, daemon=True)
    clap_thread.start()
    set_status("CLAP WAKE ACTIVE", GREEN)


def toggle_clap_wake():
    global clap_enabled
    clap_enabled = bool(clap_var.get())
    if clap_enabled:
        start_clap_listener()
        add_message("JARVIS", "فعال‌سازی با دو دست‌زدن روشن شد.", "jarvis")
    else:
        stop_clap_listener()
        set_status("CLAP WAKE OFF", YELLOW)
        add_message("JARVIS", "فعال‌سازی با دست‌زدن خاموش شد.", "jarvis")


def on_double_clap():
    stop_clap_listener()
    set_status("WAKE DETECTED", GREEN)
    greeting = "سلام رئیس! آماده دریافت فرمان هستم."
    add_message("JARVIS", greeting, "jarvis")

    def greet_then_listen():
        if speak_var.get():
            speak_text(greeting, language_var.get())
        ui_queue.put(("wake_listen", None))

    threading.Thread(target=greet_then_listen, daemon=True).start()


def start_microphone():
    stop_clap_listener()
    if not VOICE_INPUT_AVAILABLE:
        voice_error("کتابخانه‌های صدا نصب نیستند؛ نصب sounddevice و SpeechRecognition را بررسی کن.")
        return
    mic_button.config(state="disabled")
    set_status("LISTENING...", YELLOW)
    add_message("JARVIS", "در حال گوش دادن؛ تا ۵ ثانیه صحبت کن...", "jarvis")
    lang_code = "fa-IR" if language_var.get() == "فارسی" else "en-US"

    def record():
        try:
            recording = sd.rec(5 * 16000, samplerate=16000, channels=1, dtype="int16")
            sd.wait()
            audio = sr.AudioData(recording.tobytes(), 16000, 2)
            recognized = sr.Recognizer().recognize_google(audio, language=lang_code)
            ui_queue.put(("voice_ok", recognized))
        except sr.UnknownValueError:
            ui_queue.put(("voice_error", "گفتار تشخیص داده نشد؛ دوباره امتحان کن."))
        except sr.RequestError:
            ui_queue.put(("voice_error", "سرویس تشخیص گفتار در دسترس نیست؛ اینترنت را بررسی کن."))
        except Exception as exc:
            ui_queue.put(("voice_error", f"خطای میکروفون: {exc}"))

    threading.Thread(target=record, daemon=True).start()


def refresh_phone():
    if not phone_api.get("token"):
        phone_status.config(text="ابتدا گوشی را از طریق WI-FI PHONE متصل کن.", fg=YELLOW)
        return
    phone_button.config(state="disabled")
    phone_status.config(text="در حال دریافت وضعیت گوشی از طریق Wi-Fi...", fg=YELLOW)

    def worker():
        result = read_phone_status()
        ui_queue.put(("phone_result", result))

    threading.Thread(target=worker, daemon=True).start()


def connect_wifi_phone():
    address = simpledialog.askstring(
        "اتصال امن JARVIS Mobile",
        "در برنامهٔ JARVIS Mobile، نشانی IP و PORT را ببین.\n"
        "آن را به شکل IP:PORT وارد کن (مثلاً 192.168.1.6:8765):",
        parent=root
    )
    if not address:
        return
    address = address.strip().replace("http://", "").rstrip("/")
    if ":" not in address or any(ch.isspace() for ch in address) or "/" in address:
        messagebox.showerror("آدرس نامعتبر", "آدرس باید به شکل IP:PORT باشد.")
        return
    base_url = "http://" + address
    pin = simpledialog.askstring(
        "کد جفت‌سازی",
        "کد شش‌رقمی نمایش‌داده‌شده در برنامهٔ JARVIS Mobile را وارد کن:",
        parent=root
    )
    if not pin:
        return
    pin = pin.strip()
    if not (pin.isdigit() and len(pin) == 6):
        messagebox.showerror("کد نامعتبر", "کد باید دقیقاً ۶ رقم باشد.")
        return
    phone_status.config(text="در حال جفت‌سازی از طریق شبکهٔ محلی...", fg=YELLOW)

    def worker():
        result, error = http_json_request(base_url, "/pair", {"code": pin}, timeout=6)
        ui_queue.put(("wifi_result", (base_url, result, error)))

    threading.Thread(target=worker, daemon=True).start()


def show_phone_controls():
    if not phone_api.get("token"):
        messagebox.showinfo("JARVIS Mobile", "ابتدا گوشی را با دکمهٔ WI-FI PHONE متصل کن.")
        return
    win = tk.Toplevel(root)
    win.title("JARVIS | Safe phone controls")
    win.geometry("430x360")
    win.configure(bg=BG)
    win.transient(root)
    tk.Label(win, text="SAFE PHONE CONTROLS", bg=BG, fg=CYAN,
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=18, pady=(18, 6))
    tk.Label(win,
             text="فقط فرمان‌های محدود و مجاز؛ بدون دسترسی به فایل‌های شخصی، به‌روزرسانی، پاک‌سازی یا بازنشانی گوشی.",
             bg=BG, fg=MUTED, wraplength=390, justify="left",
             font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 12))

    button_style = {"bg": "#123A55", "fg": WHITE, "activebackground": "#1B587A",
                    "relief": "flat", "font": ("Segoe UI", 9, "bold"),
                    "pady": 8, "cursor": "hand2"}
    tk.Button(win, text="گزارش حافظهٔ آزاد گوشی", command=lambda: send_phone_command("get_storage"),
              **button_style).pack(fill="x", padx=18, pady=4)
    volume_row = tk.Frame(win, bg=BG)
    volume_row.pack(fill="x", padx=18, pady=4)
    tk.Button(volume_row, text="صدای رسانه −", command=lambda: send_phone_command("volume_down"),
              **button_style).pack(side="left", fill="x", expand=True, padx=(0, 4))
    tk.Button(volume_row, text="صدای رسانه +", command=lambda: send_phone_command("volume_up"),
              **button_style).pack(side="left", fill="x", expand=True, padx=(4, 0))

    tk.Label(win, text="بازکردن یک برنامه با نام بسته (Package name)", bg=BG, fg=WHITE,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18, pady=(14, 4))
    package_entry = tk.Entry(win, bg=PANEL2, fg=WHITE, insertbackground=CYAN,
                             relief="flat", font=("Segoe UI", 10))
    package_entry.pack(fill="x", padx=18, ipady=7)
    def open_package():
        package = package_entry.get().strip()
        if not package or len(package) > 180:
            messagebox.showwarning("نام برنامه", "نام بستهٔ برنامه را وارد کن.", parent=win)
            return
        send_phone_command("open_app", package=package)
    tk.Button(win, text="OPEN APP", command=open_package, **button_style).pack(fill="x", padx=18, pady=8)
    tk.Label(win, text="فقط صدای رسانه و بازکردن برنامه‌ها فعال است. دسترسی به فایل‌ها یا فرمان‌های تخریبی وجود ندارد.",
             bg=BG, fg=MUTED, wraplength=390, justify="left",
             font=("Segoe UI", 8)).pack(anchor="w", padx=18, pady=(8, 14))


def scan_bluetooth():
    """List Bluetooth devices registered in Windows using built-in PowerShell."""
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        messagebox.showwarning(
            "PowerShell پیدا نشد",
            "ابزار Windows PowerShell در این ویندوز پیدا نشد؛ فهرست بلوتوث در دسترس نیست."
        )
        return

    bt_scan_button.config(state="disabled", text="CHECKING...")
    bluetooth_status.config(text="BLUETOOTH: CHECKING WINDOWS...", fg=YELLOW)
    add_message("JARVIS", "در حال خواندن فهرست دستگاه‌های بلوتوث ثبت‌شده در ویندوز...", "jarvis")

    def worker():
        script = (
            "$ErrorActionPreference='SilentlyContinue'; "
            "$items=@(Get-PnpDevice -Class Bluetooth | "
            "Where-Object {$_.FriendlyName} | "
            "Select-Object @{Name='name';Expression={$_.FriendlyName}}, "
            "@{Name='status';Expression={$_.Status}}, "
            "@{Name='id';Expression={$_.InstanceId}}); "
            "if ($items.Count -eq 0) {'[]'} "
            "else {ConvertTo-Json -InputObject $items -Compress -Depth 3}"
        )
        try:
            result = subprocess.run(
                [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                capture_output=True, text=True, timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            if result.returncode != 0:
                error = result.stderr.strip() or "خواندن فهرست بلوتوث ناموفق بود."
                ui_queue.put(("bluetooth_result", ([], error)))
                return
            raw = result.stdout.strip()
            devices = json.loads(raw) if raw else []
            if isinstance(devices, dict):
                devices = [devices]
            normalized = []
            for device in devices:
                if isinstance(device, dict):
                    normalized.append({
                        "name": str(device.get("name") or "Bluetooth device"),
                        "status": str(device.get("status") or "Unknown"),
                        "id": str(device.get("id") or "")
                    })
            ui_queue.put(("bluetooth_result", (normalized, None)))
        except subprocess.TimeoutExpired:
            ui_queue.put(("bluetooth_result", ([], "زمان بررسی بلوتوث تمام شد.")))
        except json.JSONDecodeError:
            ui_queue.put(("bluetooth_result", ([], "پاسخ PowerShell قابل‌خواندن نبود.")))
        except Exception as exc:
            ui_queue.put(("bluetooth_result", ([], str(exc))))

    threading.Thread(target=worker, daemon=True).start()


def open_bluetooth_settings():
    """Open Windows Bluetooth settings; pairing remains under user control."""
    try:
        subprocess.Popen(["explorer.exe", "ms-settings:bluetooth"])
        add_message("JARVIS", "تنظیمات بلوتوث ویندوز باز شد. اتصال و جفت‌سازی را خودت از همان‌جا تأیید کن.", "jarvis")
    except Exception as exc:
        messagebox.showerror("Bluetooth settings", f"بازکردن تنظیمات ناموفق بود:\n{exc}")


def show_bluetooth_results(devices):
    window = tk.Toplevel(root)
    window.title("JARVIS | Bluetooth devices")
    window.geometry("520x390")
    window.configure(bg=BG)
    window.transient(root)

    tk.Label(window, text="WINDOWS BLUETOOTH DEVICES", bg=BG, fg=CYAN,
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(16, 8))
    tk.Label(window, text="این‌ها دستگاه‌هایی هستند که ویندوز در بخش Bluetooth ثبت کرده است؛\n"
             "برای پیدا کردن و Pair کردن دستگاه جدید، تنظیمات ویندوز را باز کن.",
             bg=BG, fg=MUTED, justify="left", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 10))

    listing = tk.Listbox(window, bg=PANEL2, fg=WHITE, selectbackground="#087FB5",
                         font=("Segoe UI", 10), relief="flat", activestyle="none")
    listing.pack(fill="both", expand=True, padx=16, pady=4)
    for device in devices:
        listing.insert("end", f"{device['name']}    |    {device['status']}")

    tk.Button(window, text="OPEN WINDOWS BLUETOOTH SETTINGS",
              command=open_bluetooth_settings, bg="#087FB5", fg=WHITE,
              relief="flat", font=("Segoe UI", 9, "bold"), pady=9,
              cursor="hand2").pack(fill="x", padx=16, pady=14)


def handle_bluetooth_result(data):
    devices, error = data
    bt_scan_button.config(state="normal", text="BLUETOOTH DEVICES")
    if error:
        bluetooth_status.config(text="BLUETOOTH: CHECK ERROR", fg=RED)
        add_message("JARVIS", "بررسی بلوتوث انجام نشد: " + error, "jarvis")
        return
    if not devices:
        bluetooth_status.config(text="BLUETOOTH: NO REGISTERED DEVICES", fg=YELLOW)
        add_message("JARVIS", "دستگاه ثبت‌شده‌ای در فهرست Bluetooth ویندوز پیدا نشد. برای افزودن دستگاه جدید، تنظیمات بلوتوث را باز کن.", "jarvis")
        messagebox.showinfo("Bluetooth", "دستگاه ثبت‌شده‌ای پیدا نشد. برای جست‌وجو و افزودن دستگاه جدید، تنظیمات بلوتوث ویندوز را باز کن.")
        return
    bluetooth_status.config(text=f"BLUETOOTH: {len(devices)} DEVICE(S)", fg=GREEN)
    add_message("JARVIS", f"بررسی تمام شد؛ {len(devices)} دستگاه در فهرست ویندوز پیدا شد.", "jarvis")
    show_bluetooth_results(devices)


# ---------- Header ----------
header = tk.Frame(root, bg=PANEL, height=82)
header.pack(fill="x")
header.pack_propagate(False)

tk.Label(header, text="J.A.R.V.I.S", bg=PANEL, fg=CYAN,
         font=("Segoe UI", 26, "bold")).pack(side="left", padx=(24, 10), pady=16)
tk.Label(header, text=APP_NAME.upper(), bg=PANEL, fg=WHITE,
         font=("Segoe UI", 10, "bold")).pack(side="left", pady=(25, 0))

header_right = tk.Frame(header, bg=PANEL)
header_right.pack(side="right", padx=24)
status_label = tk.Label(header_right, text="● SYSTEM ONLINE", bg=PANEL, fg=GREEN,
                         font=("Segoe UI", 10, "bold"))
status_label.pack(anchor="e", pady=(18, 3))
tk.Label(header_right, text="PERSONAL AI  |  VERSION 12.0", bg=PANEL, fg=MUTED,
         font=("Segoe UI", 8)).pack(anchor="e")

# ---------- Main layout ----------
body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=16, pady=16)

left = panel(body, width=205)
left.pack(side="left", fill="y", padx=(0, 12))
left.pack_propagate(False)
label(left, "SYSTEM MODULES", 10, CYAN, True).pack(anchor="w", padx=15, pady=(18, 14))

modules = [
    ("◈", "VOICE ENGINE", "Microphone and speech"),
    ("▣", "LOCAL MEMORY", "Notes stored on PC"),
    ("▤", "PHONE LINK", "Local Wi-Fi companion"),
    ("⌘", "DESKTOP", "Windows assistant"),
    ("◇", "MINECRAFT", "Integration planned"),
]
for symbol, title, desc in modules:
    item = tk.Frame(left, bg=PANEL2)
    item.pack(fill="x", padx=10, pady=5)
    tk.Label(item, text=symbol, bg=PANEL2, fg=CYAN,
             font=("Segoe UI", 16, "bold")).pack(side="left", padx=9, pady=8)
    block = tk.Frame(item, bg=PANEL2)
    block.pack(side="left", fill="x", pady=7)
    tk.Label(block, text=title, bg=PANEL2, fg=WHITE,
             font=("Segoe UI", 8, "bold")).pack(anchor="w")
    tk.Label(block, text=desc, bg=PANEL2, fg=MUTED,
             font=("Segoe UI", 7)).pack(anchor="w")

label(left, "CONNECTION", 9, CYAN, True).pack(anchor="w", padx=15, pady=(22, 8))
tk.Button(left, text="PHONE STATUS", command=refresh_phone, bg="#123A55",
          fg=WHITE, activebackground="#1B587A", relief="flat",
          font=("Segoe UI", 9, "bold"), pady=9, cursor="hand2").pack(fill="x", padx=10, pady=4)
tk.Button(left, text="WI-FI PHONE", command=connect_wifi_phone, bg="#087FB5",
          fg=WHITE, activebackground="#1B587A", relief="flat",
          font=("Segoe UI", 9, "bold"), pady=9, cursor="hand2").pack(fill="x", padx=10, pady=4)
tk.Button(left, text="PHONE CONTROLS", command=show_phone_controls, bg="#24384B",
          fg=WHITE, relief="flat", font=("Segoe UI", 8, "bold"),
          pady=8, cursor="hand2").pack(fill="x", padx=10, pady=4)
bt_scan_button = tk.Button(left, text="BLUETOOTH DEVICES", command=scan_bluetooth,
                            bg="#087FB5", fg=WHITE, relief="flat",
                            font=("Segoe UI", 8, "bold"), pady=8, cursor="hand2")
bt_scan_button.pack(fill="x", padx=10, pady=4)
tk.Button(left, text="BLUETOOTH SETTINGS", command=open_bluetooth_settings,
          bg="#24384B", fg=WHITE, relief="flat", font=("Segoe UI", 8),
          pady=8, cursor="hand2").pack(fill="x", padx=10, pady=4)

center = tk.Frame(body, bg=BG)
center.pack(side="left", fill="both", expand=True)

welcome = panel(center)
welcome.pack(fill="x", pady=(0, 12))
tk.Label(welcome, text="◉  JARVIS CORE", bg=PANEL, fg=CYAN,
         font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(12, 3))
tk.Label(welcome, text="YOUR PERSONAL ASSISTANT IS READY",
         bg=PANEL, fg=WHITE, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=16)
tk.Label(welcome, text="Voice • Memory • Desktop • Android connection",
         bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(3, 12))

chat_panel = panel(center)
chat_panel.pack(fill="both", expand=True)
chat = scrolledtext.ScrolledText(
    chat_panel, bg="#071321", fg=WHITE, font=("Segoe UI", 10),
    insertbackground=CYAN, relief="flat", wrap="word",
    padx=15, pady=14, state="disabled"
)
chat.pack(fill="both", expand=True, padx=2, pady=2)
chat.tag_config("jarvis", foreground=CYAN, font=("Segoe UI", 9, "bold"))
chat.tag_config("user", foreground=GREEN, font=("Segoe UI", 9, "bold"))
chat.tag_config("body", foreground=WHITE, font=("Segoe UI", 10))

controls = tk.Frame(center, bg=PANEL)
controls.pack(fill="x", pady=(12, 0))
language_var = tk.StringVar(value="فارسی")
language_menu = tk.OptionMenu(controls, language_var, "فارسی", "English")
language_menu.config(bg="#173B58", fg=WHITE, activebackground="#245477",
                     activeforeground=WHITE, relief="flat", highlightthickness=0)
language_menu["menu"].config(bg=PANEL2, fg=WHITE)
language_menu.pack(side="left", padx=(9, 4), pady=9)

speak_var = tk.BooleanVar(value=True)
tk.Checkbutton(controls, text="Speak replies", variable=speak_var, bg=PANEL,
               fg=MUTED, selectcolor=PANEL2, activebackground=PANEL,
               activeforeground=WHITE, font=("Segoe UI", 8)).pack(side="left", padx=4)

entry = tk.Entry(controls, bg=PANEL2, fg=WHITE, insertbackground=CYAN,
                 font=("Segoe UI", 11), relief="flat")
entry.pack(side="left", fill="x", expand=True, padx=7, pady=10, ipady=9)
entry.bind("<Return>", send_message)

clap_var = tk.BooleanVar(value=True)
tk.Checkbutton(controls, text="👏👏 Clap wake", variable=clap_var,
               command=toggle_clap_wake, bg=PANEL, fg=CYAN,
               selectcolor=PANEL2, activebackground=PANEL,
               activeforeground=WHITE, font=("Segoe UI", 8)).pack(side="left", padx=5)

mic_button = tk.Button(controls, text="🎙", command=start_microphone,
                       bg="#174766", fg=WHITE, font=("Segoe UI", 13),
                       relief="flat", cursor="hand2", padx=11)
mic_button.pack(side="left", padx=4, pady=7)
tk.Button(controls, text="SEND", command=send_message, bg="#087FB5",
          fg="white", font=("Segoe UI", 9, "bold"), relief="flat",
          padx=15, pady=10, cursor="hand2").pack(side="right", padx=9)

right = panel(body, width=220)
right.pack(side="right", fill="y", padx=(12, 0))
right.pack_propagate(False)
label(right, "DEVICE MONITOR", 10, CYAN, True).pack(anchor="w", padx=14, pady=(18, 12))

phone_status = tk.Label(right, text="PHONE: NOT CHECKED", bg=PANEL, fg=YELLOW,
                        font=("Segoe UI", 9, "bold"), wraplength=185, justify="left")
phone_status.pack(anchor="w", padx=14, pady=(2, 10))
bluetooth_status = tk.Label(right, text="BLUETOOTH: TOOLS READY" if BLUETOOTH_TOOLS_AVAILABLE else "BLUETOOTH: POWERSHELL MISSING",
                            bg=PANEL, fg=GREEN if BLUETOOTH_TOOLS_AVAILABLE else YELLOW,
                            font=("Segoe UI", 8, "bold"), wraplength=185, justify="left")
bluetooth_status.pack(anchor="w", padx=14, pady=(0, 10))

def monitor_value(title, value):
    card = tk.Frame(right, bg=PANEL2)
    card.pack(fill="x", padx=10, pady=5)
    tk.Label(card, text=title, bg=PANEL2, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(8, 1))
    val = tk.Label(card, text=value, bg=PANEL2, fg=WHITE,
                   font=("Segoe UI", 10, "bold"), wraplength=180, justify="left")
    val.pack(anchor="w", padx=10, pady=(1, 8))
    return val

model_value = monitor_value("DEVICE MODEL", "—")
android_value = monitor_value("ANDROID VERSION", "—")
battery_value = monitor_value("BATTERY LEVEL", "—")
connection_value = monitor_value("CONNECTION", "LOCAL Wi-Fi")

label(right, "CAPABILITIES", 9, CYAN, True).pack(anchor="w", padx=14, pady=(20, 8))
for text in [
    "Voice input: " + ("READY" if VOICE_INPUT_AVAILABLE else "NOT INSTALLED"),
    "Speech output: " + ("READY" if TTS_AVAILABLE else "OPTIONAL"),
    "Local memory: READY",
    "Android companion: LOCAL Wi-Fi",
    "Bluetooth devices: " + ("WINDOWS" if BLUETOOTH_TOOLS_AVAILABLE else "UNAVAILABLE"),
]:
    tk.Label(right, text="• " + text, bg=PANEL, fg=MUTED,
             font=("Segoe UI", 8), wraplength=190, justify="left").pack(anchor="w", padx=14, pady=3)

footer = tk.Frame(root, bg=BG)
footer.pack(fill="x", padx=20, pady=(0, 9))
tk.Label(footer, text="JARVIS 12.0  |  Publisher: Mobin Azimi Pour  |  Creators: Mobin Azimi Pour & ChatGPT",
         bg=BG, fg=MUTED, font=("Segoe UI", 7)).pack(side="left")
tk.Button(footer, text="EXIT", command=root.destroy, bg="#24384B", fg=WHITE,
          relief="flat", font=("Segoe UI", 8, "bold"), padx=12, pady=5).pack(side="right")


def handle_phone_result(result):
    phone_button.config(state="normal")
    if result.get("error"):
        phone_status.config(text="PHONE ERROR: " + result["error"], fg=RED)
        connection_value.config(text="Wi-Fi error")
        return
    if not result.get("connected"):
        phone_status.config(text=result.get("message", "گوشی متصل نیست."), fg=YELLOW)
        model_value.config(text="—")
        android_value.config(text="—")
        battery_value.config(text="—")
        return
    phone_status.config(text="● PHONE CONNECTED (LOCAL Wi-Fi)", fg=GREEN)
    model_value.config(text=result.get("model", "Android"))
    android_value.config(text=result.get("android", "Unknown"))
    battery_value.config(text=str(result.get("battery_percent", "Unknown")) + "%")
    connection_value.config(text="Authenticated Wi-Fi")
    free_gb = result.get("free_storage_gb")
    if free_gb is not None:
        add_message("JARVIS", f"حافظهٔ آزاد گوشی: {free_gb} گیگابایت.", "jarvis")


def handle_wifi_result(data):
    base_url, result, error = data
    if error:
        phone_status.config(text="Wi-Fi: " + error, fg=RED)
        return
    phone_api["base_url"] = base_url
    phone_api["token"] = result.get("token")
    phone_status.config(text="جفت‌سازی موفق؛ در حال بررسی گوشی...", fg=GREEN)
    add_message("JARVIS", "اتصال امن محلی برقرار شد. هیچ دسترسی به فایل‌های شخصی درخواست نشده است.", "jarvis")
    refresh_phone()


def handle_phone_action_result(data):
    command, result, error = data
    if error:
        add_message("JARVIS", "فرمان گوشی انجام نشد: " + error, "jarvis")
        return
    if command in ("get_storage",):
        add_message("JARVIS", f"حافظهٔ آزاد گوشی: {result.get('free_storage_gb', 'نامشخص')} گیگابایت.", "jarvis")
    elif command == "get_status":
        add_message("JARVIS", "وضعیت گوشی دریافت شد.", "jarvis")
        handle_phone_result({"connected": True, **result})
    elif command in ("volume_up", "volume_down", "set_media_volume"):
        add_message("JARVIS", f"صدای رسانهٔ گوشی: {result.get('music_volume', '?')} از {result.get('music_volume_max', '?')}.", "jarvis")
    elif command == "open_app":
        add_message("JARVIS", result.get("message", "درخواست بازکردن برنامه ارسال شد."), "jarvis")


def poll_ui_queue():
    try:
        while True:
            kind, value = ui_queue.get_nowait()
            if kind == "voice_ok":
                voice_result(value)
            elif kind == "voice_error":
                voice_error(value)
            elif kind == "phone_result":
                handle_phone_result(value)
            elif kind == "wifi_result":
                handle_wifi_result(value)
            elif kind == "phone_action_result":
                handle_phone_action_result(value)
            elif kind == "bluetooth_result":
                handle_bluetooth_result(value)
            elif kind == "double_clap":
                on_double_clap()
            elif kind == "wake_listen":
                start_microphone()
            elif kind == "clap_error":
                set_status("CLAP SENSOR ERROR", RED)
                add_message("JARVIS", "حسگر دست‌زدن فعال نشد: " + str(value), "jarvis")
            elif kind == "resume_clap":
                start_clap_listener()
    except queue.Empty:
        pass
    if root.winfo_exists():
        root.after(100, poll_ui_queue)


# Button reference used by the refresh worker callback.
phone_button = None
# The left-side refresh button is also available through this alias.
for child in left.winfo_children():
    if isinstance(child, tk.Button) and child.cget("text") == "PHONE STATUS":
        phone_button = child
        break


add_message(
    "JARVIS",
    f"سلام! {APP_NAME} نسخه ۱۲.۰ آماده است.\n"
    "برای بیدارکردن جارویس دو بار دست بزن؛ سپس فرمانت را بگو.\n"
    "برای دیدن دستگاه‌های بلوتوث ثبت‌شده، بگو «فهرست بلوتوث» یا دکمه BLUETOOTH DEVICES را بزن.\n"
    "همچنین می‌توانی «ساعت»، «تاریخ»، «یادداشت ...» یا «یادداشت‌ها» را امتحان کنی.\n"
    "برای اتصال گوشی، برنامهٔ JARVIS Mobile را روی همان Wi-Fi باز کن و دکمه WI-FI PHONE را بزن.\n"
    "دسترسی به فایل‌های شخصی، به‌روزرسانی، پاک‌کردن یا بازنشانی گوشی در این نسخه وجود ندارد.",
    "jarvis"
)
root.after(100, poll_ui_queue)
if VOICE_INPUT_AVAILABLE:
    root.after(900, start_clap_listener)
else:
    clap_var.set(False)
    clap_enabled = False
    add_message("JARVIS", "برای Clap Wake ابتدا sounddevice و SpeechRecognition را نصب کن.", "jarvis")
root.mainloop()
