"""Komut satiri arayuzu.

Kullanim ornekleri:
    python -m src.cli discover
    python -m src.cli profile
    python -m src.cli media --limit 5
    python -m src.cli insights <MEDIA_ID>
    python -m src.cli post --image https://.../foto.jpg --caption "Merhaba"
    python -m src.cli carousel --images a.jpg b.jpg --caption "Galeri"
    python -m src.cli comments <MEDIA_ID>
    python -m src.cli reply <COMMENT_ID> "Tesekkurler!"
    python -m src.cli dm <RECIPIENT_ID> "Merhaba"
    python -m src.cli schedule --file content/posts.example.yaml --once
"""
from __future__ import annotations

import argparse
import json
import sys

from rich.console import Console
from rich.table import Table

from .instagram_manager import InstagramError, InstagramManager

console = Console()


def _print(data) -> None:
    console.print_json(json.dumps(data, ensure_ascii=False, default=str))


def cmd_discover(_args) -> None:
    mgr = InstagramManager()
    tools = mgr.discover_tools()
    if not tools:
        console.print(
            "[yellow]Arac listesi alinamadi.[/] SDK surumunu kontrol et veya "
            "Composio panelinden Instagram araclarini dogrula."
        )
        return
    table = Table(title="Kullanilabilir Instagram Araclari (Composio)")
    table.add_column("Slug", style="cyan", no_wrap=True)
    table.add_column("Aciklama", style="white")
    for tool in tools:
        table.add_row(tool["name"], tool.get("description", ""))
    console.print(table)


def cmd_profile(_args) -> None:
    _print(InstagramManager().get_account_info())


def cmd_media(args) -> None:
    _print(InstagramManager().list_media(limit=args.limit))


def cmd_insights(args) -> None:
    _print(InstagramManager().get_media_insights(args.media_id))


def cmd_post(args) -> None:
    res = InstagramManager().create_photo_post(args.image, args.caption or "")
    console.print("[green]Gonderi yayinlandi.[/]")
    _print(res)


def cmd_carousel(args) -> None:
    res = InstagramManager().create_carousel(args.images, args.caption or "")
    console.print("[green]Carousel gonderi yayinlandi.[/]")
    _print(res)


def cmd_reel(args) -> None:
    res = InstagramManager().create_video_post(
        args.video, args.caption or "", as_reel=not args.feed
    )
    console.print("[green]Video yayinlandi.[/]")
    _print(res)


def cmd_report(args) -> None:
    report = InstagramManager().analytics_report(limit=args.limit)
    table = Table(title=f"Analitik Ozet - son {report['gonderi_sayisi']} gonderi")
    cols = sorted({k for r in report["gonderiler"] for k in r if k not in ("media_id", "caption")})
    table.add_column("Gonderi", style="white")
    for c in cols:
        table.add_column(c, style="cyan", justify="right")
    for r in report["gonderiler"]:
        table.add_row(r.get("caption", "")[:40], *[str(r.get(c, "-")) for c in cols])
    console.print(table)
    console.print("[bold]Toplam:[/]")
    _print(report["toplam"])


def cmd_auto_reply(args) -> None:
    results = InstagramManager().auto_reply_comments(
        args.media_id, args.message, limit=args.limit
    )
    _print(results)


def cmd_comments(args) -> None:
    _print(InstagramManager().get_comments(args.media_id))


def cmd_reply(args) -> None:
    _print(InstagramManager().reply_comment(args.comment_id, args.message))
    console.print("[green]Yanit gonderildi.[/]")


def cmd_delete_comment(args) -> None:
    _print(InstagramManager().delete_comment(args.comment_id))
    console.print("[green]Yorum silindi.[/]")


def cmd_conversations(_args) -> None:
    _print(InstagramManager().list_conversations())


def cmd_dm(args) -> None:
    _print(InstagramManager().send_message(args.recipient_id, args.text))
    console.print("[green]Mesaj gonderildi.[/]")


def cmd_schedule(args) -> None:
    from .scheduler import run_scheduler

    run_scheduler(args.file, run_once=args.once, interval=args.interval)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sosyal-medya-fabrikasi",
        description="Composio ile profesyonel Instagram yonetimi.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("discover", help="Kullanilabilir Instagram araclarini listele")
    sub.add_parser("profile", help="Hesap/profil bilgisini goster")

    p = sub.add_parser("media", help="Son gonderileri listele")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("insights", help="Bir gonderinin istatistiklerini goster")
    p.add_argument("media_id")

    p = sub.add_parser("post", help="Tek fotograf paylas")
    p.add_argument("--image", required=True, help="Halka acik gorsel URL'si")
    p.add_argument("--caption", default="")

    p = sub.add_parser("carousel", help="Coklu gorselli gonderi paylas")
    p.add_argument("--images", nargs="+", required=True)
    p.add_argument("--caption", default="")

    p = sub.add_parser("reel", help="Video / Reels paylas")
    p.add_argument("--video", required=True, help="Halka acik video URL'si")
    p.add_argument("--caption", default="")
    p.add_argument("--feed", action="store_true", help="Reels yerine normal video olarak paylas")

    p = sub.add_parser("report", help="Son gonderilerin analitik ozeti")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("auto-reply", help="Bir gonderideki yorumlara toplu yanit ver")
    p.add_argument("media_id")
    p.add_argument("message")
    p.add_argument("--limit", type=int, default=None, help="En fazla kac yoruma yanit verilsin")

    p = sub.add_parser("comments", help="Bir gonderinin yorumlarini goster")
    p.add_argument("media_id")

    p = sub.add_parser("reply", help="Bir yoruma yanit ver")
    p.add_argument("comment_id")
    p.add_argument("message")

    p = sub.add_parser("delete-comment", help="Bir yorumu sil")
    p.add_argument("comment_id")

    sub.add_parser("conversations", help="DM konusmalarini listele")

    p = sub.add_parser("dm", help="DM (mesaj) gonder")
    p.add_argument("recipient_id")
    p.add_argument("text")

    p = sub.add_parser("schedule", help="Icerik takvimini calistir (zamanlanmis paylasim)")
    p.add_argument("--file", default="content/posts.example.yaml")
    p.add_argument("--once", action="store_true", help="Tek seferlik kontrol yap ve cik")
    p.add_argument("--interval", type=int, default=60, help="Kontrol araligi (saniye)")

    return parser


_HANDLERS = {
    "discover": cmd_discover,
    "profile": cmd_profile,
    "media": cmd_media,
    "insights": cmd_insights,
    "post": cmd_post,
    "carousel": cmd_carousel,
    "reel": cmd_reel,
    "report": cmd_report,
    "auto-reply": cmd_auto_reply,
    "comments": cmd_comments,
    "reply": cmd_reply,
    "delete-comment": cmd_delete_comment,
    "conversations": cmd_conversations,
    "dm": cmd_dm,
    "schedule": cmd_schedule,
}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        _HANDLERS[args.command](args)
        return 0
    except InstagramError as exc:
        console.print(f"[red]Instagram hatasi:[/] {exc}")
        return 1
    except RuntimeError as exc:
        console.print(f"[red]Hata:[/] {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
