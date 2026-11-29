r"""YAVER v0.15.0: Windows sistem izleme ve bakım araçları.

Çalıştırma: .\.venv\Scripts\python.exe yaver.py
Gereksinimler: PySide6, psutil.
"""
import ctypes
import base64
import shutil
import hashlib
import json
import math
import os
import re
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

import psutil
from PySide6.QtCore import Qt, QThread, QTimer, Signal, QFile, QRectF, QPointF, QSize, QPropertyAnimation, QEasingCurve, Property, QEvent
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QIcon, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QMainWindow, QPushButton, QProgressBar, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QDialog, QDialogButtonBox, QScrollArea,
    QCheckBox, QMessageBox, QSizePolicy,
)

VERSION = "0.15.0"
IS_WINDOWS = sys.platform == "win32"
SENSOR_VERSION = "v0.9.6"
SENSOR_URL = "https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip"
SENSOR_SHA256 = "086d9f1b5a99e643edc2cfaaac16051685b551e4c5ac0b32a57c58c0e529c001"


STYLE = """
QWidget { background: #000000; color: #ededed; font-family: '__UI_FONT__'; font-size: 13px; }
QLabel { background: transparent; }
QFrame#sidebar { background: #060606; border-right: 1px solid #202020; }
QFrame#card, QFrame#hardwareStrip { background: #090909; border: 1px solid #252525; border-radius: 0; }
QFrame#card QLabel, QFrame#hardwareStrip QWidget { background: transparent; }
QFrame#metricCard { background: transparent; border: 0; border-bottom: 1px solid #252525; }
QLabel#brand { font-family: '__DISPLAY_FONT__'; font-size: 21px; font-weight: 600; letter-spacing: 2px; }
QLabel#heading { font-family: '__DISPLAY_FONT__'; font-size: 30px; font-weight: 500; letter-spacing: -0.5px; }
QLabel#section { font-size: 14px; font-weight: 600; }
QLabel#muted { color: #9a9a9a; font-size: 12px; }
QLabel#eyebrow, QLabel#accent { color: #888888; font-size: 10px; font-weight: 500; letter-spacing: 1.4px; }
QLabel#metric { font-family: '__DISPLAY_FONT__'; font-size: 29px; font-weight: 500; }
QLabel#hardwareValue { font-family: '__DISPLAY_FONT__'; font-size: 26px; font-weight: 500; }
QLabel#badge { background: #121212; border: 1px solid #282828; color: #aaaaaa; padding: 5px 10px; font-size: 11px; }
QLabel#welcomeTitle { font-family: '__DISPLAY_FONT__'; font-size: 52px; font-weight: 500; letter-spacing: -1.5px; }
QLabel#welcomeLead { font-size: 17px; color: #ababab; }
QLabel#featureNumber { color: #656565; font-size: 11px; }
QPushButton { background: #111111; border: 1px solid #303030; border-radius: 2px; padding: 10px 15px; font-weight: 500; }
QPushButton:hover { background: #1c1c1c; border-color: #626262; }
QPushButton:pressed { background: #252525; }
QPushButton:focus { border: 1px solid #bcbcbc; }
QPushButton#primary { background: #eeeeee; border-color: #eeeeee; color: #101010; font-weight: 600; }
QPushButton#primary:hover { background: #ffffff; border-color: #ffffff; }
QPushButton:disabled, QPushButton#primary:disabled { color: #707070; background: #111111; border-color: #242424; }
QPushButton#nav { text-align: left; background: transparent; border: 1px solid transparent; border-left: 2px solid transparent; border-radius: 0; padding: 11px 12px; color: #9b9b9b; font-weight: 400; }
QPushButton#nav:hover { background: #121212; color: #eeeeee; }
QPushButton#nav:checked { background: #171717; border-left: 2px solid #eeeeee; color: #ffffff; font-weight: 500; }
QProgressBar { background: #242424; border: 0; border-radius: 0; height: 3px; }
QProgressBar::chunk { background: #cdcdcd; border-radius: 0; }
QTableWidget { background: #060606; alternate-background-color: #090909; border: 0; border-top: 1px solid #292929; border-bottom: 1px solid #292929; gridline-color: transparent; selection-background-color: #282828; selection-color: #ffffff; outline: 0; }
QTableWidget::item { padding: 9px 12px; border-bottom: 1px solid #191919; }
QTableWidget::item:hover { background: #151515; }
QHeaderView::section { background: #101010; color: #919191; border: 0; border-bottom: 1px solid #292929; padding: 11px 12px; font-size: 11px; font-weight: 500; }
QTableWidget::indicator, QCheckBox::indicator { width: 17px; height: 17px; border: 1px solid #646464; border-radius: 2px; background: #101010; }
QTableWidget::indicator:checked, QCheckBox::indicator:checked { background: #eeeeee; border: 3px solid #737373; }
QCheckBox { background: transparent; spacing: 11px; padding: 6px 0; }
QScrollArea { border: 0; background: #000000; }
QScrollBar:vertical { background: #070707; width: 7px; margin: 0; }
QScrollBar::handle:vertical { background: #3b3b3b; min-height: 36px; }
QScrollBar:horizontal { background: #070707; height: 7px; }
QScrollBar::handle:horizontal { background: #3b3b3b; min-width: 36px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QToolTip { background: #171717; color: #eeeeee; border: 1px solid #454545; padding: 7px; }
QDialog { background: #0a0a0a; }
"""


def configure_typography(app):
    """Select installed font families; packaged builds do not download fonts."""
    installed = {family.casefold(): family for family in QFontDatabase.families()}

    def choose(candidates):
        return next((installed[name.casefold()] for name in candidates if name.casefold() in installed),
                    QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family())

    body = choose(("Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", "Inter", "Noto Sans", "DejaVu Sans"))
    display = choose(("Segoe UI Variable Display", "Segoe UI Variable", body))
    font = QFont(body)
    font.setPointSizeF(10.0)
    app.setFont(font)
    app.setStyleSheet(STYLE.replace("__UI_FONT__", body).replace("__DISPLAY_FONT__", display))
    return body, display


def application_icon():
    path = Path(__file__).resolve().with_name("yaver.ico")
    if path.is_file():
        icon = QIcon(str(path))
        if not icon.isNull():
            return icon
    return app_icon()


