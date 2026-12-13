"""
main.py — TGSolver Mobile (Kivy)
---------------------------------
Интерфейс поверх telethon_service.TelethonService. Экраны соответствуют
макету: Вход, Дашборд, Группы/Каналы (и ЛС), Чат-терминал (с медиа,
упоминанием, реплаем, антипином), Сессии.

Сборка в APK — см. buildozer.spec и README.md рядом с этим файлом.
"""

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition

from telethon_service import TelethonService

Window.clearcolor = (0.04, 0.05, 0.07, 1)

KV = """
#:import utils kivy.utils

<RootLabel@Label>:
    color: 0.85, 0.88, 0.92, 1
    halign: "left"
    valign: "middle"
    text_size: self.width, None

<Hint@Label>:
    color: 0.45, 0.5, 0.58, 1
    font_size: "12sp"
    halign: "left"
    text_size: self.width, None
    size_hint_y: None
    height: self.texture_size[1] + dp(4)

<Field@TextInput>:
    background_color: 0.09, 0.11, 0.15, 1
    foreground_color: 0.9, 0.95, 1, 1
    cursor_color: 0.2, 0.85, 0.95, 1
    hint_text_color: 0.4, 0.45, 0.52, 1
    padding: dp(10), dp(10)
    size_hint_y: None
    height: dp(44)
    multiline: False

<PrimaryButton@Button>:
    background_normal: ""
    background_color: 0.1, 0.72, 0.85, 1
    color: 0.02, 0.05, 0.07, 1
    bold: True
    size_hint_y: None
    height: dp(46)

<DangerButton@Button>:
    background_normal: ""
    background_color: 0.78, 0.18, 0.22, 1
    color: 1, 1, 1, 1
    size_hint_y: None
    height: dp(44)

<GhostButton@Button>:
    background_normal: ""
    background_color: 0.12, 0.14, 0.18, 1
    color: 0.8, 0.85, 0.9, 1
    size_hint_y: None
    height: dp(44)

<Toggle@ToggleButton>:
    background_normal: ""
    background_down: ""
    background_color: (0.1, 0.72, 0.85, 1) if self.state == "down" else (0.14, 0.16, 0.2, 1)
    color: (0.02,0.05,0.07,1) if self.state=="down" else (0.7,0.75,0.8,1)
    size_hint_y: None
    height: dp(40)

<Card@BoxLayout>:
    orientation: "vertical"
    padding: dp(14)
    spacing: dp(8)
    size_hint_y: None
    canvas.before:
        Color:
            rgba: 0.08, 0.10, 0.13, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<ListRow@BoxLayout>:
    size_hint_y: None
    height: dp(56)
    padding: dp(12), dp(6)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: 0.08, 0.10, 0.13, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]

<LoginScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(24)
        spacing: dp(14)
        Label:
            text: "⚡ TGSOLVER"
            font_size: "26sp"
            bold: True
            color: 0.1, 0.85, 0.95, 1
            size_hint_y: None
            height: dp(60)
        Hint:
            text: "Первый запуск — укажите данные с my.telegram.org"
        Field:
            id: api_id
            hint_text: "API ID"
            input_filter: "int"
        Field:
            id: api_hash
            hint_text: "API Hash"
        Field:
            id: phone
            hint_text: "Телефон +7..."
        Label:
            id: login_status
            text: ""
            color: 0.9, 0.4, 0.4, 1
            size_hint_y: None
            height: dp(24)
        PrimaryButton:
            text: "ВОЙТИ В АККАУНТ"
            on_release: root.start_login()
        Widget:

<CodeScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(24)
        spacing: dp(14)
        Label:
            text: "Код подтверждения"
            font_size: "20sp"
            bold: True
            color: 0.9, 0.93, 0.96, 1
            size_hint_y: None
            height: dp(40)
        Hint:
            id: code_hint
            text: ""
        Field:
            id: code
            hint_text: "Код из Telegram/SMS"
            input_filter: "int"
        Field:
            id: password
            hint_text: "Пароль 2FA (если есть)"
            password: True
        Label:
            id: code_status
            text: ""
            color: 0.9, 0.4, 0.4, 1
            size_hint_y: None
            height: dp(24)
        PrimaryButton:
            text: "ПОДТВЕРДИТЬ"
            on_release: root.confirm_code()
        Widget:

<DashboardScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(18)
        spacing: dp(12)
        BoxLayout:
            size_hint_y: None
            height: dp(50)
            Label:
                id: who
                text: "Загрузка..."
                color: 0.9, 0.93, 0.96, 1
                bold: True
                halign: "left"
                text_size: self.width, None
            GhostButton:
                text: "⇄"
                size_hint_x: None
                width: dp(44)
                on_release: root.manager.current = "sessions"
        GridLayout:
            cols: 2
            spacing: dp(10)
            size_hint_y: None
            height: dp(100)
            Card:
                height: dp(100)
                on_touch_down: if self.collide_point(*args[1].pos): root.open_list("group")
                Label:
                    text: "👥 Группы и\\nКаналы"
                    color: 0.1, 0.85, 0.95, 1
                    halign: "left"
                    text_size: self.width, None
            Card:
                height: dp(100)
                on_touch_down: if self.collide_point(*args[1].pos): root.open_list("dm")
                Label:
                    text: "✉ Личные\\nсообщения"
                    color: 0.75, 0.55, 0.95, 1
                    halign: "left"
                    text_size: self.width, None
        PrimaryButton:
            text: "⚙  НАСТРОЙКИ (ФОТО / ВИДЕО / УПОМИНАНИЕ)"
            on_release: root.manager.current = "settings"
        DangerButton:
            text: "⇄  СМЕНИТЬ АККАУНТ"
            on_release: root.manager.current = "change_account"
        Widget:

<ChatListScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(14)
        spacing: dp(10)
        BoxLayout:
            size_hint_y: None
            height: dp(40)
            GhostButton:
                text: "←"
                size_hint_x: None
                width: dp(44)
                on_release: root.manager.current = "dashboard"
            Label:
                id: title
                text: "Группы и каналы"
                bold: True
                color: 0.9, 0.93, 0.96, 1
        Field:
            id: search
            hint_text: "Поиск..."
            on_text: root.filter(self.text)
        ScrollView:
            BoxLayout:
                id: list_box
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height

<ChatScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(12)
        spacing: dp(8)
        BoxLayout:
            size_hint_y: None
            height: dp(40)
            GhostButton:
                text: "←"
                size_hint_x: None
                width: dp(44)
                on_release: root.manager.current = "dashboard"
            Label:
                id: title
                text: ""
                bold: True
                color: 0.9, 0.93, 0.96, 1
                halign: "left"
                text_size: self.width, None
            GhostButton:
                text: "⚙"
                size_hint_x: None
                width: dp(44)
                on_release: root.open_chat_settings()
        BoxLayout:
            size_hint_y: None
            height: dp(26)
            spacing: dp(6)
            Label:
                id: badges
                text: ""
                color: 0.5, 0.85, 0.6, 1
                font_size: "12sp"
                halign: "left"
                text_size: self.width, None
        ScrollView:
            BoxLayout:
                id: log_box
                orientation: "vertical"
                spacing: dp(6)
                size_hint_y: None
                height: self.minimum_height
                padding: dp(4)
        BoxLayout:
            size_hint_y: None
            height: dp(46)
            spacing: dp(8)
            Field:
                id: msg_input
                hint_text: "Сообщение..."
                height: dp(46)
                multiline: False
                on_text_validate: root.send()
            PrimaryButton:
                text: "➤"
                size_hint_x: None
                width: dp(56)
                on_release: root.send()

<SettingsScreen>:
    ScrollView:
        BoxLayout:
            orientation: "vertical"
            padding: dp(16)
            spacing: dp(12)
            size_hint_y: None
            height: self.minimum_height
            BoxLayout:
                size_hint_y: None
                height: dp(40)
                GhostButton:
                    text: "←"
                    size_hint_x: None
                    width: dp(44)
                    on_release: root.manager.current = "dashboard"
                Label:
                    text: "Настройки"
                    bold: True
                    color: 0.9, 0.93, 0.96, 1
            Card:
                height: dp(150)
                Label:
                    text: "🖼  Фото к сообщениям"
                    bold: True
                    color: 0.9, 0.93, 0.96, 1
                    size_hint_y: None
                    height: dp(24)
                Field:
                    id: photo_input
                    hint_text: "Путь к файлу или ссылка на сообщение TG"
                BoxLayout:
                    size_hint_y: None
                    height: dp(40)
                    spacing: dp(8)
                    Toggle:
                        id: photo_toggle
                        text: "Включено"
                        group: "nogroup1"
                        on_release: root.set_photo()
                    GhostButton:
                        text: "Убрать"
                        on_release: root.clear_photo()
            Card:
                height: dp(150)
                Label:
                    text: "🎬 Видео к сообщениям"
                    bold: True
                    color: 0.9, 0.93, 0.96, 1
                    size_hint_y: None
                    height: dp(24)
                Field:
                    id: video_input
                    hint_text: "Путь к файлу или ссылка на сообщение TG"
                BoxLayout:
                    size_hint_y: None
                    height: dp(40)
                    spacing: dp(8)
                    Toggle:
                        id: video_toggle
                        text: "Включено"
                        group: "nogroup2"
                        on_release: root.set_video()
                    GhostButton:
                        text: "Убрать"
                        on_release: root.clear_video()
            Card:
                height: dp(150)
                Label:
                    text: "👤 Упоминание юзернейма"
                    bold: True
                    color: 0.9, 0.93, 0.96, 1
                    size_hint_y: None
                    height: dp(24)
                Field:
                    id: mention_input
                    hint_text: "username (без @ или с @)"
                BoxLayout:
                    size_hint_y: None
                    height: dp(40)
                    spacing: dp(8)
                    Toggle:
                        id: mention_toggle
                        text: "Включено"
                        on_release: root.set_mention()
            Card:
                height: dp(160)
                Label:
                    text: "🛡  Антипин (защита закреплённых)"
                    bold: True
                    color: 0.9, 0.93, 0.96, 1
                    size_hint_y: None
                    height: dp(24)
                Hint:
                    id: antipin_count
                    text: "Выберите чат, чтобы настроить антипин"
                Field:
                    id: antipin_link
                    hint_text: "Ссылка на сообщение (t.me/.../123)"
                BoxLayout:
                    size_hint_y: None
                    height: dp(40)
                    spacing: dp(8)
                    PrimaryButton:
                        text: "Защитить"
                        on_release: root.protect_message()
                    DangerButton:
                        text: "Снять всё"
                        on_release: root.unprotect_chat()

<SessionsScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(14)
        spacing: dp(10)
        BoxLayout:
            size_hint_y: None
            height: dp(40)
            GhostButton:
                text: "←"
                size_hint_x: None
                width: dp(44)
                on_release: root.manager.current = "dashboard"
            Label:
                text: "Управление сессиями"
                bold: True
                color: 0.9, 0.93, 0.96, 1
        ScrollView:
            BoxLayout:
                id: list_box
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
        DangerButton:
            text: "КИКНУТЬ ВСЕ ДРУГИЕ СЕССИИ"
            on_release: root.kick_all()

<ChangeAccountScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: dp(24)
        spacing: dp(14)
        BoxLayout:
            size_hint_y: None
            height: dp(40)
            GhostButton:
                text: "←"
                size_hint_x: None
                width: dp(44)
                on_release: root.manager.current = "dashboard"
            Label:
                text: "Сменить аккаунт"
                bold: True
                color: 0.9, 0.93, 0.96, 1
        Field:
            id: new_phone
            hint_text: "Номер НОВОГО аккаунта +7..."
        Label:
            id: status
            text: ""
            color: 0.9, 0.4, 0.4, 1
            size_hint_y: None
            height: dp(24)
        PrimaryButton:
            text: "ВЫЙТИ И ВОЙТИ ПОД ДРУГИМ НОМЕРОМ"
            on_release: root.start_change()
"""


