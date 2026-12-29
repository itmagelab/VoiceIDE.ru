#!/usr/bin/env python3
"""Список экранов сайта, проверка и съёмка скриншотов VoiceIDE.

Единый источник правды — screenshots.json в корне репозитория.

Команды для человека (ручная съёмка):
  python3 tools/screenshots/gen.py list
  python3 tools/screenshots/gen.py check [--strict]
  python3 tools/screenshots/gen.py capture chats review-diff
  python3 tools/screenshots/gen.py capture --all [--avd Pixel_10a] [--apk app-debug.apk]

Команды для агента (самостоятельное управление эмулятором после входа):
  python3 tools/screenshots/gen.py launch
  python3 tools/screenshots/gen.py ui [--json]
  python3 tools/screenshots/gen.py tap "Chats" | tap 540 1200
  python3 tools/screenshots/gen.py type "Add a Usage section"
  python3 tools/screenshots/gen.py key back
  python3 tools/screenshots/gen.py swipe 540 1800 540 600
  python3 tools/screenshots/gen.py wait "Pull request is open" --timeout 300
  python3 tools/screenshots/gen.py snap pull-request

Зависимости для check/list/ui/управления: только стандартная библиотека Python 3
и adb. Для capture/snap нужен Android-эмулятор с debug-сборкой
com.voiceide.app.debug. snap проверяет маркеры экрана из verify и запрещённые
шаблоны и сохраняет снимок как approved; агент затем просматривает картинку
глазами перед публикацией.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "screenshots.json"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
METADATA_CHUNKS = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
FORBIDDEN_STATUSES = {"legacy", "needs-reshoot"}


class CheckError(Exception):
    """Ошибка согласованности манифеста или файлов."""


def log(message: str = "") -> None:
    print(message, file=sys.stderr, flush=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CheckError(f"Не найден {path.relative_to(ROOT)}") from exc
    except json.JSONDecodeError as exc:
        raise CheckError(f"Некорректный JSON в {path.relative_to(ROOT)}: {exc}") from exc


def write_manifest(manifest: dict, path: Path = MANIFEST_PATH) -> None:
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def png_chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    if not data.startswith(PNG_SIGNATURE):
        raise CheckError("файл не является PNG")
    chunks: list[tuple[bytes, bytes]] = []
    pos = len(PNG_SIGNATURE)
    while pos < len(data):
        if pos + 8 > len(data):
            raise CheckError("обрезанный PNG-чанк")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        body_start = pos + 8
        body_end = body_start + length
        if body_end + 4 > len(data):
            raise CheckError("обрезанный PNG-чанк")
        chunks.append((ctype, data[pos:pos + 12 + length]))
        pos = body_end + 4
        if ctype == b"IEND":
            break
    return chunks


def png_size(data: bytes) -> tuple[int, int]:
    chunks = png_chunks(data)
    for ctype, raw in chunks:
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", raw[8:16])
            return width, height
    raise CheckError("в PNG нет IHDR")


def png_metadata_chunks(data: bytes) -> list[str]:
    return [
        ctype.decode("latin1")
        for ctype, _raw in png_chunks(data)
        if ctype in METADATA_CHUNKS
    ]


def strip_png_metadata(data: bytes) -> bytes:
    """Убирает текстовые/EXIF/time-чанки, сохраняя пиксели без изменений."""
    png_chunks(data)  # заодно проверяет целостность структуры
    out = bytearray(PNG_SIGNATURE)
    for ctype, raw in png_chunks(data):
        if ctype in METADATA_CHUNKS:
            continue
        out += raw
    return bytes(out)


def check_png(path: Path, expected_size: tuple[int, int] | None, *, reject_metadata: bool) -> tuple[int, int]:
    if not path.is_file():
        raise CheckError(f"файл не найден: {path.relative_to(ROOT)}")
    data = path.read_bytes()
    chunks = png_chunks(data)
    width, height = png_size(data)
    if expected_size and (width, height) != tuple(expected_size):
        raise CheckError(
            f"{path.relative_to(ROOT)}: размер {width}×{height}, ожидается "
            f"{expected_size[0]}×{expected_size[1]}"
        )
    if reject_metadata:
        metadata = png_metadata_chunks(data)
        if metadata:
            raise CheckError(
                f"{path.relative_to(ROOT)}: найдены метаданные PNG "
                f"({', '.join(metadata)}); переснимите через capture"
            )
    if not any(ctype == b"IEND" for ctype, _ in chunks):
        raise CheckError(f"{path.relative_to(ROOT)}: нет чанка IEND")
    return width, height


def i18n_keys(path: Path) -> dict[str, set[str]]:
    text = path.read_text(encoding="utf-8")
    start = text.find("const I18N")
    if start < 0:
        raise CheckError(f"в {path.relative_to(ROOT)} не найден объект I18N")
    body = text[start:]
    result: dict[str, set[str]] = {}
    for match in re.finditer(r"(?m)^  (ru|en):\s*\{", body):
        lang = match.group(1)
        pos = match.end()
        depth = 1
        while pos < len(body) and depth:
            char = body[pos]
            if char in "'\"`":
                quote = char
                pos += 1
                while pos < len(body):
                    if body[pos] == "\\":
                        pos += 2
                        continue
                    if body[pos] == quote:
                        break
                    pos += 1
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
            pos += 1
        block = body[match.end():pos - 1]
        keys = {
            key
            for _quote, key in re.findall(
                r"(?m)^\s*(['\"])([^'\"]+)\1\s*:", block
            )
        }
        result[lang] = keys
    if set(result) != {"ru", "en"}:
        raise CheckError(f"в {path.relative_to(ROOT)} не найдены словари I18N.ru и I18N.en")
    return result


def jsonld_app(html_text: str) -> dict:
    match = re.search(
        r'<script\s+type="application/ld\+json">\s*(.*?)\s*</script>',
        html_text,
        re.S,
    )
    if not match:
        raise CheckError("в index.html не найден JSON-LD")
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise CheckError(f"в index.html некорректный JSON-LD: {exc}") from exc
    graph = data.get("@graph", [data]) if isinstance(data, dict) else data
    for item in graph:
        if isinstance(item, dict) and item.get("@type") == "SoftwareApplication":
            return item
    raise CheckError("в JSON-LD не найден SoftwareApplication")


def validate_manifest(manifest: dict, *, strict: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    def fail(message: str) -> None:
        errors.append(message)

    def warn(message: str) -> None:
        warnings.append(message)

    site = manifest.get("site", {})
    base_url = site.get("baseUrl", "")
    if not base_url:
        fail("site.baseUrl не задан")

    screens = manifest.get("screens")
    if not isinstance(screens, list) or not screens:
        fail("screens должен быть непустым списком")
        return errors, warnings

    capture = manifest.get("capture", {})
    expected_size = capture.get("size")
    if not (isinstance(expected_size, list) and len(expected_size) == 2 and all(isinstance(v, int) and v > 0 for v in expected_size)):
        fail("capture.size должен быть [ширина, высота]")
        expected_size = None

    privacy = manifest.get("privacy", {})
    patterns = privacy.get("forbiddenPatterns", [])
    if not isinstance(patterns, list) or not patterns:
        fail("privacy.forbiddenPatterns должен быть непустым списком")
    else:
        for raw in patterns:
            try:
                re.compile(raw)
            except re.error as exc:
                fail(f"некорректный regex в privacy.forbiddenPatterns: {raw!r}: {exc}")

    ids: set[str] = set()
    files: set[str] = set()
    orders: set[int] = set()
    for index, screen in enumerate(screens, start=1):
        if not isinstance(screen, dict):
            fail(f"screens[{index}] должен быть объектом")
            continue
        sid = screen.get("id")
        if not isinstance(sid, str) or not sid:
            fail(f"screens[{index}]: не задан id")
            sid = f"#{index}"
        elif sid in ids:
            fail(f"повторяется id экрана: {sid}")
        ids.add(sid)

        order = screen.get("order")
        if not isinstance(order, int) or order in orders:
            fail(f"{sid}: order должен быть уникальным целым числом")
        else:
            orders.add(order)

        rel_file = screen.get("file")
        if not isinstance(rel_file, str) or not rel_file.startswith((site.get("imageDir", "assets/img") + "/")):
            fail(f"{sid}: file должен лежать в {site.get('imageDir', 'assets/img')}/")
            continue
        if ".." in Path(rel_file).parts:
            fail(f"{sid}: недопустимый путь {rel_file}")
            continue
        if rel_file in files:
            fail(f"файл указан дважды: {rel_file}")
        files.add(rel_file)
        path = ROOT / rel_file
        try:
            check_png(path, tuple(expected_size) if expected_size else None, reject_metadata=True)
        except CheckError as exc:
            fail(f"{sid}: {exc}")

        expected_hash = screen.get("sha256")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            fail(f"{sid}: не задан корректный sha256")
        elif path.is_file():
            actual_hash = sha256_file(path)
            if actual_hash != expected_hash:
                fail(
                    f"{sid}: sha256 не совпадает с {rel_file}. Файл заменён вручную? "
                    "Снимите экран через tools/screenshots/gen.py capture."
                )

        for field in ("title", "route", "scenario", "auth", "content", "verify", "placements", "i18n", "privacy"):
            if field not in screen:
                fail(f"{sid}: нет поля {field}")
        verify = screen.get("verify")
        if not isinstance(verify, dict):
            fail(f"{sid}: verify должен быть объектом с allText и/или anyText")
        else:
            all_text = verify.get("allText") or []
            any_text = verify.get("anyText") or []
            if not all_text and not any_text:
                fail(f"{sid}: verify должен содержать непустой allText или anyText")
            for key in ("allText", "anyText"):
                values = verify.get(key) or []
                if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
                    fail(f"{sid}: verify.{key} должен быть списком непустых строк")
        i18n = screen.get("i18n") or {}
        for key_name in ("alt", "caption"):
            if not i18n.get(key_name):
                fail(f"{sid}: не задан i18n.{key_name}")

        screen_privacy = screen.get("privacy") or {}
        status = screen_privacy.get("status")
        if status not in ("approved", "legacy", "needs-reshoot"):
            fail(f"{sid}: privacy.status должен быть approved, legacy или needs-reshoot")
        if status in FORBIDDEN_STATUSES:
            warn(
                f"{sid}: статус {status} — скриншот ещё не подтверждён; "
                "нужен snap для чистой съёмки на демо-данных"
            )
            if strict:
                fail(f"{sid}: в строгом режиме все скриншоты должны иметь privacy.status = approved")
        elif status == "approved" and not screen_privacy.get("reviewedAt"):
            fail(f"{sid}: для approved нужен privacy.reviewedAt")
        if status in FORBIDDEN_STATUSES and not screen_privacy.get("note"):
            warn(f"{sid}: добавьте privacy.note с причиной, что нужно переснять")

    if orders and orders != set(range(1, len(screens) + 1)):
        warn("order экранов лучше сделать непрерывным: 1, 2, 3, ...")

    # --- сайт: index.html ---
    html_path = ROOT / site.get("html", "index.html")
    if not html_path.is_file():
        fail(f"не найден {site.get('html', 'index.html')}")
        html_text = ""
    else:
        html_text = html_path.read_text(encoding="utf-8")
        for rel_file in sorted(files):
            if rel_file not in html_text:
                fail(f"{rel_file} указан в screenshots.json, но не используется в index.html")

        allowed = set(files)
        for derived in manifest.get("derived", []):
            allowed.add(derived.get("file", ""))
        for asset in manifest.get("staticAssets", []):
            allowed.add(asset.get("file", ""))
        referenced = set(re.findall(r'(?:src|href)="(assets/img/[^"]+)"', html_text))
        for ref in sorted(referenced - allowed):
            fail(f"{ref} используется в index.html, но не описан в screenshots.json")
        for ref in sorted(allowed):
            if ref and ref not in html_text:
                warn(f"{ref} описан в screenshots.json, но не найден в разметке index.html")

        image_dir = ROOT / site.get("imageDir", "assets/img")
        if image_dir.is_dir():
            for image in sorted(image_dir.glob("*.png")):
                rel = image.relative_to(ROOT).as_posix()
                if rel not in allowed:
                    fail(f"лишний файл {rel}: добавьте его в screenshots.json или удалите")

    # --- словари i18n ---
    i18n_path = ROOT / site.get("i18n", "assets/main.js")
    if not i18n_path.is_file():
        fail(f"не найден {site.get('i18n', 'assets/main.js')}")
    else:
        keys_by_lang = i18n_keys(i18n_path)
        for screen in screens:
            sid = screen.get("id", "?")
            i18n = screen.get("i18n") or {}
            for key_name in ("alt", "caption"):
                key = i18n.get(key_name)
                if not key:
                    continue
                for lang in ("ru", "en"):
                    if key not in keys_by_lang[lang]:
                        fail(f"{sid}: ключ {key} ({key_name}) отсутствует в I18N.{lang}")

    # --- sitemap.xml ---
    sitemap_path = ROOT / site.get("sitemap", "sitemap.xml")
    if not sitemap_path.is_file():
        fail(f"не найден {site.get('sitemap', 'sitemap.xml')}")
    else:
        try:
            tree = ET.parse(sitemap_path)
        except ET.ParseError as exc:
            fail(f"некорректный XML в sitemap.xml: {exc}")
        else:
            image_ns = "{http://www.google.com/schemas/sitemap-image/1.1}"
            sitemap_images = {
                (node.text or "").strip()
                for node in tree.iter(f"{image_ns}loc")
            }
            for screen in screens:
                if "sitemap" not in (screen.get("placements") or []):
                    continue
                expected = base_url + screen.get("file", "")
                if expected not in sitemap_images:
                    fail(f"{screen.get('id')}: {expected} отсутствует в sitemap.xml")
            for derived in manifest.get("derived", []):
                expected = base_url + derived.get("file", "")
                if expected not in sitemap_images:
                    fail(f"{derived.get('id', '?')}: {expected} отсутствует в sitemap.xml")

    # --- JSON-LD ---
    if html_text:
        try:
            app = jsonld_app(html_text)
        except CheckError as exc:
            fail(str(exc))
        else:
            jsonld_shots = set(app.get("screenshot") or [])
            for screen in screens:
                if "jsonld" not in (screen.get("placements") or []):
                    continue
                expected = base_url + screen.get("file", "")
                if expected not in jsonld_shots:
                    fail(f"{screen.get('id')}: {expected} отсутствует в JSON-LD screenshot")
            allowed_jsonld = {
                base_url + screen.get("file", "")
                for screen in screens
                if "jsonld" in (screen.get("placements") or [])
            }
            for shot in sorted(jsonld_shots - allowed_jsonld):
                fail(f"JSON-LD screenshot содержит незапланированный файл: {shot}")

    # --- производные изображения и статика ---
    for derived in manifest.get("derived", []):
        did = derived.get("id", "?")
        rel_file = derived.get("file")
        path = ROOT / rel_file if rel_file else None
        if not path:
            fail(f"{did}: не задан file")
            continue
        try:
            check_png(path, tuple(derived.get("size") or []), reject_metadata=False)
        except (CheckError, TypeError) as exc:
            fail(f"{did}: {exc}")
        expected_hash = derived.get("sha256")
        if expected_hash and path.is_file() and sha256_file(path) != expected_hash:
            fail(
                f"{did}: sha256 не совпадает с {rel_file}; перегенерируйте: "
                f"{derived.get('generator', '')}"
            )
        source_ids = derived.get("sources") or []
        for source in source_ids:
            if source not in ids:
                fail(f"{did}: источник {source!r} отсутствует в screens")
        if not source_ids:
            fail(f"{did}: не заданы sources")
        generator = derived.get("generator", "")
        if not generator:
            fail(f"{did}: не задан generator")
        else:
            tool = shlex.split(generator)[0]
            if not (shutil.which(tool) or (ROOT / tool).exists()):
                warn(f"{did}: команда генерации {generator!r} может быть недоступна на этой машине")

    for asset in manifest.get("staticAssets", []):
        aid = asset.get("id", "?")
        path = ROOT / asset.get("file", "")
        try:
            check_png(path, tuple(asset.get("size") or []), reject_metadata=True)
        except (CheckError, TypeError) as exc:
            fail(f"{aid}: {exc}")
        expected_hash = asset.get("sha256")
        if expected_hash and path.is_file() and sha256_file(path) != expected_hash:
            fail(f"{aid}: sha256 не совпадает с {asset.get('file')}")

    return errors, warnings


def cmd_check(args: argparse.Namespace) -> int:
    manifest = load_manifest()
    errors, warnings = validate_manifest(manifest, strict=args.strict)
    for warning in warnings:
        log(f"⚠ {warning}")
    for error in errors:
        log(f"✗ {error}")
    screens = len(manifest.get("screens", []))
    derived = len(manifest.get("derived", []))
    static = len(manifest.get("staticAssets", []))
    if errors:
        log(f"\nОшибки: {len(errors)}, предупреждения: {len(warnings)}")
        return 1
    log(
        f"✓ screenshots.json согласован с сайтом: экранов {screens}, "
        f"производных {derived}, статических {static}; предупреждений: {len(warnings)}"
    )
    if warnings and not args.strict:
        log("Подсказка: перед релизом запустите check --strict, когда все скриншоты подтверждены.")
    return 0


def cmd_list(_args: argparse.Namespace) -> int:
    manifest = load_manifest()
    status_names = {
        "approved": "подтверждён",
        "legacy": "legacy — переснять",
        "needs-reshoot": "переснять",
    }
    log("Экраны VoiceIDE на сайте (screenshots.json):")
    log()
    for screen in sorted(manifest.get("screens", []), key=lambda item: item.get("order", 0)):
        title = (screen.get("title") or {}).get("ru", "")
        status = (screen.get("privacy") or {}).get("status", "?")
        auth = ", ".join((screen.get("auth") or {}).keys()) or "—"
        log(f"{screen.get('order', '?'):>2}. [{screen.get('id')}] {title}")
        log(f"    файл:   {screen.get('file')}")
        log(f"    экран:  {screen.get('route')} ({screen.get('appScreen', '—')})")
        log(f"    вход:   {auth}")
        log(f"    статус: {status_names.get(status, status)}")
        note = (screen.get("privacy") or {}).get("note")
        if note:
            log(f"    заметка: {note}")
        log()
    derived = manifest.get("derived", [])
    if derived:
        log("Производные изображения:")
        for item in derived:
            title = (item.get("title") or {}).get("ru", "")
            log(f"  - [{item.get('id')}] {title}: {item.get('file')} ({', '.join(item.get('sources', []))})")
        log()
    log("Съёмка: python3 tools/screenshots/gen.py capture <id...> или capture --all")
    return 0


# ---------------------------------------------------------------------------
# capture: локальный эмулятор, adb, проверка и подтверждение
# ---------------------------------------------------------------------------


def find_sdk_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    roots = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        str(Path.home() / "Library/Android/sdk"),
        str(Path.home() / "Android/Sdk"),
    ]
    relative = {
        "adb": Path("platform-tools/adb"),
        "emulator": Path("emulator/emulator"),
    }[name]
    for root in roots:
        if not root:
            continue
        candidate = Path(root) / relative
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def adb_run(adb: str, serial: str | None, args: list[str], *, timeout: int | None = 30) -> subprocess.CompletedProcess:
    command = [adb]
    if serial:
        command += ["-s", serial]
    command += args
    return subprocess.run(
        command,
        capture_output=True,
        timeout=timeout,
    )


def adb_text(result: subprocess.CompletedProcess) -> str:
    return (result.stdout or b"").decode("utf-8", errors="replace").strip()


def adb_devices(adb: str) -> list[str]:
    try:
        result = subprocess.run([adb, "devices"], capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return []
    devices: list[str] = []
    for line in adb_text(result).splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def pick_device(adb: str, preferred: str | None) -> str | None:
    devices = adb_devices(adb)
    if preferred:
        if preferred in devices:
            return preferred
        log(f"⚠ Устройство {preferred} не найдено (доступны: {', '.join(devices) or 'нет'})")
        return None
    for device in devices:
        if device.startswith("emulator-"):
            return device
    return devices[0] if devices else None


def start_emulator(adb: str, avd: str) -> str:
    emulator = find_sdk_tool("emulator")
    if not emulator:
        raise CheckError(
            "Не найден Android emulator. Установите Android SDK или запустите эмулятор вручную."
        )
    log(f"Запускаю эмулятор {avd!r}…")
    subprocess.Popen(
        [emulator, "-avd", avd, "-allow-host-audio", "-no-snapshot-load"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    deadline = time.time() + 240
    while time.time() < deadline:
        devices = adb_devices(adb)
        emulators = [device for device in devices if device.startswith("emulator-")]
        if emulators:
            serial = emulators[0]
            try:
                boot = adb_text(adb_run(adb, serial, ["shell", "getprop", "sys.boot_completed"], timeout=5))
            except (OSError, subprocess.TimeoutExpired):
                boot = ""
            if boot == "1":
                log(f"✓ Эмулятор {serial} загружен")
                return serial
        time.sleep(2)
    raise CheckError("Эмулятор не загрузился за 4 минуты")


def ensure_device(adb: str, preferred: str | None, avd: str | None) -> str:
    serial = pick_device(adb, preferred)
    if serial:
        log(f"Использую устройство {serial}")
        return serial
    if preferred:
        raise CheckError(f"Устройство {preferred} не найдено")
    if avd:
        return start_emulator(adb, avd)
    raise CheckError(
        "Нет подключённого Android-эмулятора. Запустите его вручную или передайте --avd <имя AVD>."
    )


def maybe_install_apk(adb: str, serial: str, apk: str | None) -> None:
    if not apk:
        return
    apk_path = Path(apk).expanduser().resolve()
    if not apk_path.is_file():
        raise CheckError(f"APK не найден: {apk_path}")
    log(f"Устанавливаю {apk_path.name} в эмулятор…")
    result = adb_run(adb, serial, ["install", "-r", str(apk_path)], timeout=180)
    output = adb_text(result)
    if result.returncode != 0 or "Success" not in output:
        raise CheckError(f"Не удалось установить APK: {output or 'нет вывода'}")
    log("✓ APK установлен")


def maybe_launch_app(adb: str, serial: str, capture: dict) -> None:
    package = capture.get("debugApplicationId")
    activity = capture.get("debugActivity")
    if not package or not activity:
        return
    try:
        packages = adb_text(adb_run(adb, serial, ["shell", "pm", "list", "packages", package]))
    except (OSError, subprocess.TimeoutExpired):
        packages = ""
    if f"package:{package}" not in packages:
        log(
            f"⚠ В эмуляторе не найдено приложение {package}. "
            "Установите debug-сборку или передайте --apk."
        )
        return
    try:
        result = adb_run(adb, serial, ["shell", "am", "start", "-n", f"{package}/{activity}"])
        if result.returncode == 0:
            log("Приложение запущено; при необходимости войдите в демо-аккаунт вручную.")
    except (OSError, subprocess.TimeoutExpired):
        pass


def capture_screen(adb: str, serial: str, expected_size: tuple[int, int]) -> bytes:
    result = adb_run(adb, serial, ["exec-out", "screencap", "-p"], timeout=30)
    data = result.stdout or b""
    if result.returncode != 0 or not data.startswith(PNG_SIGNATURE):
        stderr = (result.stderr or b"").decode("utf-8", errors="replace")
        raise CheckError(f"adb screencap не вернул PNG: {stderr.strip() or 'ошибка adb'}")
    width, height = png_size(data)
    if (width, height) != expected_size:
        raise CheckError(
            f"размер экрана эмулятора {width}×{height}, а нужен "
            f"{expected_size[0]}×{expected_size[1]}. Настройте разрешение/плотность AVD."
        )
    return strip_png_metadata(data)


def ui_xml(adb: str, serial: str) -> str | None:
    """Возвращает XML-иерархию текущего экрана (только если приложение Flutter
    отдаёт семантику в uiautomator)."""
    for attempt in range(4):
        if attempt:
            time.sleep(0.5)
        try:
            result = adb_run(adb, serial, ["exec-out", "uiautomator", "dump", "/dev/tty"], timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            result = None
        if result is not None:
            text = (result.stdout or b"").decode("utf-8", errors="replace")
            start = text.find("<hierarchy")
            end = text.rfind("</hierarchy>")
            if start >= 0 and end >= 0:
                return text[start:end + len("</hierarchy>")]
        remote = "/sdcard/voiceide-ui.xml"
        try:
            adb_run(adb, serial, ["shell", "uiautomator", "dump", remote], timeout=20)
            result = adb_run(adb, serial, ["exec-out", "cat", remote], timeout=20)
            adb_run(adb, serial, ["shell", "rm", "-f", remote], timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            continue
        text = (result.stdout or b"").decode("utf-8", errors="replace")
        start = text.find("<hierarchy")
        end = text.rfind("</hierarchy>")
        if start >= 0 and end >= 0:
            return text[start:end + len("</hierarchy>")]
    return None


def visible_ui_text(adb: str, serial: str) -> str | None:
    xml_text = ui_xml(adb, serial)
    if not xml_text:
        return None
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    texts = []
    for node in root.iter("node"):
        for attr in ("text", "content-desc", "hint"):
            value = node.attrib.get(attr)
            if value:
                texts.append(html.unescape(value))
    return "\n".join(texts)


BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def parse_bounds(raw: str) -> tuple[int, int, int, int] | None:
    match = BOUNDS_RE.fullmatch(raw or "")
    if not match:
        return None
    return tuple(int(value) for value in match.groups())  # type: ignore[return-value]


def bounds_center(bounds: tuple[int, int, int, int]) -> tuple[int, int]:
    x1, y1, x2, y2 = bounds
    return ((x1 + x2) // 2, (y1 + y2) // 2)


def parse_ui_nodes(xml_text: str) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise CheckError(f"не удалось разобрать иерархию UI: {exc}") from exc
    nodes: list[dict] = []

    def walk(element: ET.Element, parent_click_bounds: tuple[int, int, int, int] | None) -> None:
        bounds = parse_bounds(element.attrib.get("bounds", ""))
        clickable = element.attrib.get("clickable") == "true"
        click_bounds = bounds if clickable and bounds else parent_click_bounds
        text = html.unescape(element.attrib.get("text", "") or "")
        desc = html.unescape(element.attrib.get("content-desc", "") or "")
        hint = html.unescape(element.attrib.get("hint", "") or "")
        display = " / ".join(part for part in (text, desc, hint) if part)
        if display or clickable:
            target_bounds = click_bounds or bounds
            nodes.append({
                "text": text,
                "desc": desc,
                "hint": hint,
                "display": display,
                "class": (element.attrib.get("class") or "").split(".")[-1],
                "bounds": bounds,
                "click_bounds": click_bounds,
                "clickable": clickable,
                "enabled": element.attrib.get("enabled") != "false",
                "center": bounds_center(target_bounds) if target_bounds else None,
            })
        for child in element:
            if child.tag == "node":
                walk(child, click_bounds)

    for child in root:
        if child.tag == "node":
            walk(child, None)
    return nodes


def get_ui_nodes(adb: str, serial: str) -> list[dict]:
    xml_text = ui_xml(adb, serial)
    if not xml_text:
        raise CheckError(
            "не удалось получить иерархию UI. Проверьте, что эмулятор разблокирован, "
            "приложение открыто и adb видит устройство."
        )
    return parse_ui_nodes(xml_text)


def find_ui_node(nodes: list[dict], query: str, *, exact: bool, index: int) -> dict:
    needle = query.casefold()
    exact_matches = []
    partial_matches = []
    for node in nodes:
        haystack = node["display"].casefold()
        if not haystack:
            continue
        if haystack == needle:
            exact_matches.append(node)
        elif needle in haystack:
            partial_matches.append(node)
    matches = exact_matches if exact or exact_matches else partial_matches
    if not matches:
        raise CheckError(f"в текущем UI не найден элемент с текстом {query!r}; используйте ui")
    if index < 0 or index >= len(matches):
        lines = [
            f"  {i}: {item['display'][:120]} @ {item['center']}"
            for i, item in enumerate(matches[:10])
        ]
        raise CheckError(
            f"элемент {query!r} найден {len(matches)} раз, индекс {index} вне диапазона:\n"
            + "\n".join(lines)
        )
    return matches[index]


def verify_screen_text(screen: dict, ui_text: str) -> None:
    verify = screen.get("verify") or {}
    all_text = verify.get("allText") or []
    any_text = verify.get("anyText") or []
    haystack = ui_text.casefold()
    missing = [text for text in all_text if text.casefold() not in haystack]
    if missing:
        raise CheckError(
            f"{screen['id']}: на текущем экране нет обязательного текста: "
            + ", ".join(repr(item) for item in missing)
            + ". Откройте нужный экран и повторите snap."
        )
    if any_text and not any(text.casefold() in haystack for text in any_text):
        raise CheckError(
            f"{screen['id']}: на текущем экране не найден ни один из маркеров: "
            + ", ".join(repr(item) for item in any_text)
            + ". Откройте нужный экран и повторите snap."
        )


def ocr_text(image_path: Path) -> str | None:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        return None
    try:
        result = subprocess.run(
            [tesseract, str(image_path), "stdout"],
            capture_output=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace")


def scan_forbidden(text: str, patterns: list[str]) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    for pattern in patterns:
        try:
            regex = re.compile(pattern)
        except re.error:
            continue
        for match in regex.finditer(text):
            value = match.group(0)
            if len(value) > 80:
                value = value[:77] + "…"
            matches.append((pattern, value))
    return matches


def open_preview(path: Path) -> None:
    opener = None
    if sys.platform == "darwin":
        opener = "open"
    elif shutil.which("xdg-open"):
        opener = "xdg-open"
    if opener:
        try:
            subprocess.Popen(
                [opener, str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return "q"


def confirm(prompt: str) -> bool:
    while True:
        answer = ask(prompt)
        if answer in {"да", "д", "yes", "y"}:
            return True
        if answer in {"нет", "н", "no", "n", "s", "skip", "q"}:
            return False


def load_manifest_for_capture() -> dict:
    manifest = load_manifest()
    if not manifest.get("screens"):
        raise CheckError("В screenshots.json нет экранов")
    return manifest


def update_screen_in_manifest(manifest: dict, screen_id: str, digest: str, today: str) -> None:
    for screen in manifest["screens"]:
        if screen["id"] == screen_id:
            screen["sha256"] = digest
            privacy = screen.setdefault("privacy", {})
            privacy["status"] = "approved"
            privacy["reviewedAt"] = today
            privacy.pop("note", None)
            manifest["updated"] = today
            return
    raise CheckError(f"Экран {screen_id} не найден в screenshots.json")


def refresh_derived(manifest: dict, captured_ids: set[str]) -> bool:
    changed = False
    for derived in manifest.get("derived", []):
        sources = set(derived.get("sources") or [])
        if not (sources & captured_ids):
            continue
        command = derived.get("generator")
        if not command:
            continue
        argv = shlex.split(command)
        tool = argv[0]
        executable = shutil.which(tool) or (str(ROOT / tool) if (ROOT / tool).is_file() else None)
        if not executable:
            log(f"⚠ Не найдена команда {tool!r}; перегенерируйте вручную: {command}")
            continue
        argv[0] = executable
        log(f"Перегенерирую {derived.get('id')}: {command}")
        result = subprocess.run(argv, cwd=ROOT)
        if result.returncode != 0:
            log(f"⚠ Команда завершилась с кодом {result.returncode}; обновите файл вручную.")
            continue
        path = ROOT / derived["file"]
        if path.is_file():
            derived["sha256"] = sha256_file(path)
            changed = True
            log(f"✓ Обновлён {derived['file']}")
    return changed


def cmd_capture(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    screens = sorted(manifest["screens"], key=lambda item: item.get("order", 0))
    by_id = {screen["id"]: screen for screen in screens}

    if args.all:
        selected_ids = [screen["id"] for screen in screens]
    else:
        selected_ids = args.ids
    if not selected_ids:
        log("Укажите id экранов или --all. Список id: gen.py list")
        return 2
    unknown = [sid for sid in selected_ids if sid not in by_id]
    if unknown:
        log(f"Неизвестные id: {', '.join(unknown)}. Список: gen.py list")
        return 2
    selected = [by_id[sid] for sid in selected_ids]

    adb = find_sdk_tool("adb")
    if not adb:
        log("✗ Не найден adb. Установите Android SDK platform-tools.")
        return 1
    try:
        serial = ensure_device(adb, args.device, args.avd or manifest.get("capture", {}).get("emulatorAvd"))
        maybe_install_apk(adb, serial, args.apk)
        maybe_launch_app(adb, serial, manifest.get("capture", {}))
    except CheckError as exc:
        log(f"✗ {exc}")
        return 1

    capture_cfg = manifest.get("capture", {})
    expected_size = tuple(capture_cfg.get("size", [1080, 2424]))
    privacy_cfg = manifest.get("privacy", {})
    patterns = privacy_cfg.get("forbiddenPatterns", [])

    log()
    log("Памятка по приватности:")
    for rule in privacy_cfg.get("rules", []):
        log(f"  • {rule}")
    log()
    log("Войдите в демо-аккаунт сами в приложении на эмуляторе. Пароли и токены")
    log("не вводите в терминал и не сохраняйте в репозитории.")
    log()

    captured_ids: set[str] = set()
    try:
        for screen in selected:
            sid = screen["id"]
            title = (screen.get("title") or {}).get("ru", sid)
            log("─" * 72)
            log(f"[{screen.get('order', '?')}] {sid} — {title}")
            log(f"Файл: {screen.get('file')}")
            log(f"Маршрут: {screen.get('route')} ({screen.get('appScreen', '—')})")
            auth = screen.get("auth") or {}
            if auth:
                log("Нужна авторизация:")
                for service, description in auth.items():
                    log(f"  - {service}: {description}")
            log(f"Сценарий: {screen.get('scenario')}")
            log("На экране должно быть:")
            for item in screen.get("content", []):
                log(f"  • {item}")
            current_privacy = screen.get("privacy") or {}
            if current_privacy.get("status") in FORBIDDEN_STATUSES:
                log(f"⚠ Текущий файл требует пересъёмки: {current_privacy.get('note', 'нет заметки')}")
            log()

            action = ask("Подготовьте экран в эмуляторе. Enter — снять, s — пропустить, q — выйти: ")
            if action == "q":
                break
            if action == "s":
                continue

            while True:
                try:
                    png_bytes = capture_screen(adb, serial, expected_size)
                except CheckError as exc:
                    log(f"✗ {exc}")
                    retry = ask("Enter — попробовать снова, s — пропустить, q — выйти: ")
                    if retry == "q":
                        action = "q"
                        break
                    if retry == "s":
                        action = "s"
                        break
                    continue

                fd, temp_name = tempfile.mkstemp(prefix=f"voiceide-{sid}-", suffix=".png")
                os.close(fd)
                temp_path = Path(temp_name)
                temp_path.write_bytes(png_bytes)

                # Проверка видимого текста из иерархии Android UI.
                ui_text = visible_ui_text(adb, serial)
                if ui_text:
                    try:
                        verify_screen_text(screen, ui_text)
                    except CheckError as exc:
                        log(f"✗ {exc}")
                        temp_path.unlink(missing_ok=True)
                        again = ask("Откройте нужный экран. Enter — снять заново, s — пропустить, q — выйти: ")
                        if again == "q":
                            action = "q"
                            break
                        if again == "s":
                            action = "s"
                            break
                        continue
                scan_text = ui_text or ""
                if args.ocr:
                    ocr = ocr_text(temp_path)
                    if ocr:
                        scan_text += "\n" + ocr
                    else:
                        log("⚠ OCR недоступен (нужен tesseract); проверьте текст глазами.")
                elif not ui_text:
                    log("⚠ Не удалось прочитать иерархию UI; проверьте текст глазами.")

                matches = scan_forbidden(scan_text, patterns)
                if matches:
                    log("✗ В видимом тексте найдены запрещённые приватные/тестовые данные:")
                    seen: set[tuple[str, str]] = set()
                    for pattern, value in matches:
                        if (pattern, value) in seen:
                            continue
                        seen.add((pattern, value))
                        log(f"  • {value!r}  (шаблон: {pattern})")
                    temp_path.unlink(missing_ok=True)
                    log("Исправьте данные на экране (демо-аккаунт/демо-проект, без тестовых названий).")
                    again = ask("Enter — снять заново, s — пропустить, q — выйти: ")
                    if again == "q":
                        action = "q"
                        break
                    if again == "s":
                        action = "s"
                        break
                    continue

                log(f"Снимок готов: {temp_path}")
                if not args.no_preview:
                    open_preview(temp_path)
                log("Проверьте глазами: на снимке не должно быть реальных имён, email, телефонов,")
                log("токенов, приватных и тестовых проектов, локальных адресов и отладочных данных.")
                answer = ask(
                    "Сохранить снимок как публичный? (да/yes — сохранить, нет/no — переснять, s — пропустить, q — выйти): "
                )
                if answer in {"s", "skip"}:
                    temp_path.unlink(missing_ok=True)
                    action = "s"
                    break
                if answer == "q":
                    temp_path.unlink(missing_ok=True)
                    action = "q"
                    break
                if answer not in {"да", "д", "yes", "y"}:
                    temp_path.unlink(missing_ok=True)
                    prepare = ask("Подготовьте экран заново. Enter — снять ещё раз, s — пропустить, q — выйти: ")
                    if prepare == "s":
                        action = "s"
                        break
                    if prepare == "q":
                        action = "q"
                        break
                    continue

                target = ROOT / screen["file"]
                target.parent.mkdir(parents=True, exist_ok=True)
                temp_target = target.with_name(target.name + ".tmp")
                temp_target.write_bytes(png_bytes)
                temp_target.replace(target)
                temp_path.unlink(missing_ok=True)

                today = datetime.date.today().isoformat()
                update_screen_in_manifest(manifest, sid, sha256_bytes(png_bytes), today)
                write_manifest(manifest)
                captured_ids.add(sid)
                log(f"✓ Сохранён {screen['file']} и отмечен как approved ({today})")
                log()
                action = None
                break

            if action == "q":
                break
    finally:
        if captured_ids:
            if refresh_derived(manifest, captured_ids):
                write_manifest(manifest)
            log()
            log("Готово. Дальше: python3 tools/screenshots/gen.py check, при необходимости")
            log("обновите lastmod в sitemap.xml и версию в index.html/assets/main.js.")

    return 0


def connect_device(args: argparse.Namespace, manifest: dict, *, install_apk: str | None = None) -> tuple[str, str]:
    adb = find_sdk_tool("adb")
    if not adb:
        raise CheckError("Не найден adb. Установите Android SDK platform-tools.")
    avd = getattr(args, "avd", None) or manifest.get("capture", {}).get("emulatorAvd")
    serial = ensure_device(adb, getattr(args, "device", None), avd)
    if install_apk:
        maybe_install_apk(adb, serial, install_apk)
    return adb, serial


def cmd_launch(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest, install_apk=getattr(args, "apk", None))
    capture = manifest.get("capture", {})
    package = capture.get("debugApplicationId")
    activity = capture.get("debugActivity")
    if not package or not activity:
        raise CheckError("в screenshots.json не заданы capture.debugApplicationId/debugActivity")
    if args.restart:
        adb_run(adb, serial, ["shell", "am", "force-stop", package])
    result = adb_run(adb, serial, ["shell", "am", "start", "-n", f"{package}/{activity}"])
    output = adb_text(result)
    if result.returncode != 0 or "Error" in output:
        raise CheckError(f"не удалось запустить {package}: {output or 'нет вывода'}")
    log(f"✓ Запущено {package}/{activity}")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    nodes = get_ui_nodes(adb, serial)
    if args.json:
        payload = [
            {
                "text": node["text"],
                "desc": node["desc"],
                "hint": node["hint"],
                "display": node["display"],
                "class": node["class"],
                "clickable": node["clickable"],
                "enabled": node["enabled"],
                "bounds": node["bounds"],
                "click_bounds": node["click_bounds"],
                "center": node["center"],
            }
            for node in nodes
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
        return 0
    log(f"Текущий UI ({serial}):")
    for index, node in enumerate(nodes):
        if not node["display"] and not node["clickable"]:
            continue
        center = f"{node['center'][0]},{node['center'][1]}" if node["center"] else "-"
        tap = "tap" if node["click_bounds"] or node["clickable"] else "   "
        display = node["display"].replace("\n", " ")
        if len(display) > 180:
            display = display[:177] + "…"
        if not display and node["clickable"]:
            display = "(кнопка без текста)"
        log(f"{index:>3}  {center:<11} {tap:<3} {node['class'][:12]:<12} {display}")
    return 0


def cmd_tap(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    target = args.target
    if len(target) == 2 and all(re.fullmatch(r"\d+", part) for part in target):
        x, y = int(target[0]), int(target[1])
        description = f"координаты {x},{y}"
    else:
        query = " ".join(target)
        nodes = get_ui_nodes(adb, serial)
        node = find_ui_node(nodes, query, exact=args.exact, index=args.index)
        if not node["center"]:
            raise CheckError(f"у элемента {query!r} нет координат для нажатия")
        x, y = node["center"]
        description = f"{node['display'][:120]!r}"
    result = adb_run(adb, serial, ["shell", "input", "tap", str(x), str(y)])
    if result.returncode != 0:
        raise CheckError(f"adb input tap не сработал: {adb_text(result)}")
    time.sleep(0.4)
    log(f"✓ Нажато {description} в {x},{y}")
    return 0


def cmd_type(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    text = " ".join(args.text)
    if not text:
        raise CheckError("пустой текст")
    if any(ord(char) > 127 for char in text):
        raise CheckError(
            "adb input text поддерживает только ASCII. Для демо-задач используйте "
            "английский текст; кириллицу вводите вручную в эмуляторе."
        )
    if "\n" in text or "\r" in text:
        raise CheckError("перевод строки не поддерживается: отправьте текст, затем key enter")
    escaped = text.replace("%", "%25").replace(" ", "%s")
    command = "input text " + shlex.quote(escaped)
    result = adb_run(adb, serial, ["shell", command])
    if result.returncode != 0:
        raise CheckError(f"adb input text не сработал: {adb_text(result)}")
    log(f"✓ Введён текст: {text}")
    return 0


KEYCODES = {
    "back": "KEYCODE_BACK",
    "home": "KEYCODE_HOME",
    "enter": "KEYCODE_ENTER",
    "del": "KEYCODE_DEL",
    "delete": "KEYCODE_DEL",
    "tab": "KEYCODE_TAB",
    "space": "KEYCODE_SPACE",
    "escape": "KEYCODE_ESCAPE",
    "up": "KEYCODE_DPAD_UP",
    "down": "KEYCODE_DPAD_DOWN",
    "left": "KEYCODE_DPAD_LEFT",
    "right": "KEYCODE_DPAD_RIGHT",
    "app_switch": "KEYCODE_APP_SWITCH",
    "power": "KEYCODE_POWER",
}


def cmd_key(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    raw = args.key.lower()
    keycode = KEYCODES.get(raw, raw.upper() if raw.startswith(("keycode_", "0")) or raw.isdigit() else None)
    if not keycode:
        raise CheckError(
            f"неизвестный ключ {args.key!r}; используйте back, home, enter, del, tab, "
            "space или числовой/KEYCODE_* код"
        )
    result = adb_run(adb, serial, ["shell", "input", "keyevent", keycode])
    if result.returncode != 0:
        raise CheckError(f"adb input keyevent не сработал: {adb_text(result)}")
    time.sleep(0.3)
    log(f"✓ Отправлен ключ {keycode}")
    return 0


def cmd_swipe(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    result = adb_run(
        adb,
        serial,
        [
            "shell", "input", "swipe",
            str(args.x1), str(args.y1), str(args.x2), str(args.y2), str(args.duration),
        ],
    )
    if result.returncode != 0:
        raise CheckError(f"adb input swipe не сработал: {adb_text(result)}")
    time.sleep(0.5)
    log(f"✓ Свайп {args.x1},{args.y1} → {args.x2},{args.y2}")
    return 0


def cmd_wait(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    adb, serial = connect_device(args, manifest)
    query = " ".join(args.text)
    needle = query.casefold()
    deadline = time.monotonic() + args.timeout
    last_note = 0.0
    while True:
        text = visible_ui_text(adb, serial)
        present = bool(text) and needle in text.casefold()
        if present != args.gone:
            state = "исчез" if args.gone else "появился"
            log(f"✓ Текст {query!r} {state} на экране")
            return 0
        if time.monotonic() >= deadline:
            action = "исчезнуть" if args.gone else "появиться"
            raise CheckError(f"не дождались, пока текст {query!r} успеет {action} за {args.timeout:g} с")
        now = time.monotonic()
        if now - last_note >= 5:
            verb = "ждём исчезновения" if args.gone else "ждём"
            log(f"… {verb} {query!r} (осталось {max(0, deadline - now):.0f} с)")
            last_note = now
        time.sleep(1.0)


def cmd_snap(args: argparse.Namespace) -> int:
    manifest = load_manifest_for_capture()
    screen = next((item for item in manifest["screens"] if item.get("id") == args.id), None)
    if not screen:
        raise CheckError(f"экран {args.id!r} не найден в screenshots.json; список: gen.py list")
    adb, serial = connect_device(args, manifest)
    expected_size = tuple(manifest.get("capture", {}).get("size", [1080, 2424]))
    privacy = manifest.get("privacy", {})
    patterns = privacy.get("forbiddenPatterns", [])

    png_bytes = capture_screen(adb, serial, expected_size)  # type: ignore[arg-type]
    ui_text = visible_ui_text(adb, serial)
    if not ui_text:
        raise CheckError(
            "не удалось прочитать видимый текст UI; snap не может проверить экран. "
            "Убедитесь, что приложение открыто и эмулятор разблокирован."
        )
    verify_screen_text(screen, ui_text)

    fd, temp_name = tempfile.mkstemp(prefix=f"voiceide-{screen['id']}-", suffix=".png")
    os.close(fd)
    temp_path = Path(temp_name)
    temp_path.write_bytes(png_bytes)

    scan_text = ui_text
    if args.ocr:
        ocr = ocr_text(temp_path)
        if ocr:
            scan_text += "\n" + ocr
        else:
            log("⚠ OCR недоступен (нужен tesseract); проверьте текст глазами.")
    matches = scan_forbidden(scan_text, patterns)
    if matches:
        temp_path.unlink(missing_ok=True)
        lines = []
        seen = set()
        for pattern, value in matches:
            if (pattern, value) in seen:
                continue
            seen.add((pattern, value))
            lines.append(f"  • {value!r} (шаблон: {pattern})")
        raise CheckError(
            "в видимом тексте найдены запрещённые приватные данные:\n" + "\n".join(lines)
        )

    if args.dry_run:
        log(f"✓ Экран {screen['id']} прошёл проверку; файл не изменён, превью: {temp_path}")
        return 0

    target = ROOT / screen["file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_target = target.with_name(target.name + ".tmp")
    temp_target.write_bytes(png_bytes)
    temp_target.replace(target)
    temp_path.unlink(missing_ok=True)

    today = datetime.date.today().isoformat()
    update_screen_in_manifest(manifest, screen["id"], sha256_bytes(png_bytes), today)
    write_manifest(manifest)
    if refresh_derived(manifest, {screen["id"]}):
        write_manifest(manifest)
    log(f"✓ Снимок {screen['id']} сохранён: {screen['file']} (approved, {today})")
    log("Обязательно просмотрите изображение глазами перед публикацией: snap проверил")
    log("маркеры экрана и запрещённые шаблоны, но не заменяет визуальную проверку.")
    return 0


def add_device_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--device", help="серийный номер adb-устройства")
    parser.add_argument("--avd", help="имя AVD для автозапуска эмулятора")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command")

    p_check = sub.add_parser("check", help="проверить манифест, файлы и согласованность с сайтом")
    p_check.add_argument("--strict", action="store_true", help="считать неподтверждённые скриншоты ошибкой")

    sub.add_parser("list", help="показать список экранов из screenshots.json")

    p_capture = sub.add_parser("capture", help="ручная съёмка скриншотов с локального Android-эмулятора")
    p_capture.add_argument("ids", nargs="*", help="id экранов из screenshots.json")
    p_capture.add_argument("--all", action="store_true", help="снять все экраны из списка")
    add_device_args(p_capture)
    p_capture.add_argument("--apk", help="путь к debug APK для установки в эмулятор")
    p_capture.add_argument("--ocr", action="store_true", help="дополнительно проверить текст через tesseract, если он установлен")
    p_capture.add_argument("--no-preview", action="store_true", help="не открывать превью автоматически")

    p_launch = sub.add_parser("launch", help="запустить debug-приложение в эмуляторе")
    add_device_args(p_launch)
    p_launch.add_argument("--apk", help="путь к debug APK для установки перед запуском")
    p_launch.add_argument("--restart", action="store_true", help="сначала остановить приложение")

    p_ui = sub.add_parser("ui", help="показать текстовые элементы и кнопки текущего экрана")
    add_device_args(p_ui)
    p_ui.add_argument("--json", action="store_true", help="вывести полный JSON для агента")

    p_tap = sub.add_parser("tap", help="нажать элемент по тексту или координатам x y")
    p_tap.add_argument("target", nargs="+", help="текст/подпись элемента или два числа x y")
    p_tap.add_argument("--exact", action="store_true", help="искать точное совпадение текста")
    p_tap.add_argument("--index", type=int, default=0, help="индекс совпадения при нескольких элементах")
    add_device_args(p_tap)

    p_type = sub.add_parser("type", help="ввести ASCII-текст в активное поле")
    p_type.add_argument("text", nargs="+")
    add_device_args(p_type)

    p_key = sub.add_parser("key", help="отправить Android keyevent (back, home, enter, del…)")
    p_key.add_argument("key")
    add_device_args(p_key)

    p_swipe = sub.add_parser("swipe", help="свайп по координатам")
    p_swipe.add_argument("x1", type=int)
    p_swipe.add_argument("y1", type=int)
    p_swipe.add_argument("x2", type=int)
    p_swipe.add_argument("y2", type=int)
    p_swipe.add_argument("duration", type=int, nargs="?", default=300)
    add_device_args(p_swipe)

    p_wait = sub.add_parser("wait", help="ждать появления или исчезновения текста на экране")
    p_wait.add_argument("text", nargs="+")
    p_wait.add_argument("--timeout", type=float, default=120.0, help="таймаут в секундах")
    p_wait.add_argument("--gone", action="store_true", help="ждать исчезновения текста")
    add_device_args(p_wait)

    p_snap = sub.add_parser("snap", help="снять текущий экран без диалога и сохранить как approved")
    p_snap.add_argument("id", help="id экрана из screenshots.json")
    p_snap.add_argument("--ocr", action="store_true", help="дополнительно проверить текст через tesseract")
    p_snap.add_argument("--dry-run", action="store_true", help="проверить экран и оставить превью во временном файле")
    add_device_args(p_snap)
    return parser


def main() -> int:
    parser = build_parser()
    if len(sys.argv) == 1:
        parser.print_help()
        return 0
    args = parser.parse_args()
    try:
        handlers = {
            "check": cmd_check,
            "list": cmd_list,
            "capture": cmd_capture,
            "launch": cmd_launch,
            "ui": cmd_ui,
            "tap": cmd_tap,
            "type": cmd_type,
            "key": cmd_key,
            "swipe": cmd_swipe,
            "wait": cmd_wait,
            "snap": cmd_snap,
        }
        return handlers[args.command](args)
    except CheckError as exc:
        log(f"✗ {exc}")
        return 1
    except KeyboardInterrupt:
        log("\nПрервано.")
        return 130
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