def app_icon(kind="brand", color="#bdbdbd"):
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(2, 2)
    painter.setPen(QPen(QColor(color), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    if kind == "brand":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#dedede"))
        painter.drawRoundedRect(QRectF(0, 0, 32, 32), 2, 2)
        painter.setPen(QPen(QColor("#111111"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(9, 9), QPointF(16, 17))
        painter.drawLine(QPointF(23, 9), QPointF(16, 17))
        painter.drawLine(QPointF(16, 17), QPointF(16, 24))
    elif kind == "overview":
        for x, y in ((5, 5), (18, 5), (5, 18), (18, 18)):
            painter.drawRoundedRect(QRectF(x, y, 9, 9), 2, 2)
    elif kind == "startup":
        painter.drawArc(QRectF(5, 5, 22, 22), 45 * 16, 270 * 16)
        painter.drawLine(QPointF(16, 3), QPointF(16, 16))
    elif kind == "files":
        path = QPainterPath(QPointF(4, 9))
        for x, y in ((12, 9), (15, 12), (28, 12), (28, 26), (4, 26), (4, 9)):
            path.lineTo(x, y)
        painter.drawPath(path)
        painter.drawLine(QPointF(9, 19), QPointF(23, 19))
    elif kind == "memory":
        painter.drawRoundedRect(QRectF(6, 9, 20, 14), 3, 3)
        for x in (10, 16, 22):
            painter.drawLine(QPointF(x, 5), QPointF(x, 9))
            painter.drawLine(QPointF(x, 23), QPointF(x, 27))
        painter.drawLine(QPointF(11, 16), QPointF(21, 16))
    else:
        painter.drawEllipse(QRectF(4, 4, 24, 24))
        painter.drawLine(QPointF(16, 14), QPointF(16, 23))
        painter.drawPoint(QPointF(16, 9))
    painter.end()
    return QIcon(pixmap)


class HistoryChart(QWidget):
    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.values = []
        self.setFixedHeight(46)
        self.setMinimumWidth(90)
        self.setToolTip("Son 60 ölçüm · 2 saniye aralıklarla · dikey ölçek %0–100")

    def push(self, value):
        self.values = (self.values + [max(0, min(100, value))])[-60:]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width() - 4, self.height() - 6
        painter.setPen(QPen(QColor("#2a2a2a"), 1))
        painter.drawLine(QPointF(2, height + 2), QPointF(width + 2, height + 2))
        if not self.values:
            return
        points = [QPointF(2 + i * width / 59, 2 + height * (1 - v / 100)) for i, v in enumerate(self.values)]
        path = QPainterPath(points[0])
        for point in points[1:]:
            path.lineTo(point)
        if len(points) > 1:
            fill = QPainterPath(path)
            fill.lineTo(points[-1].x(), height + 2)
            fill.lineTo(points[0].x(), height + 2)
            fill.closeSubpath()
            shade = QColor(self.color)
            shade.setAlpha(30)
            painter.fillPath(fill, shade)
        painter.setPen(QPen(self.color, 2))
        painter.drawPath(path)
        painter.setBrush(self.color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(points[-1], 2.5, 2.5)


class DataAccess:
    """Uygulama içi, oturuma özel izin. Varsayılan kapalı; OS izinlerini değiştirmez."""
    def __init__(self):
        self._allowed = threading.Event()
        self.revision = 0

    @property
    def allowed(self):
        return self._allowed.is_set()

    def set_allowed(self, allowed):
        if self.allowed == allowed:
            return
        self.revision += 1
        if allowed:
            self._allowed.set()
        else:
            self._allowed.clear()

    def require(self, revision=None):
        if not self.allowed or (revision is not None and revision != self.revision):
            raise PermissionError("İzin yok. Bu özellik için veri erişim izni vermelisin.")


def size_text(value):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(value) < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"
        value /= 1024


def label(text, name=None):
    widget = QLabel(text)
    widget.setWordWrap(name not in {"badge", "accent", "brand", "section"})
    if name:
        widget.setObjectName(name)
    return widget


def button(text, action, primary=False):
    widget = QPushButton(text)
    if primary:
        widget.setObjectName("primary")
    widget.clicked.connect(action)
    return widget


# Bağımsız Python uygulaması için incelenen kaynaklar (kaynak kod kopyalanmadı):
# https://github.com/henrypp/memreduct — çalışma kümesi/bellek listesi ayrımı.
# https://github.com/LibreHardwareMonitor/LibreHardwareMonitor — sensör JSON arayüzü.
# https://learn.microsoft.com/windows/win32/api/psapi/nf-psapi-emptyworkingset

CRITICAL_PROCESSES = {
    "system", "registry", "idle", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe",
    "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "explorer.exe", "msmpeng.exe",
    "securityhealthservice.exe", "sihost.exe", "fontdrvhost.exe", "memory compression",
    "shellexperiencehost.exe", "startmenuexperiencehost.exe",
}


def ram_candidates(access, revision):
    access.require(revision)
    if not IS_WINDOWS:
        raise OSError("RAM temizliği yalnızca Windows'ta desteklenir.")
    owner = psutil.Process().username()
    records = []
    for process in psutil.process_iter(["pid", "name", "memory_info", "create_time", "username"], ad_value=None):
        access.require(revision)
        try:
            info = process.info
            if (info["pid"] != os.getpid() and info["username"] == owner
                    and info["name"] and info["name"].casefold() not in CRITICAL_PROCESSES
                    and info["memory_info"] and info["memory_info"].rss >= 32 * 1024**2
                    and info["create_time"]):
                records.append({"pid": info["pid"], "name": info["name"], "owner": owner,
                                "created": info["create_time"], "rss": info["memory_info"].rss})
        except (psutil.Error, OSError):
            continue
    return sorted(records, key=lambda item: item["rss"], reverse=True)[:40]


class WindowsMemoryApi:
    def __init__(self):
        if not IS_WINDOWS:
            raise OSError("RAM temizliği yalnızca Windows'ta desteklenir.")
        from ctypes import wintypes
        self.wintypes = wintypes
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        self.kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        self.kernel.GetProcessTimes.restype = wintypes.BOOL
        self.psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
        self.psapi.EmptyWorkingSet.restype = wintypes.BOOL

    def open(self, pid):
        handle = self.kernel.OpenProcess(0x0100 | 0x1000, False, pid)  # SET_QUOTA | QUERY_LIMITED_INFORMATION
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def created(self, handle):
        values = [self.wintypes.FILETIME() for _ in range(4)]
        if not self.kernel.GetProcessTimes(handle, *(ctypes.byref(v) for v in values)):
            raise ctypes.WinError(ctypes.get_last_error())
        return ((values[0].dwHighDateTime << 32) | values[0].dwLowDateTime) / 10000000 - 11644473600

    def trim(self, handle):
        if not self.psapi.EmptyWorkingSet(handle):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self, handle):
        self.kernel.CloseHandle(handle)


def trim_process(record, access, revision, api=None):
    access.require(revision)
    process = psutil.Process(record["pid"])
    owner = psutil.Process().username()
    name = process.name().casefold()
    if (record["pid"] == os.getpid() or name in CRITICAL_PROCESSES or process.username() != owner
            or record["owner"] != owner or abs(process.create_time() - record["created"]) > 0.01):
        raise ValueError("Uygulama kimliği değişti veya işlem bakım kapsamı dışında.")
    backend = api if api is not None else WindowsMemoryApi()
    handle = backend.open(record["pid"])
    try:
        if abs(backend.created(handle) - record["created"]) > 0.01:
            raise ValueError("PID başka bir uygulamaya ait; işlem atlandı.")
        before = process.memory_info().rss
        access.require(revision)
        backend.trim(handle)
        try:
            after = process.memory_info().rss
        except psutil.Error:
            after = before
        return {"pid": record["pid"], "before": before, "after": after,
                "reduction": max(0, before - after), "ok": True, "error": ""}
    finally:
        backend.close(handle)


class MemoryWorker(QThread):
    result = Signal(object)
    progress = Signal(int, int)

    def __init__(self, access, records=None, parent=None):
        super().__init__(parent)
        self.access, self.records, self.revision = access, records, access.revision

    def run(self):
        data = {"permission_revision": self.revision, "error": "", "records": [], "items": [],
                "mode": "list" if self.records is None else "trim", "remaining": 0}
        try:
            self.access.require(self.revision)
            if self.records is None:
                data["records"] = ram_candidates(self.access, self.revision)
            else:
                for record in self.records:
                    if self.isInterruptionRequested():
                        break
                    self.access.require(self.revision)
                    try:
                        data["items"].append(trim_process(record, self.access, self.revision))
                    except (psutil.Error, OSError, ValueError) as error:
                        data["items"].append({"pid": record["pid"], "ok": False, "reduction": 0, "error": str(error)})
                    self.progress.emit(len(data["items"]), len(self.records))
                data["remaining"] = len(self.records) - len(data["items"])
        except Exception as error:
            data["error"] = str(error)
        self.result.emit(data)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_sensor():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open("http://127.0.0.1:8085/data.json", timeout=2) as response:
        raw = response.read(2 * 1024**2 + 1)
    if len(raw) > 2 * 1024**2:
        raise ValueError("Sensör yanıtı çok büyük.")
    return cpu_temperature_from_tree(json.loads(raw))


def sensor_archive_members(archive):
    members = archive.infolist()
    if len(members) > 2000 or sum(item.file_size for item in members) > 180 * 1024**2:
        raise ValueError("Sensör paketi boyut sınırını aşıyor.")
    seen = set()
    for item in members:
        name = item.filename.replace("\\", "/")
        parts = name.rstrip("/").split("/")
        reserved = {"CON", "PRN", "AUX", "NUL"} | {f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10)}
        if (not name or name.startswith("/") or any(
                part in {"", ".", ".."} or part.rstrip(" .") != part
                or any(char in part for char in ':<>|?*') or any(ord(char) < 32 for char in part)
                or part.split(".", 1)[0].upper() in reserved for part in parts)
                or item.file_size > 64 * 1024**2
                or stat.S_ISLNK(item.external_attr >> 16) or name.casefold() in seen):
            raise ValueError("Sensör paketinde geçersiz dosya yolu var.")
        seen.add(name.casefold())
    return members


def configure_sensor(archive, destination):
    # Ayarlar her seferinde doğrulanmış arşivden türetilir; yalnızca localhost açılır.
    config_name = "LibreHardwareMonitor.config"
    try:
        root = ET.fromstring(archive.read(config_name))
    except KeyError:
        root = ET.Element("configuration")
    settings = root.find("appSettings")
    if settings is None:
        settings = ET.SubElement(root, "appSettings")
    values = {
        "listenerIp": "127.0.0.1", "listenerPort": "8085", "runWebServerMenuItem": "true",
        "startMinMenuItem": "true", "minTrayMenuItem": "true", "minCloseMenuItem": "false",
        "cpuMenuItem": "true", "mainboardMenuItem": "false", "ramMenuItem": "false",
        "gpuMenuItem": "false", "hddMenuItem": "false", "nicMenuItem": "false",
        "psuMenuItem": "false", "batteryMenuItem": "false", "fanControllerMenuItem": "false",
        "powerMonitorMenuItem": "false", "logSensorsMenuItem": "false", "gadgetMenuItem": "false",
    }
    for key, value in values.items():
        existing = [item for item in settings.findall("add") if item.get("key") == key]
        for item in existing:
            settings.remove(item)
        ET.SubElement(settings, "add", key=key, value=value)
    target = destination / config_name
    if target.is_symlink():
        raise ValueError("Sensör ayar dosyası bir bağlantı olamaz.")
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)


def prepare_sensor_package(package, destination, access, revision):
    access.require(revision)
    if package.stat().st_size > 32 * 1024**2 or hashlib.sha256(package.read_bytes()).hexdigest() != SENSOR_SHA256:
        raise ValueError("Sensör paketi doğrulanamadı. Çalıştırılmadı.")
    if destination.is_symlink():
        raise ValueError("Sensör klasörü bir bağlantı olamaz.")
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package) as archive:
        members = sensor_archive_members(archive)
        if "LibreHardwareMonitor.exe" not in archive.namelist():
            raise ValueError("Sensör uygulaması pakette bulunamadı.")
        for member in members:
            access.require(revision)
            target = destination.joinpath(*member.filename.replace("\\", "/").rstrip("/").split("/"))
            current = destination
            for part in target.relative_to(destination).parts:
                current = current / part
                if current.exists() and linked(current.lstat()):
                    raise ValueError("Sensör klasöründe bağlantı bulundu.")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            content = archive.read(member)
            if member.filename == "LibreHardwareMonitor.config":
                continue
            if target.exists():
                if target.stat().st_size != len(content) or hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(content).digest():
                    raise ValueError("Kurulu sensör dosyası değişmiş. Başlatılmadı.")
            else:
                with target.open("xb") as output:
                    output.write(content)
        access.require(revision)
        configure_sensor(archive, destination)
    return destination / "LibreHardwareMonitor.exe"


def launch_sensor(executable):
    if not IS_WINDOWS:
        raise OSError("Sensör kurulumu Windows içindir.")
    from ctypes import wintypes
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.ShellExecuteW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                   wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int]
    shell.ShellExecuteW.restype = ctypes.c_void_p
    result = shell.ShellExecuteW(None, "runas", str(executable), None, str(executable.parent), 0)
    if not result or result <= 32:
        raise OSError("Windows yönetici onayı verilmedi veya sensör başlatılamadı.")


def sensor_already_running(executable):
    expected = os.path.normcase(str(executable))
    try:
        for process in psutil.process_iter(["name", "exe"], ad_value=None):
            info = process.info
            if str(info.get("name", "")).casefold() == "librehardwaremonitor.exe":
                path = info.get("exe")
                if path is None or os.path.normcase(path) == expected:
                    return True
    except (psutil.Error, OSError):
        pass
    return False


class SensorSetupWorker(QThread):
    progress = Signal(str)
    result = Signal(object)

    def __init__(self, access, parent=None):
        super().__init__(parent)
        self.access, self.revision = access, access.revision

    def check(self):
        self.access.require(self.revision)
        if self.isInterruptionRequested():
            raise InterruptedError("Sensör kurulumu durduruldu.")

    def run(self):
        data = {"permission_revision": self.revision, "ok": False, "error": ""}
        partial = None
        try:
            self.check()
            if not IS_WINDOWS:
                raise OSError("Sensör kurulumu yalnızca Windows'ta çalışır.")
            try:
                if read_sensor():
                    data["ok"] = True
                    return
            except (OSError, ValueError):
                pass
            self.check()
            root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "YAVER/Sensors"
            root.mkdir(parents=True, exist_ok=True)
            if linked(root.lstat()):
                raise ValueError("Sensör klasörü bir bağlantı olamaz.")
            package = root / (SENSOR_VERSION + ".zip")
            if package.is_symlink():
                raise ValueError("Sensör arşivi bir bağlantı olamaz.")
            valid = package.exists() and package.stat().st_size <= 32 * 1024**2 and hashlib.sha256(package.read_bytes()).hexdigest() == SENSOR_SHA256
            if not valid:
                self.progress.emit("Sensör indiriliyor…")
                handle, name = tempfile.mkstemp(prefix="download-", suffix=".zip", dir=root)
                partial = Path(name)
                request = urllib.request.Request(SENSOR_URL, headers={"User-Agent": "YAVER/0.7"})
                digest, size = hashlib.sha256(), 0
                with os.fdopen(handle, "wb") as output, urllib.request.urlopen(request, timeout=15) as response:
                    if not response.geturl().startswith("https://"):
                        raise ValueError("Sensör indirmesi güvenli bağlantı kullanmıyor.")
                    while True:
                        self.check()
                        block = response.read(128 * 1024)
                        if not block:
                            break
                        size += len(block)
                        if size > 32 * 1024**2:
                            raise ValueError("Sensör paketi çok büyük.")
                        digest.update(block)
                        output.write(block)
                if digest.hexdigest() != SENSOR_SHA256:
                    raise ValueError("İndirilen sensör paketi doğrulanamadı.")
                self.check()
                os.replace(partial, package)
                partial = None
            self.progress.emit("Sensör hazırlanıyor…")
            executable = prepare_sensor_package(package, root / SENSOR_VERSION, self.access, self.revision)
            self.check()
            self.progress.emit("Windows / PawnIO kurulum onayını tamamla.")
            if not sensor_already_running(executable):
                launch_sensor(executable)
            for _ in range(60):
                self.check()
                try:
                    if read_sensor():
                        data["ok"] = True
                        break
                except (OSError, ValueError):
                    pass
                self.msleep(1000)
            if not data["ok"]:
                data["error"] = "Kurulum hazır; Windows / PawnIO onayını tamamlayıp Yenile'ye bas."
        except Exception as error:
            data["error"] = str(error)
        finally:
            if partial is not None:
                try:
                    partial.unlink(missing_ok=True)
                except OSError:
                    pass
            self.result.emit(data)


def cpu_temperature_from_tree(tree):
    """LibreHardwareMonitor: CPU SensorId doğrulanır; GPU/ACPI sıcaklığı kullanılmaz."""
    stack, values, inspected = [(tree, 0)], [], 0
    while stack and inspected < 10000:
        node, depth = stack.pop()
        inspected += 1
        if not isinstance(node, dict) or depth > 40:
            continue
        sensor_id = str(node.get("SensorId", "")).lower()
        if re.match(r"/(?:intel|amd)cpu/\d+/temperature/", sensor_id):
            value = node.get("RawValue")
            if value is None:
                value = node.get("Value")
            try:
                fahrenheit = False
                if isinstance(value, str):
                    match = re.fullmatch(r"\s*(-?\d+(?:[.,]\d+)?)\s*(?:°?\s*([CF]))?\s*", value, re.IGNORECASE)
                    if not match:
                        continue
                    value = match.group(1).replace(",", ".")
                    fahrenheit = (match.group(2) or "").upper() == "F"
                if isinstance(value, bool):
                    continue
                value = float(value)
                if fahrenheit:
                    value = (value - 32) / 1.8
                if math.isfinite(value) and 0 <= value <= 130:
                    priority = 0 if any(key in str(node.get("Text", "")).lower() for key in ("package", "tctl", "tdie")) else 1
                    values.append((priority, value, str(node.get("Text", "CPU"))[:80]))
            except (ValueError, TypeError):
                pass
        children = node.get("Children", [])
        if isinstance(children, list):
            stack.extend((child, depth + 1) for child in children[:10000])
    if not values:
        return None
    best = min(item[0] for item in values)
    return max((item for item in values if item[0] == best), key=lambda item: item[1])[1:]


def memory_speeds(modules):
    if isinstance(modules, dict):
        modules = [modules]
    if not isinstance(modules, list):
        return [], False
    speeds, fallback = set(), False
    for module in modules:
        if not isinstance(module, dict):
            continue
        try:
            configured = int(module.get("ConfiguredClockSpeed") or 0)
            value = configured or int(module.get("Speed") or 0)
            if 100 <= value <= 30000:
                speeds.add(value)
                fallback = fallback or not bool(configured)
        except (ValueError, TypeError, OverflowError):
            continue
    return sorted(speeds), fallback


MEMORY_SPEED_SCRIPT = r"""
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
@(Get-CimInstance Win32_PhysicalMemory | Select-Object ConfiguredClockSpeed,Speed) | ConvertTo-Json -Compress
"""


STARTUP_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def startup_registry_sources():
    import winreg
    return [("HKCU", winreg.HKEY_CURRENT_USER, 0, "Run"),
            ("HKLM", winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY, "Run64"),
            ("HKLM", winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY, "Run32")]