# --------------------------------------------------------------------- экраны
class LoginScreen(Screen):
    def on_pre_enter(self):
        svc = App.get_running_app().svc
        if svc.load_api():
            self.ids.api_id.text   = str(svc.api_id)
            self.ids.api_hash.text = svc.api_hash or ""
            self.ids.phone.text    = svc.phone or ""

    def start_login(self):
        app = App.get_running_app()
        svc = app.svc
        api_id, api_hash, phone = (self.ids.api_id.text.strip(),
                                    self.ids.api_hash.text.strip(),
                                    self.ids.phone.text.strip())
        if not (api_id and api_hash and phone):
            self.ids.login_status.text = "Заполните все поля"
            return
        svc.save_api(api_id, api_hash, phone)
        self.ids.login_status.text = "Подключение..."

        def done(code_hash):
            app.pending_phone = phone
            app.pending_code_hash = code_hash
            app.root.get_screen("code").ids.code_hint.text = f"Код отправлен на {phone}"
            app.root.current = "code"

        def error(ex):
            self.ids.login_status.text = str(ex)

        svc.call_ui(svc.send_code(phone), on_done=done, on_error=error)


class CodeScreen(Screen):
    def confirm_code(self):
        app = App.get_running_app()
        svc = app.svc
        code = self.ids.code.text.strip()
        password = self.ids.password.text.strip() or None
        self.ids.code_status.text = "Проверка..."

        def done(me):
            app.root.current = "dashboard"

        def error(ex):
            self.ids.code_status.text = str(ex)

        svc.call_ui(
            svc.sign_in(app.pending_phone, code, app.pending_code_hash, password),
            on_done=done, on_error=error)


