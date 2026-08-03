"""Instagram'i Composio uzerinden yoneten cekirdek sinif.

Composio araclari (tool) slug'lar ile calisir. Asagidaki slug'lar Composio'nun
Instagram toolkit'inde standart olanlardir; hesabinda farkli isimler
gorursen `discover_tools()` ile gercek isimleri dogrulayabilir ve
asagidaki sabitleri guncelleyebilirsin.
"""
from __future__ import annotations

from typing import Any

from .config import Settings, get_composio_client

# --- Composio Instagram arac slug'lari -------------------------------------
# `python -m src.cli discover` komutuyla hesabindaki gercek isimleri gorebilirsin.
TOOL_GET_ACCOUNT = "INSTAGRAM_GET_BUSINESS_ACCOUNT_INFO"
TOOL_GET_USER_MEDIA = "INSTAGRAM_GET_USER_MEDIA"
TOOL_GET_MEDIA = "INSTAGRAM_GET_MEDIA"
TOOL_GET_MEDIA_INSIGHTS = "INSTAGRAM_GET_MEDIA_INSIGHTS"
TOOL_CREATE_MEDIA_CONTAINER = "INSTAGRAM_CREATE_MEDIA_CONTAINER"
TOOL_PUBLISH_MEDIA = "INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH"
TOOL_GET_POST_STATUS = "INSTAGRAM_GET_POST_STATUS"
TOOL_GET_COMMENTS = "INSTAGRAM_GET_MEDIA_COMMENTS"
TOOL_REPLY_COMMENT = "INSTAGRAM_REPLY_TO_COMMENT"
TOOL_DELETE_COMMENT = "INSTAGRAM_DELETE_COMMENT"
TOOL_LIST_CONVERSATIONS = "INSTAGRAM_LIST_ALL_CONVERSATIONS"
TOOL_LIST_MESSAGES = "INSTAGRAM_LIST_ALL_MESSAGES"
TOOL_SEND_MESSAGE = "INSTAGRAM_SEND_TEXT_MESSAGE"

# Video icin, konteyner olusturma araci genelde ayni; media_type=REELS/VIDEO ile calisir.
# Hesabinda ayri bir video araci varsa `discover` ciktisindan buraya yaz.
TOOL_CREATE_VIDEO_CONTAINER = TOOL_CREATE_MEDIA_CONTAINER


class InstagramError(RuntimeError):
    """Composio arac cagrisi basarisiz oldugunda firlatilir."""