def startup_folders():
    import winreg
    key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    folders = []
    for scope, hive, value in (("Kişisel", winreg.HKEY_CURRENT_USER, "Startup"),
                                ("Tüm kullanıcılar", winreg.HKEY_LOCAL_MACHINE, "Common Startup")):
        try:
            with winreg.OpenKey(hive, key) as handle:
                path, _ = winreg.QueryValueEx(handle, value)
            folders.append((scope, Path(os.path.expandvars(path))))
        except FileNotFoundError:
            continue
    return folders


def startup_windows_state(record):
    """Read Explorer approval flags without changing Windows settings."""
    if record["disabled"]:
        return "Kapalı"
    import winreg
    folder = record["source"] == "folder"
    group = "StartupFolder" if folder else ("Run32" if record.get("tag") == "Run32" else "Run")
    name = record["filename"] if folder else record["Name"]
    user = record["Scope"] == "Kişisel"
    hives = [winreg.HKEY_CURRENT_USER] if user else [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]
    unknown = False
    for hive in hives:
        try:
            key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved" + "\\" + group
            with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as handle:
                value, kind = winreg.QueryValueEx(handle, name)
            if kind != winreg.REG_BINARY or not isinstance(value, bytes) or len(value) < 4:
                unknown = True
                continue
            flag = int.from_bytes(value[:4], "little")
            if flag in (3, 7):
                return "Kapalı (Windows)"
            if flag not in (2, 6):
                unknown = True
        except FileNotFoundError:
            continue
        except OSError:
            unknown = True
    return "Bilinmiyor" if unknown else "Açık"


def startup_records(access, revision):
    import winreg
    access.require(revision)
    records, warnings, seen = [], [], set()
    for scope, hive, view, tag in startup_registry_sources():
        for disabled, key in ((False, STARTUP_RUN_KEY), (True, r"Software\YAVER\DisabledStartup" + "\\" + tag)):
            access.require(revision)
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as handle:
                    for i in range(winreg.QueryInfoKey(handle)[1]):
                        name, command, kind = winreg.EnumValue(handle, i)
                        identity = (scope, view, disabled, name.casefold())
                        if identity in seen or kind not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                            continue
                        seen.add(identity)
                        records.append(dict(Name=name, Scope="Kişisel" if scope == "HKCU" else "Tüm kullanıcılar",
                            disabled=disabled, source="registry", hive=scope, view=view, tag=tag,
                            value=command, kind=kind, manageable=True))
            except FileNotFoundError:
                pass
            except OSError:
                warnings.append("Bazı başlangıç kayıtları okunamadı.")
    for scope, folder in startup_folders():
        for disabled, directory in ((False, folder), (True, folder.parent / "YAVER Disabled Startup")):
            access.require(revision)
            try:
                if not directory.exists():
                    continue
                for entry in directory.iterdir():
                    if entry.name.lower() == "desktop.ini" or not entry.is_file():
                        continue
                    records.append(dict(Name=entry.stem, Scope=scope, disabled=disabled, source="folder",
                        folder=str(folder), filename=entry.name, value=fingerprint(entry.lstat()),
                        manageable=entry.suffix.lower() in (".lnk", ".url") and not entry.is_symlink()))
            except OSError:
                warnings.append("Bazı başlangıç kısayolları okunamadı.")
    for record in records:
        access.require(revision)
        record["state"] = startup_windows_state(record)
    access.require(revision)
    return sorted(records, key=lambda r: (r["Name"].casefold(), r["Scope"])), " ".join(sorted(set(warnings)))


def change_startup(record, disable, access, revision):
    """Copy before removing a Run value; rename shortcuts outside Startup. Never run commands."""
    import winreg
    access.require(revision)
    if not record.get("manageable") or bool(record["disabled"]) == disable:
        raise ValueError("Bu kayıt için işlem uygulanamıyor. Listeyi yenile.")
    if record["source"] == "registry":
        source = next((s for s in startup_registry_sources()
                       if (s[0], s[2], s[3]) == (record["hive"], record["view"], record["tag"])), None)
        if source is None:
            raise ValueError("Geçersiz başlangıç kaydı.")
        _, hive, view, tag = source
        backup = r"Software\YAVER\DisabledStartup" + "\\" + tag
        src, dst = (STARTUP_RUN_KEY, backup) if disable else (backup, STARTUP_RUN_KEY)
        rights = winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE | view
        with winreg.OpenKey(hive, src, 0, rights) as original:
            current = winreg.QueryValueEx(original, record["Name"])
            if current != (record["value"], record["kind"]):
                raise ValueError("Kayıt değişmiş. Listeyi yenile.")
            with winreg.CreateKeyEx(hive, dst, 0, rights) as target:
                try:
                    existing = winreg.QueryValueEx(target, record["Name"])
                except FileNotFoundError:
                    existing = None
                if existing is not None and existing != current:
                    raise ValueError("Aynı adlı farklı bir kayıt var; üzerine yazılmadı.")
                access.require(revision)
                if existing is None:
                    winreg.SetValueEx(target, record["Name"], 0, current[1], current[0])
                if winreg.QueryValueEx(target, record["Name"]) != current:
                    raise OSError("Yedek doğrulanamadı; asıl kayıt korundu.")
                access.require(revision)
                if winreg.QueryValueEx(original, record["Name"]) != current:
                    raise ValueError("Kayıt işlem sırasında değişti; asıl kayıt korundu.")
                winreg.DeleteValue(original, record["Name"])
                try:
                    winreg.QueryValueEx(original, record["Name"])
                except FileNotFoundError:
                    return
                raise OSError("Başlangıç kaydı kaldırılamadı.")
    elif record["source"] == "folder":
        folder = Path(record["folder"])
        if str(folder).casefold() not in {str(p).casefold() for _, p in startup_folders()}:
            raise ValueError("Başlangıç klasörü değişmiş. Listeyi yenile.")
        name = record["filename"]
        if Path(name).name != name or Path(name).suffix.lower() not in (".lnk", ".url"):
            raise ValueError("Yalnızca başlangıç kısayolları yönetilebilir.")
        backup = folder.parent / "YAVER Disabled Startup"
        src, dst = (folder / name, backup / name) if disable else (backup / name, folder / name)
        for directory in (folder, backup):
            if directory.exists() and (directory.is_symlink() or linked(directory.lstat())):
                raise ValueError("Bağlantılı klasörlerde işlem yapılamaz.")
        info = src.lstat()
        if linked(info) or not stat.S_ISREG(info.st_mode) or fingerprint(info) != tuple(record["value"]):
            raise ValueError("Kısayol değişmiş. Listeyi yenile.")
        if dst.exists():
            raise ValueError("Aynı adlı kısayol var; üzerine yazılmadı.")
        dst.parent.mkdir(parents=True, exist_ok=True)
        access.require(revision)
        src.rename(dst)  # Windows rename refuses to overwrite an existing destination.
        if src.exists() or not dst.is_file():
            raise OSError("Kısayol taşıması doğrulanamadı.")
    else:
        raise ValueError("Desteklenmeyen başlangıç kaydı.")


UNINSTALL_SCRIPT = r'''$ErrorActionPreference='Stop'
$s=New-Object -ComObject WScript.Shell
try {
 $d=[IO.Path]::GetFullPath($env:YAVER_REMOVE_DIR).TrimEnd('\')
 $expected=[IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'Programs\YAVER')).TrimEnd('\')
 if($d -ine $expected){throw 'Geçersiz kaldırma klasörü.'}
 if(((Get-Item -LiteralPath $d -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)-ne 0){throw 'Bağlantılı klasörde işlem yapılamaz.'}
 if($env:YAVER_REMOVE_CONFIRMED -ne 'yes'){
  if($s.Popup('YAVER kaldırılsın mı? Başlangıç değişiklikleri, sensör bileşeni ve geçmiş kayıtları korunur.',0,'YAVER',36)-ne 6){exit 0}
 }
 $exe=Join-Path $d 'YAVER.exe'
 for($i=0;$i -lt 25;$i++){
  $p=@(Get-Process -Name YAVER -ErrorAction SilentlyContinue|Where-Object {try{$_.Path -ieq $exe}catch{$false}})
  if($p.Count -eq 0){break};Start-Sleep -Milliseconds 200
 }
 if($p.Count -gt 0){throw 'YAVER açık. Kapatıp tekrar deneyin.'}
 if(Test-Path -LiteralPath $exe){Remove-Item -LiteralPath $exe -Force}
 foreach($f in @('Desktop','Programs')){
  $l=Join-Path ([Environment]::GetFolderPath($f)) 'YAVER.lnk'
  if((Test-Path -LiteralPath $l)-and $s.CreateShortcut($l).TargetPath -ieq $exe){Remove-Item -LiteralPath $l -Force}
 }
 $key='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\YAVER.Desktop'
 $r=Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
 if($r -and $r.InstallLocation -ieq $d){Remove-Item -LiteralPath $key}
 $cmd=Join-Path $d 'Kaldir.cmd'
 Set-Location $env:TEMP
 if(Test-Path -LiteralPath $cmd){Remove-Item -LiteralPath $cmd -Force}
 if(@(Get-ChildItem -LiteralPath $d -Force).Count -eq 0){Remove-Item -LiteralPath $d}
 $null=$s.Popup('YAVER kaldırıldı.',0,'YAVER',64)
}catch{$null=$s.Popup($_.Exception.Message,0,'YAVER',16);exit 1}
'''

SHORTCUT_SCRIPT = r'''$ErrorActionPreference='Stop'
$s=New-Object -ComObject WScript.Shell
$exe=Join-Path $env:YAVER_INSTALL_DIR 'YAVER.exe'
foreach($folder in @('Desktop','Programs')) {
 $link=Join-Path ([Environment]::GetFolderPath($folder)) 'YAVER.lnk'
 $shortcut=$s.CreateShortcut($link)
 if((Test-Path -LiteralPath $link)-and $shortcut.TargetPath -ine $exe){throw 'YAVER adlı başka bir kısayol var.'}
 $shortcut.TargetPath=$exe;$shortcut.WorkingDirectory=$env:YAVER_INSTALL_DIR
 $shortcut.IconLocation=$exe+',0';$shortcut.Save()
}
'''


def installation_directory():
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Programs" / "YAVER"


def powershell_executable():
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe")


def powershell_encoded(script):
    return base64.b64encode(script.encode("utf-16-le")).decode("ascii")


def uninstall_launcher():
    command = ('start "" "%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" '
               '-NoLogo -NoProfile -WindowStyle Hidden -EncodedCommand ' + powershell_encoded(UNINSTALL_SCRIPT))
    if len(command) > 8000:
        raise ValueError("Kaldırma komutu çok uzun.")
    return ('@echo off\r\nset "YAVER_REMOVE_DIR=%~dp0"\r\n'
            'set "YAVER_REMOVE_CONFIRMED=%~1"\r\n' + command + '\r\nexit /b\r\n')


def is_installed_copy():
    return (IS_WINDOWS and getattr(sys, "frozen", False) and
            os.path.normcase(str(Path(sys.executable).resolve())) == os.path.normcase(str((installation_directory() / "YAVER.exe").resolve())))


