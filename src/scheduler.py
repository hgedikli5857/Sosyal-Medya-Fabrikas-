"""Icerik takvimi zamanlayicisi.

YAML dosyasindaki gonderileri, planlanan saatleri geldiginde otomatik yayinlar.
Yayinlanan gonderileri `content/.published_state.json` icinde takip eder, boylece
ayni gonderi iki kez paylasilmaz.

Instagram'in resmi API'si "ileri tarihli zamanlama" ozelligini her hesapta
sunmadigindan, zamanlama bizim tarafimizda (bu betikle) guvenilir sekilde yapilir.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from rich.console import Console

from .instagram_manager import InstagramManager

console = Console()
STATE_FILE = Path("content/.published_state.json")


def _load_state() -> set[str]:
    if STATE_FILE.exists():
        try:
            return set(json.loads(STATE_FILE.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            return set()
    return set()


def _save_state(published: set[str]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(sorted(published), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _post_key(post: dict[str, Any]) -> str:
    return post.get("id") or f"{post.get('time')}|{post.get('caption', '')[:40]}"


def _load_posts(path: str) -> list[dict[str, Any]]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    posts = data.get("posts", data if isinstance(data, list) else [])
    return posts or []


def _publish(mgr: InstagramManager, post: dict[str, Any]) -> Any:
    images = post.get("images")
    if images and len(images) > 1:
        return mgr.create_carousel(images, post.get("caption", ""))
    image = post.get("image") or (images[0] if images else None)
    if not image:
        raise ValueError(f"Gonderide 'image' veya 'images' alani yok: {post}")
    return mgr.create_photo_post(image, post.get("caption", ""))


def _due(post: dict[str, Any], now: datetime) -> bool:
    when = post.get("time")
    if not when:
        return True  # zamani yoksa hemen yayinla
    scheduled = datetime.fromisoformat(str(when))
    return scheduled <= now


def run_scheduler(path: str, run_once: bool = False, interval: int = 60) -> None:
    """Takvimi calistirir. run_once=True ise tek kontrol yapip cikar."""
    mgr = InstagramManager()
    published = _load_state()
    console.print(f"[cyan]Zamanlayici basladi[/] - dosya: {path}")

    while True:
        now = datetime.now()
        posts = _load_posts(path)
        for post in posts:
            key = _post_key(post)
            if key in published:
                continue
            if not _due(post, now):
                continue
            try:
                console.print(f"[yellow]Yayinlaniyor:[/] {post.get('caption', '')[:60]}")
                _publish(mgr, post)
                published.add(key)
                _save_state(published)
                console.print("[green]Yayinlandi.[/]")
            except Exception as exc:  # bir gonderi patlarsa digerleri devam etsin
                console.print(f"[red]Yayinlanamadi:[/] {exc}")

        if run_once:
            break
        time.sleep(interval)