class DashboardScreen(Screen):
    def on_pre_enter(self):
        svc = App.get_running_app().svc
        name = (svc.me.first_name if svc.me else None) or svc.phone or "?"
        self.ids.who.text = f"👤 {name}"

    def open_list(self, mode):
        app = App.get_running_app()
        app.chat_mode = mode
        app.root.current = "chatlist"


class ChatListScreen(Screen):
    _items = ListProperty([])

    def on_pre_enter(self):
        app = App.get_running_app()
        svc = app.svc
        self.ids.title.text = "Группы и каналы" if app.chat_mode == "group" else "Личные сообщения"
        self.ids.list_box.clear_widgets()
        self.ids.search.text = ""

        coro = svc.list_groups() if app.chat_mode == "group" else svc.list_dms()

        def done(items):
            self._items = items
            self._render(items)

        def error(ex):
            from kivy.uix.label import Label
            self.ids.list_box.add_widget(Label(text=str(ex), color=(0.9, 0.4, 0.4, 1),
                                                size_hint_y=None, height=40))

        svc.call_ui(coro, on_done=done, on_error=error)

    def _render(self, items):
        from kivy.metrics import dp
        from kivy.uix.label import Label
        self.ids.list_box.clear_widgets()
        for item in items:
            row = Factory.ListRow()
            label_text = item["title"]
            if "kind" in item:
                label_text += f"   [{item['kind']}]"
            lbl = Label(text=label_text, color=(0.88, 0.9, 0.94, 1),
                        halign="left", valign="middle")
            lbl.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
            row.add_widget(lbl)
            btn = GhostButtonRow(item)
            row.add_widget(btn)
            self.ids.list_box.add_widget(row)

    def filter(self, text):
        text = text.lower().strip()
        filtered = [i for i in self._items if text in i["title"].lower()] if text else self._items
        self._render(filtered)