def install_user_copy():
    if not IS_WINDOWS or not getattr(sys, "frozen", False):
        raise OSError("Kurulum paketlenmiş Windows uygulamasında kullanılabilir.")
    import winreg
    root = installation_directory()
    if root.exists() and linked(root.lstat()):
        raise ValueError("Kurulum klasörü bir bağlantı olamaz.")
    target = root / "YAVER.exe"
    if is_installed_copy():
        return target
    for process in psutil.process_iter(["exe"], ad_value=None):
        executable = process.info.get("exe")
        if executable and os.path.normcase(executable) == os.path.normcase(str(target)):
            raise OSError("Kurulu YAVER açık. Kapatıp tekrar deneyin.")
    root.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix="install-", suffix=".tmp", dir=root)
    os.close(handle)
    temporary = Path(name)
    try:
        shutil.copyfile(sys.executable, temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    launcher = root / "Kaldir.cmd"
    launcher.write_text(uninstall_launcher(), encoding="ascii", newline="")
    env = os.environ.copy()
    env["YAVER_INSTALL_DIR"] = str(root)
    subprocess.run([powershell_executable(), "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                    powershell_encoded(SHORTCUT_SCRIPT)], env=env, capture_output=True,
                   timeout=15, check=True, creationflags=0x08000000)
    # Register the inline Windows uninstaller; no additional helper file is installed.
    encoded_path = base64.b64encode(str(root).encode("utf-8")).decode("ascii")
    prefix = "$env:YAVER_REMOVE_DIR=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('" + encoded_path + "'));"
    command = '"' + powershell_executable() + '" -NoProfile -WindowStyle Hidden -EncodedCommand ' + powershell_encoded(prefix + UNINSTALL_SCRIPT)
    key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\YAVER.Desktop"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as registration:
        for title, value in (("DisplayName", "YAVER"), ("DisplayVersion", VERSION),
                             ("InstallLocation", str(root)), ("DisplayIcon", str(target) + ",0"),
                             ("UninstallString", command)):
            winreg.SetValueEx(registration, title, 0, winreg.REG_SZ, value)
        for title, value in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", max(1, target.stat().st_size // 1024))):
            winreg.SetValueEx(registration, title, 0, winreg.REG_DWORD, value)
    legacy = root / "kaldir.ps1"
    if legacy.is_file() and not linked(legacy.lstat()):
        legacy.unlink()
    return target


HISTORY_LIMIT = 200
HISTORY_LOCK = threading.Lock()


def startup_history_path():
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    return base / "YAVER" / "startup-history.json"


def read_startup_history(path=None):
    path = Path(path) if path is not None else startup_history_path()
    if path.is_symlink() or (path.parent.exists() and linked(path.parent.lstat())):
        raise ValueError("Geçmiş dosyası bağlantı olamaz.")
    if not path.exists():
        return []
    if path.stat().st_size > 256 * 1024:
        raise ValueError("Geçmiş dosyası okunamadı.")
    data = json.loads(path.read_text(encoding="utf-8"))
    fields = {"time", "application", "action", "scope"}
    if not isinstance(data, list) or any(not isinstance(row, dict) or set(row) != fields or
            any(not isinstance(value, str) or len(value) > 160 for value in row.values()) for row in data):
        raise ValueError("Geçmiş biçimi geçersiz.")
    return data[-HISTORY_LIMIT:]


def append_startup_history(record, disable, path=None):
    """Only confirmed changes are recorded; no commands or file paths are stored."""
    path = Path(path) if path is not None else startup_history_path()
    with HISTORY_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        if linked(path.parent.lstat()):
            raise ValueError("Geçmiş klasörü bir bağlantı olamaz.")
        rows = read_startup_history(path)
        rows.append({"time": time.strftime("%Y-%m-%d %H:%M:%S"),
                     "application": str(record.get("Name", "Bilinmiyor"))[:160],
                     "action": "Başlangıçtan kaldırıldı" if disable else "Başlangıç kaydı geri yüklendi",
                     "scope": str(record.get("Scope", ""))[:160]})
        handle, name = tempfile.mkstemp(prefix="history-", suffix=".tmp", dir=path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(rows[-HISTORY_LIMIT:], stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class StartupWorker(QThread):
    result = Signal(object)

    def __init__(self, access, parent=None, record=None, disable=True):
        super().__init__(parent)
        self.access, self.revision = access, access.revision
        self.record, self.disable = record, disable

    def run(self):
        data = {"permission_revision": self.revision, "records": [], "error": "", "message": ""}
        try:
            self.access.require(self.revision)
            if not IS_WINDOWS:
                raise OSError("Başlangıç uygulamaları yalnızca Windows'ta desteklenir.")
            if self.record is not None:
                change_startup(self.record, self.disable, self.access, self.revision)
                data["message"] = "Başlangıçtan kaldırıldı." if self.disable else "Başlangıç kaydı geri yüklendi."
                try:
                    append_startup_history(self.record, self.disable)
                except (OSError, ValueError):
                    data["message"] += " İşlem uygulandı, geçmiş kaydedilemedi."
            if self.isInterruptionRequested():
                return
            data["records"], warning = startup_records(self.access, self.revision)
            if warning:
                data["message"] += " " + warning
        except PermissionError:
            data["error"] = ("İzin yok." if not self.access.allowed else
                             "Windows erişimi reddetti. Bu kayıt için yönetici yetkisi gerekebilir.")
        except Exception as error:
            data["error"] = str(error)[:180]
        self.result.emit(data)


class HardwareWorker(QThread):
    result = Signal(object)

    def __init__(self, access, parent=None):
        super().__init__(parent)
        self.access, self.revision = access, access.revision

    def run(self):
        data = {"permission_revision": self.revision, "speeds": [], "fallback": False,
                "temperature": None, "sensor": "", "speed_error": "", "temp_error": ""}
        try:
            self.access.require(self.revision)
            if not IS_WINDOWS:
                raise OSError("Donanım ayrıntıları bu sürümde Windows üzerinden okunur.")
            try:
                exe = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe")
                output = subprocess.run([exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", MEMORY_SPEED_SCRIPT],
                                        capture_output=True, encoding="utf-8-sig", errors="replace", timeout=8,
                                        creationflags=0x08000000, check=True)
                self.access.require(self.revision)
                data["speeds"], data["fallback"] = memory_speeds(json.loads(output.stdout))
                if not data["speeds"]:
                    data["speed_error"] = "Windows bellek hızını bildirmedi."
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                data["speed_error"] = str(error)[:180]
            self.access.require(self.revision)
            if self.isInterruptionRequested():
                return
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
                with opener.open("http://127.0.0.1:8085/data.json", timeout=2) as response:
                    raw = response.read(2 * 1024**2 + 1)
                if len(raw) > 2 * 1024**2:
                    raise ValueError("Sensör yanıtı çok büyük.")
                self.access.require(self.revision)
                found = cpu_temperature_from_tree(json.loads(raw))
                if not found:
                    raise ValueError("CPU sıcaklık sensörü bulunamadı.")
                data["temperature"], data["sensor"] = found
            except (OSError, ValueError) as error:
                data["temp_error"] = str(error)[:180]
        except Exception as error:
            data["speed_error"] = data["temp_error"] = str(error)[:180]
        self.result.emit(data)


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def temp_scope(access, revision=None):
    access.require(revision)
    root = Path(tempfile.gettempdir()).absolute()
    info = root.lstat()
    resolved = root.resolve(strict=True)
    if root == Path(root.anchor) or resolved == Path.home().resolve() or linked(info):
        raise ValueError("Geçici klasör yolu güvenli kapsamda değil.")
    return {"path": str(root), "resolved": str(resolved), "identity": (info.st_dev, info.st_ino)}


def validate_candidate(record, scope, access, revision=None):
    # Her dosya için kapsamı ve dosya kimliğini yeniden kontrol et.
    current_scope = temp_scope(access, revision)
    if current_scope != scope:
        raise ValueError("Geçici klasör değişmiş. Yeniden tara.")
    root, path = Path(scope["path"]), Path(record["path"])
    if not path.is_absolute() or ".." in path.parts or "\x00" in str(path):
        raise ValueError("Geçersiz dosya yolu.")
    try:
        relative = path.relative_to(root)
        canonical = path.resolve(strict=True)
        canonical.relative_to(Path(scope["resolved"]))
    except (ValueError, OSError) as error:
        raise ValueError("Dosya geçici klasörün dışında veya artık yok.") from error
    if not relative.parts or canonical == Path(scope["resolved"]):
        raise ValueError("Klasörler taşınmaz.")
    current = root
    for part in relative.parts:
        current = current / part
        info = current.lstat()
        if linked(info):
            raise ValueError("Bağlantı veya reparse noktası atlandı.")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Yalnızca normal dosyalar taşınabilir.")
    if fingerprint(info) != record["fingerprint"]:
        raise ValueError("Dosya taramadan sonra değişmiş; yeniden tara.")
    if info.st_mtime >= time.time() - 7 * 86400:
        raise ValueError("Dosya 7 günden eski değil.")
    return path


def recycle_candidate(record, scope, access, revision=None):
    path = validate_candidate(record, scope, access, revision)
    if not QFile.supportsMoveToTrash():
        raise OSError("Bu sistemde Geri Dönüşüm Kutusu desteklenmiyor.")
    file = QFile(path.as_posix())
    access.require(revision)
    if not file.moveToTrash():
        raise OSError(file.errorString() or "Kilitli, erişilemeyen veya kutuya taşınamayan dosya.")
    if os.path.lexists(path):
        raise OSError("Dosya kaynak klasörde hâlâ görünüyor. Yeniden tara.")


class RecycleWorker(QThread):
    progress = Signal(int, int)
    result = Signal(object)

    def __init__(self, records, scope, access, parent=None):
        super().__init__(parent)
        self.records = records
        self.scope = scope
        self.access = access
        self.revision = access.revision

    def run(self):
        results = []
        for record in self.records:
            if self.isInterruptionRequested():
                break
            try:
                self.access.require(self.revision)
                recycle_candidate(record, self.scope, self.access, self.revision)
                results.append({"path": record["path"], "ok": True, "size": record["size"], "error": ""})
            except Exception as error:
                results.append({"path": record["path"], "ok": False, "size": 0, "error": str(error)})
            self.progress.emit(len(results), len(self.records))
        self.result.emit({"items": results, "remaining": len(self.records) - len(results), "permission_revision": self.revision})


class TempScan(QThread):
    result = Signal(object)

    def __init__(self, access, parent=None):
        super().__init__(parent)
        self.access = access
        self.revision = access.revision

    def run(self):
        data = {"files": [], "bytes": 0, "count": 0, "skipped": 0,
                "limited": False, "cancelled": False, "error": "", "permission_revision": self.revision}
        started = time.monotonic()
        try:
            data["scope"] = temp_scope(self.access, self.revision)
            root = Path(data["scope"]["path"])
            pending = [root]
            visited = 0
            cutoff = time.time() - 7 * 86400
            while pending:
                self.access.require(self.revision)
                if self.isInterruptionRequested():
                    data["cancelled"] = True
                    break
                folder = pending.pop()
                try:
                    with os.scandir(folder) as entries:
                        for entry in entries:
                            self.access.require(self.revision)
                            if self.isInterruptionRequested():
                                data["cancelled"] = True
                                break
                            visited += 1
                            if visited > 100000 or time.monotonic() - started > 30:
                                data["limited"] = True
                                break
                            try:
                                info = entry.stat(follow_symlinks=False)
                                # Windows junction/reparse noktaları ve sembolik bağlantılar atlanır.
                                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                                    data["skipped"] += 1
                                    continue
                                if stat.S_ISDIR(info.st_mode):
                                    pending.append(Path(entry.path))
                                elif stat.S_ISREG(info.st_mode) and info.st_mtime < cutoff:
                                    data["count"] += 1
                                    data["bytes"] += info.st_size
                                    if len(data["files"]) < 500:
                                        data["files"].append({"path": entry.path, "size": info.st_size,
                                                              "fingerprint": fingerprint(info)})
                            except OSError:
                                data["skipped"] += 1
                except OSError:
                    data["skipped"] += 1
                if data["limited"] or data["cancelled"]:
                    break
        except Exception as error:
            data["error"] = str(error)
        self.result.emit(data)


class RailButton(QPushButton):
    """Keep labels and accessibility names available while the rail is collapsed."""
    def __init__(self, text, action):
        super().__init__()
        self.expanded = False
        self.full_text = text
        self.setText(text)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(44)
        self.clicked.connect(action)

    def setText(self, text):
        self.full_text = text
        self.setToolTip(text)
        self.setAccessibleName(text)
        super().setText(text if getattr(self, "expanded", False) else "")

    def set_expanded(self, expanded):
        self.expanded = expanded
        super().setText(self.full_text if expanded else "")


class HoverSidebar(QFrame):
    expanded_changed = Signal(bool)
    COLLAPSED = 72
    EXPANDED = 232

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(self.COLLAPSED)
        self.expanded = False
        self.animation = QPropertyAnimation(self, b"railWidth", self)
        self.animation.setDuration(180)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.finished.connect(self.animation_finished)
        self.close_timer = QTimer(self)
        self.close_timer.setSingleShot(True)
        self.close_timer.setInterval(160)
        self.close_timer.timeout.connect(self.close_if_outside)

    def get_width(self):
        return self.width()

    def set_width(self, width):
        self.setFixedWidth(width)

    railWidth = Property(int, get_width, set_width)

    def set_expanded(self, expanded):
        target = self.EXPANDED if expanded else self.COLLAPSED
        if expanded == self.expanded and (self.width() == target or self.animation.state() == QPropertyAnimation.State.Running):
            return
        self.expanded = expanded
        self.animation.stop()
        if not expanded:
            self.expanded_changed.emit(False)
        self.animation.setStartValue(self.width())
        self.animation.setEndValue(target)
        self.animation.start()

    def animation_finished(self):
        if self.expanded:
            self.expanded_changed.emit(True)

    def enterEvent(self, event):
        self.close_timer.stop()
        self.set_expanded(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.close_timer.start()
        super().leaveEvent(event)

    def close_if_outside(self):
        if not self.underMouse():
            self.set_expanded(False)

    def watch_focus(self, widget):
        widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.FocusIn and event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason):
            self.close_timer.stop()
            self.set_expanded(True)
        elif event.type() == QEvent.Type.FocusOut:
            QTimer.singleShot(0, self.check_keyboard_exit)
        return super().eventFilter(watched, event)

    def check_keyboard_exit(self):
        focused = QApplication.focusWidget()
        if not self.underMouse() and (focused is None or not self.isAncestorOf(focused)):
            self.set_expanded(False)


class Metric(QFrame):
    def __init__(self, title, color="#cdcdcd"):
        super().__init__()
        self.setObjectName("metricCard")
        self.setMinimumHeight(110)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 14, 0, 14)
        layout.setSpacing(20)
        text = QVBoxLayout()
        text.setSpacing(5)
        text.addWidget(label(title, "muted"))
        self.value = label("Ölçülüyor…", "metric")
        text.addWidget(self.value)
        self.detail = label("", "muted")
        text.addWidget(self.detail)
        layout.addLayout(text, 3)
        graph = QVBoxLayout()
        graph.setSpacing(8)
        self.chart = HistoryChart(color)
        self.chart.setFixedHeight(42)
        graph.addWidget(self.chart)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(2)
        self.bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; }}")
        graph.addWidget(self.bar)
        layout.addLayout(graph, 2)

    def update_value(self, text, percent, detail):
        self.value.setText(text)
        self.bar.setValue(round(percent))
        self.detail.setText(detail)
        self.chart.push(percent)


class Yaver(QMainWindow):
    def __init__(self, prompt_for_access=True):
        super().__init__()
        self.setWindowTitle("YAVER")
        self.setWindowIcon(application_icon())
        self.resize(1240, 860)
        self.setMinimumSize(960, 640)
        self.data_access = DataAccess()
        self.scan_thread = None
        self.recycle_thread = None
        self.startup_records = []
        self.startup_thread = None
        self.memory_thread = None
        self.hardware_thread = None
        self.sensor_setup_thread = None
        self.sensor_auto_attempted = False
        self.sensor_setup_error = ""
        self.memory_records = []
        self.memory_summary = None
        self.hardware_data = None
        self.hardware_read_at = None
        self.scan_records = []
        self.scan_scope = None
        self.cleanup_summary = None
        self.pending_close = False
        self.snapshot = None
        self.process_snapshot = []
        self.scan_summary = None
        self.disk_root = Path.home().anchor or "/"
        outer = QWidget()
        self.setCentralWidget(outer)
        shell = QHBoxLayout(outer)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        sidebar = HoverSidebar()
        self.sidebar = sidebar
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(10, 28, 10, 20)
        side.setSpacing(6)
        brand = QHBoxLayout()
        brand_mark = QLabel()
        brand_mark.setPixmap(application_icon().pixmap(34, 34))
        brand_mark.setFixedSize(36, 36)
        brand.addWidget(brand_mark)
        brand_text = label("YAVER", "brand")
        brand_text.hide()
        sidebar.expanded_changed.connect(brand_text.setVisible)
        brand.addWidget(brand_text)
        brand.addStretch()
        side.addLayout(brand)
        side.addSpacing(38)
        group = label("SİSTEM ARAÇLARI", "eyebrow")
        policy = group.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        group.setSizePolicy(policy)
        group.hide()
        sidebar.expanded_changed.connect(group.setVisible)
        side.addWidget(group)
        side.addSpacing(8)
        self.permission_button = RailButton("Veri erişimi: İzin yok", self.request_permission)
        self.permission_button.setIcon(app_icon("info"))
        self.permission_button.setIconSize(QSize(20, 20))
        self.permission_button.setObjectName("nav")
        sidebar.expanded_changed.connect(self.permission_button.set_expanded)
        sidebar.watch_focus(self.permission_button)
        self.nav = []
        self.pages = QStackedWidget()
        self.pages.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        for i, title in enumerate(("Genel bakış", "Dosya temizliği", "RAM bakımı", "Başlangıç", "Hakkında")):
            nav = RailButton(title, lambda checked=False, index=i: self.go(index))
            sidebar.expanded_changed.connect(nav.set_expanded)
            sidebar.watch_focus(nav)
            nav.setObjectName("nav")
            nav.setIcon(app_icon(("overview", "files", "memory", "startup", "info")[i]))
            nav.setIconSize(QSize(20, 20))
            nav.setCheckable(True)
            self.nav.append(nav)
            side.addWidget(nav)
        side.addStretch()
        side.addWidget(self.permission_button)
        side.addSpacing(6)
        version_label = label(f"YAVER  /  v{VERSION}", "muted")
        version_label.hide()
        version_policy = version_label.sizePolicy()
        version_policy.setRetainSizeWhenHidden(True)
        version_label.setSizePolicy(version_policy)
        sidebar.expanded_changed.connect(version_label.setVisible)
        side.addWidget(version_label)
        shell.addWidget(sidebar)
        shell.addWidget(self.pages, 1)
        self.build_overview()
        self.build_scan()
        self.build_memory()
        self.build_startup()
        self.build_about()
        self.go(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.hardware_timer = QTimer(self)
        self.hardware_timer.timeout.connect(self.refresh_hardware)
        self.hardware_timer.setInterval(15000)
        self.apply_access_state()
        workspace = self.takeCentralWidget()
        self.entry_stack = QStackedWidget()
        self.setCentralWidget(self.entry_stack)
        self.welcome_page = self.build_welcome()
        self.entry_stack.addWidget(self.welcome_page)
        self.entry_stack.addWidget(workspace)
        self.entry_stack.setCurrentIndex(0 if prompt_for_access else 1)
        if not prompt_for_access:
            self.pages.setFocus()

    def build_welcome(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(54, 36, 54, 32)
        outer.setSpacing(24)
        top = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(application_icon().pixmap(28, 28))
        top.addWidget(mark)
        top.addSpacing(7)
        top.addWidget(label("YAVER", "brand"))
        top.addStretch()
        top.addWidget(label("v" + VERSION, "eyebrow"))
        outer.addLayout(top)
        outer.addStretch(2)
        hero = QHBoxLayout()
        hero.setSpacing(48)
        introduction = QVBoxLayout()
        introduction.setSpacing(16)
        introduction.addWidget(label("SİSTEMİNİZ. KONTROLÜNÜZ.", "eyebrow"))
        title = label("Hoş geldiniz.", "welcomeTitle")
        title.setWordWrap(False)
        introduction.addWidget(title)
        introduction.addWidget(label("Bilgisayarınız için sade bir çalışma alanı.", "welcomeLead"))
        introduction.addSpacing(14)
        introduction.addWidget(label("İzleyin. İnceleyin. Yönetin.", "muted"))
        introduction.addStretch()
        hero.addLayout(introduction, 3)
        features = QVBoxLayout()
        features.setSpacing(24)
        for number, name, detail in (
            ("01", "Sistem izleme", "CPU, bellek ve donanım ölçümleri"),
            ("02", "Bakım araçları", "Geçici dosyalar ve uygulama belleği"),
            ("03", "Başlangıç yönetimi", "Oturum açılışında çalışan uygulamalar"),
        ):
            row = QHBoxLayout()
            row.setSpacing(16)
            row.addWidget(label(number, "featureNumber"), 0, Qt.AlignmentFlag.AlignTop)
            text = QVBoxLayout()
            text.setSpacing(7)
            text.addWidget(label(name, "section"))
            text.addWidget(label(detail, "muted"))
            row.addLayout(text, 1)
            features.addLayout(row)
        hero.addLayout(features, 2)
        outer.addLayout(hero)
        outer.addStretch(2)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: #292929;")
        outer.addWidget(line)
        self.welcome_consent = QCheckBox("Bu oturum için sistem verilerine erişime izin veriyorum.")
        self.welcome_consent.setChecked(False)
        outer.addWidget(self.welcome_consent)
        note = label("İzin olmadan izleme ve bakım araçları kapalı kalır. Dosya taşıma ayrıca seçim ve onay gerektirir.\nBaşlangıç değişiklik geçmişi bu cihazda saklanır. CPU sensörü kurulumu ayrıca Windows onayı isteyebilir.", "muted")
        outer.addWidget(note)
        bottom = QHBoxLayout()
        bottom.addWidget(label("Hesap gerektirmez.", "eyebrow"))
        bottom.addStretch()
        self.install_button = button("Bilgisayara kur", self.install_application)
        self.install_button.setVisible(IS_WINDOWS and getattr(sys, "frozen", False) and not is_installed_copy())
        bottom.addWidget(self.install_button)
        self.welcome_start = button("Çalışma alanını aç  →", self.start_workspace, True)
        self.welcome_start.setMinimumSize(218, 44)
        bottom.addWidget(self.welcome_start)
        outer.addLayout(bottom)
        return page

    def install_application(self):
        if not IS_WINDOWS or not getattr(sys, "frozen", False):
            return
        answer = QMessageBox.question(self, "YAVER'i kur", "YAVER kullanıcı klasörüne kurulacak; masaüstü ve Başlat menüsü kısayolları oluşturulacak.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            installed = install_user_copy()
            subprocess.Popen([str(installed)], close_fds=True)
        except (OSError, ValueError, subprocess.SubprocessError):
            self.show_help("Kurulum", "Kurulum tamamlanamadı. Kurulu YAVER'i kapatıp yeniden deneyin; klasör ve kısayol izinlerini kontrol edin.")
            return
        self.close()

    def start_workspace(self):
        self.data_access.set_allowed(self.welcome_consent.isChecked())
        self.entry_stack.setCurrentIndex(1)
        self.go(0)
        self.apply_access_state()
        self.pages.setFocus()

    def request_permission(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("YAVER — Veri erişim izni")
        dialog.resize(660, 400)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(20)
        layout.addWidget(label("YAVER", "accent"))
        layout.addWidget(label("Verilerine erişim izni", "heading"))
        layout.addWidget(label("Sistem takibi, başlangıç uygulamalarını yönetme, RAM bakımı ve geçici dosya işlemleri için izin gerekir. CPU sıcaklığı için resmî LibreHardwareMonitor paketi otomatik indirilip başlatılır. Windows / PawnIO kurulum onayı çıkabilir.", "muted"))
        checkbox = QCheckBox("Sistem bilgilerime ve geçici dosyalarıma erişime,\nseçtiğim uygulamalarda RAM bakımı ve başlangıç yönetimine izin veriyorum.")
        checkbox.setObjectName("dataConsent")
        checkbox.setChecked(self.data_access.allowed)
        layout.addWidget(checkbox)
        layout.addWidget(label("İzin bu oturum içindir. Kutuyu işaretlemeden devam edersen izleme, RAM bakımı ve dosya işlemleri kullanılamaz. Başlangıç değişiklik geçmişi bu cihazda saklanır. Windows dosya ve uygulama yetkileri değişmez.", "muted"))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Devam et")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Vazgeç")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.data_access.set_allowed(checkbox.isChecked())
            self.apply_access_state()
        dialog.deleteLater()

    def require_data_access(self):
        if self.data_access.allowed:
            return True
        QMessageBox.warning(self, "İzin yok", "Bu özellik için veri erişim izni verilmedi. Sol menüdeki ‘Veri erişimi’ düğmesinden izin verebilirsin.")
        return False

    def apply_access_state(self):
        allowed = self.data_access.allowed
        self.startup_history_button.setEnabled(allowed)
        self.permission_button.setText("Veri erişimi: Açık" if allowed else "Veri erişimi: İzin yok")
        self.startup_refresh_button.setEnabled(allowed and not (self.startup_thread and self.startup_thread.isRunning()))
        if allowed:
            self.startup_status.setText("Listelemek için Yenile’ye bas.")
            self.scan_path.setText(f"Tarama yolu: {tempfile.gettempdir()}")
            self.scan_status.setText("Tarama yapabilirsin. Dosya taşımak için ayrıca seçim ve onay gerekir.")
            self.temperature_value.setText("Okunuyor…")
            self.speed_value.setText("Okunuyor…")
            self.temperature_detail.setText("")
            self.speed_detail.setText("")
            psutil.cpu_percent(interval=None)
            self.refresh()
            self.hardware_timer.start()
            self.refresh_hardware()
        else:
            self.hardware_timer.stop()
            for worker in self.workers():
                if worker and worker.isRunning():
                    worker.requestInterruption()
            self.snapshot = None
            self.process_snapshot = []
            self.scan_summary = None
            self.cleanup_summary = None
            self.memory_summary = None
            self.hardware_data = None
            self.hardware_read_at = None
            self.memory_records = []
            self.scan_records = []
            self.scan_scope = None
            self.processes.setRowCount(0)
            self.files.setRowCount(0)
            self.startup_records = []
            self.startup_table.setRowCount(0)
            self.startup_status.setText("İzin yok. Başlangıç uygulamaları okunamıyor.")
            self.memory_table.setRowCount(0)
            self.memory_status.setText("İzin yok. RAM temizliği kullanılamaz.")
            for value in (self.temperature_value, self.speed_value):
                value.setText("İzin yok")
            self.temperature_detail.setText("Veri erişim izni gerekli")
            self.speed_detail.setText("Veri erişim izni gerekli")
            for metric in (self.cpu, self.ram, self.disk):
                metric.value.setText("İzin yok")
                metric.bar.setValue(0)
                metric.detail.setText("Veri erişim izni gerekli")
                metric.chart.values.clear()
                metric.chart.update()
            self.health.setText("İzin yok · Sistem bilgileri okunmuyor.")
            self.scan_path.setText("Tarama yolu: İzin verilmeden okunmaz.")
            self.scan_status.setText("İzin yok. Dosya tarama ve taşıma özellikleri kullanılamaz.")
            self.recycle_progress.setVisible(False)
        self.files.setEnabled(allowed and not self.file_operation_running())
        self.sensor_setup_button.setEnabled(allowed and not (self.sensor_setup_thread and self.sensor_setup_thread.isRunning()))
        self.selection_changed()
        self.memory_selection_changed()
        self.startup_selection_changed()

    def go(self, index):
        self.pages.setCurrentIndex(index)
        for i, nav in enumerate(self.nav):
            nav.setChecked(i == index)
        if index == 3 and self.data_access.allowed and self.startup_table.rowCount() == 0:
            self.load_startup()
        if index == 2 and self.data_access.allowed and not self.memory_records and not self.memory_busy():
            self.load_memory()

    def new_page(self, eyebrow, title, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(38, 32, 38, 32)
        layout.setSpacing(22)
        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(7)
        subtitle = label(eyebrow, "eyebrow")
        subtitle.setWordWrap(False)
        titles.addWidget(subtitle)
        page_title = label(title, "heading")
        page_title.setWordWrap(False)
        titles.addWidget(page_title)
        heading.addLayout(titles, 1)
        heading.addWidget(label("YAVER / " + VERSION, "eyebrow"))
        layout.addLayout(heading)
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: #242424;")
        layout.addWidget(divider)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        self.pages.addWidget(scroll)
        return layout

    def build_overview(self):
        layout = self.new_page("ÇALIŞMA ALANI", "Sistem özeti", "")
        upper = QHBoxLayout()
        upper.setSpacing(30)
        monitoring = QVBoxLayout()
        monitoring.setSpacing(0)
        monitoring.addWidget(label("KAYNAK KULLANIMI", "eyebrow"))
        self.cpu = Metric("İşlemci", "#dedede")
        self.ram = Metric("Bellek", "#b8b8b8")
        self.disk = Metric("Sistem diski", "#8f8f8f")
        for metric in (self.cpu, self.ram, self.disk):
            monitoring.addWidget(metric)
        self.health = label("Veriler okunuyor…", "muted")
        monitoring.addSpacing(12)
        monitoring.addWidget(self.health)
        upper.addLayout(monitoring, 3)
        hardware = QFrame()
        hardware.setObjectName("hardwareStrip")
        hardware.setMinimumWidth(210)
        readings = QVBoxLayout(hardware)
        readings.setContentsMargins(22, 22, 22, 20)
        readings.setSpacing(16)
        readings.addWidget(label("DONANIM", "eyebrow"))
        for title, value_attr, detail_attr in (
            ("CPU sıcaklığı", "temperature_value", "temperature_detail"),
            ("RAM hızı", "speed_value", "speed_detail"),
        ):
            box = QVBoxLayout()
            box.setSpacing(6)
            box.addWidget(label(title, "muted"))
            value = label("Bekleniyor", "hardwareValue")
            detail = label("", "muted")
            setattr(self, value_attr, value)
            setattr(self, detail_attr, detail)
            box.addWidget(value)
            box.addWidget(detail)
            readings.addLayout(box)
        readings.addStretch()
        controls = QHBoxLayout()
        controls.setSpacing(6)
        controls.addWidget(button("Yenile", self.refresh_hardware), 1)
        help_button = button("?", self.sensor_help)
        help_button.setFixedWidth(32)
        help_button.setStyleSheet("padding: 0;")
        controls.addWidget(help_button)
        readings.addLayout(controls)
        self.sensor_setup_button = button("Sensör kurulumu", self.start_sensor_setup)
        readings.addWidget(self.sensor_setup_button)
        upper.addWidget(hardware, 2)
        layout.addLayout(upper)
        section = QHBoxLayout()
        section.addWidget(label("Çalışan uygulamalar", "section"))
        section.addStretch()
        process_hint = label("Bellek kullanımına göre ilk 8 işlem", "muted")
        process_hint.setWordWrap(False)
        section.addWidget(process_hint)
        layout.addLayout(section)
        self.processes = self.table(["Uygulama", "PID", "Bellek"])
        layout.addWidget(self.processes, 1)

    def build_scan(self):
        layout = self.new_page("DEPOLAMA BAKIMI", "Dosya temizliği",
                               "Geçici klasörde 7 gündür değiştirilmemiş dosyalar. Dosya yaşı tek başına gereksiz olduğunu göstermez.")
        self.scan_path = label("Tarama yolu: İzin verilmeden okunmaz.", "muted")
        self.scan_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.scan_path)
        row = QHBoxLayout()
        self.scan_button = button("Taramayı başlat", self.start_scan, True)
        self.cancel_button = button("Taramayı durdur", self.cancel_scan)
        self.cancel_button.setEnabled(False)
        row.addWidget(self.scan_button)
        row.addWidget(self.cancel_button)
        layout.addLayout(row)
        self.scan_status = label("Henüz tarama yapılmadı. Taşıma için önce dosya seçmen ve onaylaman gerekir.", "muted")
        layout.addWidget(self.scan_status)
        self.files = self.table(["Dosya yolu / seçim", "Boyut", "Sonuç"])
        self.files.itemChanged.connect(self.selection_changed)
        layout.addWidget(self.files, 1)
        actions = QHBoxLayout()
        self.select_all_button = button("Listedekileri seç", lambda: self.select_candidates(True))
        self.select_none_button = button("Seçimi kaldır", lambda: self.select_candidates(False))
        self.recycle_button = button("Seçilenleri kutuya taşı", self.confirm_recycle, True)
        self.recycle_stop = button("Taşımayı durdur", self.cancel_recycle)
        self.recycle_stop.setEnabled(False)
        for control in (self.select_all_button, self.select_none_button):
            actions.addWidget(control)
        actions.addStretch()
        layout.addLayout(actions)
        operations = QHBoxLayout()
        operations.addWidget(self.recycle_button)
        operations.addWidget(self.recycle_stop)
        operations.addStretch()
        layout.addLayout(operations)
        self.selection_label = label("Seçilen: 0 dosya · 0 B", "muted")
        layout.addWidget(self.selection_label)
        self.recycle_progress = QProgressBar()
        self.recycle_progress.setVisible(False)
        layout.addWidget(self.recycle_progress)
        help_row = QHBoxLayout()
        help_row.addWidget(label("7 günden eski geçici dosyalar", "muted"))
        help_row.addStretch()
        help_row.addWidget(button("?", lambda: self.show_help("Dosya taraması", "Yalnızca geçici klasörde 7 gündür değişmemiş dosyalar listelenir. Dosya yaşı gereksiz olduğu anlamına gelmez.\n\nGeri Dönüşüm Kutusu'na taşımak aynı diskte hemen yer açmaz; Windows kutusundan geri yükleyebilirsin.\n\nEn fazla 500 dosya gösterilir. Tarama 30 saniye veya 100.000 girdide durur; bağlantılar ve erişilemeyen kayıtlar atlanır.")))
        layout.addLayout(help_row)
        self.selection_changed()

    def build_memory(self):
        layout = self.new_page("BELLEK BAKIMI", "RAM bakımı",
                               "Uygulamaları kapatmadan, seçtiğin işlemlerin fiziksel bellekte tuttuğu çalışma kümesini azalt.")
        tools = QHBoxLayout()
        self.memory_refresh_button = button("Uygulamaları yenile", self.load_memory)
        self.memory_select_button = button("Listedekileri seç", self.select_memory)
        tools.addWidget(self.memory_refresh_button)
        tools.addWidget(self.memory_select_button)
        tools.addStretch()
        tools.addWidget(button("?", lambda: self.show_help("RAM temizliği", "Seçilen uygulamaların çalışma kümesini azaltır; uygulamaları kapatmaz. Etki geçici olabilir, hız artışı garantisi yoktur.\n\nYalnızca kendi hesabındaki, en az 32 MB kullanan ilk 40 uygun uygulama listelenir. Windows'un temel süreçleri ve erişilemeyen uygulamalar atlanır.\n\nSonuçtaki çalışma kümesi azalışı fiziksel olarak boşalan toplam RAM değildir.")))
        layout.addLayout(tools)
        self.memory_table = self.table(["Uygulama / seçim", "PID", "RAM", "Sonuç"])
        self.memory_table.itemChanged.connect(self.memory_selection_changed)
        layout.addWidget(self.memory_table, 1)
        actions = QHBoxLayout()
        self.memory_trim_button = button("Seçilenlerin RAM'ini azalt", self.clean_memory, True)
        self.memory_stop_button = button("Durdur", self.stop_memory)
        self.memory_stop_button.setEnabled(False)
        actions.addWidget(self.memory_trim_button)
        actions.addWidget(self.memory_stop_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.memory_status = label("İzin yok. RAM temizliği kullanılamaz.", "muted")
        layout.addWidget(self.memory_status)
        self.memory_selection_changed()

    def memory_busy(self):
        return bool(self.memory_thread and self.memory_thread.isRunning())

    def memory_selection_changed(self, *args):
        busy = self.memory_busy()
        selected = sum(self.memory_table.item(row, 0).checkState() == Qt.CheckState.Checked
                       for row in range(self.memory_table.rowCount())) if self.data_access.allowed else 0
        self.memory_trim_button.setEnabled(bool(selected) and not busy)
        self.memory_select_button.setEnabled(bool(self.memory_records) and not busy and self.data_access.allowed)
        self.memory_refresh_button.setEnabled(not busy)
        self.memory_trim_button.setText(f"Seçilenlerin RAM'ini azalt ({selected})" if selected else "Seçilenlerin RAM'ini azalt")

    def select_memory(self):
        if self.memory_busy() or not self.data_access.allowed:
            return
        checked = any(self.memory_table.item(row, 0).checkState() == Qt.CheckState.Unchecked
                      for row in range(self.memory_table.rowCount()))
        self.memory_table.blockSignals(True)
        for row in range(self.memory_table.rowCount()):
            self.memory_table.item(row, 0).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.memory_table.blockSignals(False)
        self.memory_selection_changed()

    def load_memory(self):
        if not self.require_data_access() or self.memory_busy():
            return
        self.begin_memory(None)

    def clean_memory(self):
        if not self.require_data_access() or self.memory_busy():
            return
        records = [dict(record) for row, record in enumerate(self.memory_records)
                   if self.memory_table.item(row, 0).checkState() == Qt.CheckState.Checked]
        if records:
            self.begin_memory(records)

    def begin_memory(self, records):
        if not self.data_access.allowed or self.memory_busy():
            return
        if self.memory_thread:
            self.memory_thread.deleteLater()
        self.memory_thread = MemoryWorker(self.data_access, records, self)
        self.memory_thread.result.connect(self.show_memory)
        self.memory_thread.progress.connect(self.memory_progress)
        self.memory_thread.finished.connect(self.memory_finished)
        self.memory_status.setText("Uygulamalar okunuyor…" if records is None else "Seçilen uygulamalarda RAM bakımı yapılıyor…")
        self.memory_table.setEnabled(False)
        self.memory_stop_button.setEnabled(records is not None)
        self.memory_thread.start()
        self.memory_selection_changed()

    def memory_progress(self, done, total):
        if self.data_access.allowed:
            self.memory_status.setText(f"RAM bakımı: {done} / {total}")

    def show_memory(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        if data["error"]:
            self.memory_status.setText("İşlem tamamlanamadı: " + data["error"])
            return
        self.memory_table.blockSignals(True)
        if data["mode"] == "list":
            self.memory_records = data["records"]
            self.memory_table.setRowCount(len(self.memory_records))
            for row, record in enumerate(self.memory_records):
                item = QTableWidgetItem(record["name"])
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.memory_table.setItem(row, 0, item)
                self.memory_table.setItem(row, 1, QTableWidgetItem(str(record["pid"])))
                self.memory_table.setItem(row, 2, QTableWidgetItem(size_text(record["rss"])))
                self.memory_table.setItem(row, 3, QTableWidgetItem("Hazır"))
            self.memory_status.setText(f"{len(self.memory_records)} uygun uygulama. Bakım yapmak istediklerini seç.")
        else:
            results = {item["pid"]: item for item in data["items"]}
            successes = [item for item in data["items"] if item["ok"]]
            self.memory_summary = {"islenen": len(successes), "atlanan": len(results) - len(successes),
                                   "kume_azalisi_bytes": sum(item["reduction"] for item in successes)}
            for row, record in enumerate(self.memory_records):
                result = results.get(record["pid"])
                if result:
                    self.memory_table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)
                    status = QTableWidgetItem("Uygulandı" if result["ok"] else "Atlandı")
                    status.setToolTip(result.get("error", ""))
                    self.memory_table.setItem(row, 3, status)
                    if result["ok"]:
                        record["rss"] = result["after"]
                        self.memory_table.setItem(row, 2, QTableWidgetItem(size_text(result["after"])))
            self.memory_status.setText(f"{len(successes)} uygulandı · {len(results) - len(successes)} atlandı · "
                                       f"Küme farkı: {size_text(self.memory_summary['kume_azalisi_bytes'])}")
            self.memory_status.setToolTip(f"İşlenmeyen: {data['remaining']}. Çalışma kümesi toplamındaki azalış fiziksel RAM kazancı değildir.")
        self.memory_table.blockSignals(False)
        self.memory_selection_changed()

    def stop_memory(self):
        if self.memory_busy():
            self.memory_thread.requestInterruption()
            self.memory_stop_button.setEnabled(False)
            self.memory_status.setText("Durduruluyor…")

    def memory_finished(self):
        self.memory_table.setEnabled(self.data_access.allowed)
        self.memory_stop_button.setEnabled(False)
        self.memory_selection_changed()
        if not self.data_access.allowed:
            self.memory_status.setText("İzin yok. RAM bakımı durduruldu.")
        self.background_finished()

    def sensor_help(self):
        details = "LibreHardwareMonitor v0.9.6 resmî GitHub paketinden indirilir; SHA-256 doğrulanır ve yalnızca 127.0.0.1:8085 bağlantısı ayarlanır.\n\nİlk kullanımda internet ve Windows yönetici onayı gerekir. PawnIO sürücü kurulumu sorulursa resmi kurulum penceresini tamamla. Ardından Yenile'ye basabilirsin.\n\nSensör bileşeni Windows tepsisinde ayrı çalışır. Desteklenmeyen bir sensörde sıcaklık okunamayabilir.\n\nKaynak: github.com/LibreHardwareMonitor/LibreHardwareMonitor"
        if self.sensor_setup_error:
            details += "\n\nSon durum: " + self.sensor_setup_error
        self.show_help("CPU sıcaklığı", details)

    def show_help(self, title, text):
        dialog = QDialog(self)
        dialog.setWindowTitle("YAVER — " + title)
        dialog.resize(560, 320)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.addWidget(label(title, "heading"))
        layout.addWidget(label(text, "muted"))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()
        dialog.deleteLater()

    def start_sensor_setup(self, automatic=False):
        if self.pending_close or (automatic and not self.data_access.allowed):
            return
        if not self.require_data_access() or (self.sensor_setup_thread and self.sensor_setup_thread.isRunning()):
            return
        self.sensor_auto_attempted = True
        self.sensor_setup_error = ""
        if self.sensor_setup_thread:
            self.sensor_setup_thread.deleteLater()
        self.sensor_setup_thread = SensorSetupWorker(self.data_access, self)
        self.sensor_setup_thread.progress.connect(self.sensor_setup_progress)
        self.sensor_setup_thread.result.connect(self.sensor_setup_result)
        self.sensor_setup_thread.finished.connect(self.sensor_setup_finished)
        self.sensor_setup_button.setEnabled(False)
        self.sensor_setup_button.setText("Hazırlanıyor…")
        self.sensor_setup_thread.start()

    def sensor_setup_progress(self, text):
        if self.data_access.allowed and self.sensor_setup_thread.revision == self.data_access.revision:
            self.temperature_detail.setText(text)

    def sensor_setup_result(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        self.sensor_setup_error = data["error"]
        self.temperature_detail.setText("Sensör hazır" if data["ok"] else "Kurulum bekleniyor · ?")
        self.temperature_detail.setToolTip(data["error"])
        self.refresh_hardware()

    def sensor_setup_finished(self):
        self.sensor_setup_button.setText("Sensörü kur")
        self.sensor_setup_button.setEnabled(self.data_access.allowed)
        self.background_finished()

    def refresh_hardware(self):
        if not self.data_access.allowed or (self.hardware_thread and self.hardware_thread.isRunning()):
            return
        if self.hardware_thread:
            self.hardware_thread.deleteLater()
        self.hardware_thread = HardwareWorker(self.data_access, self)
        self.hardware_thread.result.connect(self.show_hardware)
        self.hardware_thread.finished.connect(self.background_finished)
        self.hardware_thread.start()

    def show_hardware(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        self.hardware_data, self.hardware_read_at = data, time.monotonic()
        temperature = data["temperature"]
        self.temperature_value.setText(f"{temperature:.1f} °C" if temperature is not None else "Okunamadı")
        setup_busy = bool(self.sensor_setup_thread and self.sensor_setup_thread.isRunning())
        if not setup_busy:
            self.temperature_detail.setText(data["sensor"] if temperature is not None else ("Kurulum bekleniyor · ?" if self.sensor_setup_error else "Sensör kurulumu gerekli"))
        self.temperature_value.setToolTip(data["temp_error"] or "15 saniyede bir güncellenir")
        self.speed_value.setText(" / ".join(str(speed) for speed in data["speeds"]) + " MHz" if data["speeds"] else "Okunamadı")
        self.speed_detail.setText("Modül hızı" if data["fallback"] else "Yapılandırılmış hız")
        if not data["speeds"]:
            self.speed_detail.setText("Windows hız bilgisini bildirmedi")
        self.speed_value.setToolTip(data["speed_error"] or "SMBIOS/WMI bildirimi; anlık saat ölçümü değildir.")
        if temperature is None and IS_WINDOWS and not self.sensor_auto_attempted:
            self.sensor_auto_attempted = True
            QTimer.singleShot(0, lambda: self.start_sensor_setup(automatic=True))

    def workers(self):
        return (self.scan_thread, self.recycle_thread, self.memory_thread, self.hardware_thread, self.sensor_setup_thread, self.startup_thread)

    def background_finished(self):
        if self.pending_close:
            QTimer.singleShot(0, self.close)

    def build_startup(self):
        layout = self.new_page("BAŞLANGIÇ", "Başlangıç uygulamaları", "")
        tools = QHBoxLayout()
        self.startup_refresh_button = button("Yenile", self.load_startup, True)
        tools.addWidget(self.startup_refresh_button)
        tools.addWidget(button("Windows ayarları", self.open_startup_settings))
        tools.addStretch()
        self.startup_history_button = button("Geçmiş", self.show_startup_history)
        self.startup_history_button.setToolTip("Uygulanan başlangıç değişiklikleri")
        tools.addWidget(self.startup_history_button)
        tools.addWidget(button("?", lambda: self.show_help("Başlangıç uygulamaları",
            "Bir uygulama seçip başlangıçtan kaldırabilir veya YAVER ile kapattığın kaydı geri açabilirsin. Çalışan uygulama kapanmaz; değişiklik sonraki oturum açılışına uygulanır.\n\nAçık: başlangıç kaydı var ve Windows engeli bulunamadı. Kapalı: YAVER kaydı yedekleyip kaldırdı. Kapalı (Windows): Windows ayarlarından kapatılmıştır; Windows Başlangıç ayarlarından açılabilir. Bilinmiyor: Windows durumu okunamadı.\n\nRun kayıtları ve başlangıç klasöründeki kısayollar desteklenir. Hizmetler, zamanlanmış görevler ve mağaza uygulamalarının tümü kapsanmaz. Tüm kullanıcılar kapsamındaki değişiklikler yönetici yetkisi gerektirebilir.")))
        layout.addLayout(tools)
        self.startup_table = self.table(["Uygulama", "Kapsam", "Durum"])
        self.startup_table.itemSelectionChanged.connect(self.startup_selection_changed)
        layout.addWidget(self.startup_table, 1)
        actions = QHBoxLayout()
        self.startup_disable_button = button("Başlangıçtan kaldır", lambda: self.toggle_startup(True), True)
        self.startup_enable_button = button("Yeniden aç", lambda: self.toggle_startup(False))
        actions.addWidget(self.startup_disable_button)
        actions.addWidget(self.startup_enable_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.startup_status = label("İzin yok. Başlangıç uygulamaları okunamıyor.", "muted")
        layout.addWidget(self.startup_status)
        self.startup_selection_changed()

    def show_startup_history(self):
        if not self.require_data_access():
            return
        try:
            rows = read_startup_history()
        except (OSError, ValueError) as error:
            self.show_help("Geçmiş", str(error))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("YAVER — Başlangıç geçmişi")
        dialog.resize(760, 420)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        header = QHBoxLayout()
        header.addWidget(label("Başlangıç geçmişi", "section"))
        header.addStretch()
        header.addWidget(label(f"{len(rows)} kayıt", "muted"))
        layout.addLayout(header)
        if rows:
            table = self.table(["Uygulama", "Tarih", "İşlem", "Kapsam"])
            for row, record in enumerate(reversed(rows)):
                table.insertRow(row)
                for column, key in enumerate(("application", "time", "action", "scope")):
                    table.setItem(row, column, QTableWidgetItem(record[key]))
            layout.addWidget(table, 1)
        else:
            empty = label("Henüz kaydedilmiş bir değişiklik yok.", "muted")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(empty, 1)
        layout.addWidget(label("Son 200 başarılı değişiklik saklanır. Önceki sürümlerdeki işlemler listelenmez.", "muted"))
        actions = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        actions.button(QDialogButtonBox.StandardButton.Close).setText("Kapat")
        actions.rejected.connect(dialog.reject)
        layout.addWidget(actions)
        dialog.exec()
        dialog.deleteLater()

    def selected_startup(self):
        row = self.startup_table.currentRow()
        return self.startup_records[row] if 0 <= row < len(self.startup_records) else None

    def startup_selection_changed(self):
        record = self.selected_startup()
        ready = (self.data_access.allowed and record is not None and record.get("manageable") and
                 not (self.startup_thread and self.startup_thread.isRunning()))
        self.startup_disable_button.setEnabled(bool(ready and not record["disabled"]))
        self.startup_enable_button.setEnabled(bool(ready and record["disabled"]))

    def load_startup(self):
        self.begin_startup()

    def toggle_startup(self, disable):
        if not self.require_data_access():
            return
        record = self.selected_startup()
        if record is None:
            return
        self.begin_startup(record.copy(), disable)

    def begin_startup(self, record=None, disable=True):
        if not self.require_data_access() or (self.startup_thread and self.startup_thread.isRunning()):
            return
        self.startup_refresh_button.setEnabled(False)
        self.startup_disable_button.setEnabled(False)
        self.startup_enable_button.setEnabled(False)
        self.startup_status.setText("Uygulanıyor…" if record else "Okunuyor…")
        self.startup_thread = StartupWorker(self.data_access, self, record=record, disable=disable)
        self.startup_thread.result.connect(self.show_startup)
        self.startup_thread.finished.connect(self.startup_finished)
        self.startup_thread.start()

    def show_startup(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        self.startup_records = []
        self.startup_table.setRowCount(0)
        self.startup_records = data["records"]
        for record in self.startup_records:
            row = self.startup_table.rowCount()
            self.startup_table.insertRow(row)
            state = record.get("state", "Kapalı" if record["disabled"] else "Bilinmiyor")
            for col, text in enumerate((record["Name"], record["Scope"], state)):
                item = QTableWidgetItem(str(text))
                if col == 2:
                    color = "#c3ae85" if state.startswith("Kapalı") else ("#93b3a4" if state == "Açık" else "#a3aab3")
                    item.setForeground(QColor(color))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.startup_table.setItem(row, col, item)
        self.startup_status.setText(data["error"] or data.get("message", "").strip() or f"{len(data['records'])} başlangıç kaydı")

    def startup_finished(self):
        self.startup_refresh_button.setEnabled(self.data_access.allowed)
        self.startup_selection_changed()
        self.background_finished()

    def open_startup_settings(self):
        if not IS_WINDOWS:
            self.show_help("Başlangıç uygulamaları", "Bu işlem yalnızca Windows'ta desteklenir.")
            return
        try:
            os.startfile("ms-settings:startupapps")
        except OSError as error:
            self.show_help("Windows ayarları", str(error))

    def build_about(self):
        layout = self.new_page("UYGULAMA BİLGİLERİ", "Hakkında", "")
        card = QFrame()
        card.setObjectName("card")
        content = QVBoxLayout(card)
        content.setContentsMargins(24, 24, 24, 24)
        content.setSpacing(18)
        for title, value in (
            ("Uygulama", "YAVER"),
            ("Sürüm", VERSION),
            ("Hedef platform", "Windows 11"),
            ("Uygulama mimarisi", "64 bit" if sys.maxsize > 2**32 else "32 bit"),
            ("Lisans", "MIT"),
        ):
            row = QHBoxLayout()
            row.addWidget(label(title, "muted"))
            row.addStretch()
            row.addWidget(label(value, "section"))
            content.addLayout(row)
        layout.addWidget(card)
        actions = QHBoxLayout()
        uninstall = button("YAVER'i kaldır", self.uninstall_application)
        installed = is_installed_copy() and (installation_directory() / "Kaldir.cmd").is_file()
        uninstall.setEnabled(installed)
        uninstall.setToolTip("Windows kaldırma işlemini açar." if installed else "Kaldırma seçeneği kurulum paketiyle yüklenen sürümde kullanılabilir.")
        actions.addWidget(uninstall)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch()

    def uninstall_application(self):
        if not is_installed_copy():
            return
        if any(worker and worker.isRunning() for worker in self.workers()):
            self.show_help("Kaldırma", "Devam eden işlemleri tamamlayıp tekrar deneyin.")
            return
        uninstaller = installation_directory() / "Kaldir.cmd"
        if not uninstaller.is_file():
            self.show_help("Kaldırma", "Kaldırıcı bulunamadı. Windows uygulama ayarlarını kullanın.")
            return
        answer = QMessageBox.question(self, "YAVER'i kaldır", "Windows kaldırma işlemi açılacak ve YAVER kapanacak.\nBaşlangıçta yaptığınız değişiklikler korunur; geri almak istiyorsanız önce Başlangıç sayfasını kullanın.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            os.startfile(str(uninstaller), arguments="yes")
        except OSError as error:
            self.show_help("Kaldırma", str(error))
            return
        self.close()

    @staticmethod
    def table(headers):
        widget = QTableWidget(0, len(headers))
        widget.setHorizontalHeaderLabels(headers)
        widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, len(headers)):
            widget.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        widget.verticalHeader().setVisible(False)
        widget.verticalHeader().setDefaultSectionSize(44)
        widget.setAlternatingRowColors(True)
        widget.setShowGrid(False)
        widget.setMinimumHeight(190)
        widget.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        return widget

    def refresh(self):
        if not self.data_access.allowed:
            return
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage(self.disk_root)
            self.snapshot = (cpu, ram, disk)
            self.snapshot_time = time.monotonic()
            physical = psutil.cpu_count(logical=False)
            threads = psutil.cpu_count(logical=True)
            topology = " / ".join(part for part in (
                f"{physical}C" if physical else "",
                f"{threads}T" if threads else "",
            ) if part) or "Topoloji okunamadı"
            self.cpu.update_value(f"%{cpu:.0f}", cpu, topology)
            self.cpu.detail.setToolTip("CPU topolojisi · C: fiziksel çekirdek · T: iş parçacığı")
            self.ram.update_value(f"%{ram.percent:.0f}", ram.percent,
                                  f"Kullanılabilir: {size_text(ram.available)} / {size_text(ram.total)}")
            self.disk.update_value(f"%{disk.percent:.0f}", disk.percent,
                                   f"Boş: {size_text(disk.free)} · {self.disk_root}")
            self.health.setText(f"● Canlı  ·  {time.strftime('%H:%M:%S')}")
            rows = []
            for proc in psutil.process_iter(["pid", "name", "memory_info"], ad_value=None):
                try:
                    info = proc.info
                    if info["memory_info"] is not None:
                        rows.append((info["name"] or "Bilinmiyor", info["pid"], info["memory_info"].rss))
                except (psutil.Error, OSError):
                    continue
            rows.sort(key=lambda row: row[2], reverse=True)
            self.process_snapshot = [{"uygulama": name[:120], "ram_bytes": memory}
                                     for name, pid, memory in rows[:8]]
            self.processes.setRowCount(min(8, len(rows)))
            for i, (name, pid, memory) in enumerate(rows[:8]):
                for j, value in enumerate((name, str(pid), size_text(memory))):
                    self.processes.setItem(i, j, QTableWidgetItem(value))
            if self.hardware_read_at is not None and time.monotonic() - self.hardware_read_at > 35:
                self.temperature_value.setText("Güncel veri yok")
                self.temperature_detail.setText("Sensör bağlantısını kontrol et")
        except (psutil.Error, OSError) as error:
            self.health.setText(f"Bazı sistem bilgileri okunamadı: {error}")


    def start_scan(self):
        if not self.require_data_access():
            return
        if self.file_operation_running():
            return
        if self.scan_thread:
            self.scan_thread.deleteLater()
        self.scan_records = []
        self.scan_scope = None
        self.scan_summary = None
        self.files.setRowCount(0)
        self.recycle_progress.setVisible(False)
        self.scan_status.setText("Geçici dosyalar inceleniyor…")
        self.scan_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.scan_thread = TempScan(self.data_access, self)
        self.scan_thread.result.connect(self.show_scan)
        self.scan_thread.finished.connect(self.scan_finished)
        self.scan_thread.start()
        self.selection_changed()

    def cancel_scan(self):
        if self.scan_thread and self.scan_thread.isRunning():
            self.scan_thread.requestInterruption()
            self.scan_status.setText("Tarama durduruluyor…")
            self.cancel_button.setEnabled(False)

    def show_scan(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        self.scan_summary = {key: data[key] for key in ("count", "bytes", "limited", "cancelled", "error")}
        if data["error"]:
            self.scan_status.setText(f"Tarama yapılamadı: {data['error']}")
            return
        self.scan_scope = data["scope"]
        self.scan_records = data["files"]
        self.files.blockSignals(True)
        self.files.setRowCount(len(data["files"]))
        for row, record in enumerate(data["files"]):
            item = QTableWidgetItem(record["path"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setToolTip(record["path"])
            self.files.setItem(row, 0, item)
            self.files.setItem(row, 1, QTableWidgetItem(size_text(record["size"])))
            self.files.setItem(row, 2, QTableWidgetItem("Aday"))
        self.files.blockSignals(False)
        self.selection_changed()
        state = "Durduruldu · kısmi sonuç" if data["cancelled"] else ("Sınıra ulaşıldı · kısmi sonuç" if data["limited"] else "Tarama tamamlandı")
        self.scan_status.setText(f"{state}: {data['count']} aday, {size_text(data['bytes'])}. "
                                 f"Atlanan: {data['skipped']}. Dosya silinmedi.")

    def scan_finished(self):
        self.scan_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.files.setEnabled(self.data_access.allowed)
        self.selection_changed()
        if not self.data_access.allowed:
            self.scan_status.setText("İzin yok. Tarama sonucu gösterilmedi.")
        if self.pending_close:
            QTimer.singleShot(0, self.close)

    def file_operation_running(self):
        return bool((self.scan_thread and self.scan_thread.isRunning()) or
                    (self.recycle_thread and self.recycle_thread.isRunning()))

    def selected_records(self):
        if not self.data_access.allowed:
            return []
        return [record for row, record in enumerate(self.scan_records)
                if self.files.item(row, 0).checkState() == Qt.CheckState.Checked
                and self.files.item(row, 0).flags() & Qt.ItemFlag.ItemIsUserCheckable]

    def selection_changed(self, *args):
        records = self.selected_records()
        busy = self.file_operation_running()
        self.selection_label.setText(f"Seçilen: {len(records)} dosya · {size_text(sum(r['size'] for r in records))}")
        self.recycle_button.setEnabled(bool(records) and not busy)
        self.select_all_button.setEnabled(bool(self.scan_records) and not busy)
        self.select_none_button.setEnabled(bool(self.scan_records) and not busy)

    def select_candidates(self, selected):
        if self.file_operation_running():
            return
        self.files.blockSignals(True)
        for row in range(self.files.rowCount()):
            item = self.files.item(row, 0)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(Qt.CheckState.Checked if selected else Qt.CheckState.Unchecked)
        self.files.blockSignals(False)
        self.selection_changed()

    def confirm_recycle(self):
        if not self.require_data_access():
            return
        if self.file_operation_running():
            return
        records = self.selected_records()
        if not records or not self.scan_scope:
            return
        # Onay listesi sabittir; yalnızca bu listedeki kayıtlar işleme alınır.
        dialog = QDialog(self)
        dialog.setWindowTitle("YAVER — Taşıma onayı")
        dialog.resize(720, 480)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label(f"{len(records)} dosya · {size_text(sum(r['size'] for r in records))}", "heading"))
        layout.addWidget(label("Aşağıdaki dosyalar Geri Dönüşüm Kutusu'na taşınacak. Dosya yaşı gereksiz olduğu anlamına gelmez; listeyi kontrol et. Kilitli, değişmiş veya taşınamayan dosyalar atlanır.", "muted"))
        review = self.table(["Dosya yolu", "Boyut"])
        review.setRowCount(len(records))
        for row, record in enumerate(records):
            item = QTableWidgetItem(record["path"])
            item.setToolTip(record["path"])
            review.setItem(row, 0, item)
            review.setItem(row, 1, QTableWidgetItem(size_text(record["size"])))
        layout.addWidget(review, 1)
        layout.addWidget(label("Taşıma aynı diskte yer açmaz. Geri yüklemek için Windows Geri Dönüşüm Kutusu'nu açabilirsin.", "muted"))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Onayla ve kutuya taşı")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setAutoDefault(False)
        cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel.setText("Vazgeç")
        cancel.setDefault(True)
        cancel.setFocus()
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        if accepted:
            self.begin_recycle(records)

    def begin_recycle(self, records):
        if not self.require_data_access():
            return
        if self.file_operation_running():
            return
        if self.recycle_thread:
            self.recycle_thread.deleteLater()
        self.scan_button.setEnabled(False)
        self.files.setEnabled(False)
        self.recycle_stop.setEnabled(True)
        self.recycle_progress.setRange(0, len(records))
        self.recycle_progress.setValue(0)
        self.recycle_progress.setVisible(True)
        self.scan_status.setText("Seçilen dosyalar kontrol edilip kutuya taşınıyor…")
        self.recycle_thread = RecycleWorker(records, dict(self.scan_scope), self.data_access, self)
        self.recycle_thread.progress.connect(self.recycle_progress_changed)
        self.recycle_thread.result.connect(self.show_recycle)
        self.recycle_thread.finished.connect(self.recycle_finished)
        self.recycle_thread.start()
        self.selection_changed()

    def recycle_progress_changed(self, done, total):
        if not self.data_access.allowed:
            return
        self.recycle_progress.setValue(done)
        self.scan_status.setText(f"İşlenen: {done} / {total}")

    def cancel_recycle(self):
        if self.recycle_thread and self.recycle_thread.isRunning():
            self.recycle_thread.requestInterruption()
            self.recycle_stop.setEnabled(False)
            self.scan_status.setText("Durduruluyor… Tamamlanan taşımalar geri alınmaz; sonraki dosyalara geçilmez.")

    def show_recycle(self, data):
        if not self.data_access.allowed or data["permission_revision"] != self.data_access.revision:
            return
        by_path = {item["path"]: item for item in data["items"]}
        self.files.blockSignals(True)
        for row, record in enumerate(self.scan_records):
            result = by_path.get(record["path"])
            if result is None:
                continue
            item = self.files.item(row, 0)
            item.setCheckState(Qt.CheckState.Unchecked)
            if result["ok"]:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
                status = QTableWidgetItem("Kutuya taşındı")
            else:
                status = QTableWidgetItem("Atlandı")
                status.setToolTip(result["error"])
            self.files.setItem(row, 2, status)
        self.files.blockSignals(False)
        moved = [item for item in data["items"] if item["ok"]]
        failed = len(data["items"]) - len(moved)
        self.cleanup_summary = {"tasinan_dosya": len(moved), "tasinan_bytes": sum(i["size"] for i in moved),
                                "atlanan": failed, "islenmeyen": data["remaining"]}
        self.scan_summary = None  # Önceki tarama artık güncel bir sayım değildir.
        self.scan_status.setText(f"Kutuya taşınan: {len(moved)} dosya ({size_text(self.cleanup_summary['tasinan_bytes'])}). "
                                 f"Atlanan: {failed}. İşlenmeyen: {data['remaining']}. "
                                 "Bu, diskte açılan alan değildir. Güncel adaylar için yeniden tara.")
        if failed:
            self.scan_status.setText(self.scan_status.text() + " Atlanma nedeni için Sonuç hücresinin üzerine gel.")
        self.selection_changed()

    def recycle_finished(self):
        self.files.setEnabled(self.data_access.allowed)
        self.scan_button.setEnabled(True)
        self.recycle_stop.setEnabled(False)
        self.selection_changed()
        if not self.data_access.allowed:
            self.scan_status.setText("İzin yok. Dosya işlemi durduruldu; tamamlanan taşımalar Windows Geri Dönüşüm Kutusu'nda kalır.")
        if self.pending_close:
            QTimer.singleShot(0, self.close)

    def closeEvent(self, event):
        if any(worker and worker.isRunning() for worker in self.workers()):
            self.pending_close = True
            for worker in self.workers():
                if worker and worker.isRunning():
                    worker.requestInterruption()
            self.setWindowTitle("YAVER — İşlemler durduruluyor, kapatılıyor…")
            event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("YAVER")
    app.setStyle("Fusion")
    configure_typography(app)
    window = Yaver()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
