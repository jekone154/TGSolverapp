"""
telethon_service.py
--------------------
Весь Telegram-движок приложения (на базе Telethon, той же библиотеки, что и
в консольном TGSolver.py). Работает в отдельном потоке со своим asyncio-loop,
чтобы не блокировать интерфейс Kivy.

UI (main.py) вызывает методы через:
    service.call_ui(coro, on_done=..., on_error=...)
— это планирует корутину в фоновом loop и возвращает результат в
главный поток Kivy через Clock, так что обновлять виджеты можно сразу
в колбэках on_done/on_error.

Для разовых синхронных нужд (редко) есть call(coro) — блокирующий вызов,
использовать только не из UI-потока.
"""

import asyncio
import json
import os
import re
import threading

from telethon import TelegramClient, events, utils
from telethon.tl.functions.account import GetAuthorizationsRequest, ResetAuthorizationRequest
from telethon.tl.functions.messages import GetDialogsRequest, UpdatePinnedMessageRequest
from telethon.tl.types import (
    InputPeerChannel, InputPeerChat, InputPeerEmpty, InputPeerUser, PeerChannel,
    UpdatePinnedChannelMessages, UpdatePinnedMessages, User,
)

API_FILE     = "api.json"
SESSION_NAME = "session_tgsolver_mobile"


def parse_link(link: str):
    """Разбирает ссылку на сообщение: t.me/username/123 или t.me/c/CHATID/123."""
    link = link.strip()
    m = re.match(r'https?://t\.me/c/(\d+)/(\d+)', link)
    if m:
        return int(m.group(1)), int(m.group(2)), True
    m = re.match(r'https?://t\.me/([^/]+)/(\d+)', link)
    if m:
        return m.group(1), int(m.group(2)), False
    return None, None, False