class InstagramManager:
    """Instagram islemleri icin yuksek seviyeli, sade bir arayuz."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.load()
        self.client = get_composio_client(self.settings)
        self.user_id = self.settings.user_id

    # -- Dusuk seviye yardimci --------------------------------------------
    def _execute(self, slug: str, arguments: dict[str, Any] | None = None) -> Any:
        """Bir Composio aracini calistirir, sonucun 'data' kismini dondurur."""
        result = self.client.tools.execute(
            slug,
            user_id=self.user_id,
            arguments=arguments or {},
        )
        # SDK genelde {"successful": bool, "data": ..., "error": ...} dondurur.
        if isinstance(result, dict):
            successful = result.get("successful", result.get("successfull", True))
            if not successful:
                raise InstagramError(
                    f"[{slug}] basarisiz: {result.get('error') or result}"
                )
            return result.get("data", result)
        return result

    def _with_account(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Gerekliyse Instagram hesap ID'sini argumanlara ekler."""
        if self.settings.instagram_account_id and "ig_user_id" not in arguments:
            arguments = {"ig_user_id": self.settings.instagram_account_id, **arguments}
        return arguments

    # -- Kesif -------------------------------------------------------------
    def discover_tools(self) -> list[dict[str, Any]]:
        """Hesabinda kullanilabilir Instagram araclarini listeler.

        SDK surumune gore farkli metod isimleri olabildiginden birkac
        yontemi sirayla dener.
        """
        tools_api = self.client.tools
        # 1) Yeni SDK: tools.get(user_id=..., toolkits=[...])
        for kwargs in (
            {"user_id": self.user_id, "toolkits": ["INSTAGRAM"]},
            {"user_id": self.user_id, "toolkits": ["instagram"]},
        ):
            try:
                tools = tools_api.get(**kwargs)
                if tools:
                    return _normalize_tool_list(tools)
            except TypeError:
                break
            except Exception:
                continue
        # 2) Alternatif: tools.list(...)
        try:
            tools = tools_api.list(toolkits=["INSTAGRAM"])  # type: ignore[attr-defined]
            return _normalize_tool_list(tools)
        except Exception:
            return []

    # -- Profil / icerik okuma --------------------------------------------
    def get_account_info(self) -> Any:
        return self._execute(TOOL_GET_ACCOUNT, self._with_account({}))

    def list_media(self, limit: int = 10) -> Any:
        return self._execute(TOOL_GET_USER_MEDIA, self._with_account({"limit": limit}))

    def get_media(self, media_id: str) -> Any:
        return self._execute(TOOL_GET_MEDIA, {"media_id": media_id})

    def get_media_insights(self, media_id: str) -> Any:
        return self._execute(TOOL_GET_MEDIA_INSIGHTS, {"media_id": media_id})

    # -- Paylasim ----------------------------------------------------------
    def create_photo_post(self, image_url: str, caption: str = "") -> Any:
        """Tek fotograf paylasir: once konteyner olusturur, sonra yayinlar."""
        container = self._execute(
            TOOL_CREATE_MEDIA_CONTAINER,
            self._with_account({"image_url": image_url, "caption": caption}),
        )
        creation_id = _extract_id(container)
        if not creation_id:
            raise InstagramError(f"Konteyner ID alinamadi: {container}")
        return self._execute(
            TOOL_PUBLISH_MEDIA, self._with_account({"creation_id": creation_id})
        )

    def create_carousel(self, image_urls: list[str], caption: str = "") -> Any:
        """Coklu gorselli (carousel) gonderi paylasir."""
        child_ids: list[str] = []
        for url in image_urls:
            child = self._execute(
                TOOL_CREATE_MEDIA_CONTAINER,
                self._with_account({"image_url": url, "is_carousel_item": True}),
            )
            cid = _extract_id(child)
            if not cid:
                raise InstagramError(f"Carousel ogesi olusturulamadi: {url}")
            child_ids.append(cid)

        parent = self._execute(
            TOOL_CREATE_MEDIA_CONTAINER,
            self._with_account(
                {"media_type": "CAROUSEL", "children": child_ids, "caption": caption}
            ),
        )
        creation_id = _extract_id(parent)
        if not creation_id:
            raise InstagramError(f"Carousel konteyneri olusturulamadi: {parent}")
        return self._execute(
            TOOL_PUBLISH_MEDIA, self._with_account({"creation_id": creation_id})
        )

    def create_video_post(
        self, video_url: str, caption: str = "", as_reel: bool = True
    ) -> Any:
        """Video / Reels paylasir. Video islenmesi zaman aldigi icin
        yayinlamadan once durumu bekler."""
        media_type = "REELS" if as_reel else "VIDEO"
        container = self._execute(
            TOOL_CREATE_VIDEO_CONTAINER,
            self._with_account(
                {"video_url": video_url, "caption": caption, "media_type": media_type}
            ),
        )
        creation_id = _extract_id(container)
        if not creation_id:
            raise InstagramError(f"Video konteyneri olusturulamadi: {container}")
        self._wait_until_ready(creation_id)
        return self._execute(
            TOOL_PUBLISH_MEDIA, self._with_account({"creation_id": creation_id})
        )

    def _wait_until_ready(
        self, creation_id: str, timeout: int = 300, poll: int = 5
    ) -> None:
        """Video konteyneri 'FINISHED' olana kadar bekler."""
        import time

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                status = self._execute(
                    TOOL_GET_POST_STATUS, {"creation_id": creation_id}
                )
            except InstagramError:
                return  # durum araci yoksa bekleme yapmadan devam et
            code = _find_status(status)
            if code == "FINISHED":
                return
            if code == "ERROR":
                raise InstagramError(f"Video islenirken hata: {status}")
            time.sleep(poll)

    # -- Analitik raporu ---------------------------------------------------
    def analytics_report(self, limit: int = 10) -> dict[str, Any]:
        """Son gonderilerin istatistiklerini toplayip ozet rapor uretir."""
        media = self.list_media(limit=limit)
        items = _as_list(media)
        rows: list[dict[str, Any]] = []
        for item in items:
            media_id = _extract_id(item) or item.get("id") if isinstance(item, dict) else None
            if not media_id:
                continue
            try:
                insights = self.get_media_insights(str(media_id))
            except InstagramError:
                insights = {}
            metrics = _flatten_insights(insights)
            rows.append(
                {
                    "media_id": media_id,
                    "caption": (item.get("caption", "") if isinstance(item, dict) else "")[:60],
                    **metrics,
                }
            )
        totals: dict[str, int] = {}
        for row in rows:
            for key, val in row.items():
                if isinstance(val, (int, float)):
                    totals[key] = totals.get(key, 0) + int(val)
        return {"gonderi_sayisi": len(rows), "toplam": totals, "gonderiler": rows}

    # -- Yorum yonetimi ----------------------------------------------------
    def get_comments(self, media_id: str) -> Any:
        return self._execute(TOOL_GET_COMMENTS, {"media_id": media_id})

    def auto_reply_comments(
        self, media_id: str, message: str, limit: int | None = None
    ) -> list[dict[str, Any]]:
        """Bir gonderideki yorumlara ayni sablon mesajla yanit verir.
        Basit ve guvenli: sadece verilen mesaji, yanitlanacak yorumlara gonderir."""
        comments = _as_list(self.get_comments(media_id))
        results: list[dict[str, Any]] = []
        for comment in comments[: limit or len(comments)]:
            cid = _extract_id(comment) if isinstance(comment, dict) else None
            if not cid:
                continue
            try:
                self.reply_comment(str(cid), message)
                results.append({"comment_id": cid, "durum": "yanitlandi"})
            except InstagramError as exc:
                results.append({"comment_id": cid, "durum": f"hata: {exc}"})
        return results

    def reply_comment(self, comment_id: str, message: str) -> Any:
        return self._execute(
            TOOL_REPLY_COMMENT, {"comment_id": comment_id, "message": message}
        )

    def delete_comment(self, comment_id: str) -> Any:
        return self._execute(TOOL_DELETE_COMMENT, {"comment_id": comment_id})

    # -- Mesajlar (DM) -----------------------------------------------------
    def list_conversations(self) -> Any:
        return self._execute(TOOL_LIST_CONVERSATIONS, self._with_account({}))

    def list_messages(self, conversation_id: str) -> Any:
        return self._execute(TOOL_LIST_MESSAGES, {"conversation_id": conversation_id})

    def send_message(self, recipient_id: str, text: str) -> Any:
        return self._execute(
            TOOL_SEND_MESSAGE, {"recipient_id": recipient_id, "text": text}
        )