from kivy.uix.boxlayout import BoxLayout as _BL  # noqa: E402
from kivy.uix.button import Button as _Btn       # noqa: E402


class GhostButtonRow(_Btn):
    """Маленькая кнопка «Выбрать» внутри строки списка чатов."""

    def __init__(self, item, **kw):
        super().__init__(text="Выбрать", size_hint=(None, None),
                          size=(100, 36), background_normal="",
                          background_color=(0.1, 0.72, 0.85, 1),
                          color=(0.02, 0.05, 0.07, 1), **kw)
        self.item = item
        self.bind(on_release=self._choose)

    def _choose(self, *_):
        app = App.get_running_app()
        app.svc.select_entity(self.item)
        app.root.get_screen("chat").ids.title.text = self.item["title"]
        app.root.current = "chat"


class ChatScreen(Screen):
    def on_pre_enter(self):
        svc = App.get_running_app().svc
        self.ids.title.text = svc.chat_title or "Чат"
        self._refresh_badges()

    def _refresh_badges(self):
        svc = App.get_running_app().svc
        parts = []
        if svc.reply_to_id:
            parts.append(f"↩ #{svc.reply_to_id}")
        if svc.photo_on and svc.photo_media:
            parts.append("🖼 фото")
        if svc.video_on and svc.video_media:
            parts.append("🎬 видео")
        if svc.mention_on and svc.mention_username:
            parts.append(f"@{svc.mention_username}")
        n = svc.protected_count()
        if n:
            parts.append(f"🛡 {n}")
        self.ids.badges.text = "   ".join(parts)

    def open_chat_settings(self):
        App.get_running_app().root.current = "settings"

    def send(self):
        app = App.get_running_app()
        svc = app.svc
        text = self.ids.msg_input.text
        if not text.strip():
            return
        self.ids.msg_input.text = ""
        self._log(f"Я: {text}", (0.6, 0.85, 1, 1))

        def done(_):
            pass

        def error(ex):
            self._log(f"Ошибка: {ex}", (0.95, 0.4, 0.4, 1))

        svc.call_ui(svc.send(text), on_done=done, on_error=error)

    def _log(self, text, color):
        from kivy.uix.label import Label
        lbl = Label(text=text, color=color, size_hint_y=None, halign="left",
                    valign="middle")
        lbl.bind(width=lambda w, *_: setattr(w, "text_size", (w.width, None)))
        lbl.bind(texture_size=lambda w, *_: setattr(w, "height", w.texture_size[1] + 6))
        self.ids.log_box.add_widget(lbl)