class TelethonService:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.client = None
        self.api_id = None
        self.api_hash = None
        self.phone = None
        self.me = None

        # Состояние "текущего чата и настроек" — зеркало того, что было
        # в TGSolver.py (self.photo_on, self.video_on, упоминание, антипин...)
        self.target_entity    = None
        self.chat_title        = ""
        self.reply_to_id      = None
        self.photo_media      = None
        self.photo_on         = False
        self.video_media      = None
        self.video_on         = False
        self.mention_username = None
        self.mention_on       = False
        self.protected_pins   = {}   # {peer_id: {msg_id, ...}}

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    # ---------------------------------------------------------- инфраструктура
    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def call(self, coro, timeout=60):
        """Блокирующий вызов — ждать результат. НЕ использовать из UI-потока
        напрямую (заблокирует интерфейс); только из фоновых задач."""
        fut = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return fut.result(timeout)

    def call_ui(self, coro, on_done=None, on_error=None):
        """Неблокирующий вызов для UI: результат/ошибка прилетят в on_done/on_error
        уже в главном потоке Kivy (через Clock), виджеты трогать можно сразу."""
        from kivy.clock import Clock

        def _finished(fut):
            try:
                res = fut.result()
            except Exception as ex:                       # noqa: BLE001
                # Python удаляет переменную исключения сразу по выходу из
                # except-блока (PEP 3110) — поэтому сохраняем её в captured,
                # иначе к моменту срабатывания Clock-колбэка ex уже не существует.
                captured = ex
                if on_error:
                    Clock.schedule_once(lambda dt, e=captured: on_error(e))
                return
            if on_done:
                Clock.schedule_once(lambda dt: on_done(res))

        fut = asyncio.run_coroutine_threadsafe(coro, self.loop)
        fut.add_done_callback(_finished)
        return fut

    # ---------------------------------------------------------- API / сессия
    def load_api(self) -> bool:
        if os.path.exists(API_FILE):
            with open(API_FILE) as f:
                d = json.load(f)
            self.api_id, self.api_hash, self.phone = d["api_id"], d["api_hash"], d.get("phone")
            return True
        return False

    def save_api(self, api_id=None, api_hash=None, phone=None):
        if api_id is not None:
            self.api_id = int(api_id)
        if api_hash is not None:
            self.api_hash = api_hash
        if phone is not None:
            self.phone = phone
        with open(API_FILE, "w") as f:
            json.dump({"api_id": self.api_id, "api_hash": self.api_hash, "phone": self.phone}, f)

    def _ensure_client(self):
        if self.client is None:
            self.client = TelegramClient(
                SESSION_NAME, self.api_id, self.api_hash,
                connection_retries=5, request_retries=5,
                flood_sleep_threshold=0, loop=self.loop,
            )
            self.client.add_event_handler(self._on_raw_update, events.Raw())

    async def try_auto_login(self):
        """Если уже есть валидная локальная сессия — войти без запроса кода."""
        self._ensure_client()
        await self.client.connect()
        if await self.client.is_user_authorized():
            self.me = await self.client.get_me()
            return self.me
        return None

    async def send_code(self, phone: str):
        self._ensure_client()
        if not self.client.is_connected():
            await self.client.connect()
        self.phone = phone
        sent = await self.client.send_code_request(phone)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, phone_code_hash: str, password: str = None):
        from telethon.errors import SessionPasswordNeededError
        try:
            await self.client.sign_in(phone, code, phone_code_hash=phone_code_hash)
        except SessionPasswordNeededError:
            if not password:
                raise
            await self.client.sign_in(password=password)
        self.me = await self.client.get_me()
        self.save_api(phone=phone)
        return self.me

    async def change_account(self, new_phone: str):
        """Выйти из текущего аккаунта и залогиниться на новый номер — вернёт
        phone_code_hash, дальше обычный sign_in."""
        try:
            await self.client.log_out()
        except Exception:
            pass
        for ext in ("", "-journal"):
            path = f"{SESSION_NAME}.session{ext}"
            if os.path.exists(path):
                os.remove(path)
        self.client = None
        self._ensure_client()
        await self.client.connect()
        return await self.send_code(new_phone)

    # ---------------------------------------------------------- диалоги
    async def _fetch_dialogs(self):
        res = await self.client(GetDialogsRequest(
            offset_date=None, offset_id=0, offset_peer=InputPeerEmpty(),
            limit=900, hash=0))
        return res.chats, res.users

    async def list_groups(self):
        chats, _ = await self._fetch_dialogs()
        groups = [g for g in chats if not isinstance(g, User)]
        out = []
        for g in groups:
            kind = ("канал" if getattr(g, "broadcast", False) else
                    "супергруппа" if getattr(g, "megagroup", False) else "группа")
            out.append({"id": g.id, "title": g.title, "kind": kind, "obj": g})
        return out

    async def list_dms(self):
        _, users = await self._fetch_dialogs()
        out = []
        for u in users:
            if getattr(u, "bot", False) or getattr(u, "is_self", False):
                continue
            name = u.first_name or u.username or str(u.id)
            out.append({"id": u.id, "title": name, "obj": u})
        return out

    def select_entity(self, item: dict):
        g = item["obj"]
        if isinstance(g, User):
            self.target_entity = InputPeerUser(g.id, g.access_hash)
        elif getattr(g, "access_hash", None) is not None:
            self.target_entity = InputPeerChannel(g.id, g.access_hash)
        else:
            self.target_entity = InputPeerChat(g.id)
        self.chat_title  = item["title"]
        self.reply_to_id = None

    # ---------------------------------------------------------- отправка
    async def send(self, text: str):
        if not text.strip():
            return
        msg = text
        if self.mention_on and self.mention_username:
            msg = f"@{self.mention_username} {msg}"
        kw = {}
        if self.reply_to_id:
            kw["reply_to"] = self.reply_to_id

        media = []
        if self.photo_on and self.photo_media:
            media.append(self.photo_media)
        if self.video_on and self.video_media:
            media.append(self.video_media)

        if not media:
            await self.client.send_message(self.target_entity, msg, **kw)
            return
        files = media if len(media) > 1 else media[0]
        if len(msg) <= 1024:
            await self.client.send_file(self.target_entity, files, caption=msg, **kw)
        else:
            await self.client.send_file(self.target_entity, files, **kw)
            await self.client.send_message(self.target_entity, msg, **kw)

    # ---------------------------------------------------------- медиа и реплай по ссылке
    async def _get_link_message(self, link: str):
        target, mid, private = parse_link(link)
        if not mid:
            return None
        entity = await self.client.get_entity(PeerChannel(target) if private else target)
        return await self.client.get_messages(entity, ids=mid)

    async def set_photo(self, path_or_link: str):
        path_or_link = path_or_link.strip().strip('"').strip("'")
        if re.match(r'https?://', path_or_link):
            msg = await self._get_link_message(path_or_link)
            media = msg and (msg.photo or msg.document)
            if not media:
                raise ValueError("В сообщении по этой ссылке нет фото")
            self.photo_media = media
        else:
            path = os.path.abspath(os.path.expanduser(path_or_link))
            if not os.path.isfile(path):
                raise ValueError("Файл не найден")
            self.photo_media = path
        self.photo_on = True

    async def set_video(self, path_or_link: str):
        path_or_link = path_or_link.strip().strip('"').strip("'")
        if re.match(r'https?://', path_or_link):
            msg = await self._get_link_message(path_or_link)
            media = msg and (msg.video or msg.document)
            if not media:
                raise ValueError("В сообщении по этой ссылке нет видео")
            self.video_media = media
        else:
            path = os.path.abspath(os.path.expanduser(path_or_link))
            if not os.path.isfile(path):
                raise ValueError("Файл не найден")
            self.video_media = path
        self.video_on = True

    def clear_media(self):
        self.photo_media = None; self.photo_on = False
        self.video_media = None; self.video_on = False

    async def set_reply(self, link: str):
        _, mid, _ = parse_link(link)
        if not mid:
            raise ValueError("Не похоже на ссылку на сообщение")
        self.reply_to_id = mid

    # ---------------------------------------------------------- антипин
    async def protect_message(self, link: str):
        msg = await self._get_link_message(link)
        if not msg:
            raise ValueError("Сообщение не найдено (вы состоите в этом чате?)")
        await self.client(UpdatePinnedMessageRequest(
            peer=self.target_entity, id=msg.id, unpin=False, silent=True))
        key = utils.get_peer_id(self.target_entity)
        self.protected_pins.setdefault(key, set()).add(msg.id)
        return msg.id

    def protected_count(self):
        if not self.target_entity:
            return 0
        return len(self.protected_pins.get(utils.get_peer_id(self.target_entity), ()))

    def unprotect_current_chat(self):
        if self.target_entity:
            self.protected_pins.pop(utils.get_peer_id(self.target_entity), None)

    async def _on_raw_update(self, update):
        """Если кто-то открепляет защищённое сообщение — закрепляем обратно."""
        if isinstance(update, UpdatePinnedChannelMessages):
            if update.pinned:
                return
            peer = PeerChannel(update.channel_id)
        elif isinstance(update, UpdatePinnedMessages):
            if update.pinned:
                return
            peer = update.peer
        else:
            return

        ids = self.protected_pins.get(utils.get_peer_id(peer))
        if not ids:
            return
        restore = [i for i in update.messages if i in ids]
        if not restore:
            return
        try:
            entity = await self.client.get_input_entity(peer)
        except Exception:
            return
        for mid in restore:
            try:
                await self.client(UpdatePinnedMessageRequest(
                    peer=entity, id=mid, unpin=False, silent=True))
            except Exception:
                pass

    # ---------------------------------------------------------- сессии
    async def list_other_sessions(self):
        auths = await self.client(GetAuthorizationsRequest())
        return [a for a in auths.authorizations if not a.current]

    async def kick_other_sessions(self):
        others = await self.list_other_sessions()
        kicked = 0
        for a in others:
            try:
                await self.client(ResetAuthorizationRequest(hash=a.hash))
                kicked += 1
            except Exception:
                pass
        return kicked, len(others)