# --- Yardimci fonksiyonlar --------------------------------------------------
def _extract_id(data: Any) -> str | None:
    """Composio yanitindan bir 'id' degeri cikarmaya calisir."""
    if isinstance(data, dict):
        for key in ("id", "creation_id", "container_id"):
            if key in data and data[key]:
                return str(data[key])
        # Ic ice 'data' varsa oraya bak.
        if "data" in data:
            return _extract_id(data["data"])
    return None


def _as_list(data: Any) -> list[Any]:
    """Composio yanitindan bir liste cikarir (data/items/comments/... altindan)."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "items", "comments", "media", "results"):
            val = data.get(key)
            if isinstance(val, list):
                return val
            if isinstance(val, dict):
                nested = _as_list(val)
                if nested:
                    return nested
    return []


def _find_status(data: Any) -> str | None:
    """Video islenme durumunu (FINISHED/IN_PROGRESS/ERROR) bulur."""
    if isinstance(data, dict):
        for key in ("status_code", "status"):
            if key in data and isinstance(data[key], str):
                return data[key].upper()
        if "data" in data:
            return _find_status(data["data"])
    return None


def _flatten_insights(data: Any) -> dict[str, int]:
    """Insights yanitini {metrik_adi: deger} sozlugune cevirir."""
    metrics: dict[str, int] = {}
    items = _as_list(data)
    for item in items:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        values = item.get("values")
        value = None
        if isinstance(values, list) and values and isinstance(values[0], dict):
            value = values[0].get("value")
        elif "value" in item:
            value = item.get("value")
        if name and isinstance(value, (int, float)):
            metrics[str(name)] = int(value)
    return metrics


def _normalize_tool_list(tools: Any) -> list[dict[str, Any]]:
    """Farkli SDK bicimlerini {name, description} listesine cevirir."""
    normalized: list[dict[str, Any]] = []
    if isinstance(tools, dict):
        tools = tools.get("items") or tools.get("tools") or list(tools.values())
    for tool in tools or []:
        if isinstance(tool, dict):
            name = (
                tool.get("slug")
                or tool.get("name")
                or (tool.get("function") or {}).get("name")
            )
            desc = tool.get("description") or (tool.get("function") or {}).get(
                "description", ""
            )
        else:
            name = getattr(tool, "slug", None) or getattr(tool, "name", None)
            desc = getattr(tool, "description", "")
        if name:
            normalized.append({"name": name, "description": (desc or "")[:120]})
    return normalized
