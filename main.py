import json
import os
import sys
from pathlib import Path
import webview


def get_app_data_dir() -> Path:
    """Возвращает директорию для хранения автосохранений приложения."""
    base_dir = os.environ.get("APPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home())
    app_dir = Path(base_dir) / "LogicPlanner"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


def resolve_index_html() -> Path:
    """Находит index.html рядом со скриптом или в собранном бандле."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS) / "index.html"
        if candidate.exists():
            return candidate

    local_candidate = Path(__file__).resolve().parent / "index.html"
    return local_candidate


def resolve_icon_path() -> Path | None:
    """Находит icon.ico рядом со скриптом или в собранном бандле PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS) / "icon.ico"
        if candidate.exists():
            return candidate

    local_candidate = Path(__file__).resolve().parent / "icon.ico"
    return local_candidate if local_candidate.exists() else None


class LogicPlannerApi:
    """API-мост между фронтендом index.html и файловой системой через pywebview."""

    def __init__(self, autosave_path: Path):
        self.autosave_path = autosave_path
        self._window = None

    def set_window(self, window) -> None:
        self._window = window

    def load_autosave(self) -> dict:
        """Загружает последнее автосохранение схемы с диска."""
        try:
            if not self.autosave_path.exists():
                return {"ok": True, "data": None}
            content = self.autosave_path.read_text(encoding="utf-8")
            return {"ok": True, "data": content}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def save_autosave(self, json_text: str) -> dict:
        """Сохраняет текущее состояние схемы в файл автосохранения."""
        try:
            # Проверяем валидность JSON перед записью на диск
            parsed = json.loads(json_text)
            serialized = json.dumps(parsed, ensure_ascii=False, indent=2)
            self.autosave_path.write_text(serialized, encoding="utf-8")
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def save_json_file(self, json_text: str, default_filename: str = "logic-planner.json") -> dict:
        """Открывает системный диалог сохранения и записывает JSON-схему."""
        if self._window is None:
            return {"ok": False, "error": "Окно приложения не инициализировано"}

        try:
            file_dialog = getattr(webview, "FileDialog", None)
            save_mode = file_dialog.SAVE if file_dialog is not None else webview.SAVE_DIALOG

            result = self._window.create_file_dialog(
                save_mode,
                save_filename=default_filename,
                file_types=("JSON Files (*.json)", "All files (*.*)"),
            )

            if not result:
                return {"ok": False, "cancelled": True}

            target_path = Path(result[0] if isinstance(result, (list, tuple)) else result)
            if target_path.suffix.lower() != ".json":
                target_path = target_path.with_suffix(".json")

            parsed = json.loads(json_text)
            target_path.write_text(
                json.dumps(parsed, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return {"ok": True, "path": str(target_path)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


def main() -> None:
    html_path = resolve_index_html()
    if not html_path.exists():
        raise FileNotFoundError(f"Не найден файл интерфейса: {html_path}")

    icon_path = resolve_icon_path()
    autosave_file = get_app_data_dir() / "autosave.json"
    api = LogicPlannerApi(autosave_file)

    window_kwargs = {
        "title": "Logic Planner",
        "url": str(html_path),
        "js_api": api,
        "width": 1360,
        "height": 840,
        "min_size": (900, 600),
        "background_color": "#0f131a",
    }
    if icon_path is not None:
        window_kwargs["icon"] = str(icon_path)

    try:
        window = webview.create_window(**window_kwargs)
    except TypeError:
        window_kwargs.pop("icon", None)
        window = webview.create_window(**window_kwargs)

    api.set_window(window)
    webview.start()


if __name__ == "__main__":
    main()