class SettingsScreen(Screen):
    def on_pre_enter(self):
        svc = App.get_running_app().svc
        self.ids.photo_input.text   = svc.photo_media if isinstance(svc.photo_media, str) else ""
        self.ids.video_input.text   = svc.video_media if isinstance(svc.video_media, str) else ""
        self.ids.mention_input.text = svc.mention_username or ""
        self.ids.photo_toggle.state   = "down" if svc.photo_on else "normal"
        self.ids.video_toggle.state   = "down" if svc.video_on else "normal"
        self.ids.mention_toggle.state = "down" if svc.mention_on else "normal"
        n = svc.protected_count()
        self.ids.antipin_count.text = (
            f"Защищено сообщений в текущем чате: {n}" if svc.target_entity
            else "Сначала выберите чат в «Группы/ЛС», чтобы настроить антипин")

    def set_photo(self):
        svc = App.get_running_app().svc
        path = self.ids.photo_input.text.strip()
        if not path:
            svc.photo_on = self.ids.photo_toggle.state == "down"
            return

        def done(_):
            pass

        def error(ex):
            self.ids.photo_input.hint_text = str(ex)
            self.ids.photo_toggle.state = "normal"

        svc.call_ui(svc.set_photo(path), on_done=done, on_error=error)

    def clear_photo(self):
        App.get_running_app().svc.photo_on = False
        App.get_running_app().svc.photo_media = None
        self.ids.photo_input.text = ""
        self.ids.photo_toggle.state = "normal"

    def set_video(self):
        svc = App.get_running_app().svc
        path = self.ids.video_input.text.strip()
        if not path:
            svc.video_on = self.ids.video_toggle.state == "down"
            return

        def done(_):
            pass

        def error(ex):
            self.ids.video_input.hint_text = str(ex)
            self.ids.video_toggle.state = "normal"

        svc.call_ui(svc.set_video(path), on_done=done, on_error=error)

    def clear_video(self):
        App.get_running_app().svc.video_on = False
        App.get_running_app().svc.video_media = None
        self.ids.video_input.text = ""
        self.ids.video_toggle.state = "normal"

    def set_mention(self):
        svc = App.get_running_app().svc
        uname = self.ids.mention_input.text.strip().lstrip("@")
        svc.mention_username = uname or None
        svc.mention_on = bool(uname) and self.ids.mention_toggle.state == "down"

    def protect_message(self):
        svc = App.get_running_app().svc
        if not svc.target_entity:
            self.ids.antipin_count.text = "Сначала выберите чат"
            return
        link = self.ids.antipin_link.text.strip()
        if not link:
            return

        def done(mid):
            self.ids.antipin_count.text = f"Защищено сообщений в текущем чате: {svc.protected_count()}"
            self.ids.antipin_link.text = ""

        def error(ex):
            self.ids.antipin_count.text = str(ex)

        svc.call_ui(svc.protect_message(link), on_done=done, on_error=error)

    def unprotect_chat(self):
        svc = App.get_running_app().svc
        svc.unprotect_current_chat()
        self.ids.antipin_count.text = "Защищено сообщений в текущем чате: 0"


class SessionsScreen(Screen):
    def on_pre_enter(self):
        svc = App.get_running_app().svc
        self.ids.list_box.clear_widgets()

        def done(sessions):
            from kivy.uix.label import Label
            if not sessions:
                self.ids.list_box.add_widget(
                    Label(text="Других сессий нет", color=(0.6, 0.7, 0.6, 1),
                          size_hint_y=None, height=40))
                return
            for a in sessions:
                row = Factory.ListRow()
                lbl = Label(text=f"{a.app_name}  {a.device_model or ''}  {a.ip}",
                            color=(0.85, 0.88, 0.92, 1), halign="left", valign="middle")
                lbl.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
                row.add_widget(lbl)
                self.ids.list_box.add_widget(row)

        def error(ex):
            from kivy.uix.label import Label
            self.ids.list_box.add_widget(Label(text=str(ex), color=(0.9, 0.4, 0.4, 1),
                                                size_hint_y=None, height=40))

        svc.call_ui(svc.list_other_sessions(), on_done=done, on_error=error)

    def kick_all(self):
        svc = App.get_running_app().svc

        def done(res):
            kicked, total = res
            self.on_pre_enter()

        svc.call_ui(svc.kick_other_sessions(), on_done=done)


class ChangeAccountScreen(Screen):
    def start_change(self):
        app = App.get_running_app()
        svc = app.svc
        new_phone = self.ids.new_phone.text.strip()
        if not new_phone:
            return
        self.ids.status.text = "Выходим и запрашиваем код..."

        def done(code_hash):
            app.pending_phone = new_phone
            app.pending_code_hash = code_hash
            app.root.get_screen("code").ids.code_hint.text = f"Код отправлен на {new_phone}"
            app.root.current = "code"

        def error(ex):
            self.ids.status.text = str(ex)

        svc.call_ui(svc.change_account(new_phone), on_done=done, on_error=error)


class TGSolverApp(App):
    chat_mode = StringProperty("group")

    def build(self):
        self.svc = TelethonService()
        self.pending_phone = None
        self.pending_code_hash = None

        Builder.load_string(KV)
        sm = ScreenManager(transition=SlideTransition())
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(CodeScreen(name="code"))
        sm.add_widget(DashboardScreen(name="dashboard"))
        sm.add_widget(ChatListScreen(name="chatlist"))
        sm.add_widget(ChatScreen(name="chat"))
        sm.add_widget(SettingsScreen(name="settings"))
        sm.add_widget(SessionsScreen(name="sessions"))
        sm.add_widget(ChangeAccountScreen(name="change_account"))
        self._sm = sm

        Clock.schedule_once(self._try_auto_login, 0.3)
        return sm

    def _try_auto_login(self, *_):
        if not self.svc.load_api():
            self._sm.current = "login"
            return

        def done(me):
            if me:
                self._sm.current = "dashboard"
            else:
                self._sm.current = "login"

        def error(_ex):
            self._sm.current = "login"

        self.svc.call_ui(self.svc.try_auto_login(), on_done=done, on_error=error)


if __name__ == "__main__":
    TGSolverApp().run()
