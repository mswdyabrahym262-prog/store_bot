import json
import os
import threading
import time
from datetime import datetime, timedelta
from urllib.parse import urlparse

import requests
import telebot
from telebot import types

# ==============================================================================
# 1. الإعدادات الأساسية (غيّر BOT_TOKEN و ADMIN_ID فقط)
# ==============================================================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "ضع_توكن_البوت_الجديد_هنا")
ADMIN_ID = os.getenv("ADMIN_ID", "ضع_رقم_تعريف_الادمن_هنا")

WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "+213563995096")
WHATSAPP_LINK = os.getenv("WHATSAPP_LINK", "https://wa.me/213563995096")
SUPPORT_PHONE = os.getenv("SUPPORT_PHONE", f"WhatsApp: {WHATSAPP_NUMBER} | {WHATSAPP_LINK}")

# ==============================================================================
# 2. بيانات الدفع الثلاثة لاستقبال اشتراك 5$ شهرياً (بعد 30 يوماً مجانية)
# ==============================================================================
PAYPAL_LINK = os.getenv("PAYPAL_LINK", "PayPal: mswdyabrahym262@gmail.com ($5)")
BINANCE_PAY_ID = os.getenv("BINANCE_PAY_ID", "1254353409")
AIRTM_ACCOUNT = os.getenv("AIRTM_ACCOUNT", "mswdyabrahym262@gmail.com")

# ==============================================================================
# 3. إعدادات التخزين والاشتراكات والحدود
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.getenv("DATA_FILE", os.path.join(BASE_DIR, "store_bot_subscriptions.json"))

TRIAL_DAYS = 30
PLAN_DAYS = 30
MAX_STORED_LINKS = 15
LINK_TIMEOUT_SECONDS = 8
RATE_LIMIT_SECONDS = 2.0
MAX_INPUT_LENGTH = 1000

if not BOT_TOKEN or BOT_TOKEN == "ضع_توكن_البوت_الجديد_هنا":
    raise ValueError("يرجى وضع BOT_TOKEN الصحيح في أعلى الكود قبل التشغيل.")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

# ==============================================================================
# 4. النصوص والترجمات (5 لغات: العربية، الإنجليزية، الصينية، الإسبانية، الفرنسية)
# ==============================================================================
SUPPORTED_LANGUAGES = {
    "ar": "العربية",
    "en": "English",
    "zh": "中文",
    "es": "Español",
    "fr": "Français",
}

TEXTS = {
    "ar": {
        "choose_lang": "اختر لغتك / Choose language / 选择语言 / Elegir idioma / Choisir la langue:",
        "welcome": (
            "أهلاً بك في مساعد التجارة الإلكترونية وإدارة الاشتراكات الذكي!\n"
            "• فترة تجريبية مجانية: 30 يوماً كاملة.\n"
            "• الاشتراك الشهري بعد التجربة: 5$ شهرياً.\n"
            "• طرق الدفع: PayPal (أساسي)، Binance (ثانٍ)، AirTM (ثالث).\n"
            "• ميزة المتاجر: فحص الروابط والصفحات بسرعة وتنبيهات الحالة.\n"
            "• واتساب الإدارة المباشر: {wa_num} ({wa_link})"
        ),
        "btn_status": "حالة الاشتراك",
        "btn_renew": "اشتراك / تجديد 5$ (30 يوماً)",
        "btn_check_links": "فحص روابط المتجر",
        "btn_support": "خدمة العملاء والدعم / الآراء",
        "btn_lang": "تغيير اللغة",
        "status_msg": "حالة الاشتراك: {status}\nتاريخ الانتهاء: {exp}\nالروابط المحفوظة: {links_count}",
        "active": "نشط",
        "expired": "منتهي",
        "expired_block": "انتهت فترة اشتراكك. جدّد باقة الـ 5$ لمدة 30 يوماً عبر PayPal أو Binance أو AirTM لمواصلة الاستخدام.",
        "pay_msg": (
            "الاشتراك الشهري: 5$ لمدة 30 يوماً\n"
            "1) PayPal (الأساسي): {paypal}\n"
            "2) Binance Pay ID (الثانٍ): {binance}\n"
            "3) AirTM (الثالث): {airtm}\n\n"
            "بعد الدفع، أرسل رقم العملية أو تفاصيل الإثبات هنا ليتم التحقق والتفعيل."
        ),
        "proof_received": "تم استلام إثبات الدفع وإرساله للمراجعة بأمان. سيتم التفعيل فور التحقق.",
        "ask_links": (
            "أرسل روابط متجرك أو صفحاتك لفحصها (يمكنك إرسال رابط واحد أو عدة روابط مفصولة بفاصلة أو سطر جديد).\n"
            "الروابط المحفوظة حالياً: {count}"
        ),
        "no_valid_links": "لم يتم العثور على روابط صحيحة. أرسل رابطاً مثل: https://example.com",
        "check_header": "نتائج فحص الروابط والصفحات:",
        "check_summary": "الملخص: {ok} سليم | {issues} يحتاج انتباه",
        "support_prompt": (
            "أهلاً بك في خدمة العملاء والدعم الفني والآراء.\n"
            "رقم الواتساب المباشر: {phone}\n"
            "أو اكتب مشكلتك أو سؤالك أو رأيك ومقترحك لتطوير البوت هنا في رسالة واحدة."
        ),
        "support_received": "شكراً لك! تم إرسال رسالتك إلى فريق الدعم والآراء.",
        "approved_msg": "تم تفعيل/تجديد اشتراكك بنجاح لمدة 30 يوماً إضافية! تاريخ الانتهاء الجديد: {exp}",
        "rate_limit": "يرجى التمهل قليلاً بين الرسائل.",
        "empty_input": "يرجى إدخال نص واضح وغير فارغ.",
    },
    "en": {
        "choose_lang": "Choose language / اختر لغتك / 选择语言 / Elegir idioma / Choisir la langue:",
        "welcome": (
            "Welcome to the E-Commerce Assistant & Smart Subscription Bot!\n"
            "• Free trial: 30 full days.\n"
            "• Monthly plan after trial: $5/month.\n"
            "• Payment options: PayPal (Primary), Binance (Secondary), AirTM (Third).\n"
            "• Store feature: Fast link & page health checker.\n"
            "• Direct WhatsApp: {wa_num} ({wa_link})"
        ),
        "btn_status": "Subscription Status",
        "btn_renew": "Subscribe / Renew $5 (30 Days)",
        "btn_check_links": "Check Store Links",
        "btn_support": "Customer Support & Feedback",
        "btn_lang": "Change Language",
        "status_msg": "Status: {status}\nExpires on: {exp}\nSaved links: {links_count}",
        "active": "Active",
        "expired": "Expired",
        "expired_block": "Your subscription has expired. Renew the $5/30-day plan via PayPal, Binance, or AirTM to continue.",
        "pay_msg": (
            "Monthly Plan: $5 for 30 days\n"
            "1) PayPal (Primary): {paypal}\n"
            "2) Binance Pay ID (Secondary): {binance}\n"
            "3) AirTM (Third): {airtm}\n\n"
            "After paying, send your transaction ID or payment proof here for verification."
        ),
        "proof_received": "Payment proof received securely. Your plan will be activated once verified.",
        "ask_links": (
            "Send your store or page URLs to check (one link or multiple separated by comma or new line).\n"
            "Currently saved links: {count}"
        ),
        "no_valid_links": "No valid URLs found. Example: https://example.com",
        "check_header": "Link & Page Health Check Results:",
        "check_summary": "Summary: {ok} Healthy | {issues} Need Attention",
        "support_prompt": (
            "Welcome to Customer Support, Technical Help & Feedback.\n"
            "Direct WhatsApp: {phone}\n"
            "Or write your issue, question, or improvement idea here in one message."
        ),
        "support_received": "Thank you! Your message has been sent to support and feedback.",
        "approved_msg": "Your subscription is active for 30 more days! New expiration date: {exp}",
        "rate_limit": "Please slow down slightly between requests.",
        "empty_input": "Please enter a valid non-empty message.",
    },
    "zh": {
        "choose_lang": "选择语言 / Choose language / اختر لغتك / Elegir idioma / Choisir la langue:",
        "welcome": (
            "欢迎使用电子商务助手与智能订阅机器人！\n"
            "• 免费试用：完整30天。\n"
            "• 试用后月费：每月 $5。\n"
            "• 支付方式：PayPal（首选）、Binance（备选）、AirTM（第三选项）。\n"
            "• 店铺功能：快速检测店铺链接与页面状态。\n"
            "• 管理员 WhatsApp：{wa_num} ({wa_link})"
        ),
        "btn_status": "订阅状态",
        "btn_renew": "订阅 / 续费 $5（30天）",
        "btn_check_links": "检测店铺链接",
        "btn_support": "客服支持与意见反馈",
        "btn_lang": "切换语言",
        "status_msg": "状态：{status}\n到期日期：{exp}\n已保存链接：{links_count}",
        "active": "有效",
        "expired": "已过期",
        "expired_block": "您的订阅已过期。请通过 PayPal、Binance 或 AirTM 续费 $5（30天）以继续使用。",
        "pay_msg": (
            "月度套餐：30天 $5\n"
            "1) PayPal（首选）：{paypal}\n"
            "2) Binance Pay ID（备选）：{binance}\n"
            "3) AirTM（第三选项）：{airtm}\n\n"
            "付款后，请在此发送交易单号或支付凭证以便核实开通。"
        ),
        "proof_received": "已安全收到支付凭证，核实后将为您开通订阅。",
        "ask_links": (
            "请发送要检测的店铺或页面链接（可发单个或多个，用逗号或换行分隔）。\n"
            "当前已保存链接：{count}"
        ),
        "no_valid_links": "未发现有效链接，例如：https://example.com",
        "check_header": "链接与页面健康检测结果：",
        "check_summary": "汇总：{ok} 正常 | {issues} 需关注",
        "support_prompt": (
            "欢迎联系客服支持、技术帮助与意见反馈。\n"
            "直接 WhatsApp：{phone}\n"
            "或用一条消息发送您的问题、疑问或改进建议。"
        ),
        "support_received": "感谢您的反馈！您的消息已提交给支持团队。",
        "approved_msg": "您的订阅已成功续费30天！新到期日期：{exp}",
        "rate_limit": "操作过于频繁，请稍后再试。",
        "empty_input": "请输入有效的文本内容。",
    },
    "es": {
        "choose_lang": "Elegir idioma / Choose language / اختر لغتك / 选择语言 / Choisir la langue:",
        "welcome": (
            "¡Bienvenido al Asistente de Comercio Electrónico y Bot de Suscripciones!\n"
            "• Prueba gratuita: 30 días completos.\n"
            "• Plan mensual tras la prueba: $5/mes.\n"
            "• Métodos de pago: PayPal (Principal), Binance (Secundario), AirTM (Tercero).\n"
            "• Función para tiendas: Revisión rápida de enlaces y páginas.\n"
            "• WhatsApp directo: {wa_num} ({wa_link})"
        ),
        "btn_status": "Estado de Suscripción",
        "btn_renew": "Suscribirse / Renovar $5 (30 días)",
        "btn_check_links": "Revisar Enlaces de Tienda",
        "btn_support": "Soporte al Cliente y Opiniones",
        "btn_lang": "Cambiar Idioma",
        "status_msg": "Estado: {status}\nVence el: {exp}\nEnlaces guardados: {links_count}",
        "active": "Activa",
        "expired": "Vencida",
        "expired_block": "Tu suscripción ha vencido. Renueva el plan de $5 (30 días) por PayPal, Binance o AirTM para continuar.",
        "pay_msg": (
            "Plan Mensual: $5 por 30 días\n"
            "1) PayPal (Principal): {paypal}\n"
            "2) Binance Pay ID (Secundario): {binance}\n"
            "3) AirTM (Tercero): {airtm}\n\n"
            "Después de pagar, envía aquí tu ID de transacción o comprobante para verificar."
        ),
        "proof_received": "Comprobante recibido de forma segura. Se activará tras la verificación.",
        "ask_links": (
            "Envía los enlaces de tu tienda o páginas para revisar (uno o varios separados por coma o nueva línea).\n"
            "Enlaces guardados: {count}"
        ),
        "no_valid_links": "No se encontraron enlaces válidos. Ejemplo: https://example.com",
        "check_header": "Resultados de Revisión de Enlaces y Páginas:",
        "check_summary": "Resumen: {ok} Correctos | {issues} Requieren atención",
        "support_prompt": (
            "Bienvenido a Soporte al Cliente, Ayuda Técnica y Opiniones.\n"
            "WhatsApp directo: {phone}\n"
            "O escribe tu problema, consulta o sugerencia aquí en un solo mensaje."
        ),
        "support_received": "¡Gracias! Tu mensaje se envió a soporte y opiniones.",
        "approved_msg": "¡Tu suscripción está activa por 30 días más! Nueva fecha de vencimiento: {exp}",
        "rate_limit": "Por favor, espera un momento entre mensajes.",
        "empty_input": "Por favor, escribe un mensaje válido.",
    },
    "fr": {
        "choose_lang": "Choisir la langue / Choose language / اختر لغتك / 选择语言 / Elegir idioma :",
        "welcome": (
            "Bienvenue sur l'Assistant E-Commerce et Bot d'Abonnements !\n"
            "• Essai gratuit : 30 jours complets.\n"
            "• Offre mensuelle après essai : 5$/mois.\n"
            "• Paiement : PayPal (Principal), Binance (Secondaire), AirTM (Troisième).\n"
            "• Fonction boutique : Vérification rapide des liens et pages.\n"
            "• WhatsApp direct : {wa_num} ({wa_link})"
        ),
        "btn_status": "Statut de l'Abonnement",
        "btn_renew": "S'abonner / Renouveler 5$ (30 jours)",
        "btn_check_links": "Vérifier les Liens Boutique",
        "btn_support": "Support Client et Avis",
        "btn_lang": "Changer de Langue",
        "status_msg": "Statut : {status}\nExpire le : {exp}\nLiens enregistrés : {links_count}",
        "active": "Actif",
        "expired": "Expiré",
        "expired_block": "Votre abonnement a expiré. Renouvelez l'offre 5$ (30 jours) via PayPal, Binance ou AirTM pour continuer.",
        "pay_msg": (
            "Offre Mensuelle : 5$ pour 30 jours\n"
            "1) PayPal (Principal) : {paypal}\n"
            "2) Binance Pay ID (Secondaire) : {binance}\n"
            "3) AirTM (Troisième) : {airtm}\n\n"
            "Après paiement, envoyez ici votre ID de transaction ou preuve pour vérification."
        ),
        "proof_received": "Preuve de paiement reçue en sécurité. Activation après vérification.",
        "ask_links": (
            "Envoyez les liens de votre boutique ou pages à vérifier (un ou plusieurs séparés par virgule ou ligne).\n"
            "Liens enregistrés : {count}"
        ),
        "no_valid_links": "Aucun lien valide trouvé. Exemple : https://example.com",
        "check_header": "Résultats de Vérification des Liens et Pages :",
        "check_summary": "Résumé : {ok} OK | {issues} À vérifier",
        "support_prompt": (
            "Bienvenue au Support Client, Aide Technique et Avis.\n"
            "WhatsApp direct : {phone}\n"
            "Ou écrivez votre problème, question ou suggestion ici en un seul message."
        ),
        "support_received": "Merci ! Votre message a bien été envoyé au support et aux avis.",
        "approved_msg": "Votre abonnement est actif pendant 30 jours de plus ! Nouvelle date d'expiration : {exp}",
        "rate_limit": "Veuillez patienter quelques instants entre vos messages.",
        "empty_input": "Veuillez saisir un message valide.",
    },
}

# ==============================================================================
# 5. نواة إدارة الاشتراكات وتنظيف الروابط وفحصها
# ==============================================================================
class SubscriptionCore:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.RLock()
        self._last_seen = {}
        parent_dir = os.path.dirname(self.path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        if not os.path.exists(self.path):
            self._save({})

    def _load(self) -> dict:
        with self._lock:
            if not os.path.exists(self.path):
                return {}
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}

    def _save(self, data: dict) -> None:
        with self._lock:
            tmp_path = f"{self.path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.path)

    def allow_request(self, user_key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            prev = self._last_seen.get(user_key, 0.0)
            if now - prev < RATE_LIMIT_SECONDS:
                return False
            self._last_seen[user_key] = now
            return True

    @staticmethod
    def clean_text(text: str) -> str:
        if not isinstance(text, str):
            return ""
        return text.strip()[:MAX_INPUT_LENGTH]

    @staticmethod
    def normalize_url(raw_url: str) -> str | None:
        cleaned = (raw_url or "").strip()
        if not cleaned or len(cleaned) > 500:
            return None

        for prefix in ("https://", "http://"):
            idx = cleaned.find(prefix)
            if idx != -1:
                cleaned = cleaned[idx:]
                break

        for sep in (" ", "\n", "\r", "\t", "]", ")", "\"", "'", "<", ">"):
            if sep in cleaned:
                cleaned = cleaned.split(sep, 1)[0]

        cleaned = cleaned.strip(".,;:!?()[]{}\"'`")
        if not cleaned:
            return None

        if not cleaned.startswith(("http://", "https://")):
            cleaned = "https://" + cleaned

        parsed = urlparse(cleaned)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or "." not in parsed.netloc:
            return None
        return cleaned

    def get_or_create_user(self, user_key: str, default_lang: str = "ar") -> dict:
        with self._lock:
            data = self._load()
            if user_key not in data:
                today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
                exp_date = (today + timedelta(days=TRIAL_DAYS)).strftime("%Y-%m-%d")
                data[user_key] = {
                    "lang": default_lang if default_lang in SUPPORTED_LANGUAGES else "ar",
                    "expires_at": exp_date,
                    "state": None,
                    "links": [],
                }
                self._save(data)
            return data[user_key]

    def set_lang(self, user_key: str, lang: str) -> dict:
        if lang not in SUPPORTED_LANGUAGES:
            lang = "ar"
        with self._lock:
            user = self.get_or_create_user(user_key, default_lang=lang)
            data = self._load()
            user["lang"] = lang
            data[user_key] = user
            self._save(data)
            return user

    def set_state(self, user_key: str, state: str | None) -> None:
        with self._lock:
            user = self.get_or_create_user(user_key)
            data = self._load()
            user["state"] = state
            data[user_key] = user
            self._save(data)

    def is_active(self, user: dict) -> bool:
        exp_str = user.get("expires_at", "")
        try:
            exp_day = datetime.strptime(exp_str, "%Y-%m-%d").date()
            today = datetime.utcnow().date()
            return exp_day >= today
        except Exception:
            return False

    def activate_subscription(self, user_key: str, days: int = PLAN_DAYS) -> str:
        with self._lock:
            user = self.get_or_create_user(user_key)
            data = self._load()
            today = datetime.utcnow().date()
            try:
                current_exp = datetime.strptime(user.get("expires_at", ""), "%Y-%m-%d").date()
            except Exception:
                current_exp = today
            base_date = current_exp if current_exp >= today else today
            new_exp = (base_date + timedelta(days=days)).strftime("%Y-%m-%d")
            user["expires_at"] = new_exp
            user["state"] = None
            data[user_key] = user
            self._save(data)
            return new_exp

    def save_links(self, user_key: str, urls: list[str]) -> list[str]:
        with self._lock:
            user = self.get_or_create_user(user_key)
            data = self._load()
            existing = list(user.get("links", []))
            for u in urls:
                if u not in existing:
                    existing.append(u)
            existing = existing[-MAX_STORED_LINKS:]
            user["links"] = existing
            data[user_key] = user
            self._save(data)
            return existing

    def stats(self) -> tuple[int, int]:
        data = self._load()
        total = len(data)
        active = sum(1 for u in data.values() if self.is_active(u))
        return total, active


core = SubscriptionCore(DATA_FILE)

# ==============================================================================
# 6. دوال المساعدة والواجهات والرسائل الإدارية
# ==============================================================================
def get_texts(user_key: str, tg_lang: str | None = None) -> dict:
    default_lang = "ar"
    if tg_lang:
        short = tg_lang.split("-")[0].lower()
        if short in SUPPORTED_LANGUAGES:
            default_lang = short
    user = core.get_or_create_user(user_key, default_lang=default_lang)
    return TEXTS.get(user.get("lang", "ar"), TEXTS["ar"])


def is_admin(user_id: int | str) -> bool:
    return str(user_id) == str(ADMIN_ID).strip()


def notify_admin(text: str) -> None:
    admin_str = str(ADMIN_ID).strip()
    if not admin_str or admin_str.startswith("ضع_"):
        return
    try:
        bot.send_message(int(admin_str), text[:3900])
    except Exception:
        pass


def build_language_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("العربية", callback_data="lang_ar"),
        types.InlineKeyboardButton("English", callback_data="lang_en"),
        types.InlineKeyboardButton("中文", callback_data="lang_zh"),
        types.InlineKeyboardButton("Español", callback_data="lang_es"),
        types.InlineKeyboardButton("Français", callback_data="lang_fr"),
    )
    return kb


def build_main_keyboard(t: dict) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton(t["btn_status"], callback_data="act_status"),
        types.InlineKeyboardButton(t["btn_renew"], callback_data="act_renew"),
        types.InlineKeyboardButton(t["btn_check_links"], callback_data="act_check_links"),
        types.InlineKeyboardButton(t["btn_support"], callback_data="act_support"),
        types.InlineKeyboardButton(t["btn_lang"], callback_data="act_lang"),
    )
    return kb


def check_single_url(url: str) -> str:
    start = time.monotonic()
    try:
        resp = requests.get(
            url,
            timeout=LINK_TIMEOUT_SECONDS,
            allow_redirects=True,
            headers={"User-Agent": "StoreSubscriptionChecker/1.0"},
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        code = resp.status_code
        if 200 <= code < 400:
            return f"[OK {code} | {elapsed_ms}ms] {url}"
        return f"[WARN {code} | {elapsed_ms}ms] {url}"
    except requests.Timeout:
        return f"[TIMEOUT] {url}"
    except Exception:
        return f"[ERROR] {url}"


def send_welcome_and_menu(chat_id: int, user_key: str, tg_lang: str | None = None) -> None:
    t = get_texts(user_key, tg_lang)
    core.set_state(user_key, None)
    welcome_text = t["welcome"].format(wa_num=WHATSAPP_NUMBER, wa_link=WHATSAPP_LINK)
    bot.send_message(
        chat_id,
        welcome_text,
        reply_markup=build_main_keyboard(t),
        disable_web_page_preview=True,
    )

# ==============================================================================
# 7. معالجات الأوامر والأزرار والرسائل
# ==============================================================================
@bot.message_handler(commands=["start", "language", "lang"])
def cmd_start(message: types.Message) -> None:
    user_key = str(message.from_user.id)
    if not core.allow_request(user_key):
        return
    t = get_texts(user_key, getattr(message.from_user, "language_code", None))
    bot.send_message(message.chat.id, t["choose_lang"], reply_markup=build_language_keyboard())


@bot.message_handler(commands=["approve"])
def cmd_approve(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").strip().split()
    if len(parts) < 2:
        bot.reply_to(message, "الاستخدام: /approve USER_ID")
        return
    target_key = parts[1].strip()
    new_exp = core.activate_subscription(target_key, days=PLAN_DAYS)
    bot.reply_to(message, f"تم التفعيل للمستخدم {target_key} حتى {new_exp}")
    try:
        target_t = get_texts(target_key)
        bot.send_message(int(target_key), target_t["approved_msg"].format(exp=new_exp))
    except Exception:
        pass


@bot.message_handler(commands=["stats"])
def cmd_stats(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    total, active = core.stats()
    bot.reply_to(message, f"إجمالي المستخدمين: {total}\nالاشتراكات النشطة: {active}")


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call: types.CallbackQuery) -> None:
    user_key = str(call.from_user.id)
    if not core.allow_request(user_key):
        bot.answer_callback_query(call.id)
        return

    data = call.data or ""
    if data.startswith("lang_"):
        lang_code = data.split("_", 1)[1]
        core.set_lang(user_key, lang_code)
        bot.answer_callback_query(call.id)
        send_welcome_and_menu(call.message.chat.id, user_key)
        return

    user = core.get_or_create_user(user_key, getattr(call.from_user, "language_code", None))
    t = TEXTS.get(user.get("lang", "ar"), TEXTS["ar"])

    if data == "act_lang":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, t["choose_lang"], reply_markup=build_language_keyboard())
        return

    if data == "act_status":
        status_label = t["active"] if core.is_active(user) else t["expired"]
        msg = t["status_msg"].format(
            status=status_label,
            exp=user.get("expires_at", "-"),
            links_count=len(user.get("links", [])),
        )
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, msg, reply_markup=build_main_keyboard(t))
        return

    if data == "act_renew":
        core.set_state(user_key, "waiting_payment_proof")
        pay_text = t["pay_msg"].format(
            paypal=PAYPAL_LINK,
            binance=BINANCE_PAY_ID,
            airtm=AIRTM_ACCOUNT,
        )
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, pay_text)
        return

    if data == "act_check_links":
        if not core.is_active(user):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["expired_block"], reply_markup=build_main_keyboard(t))
            return
        core.set_state(user_key, "waiting_links")
        ask_text = t["ask_links"].format(count=len(user.get("links", [])))
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, ask_text)
        return

    if data == "act_support":
        core.set_state(user_key, "waiting_support")
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            t["support_prompt"].format(phone=SUPPORT_PHONE),
            disable_web_page_preview=True,
        )
        return

    bot.answer_callback_query(call.id)


@bot.message_handler(content_types=["text"])
def handle_messages(message: types.Message) -> None:
    user_key = str(message.from_user.id)
    if not core.allow_request(user_key):
        return

    user = core.get_or_create_user(user_key, getattr(message.from_user, "language_code", None))
    t = TEXTS.get(user.get("lang", "ar"), TEXTS["ar"])
    clean = core.clean_text(message.text or "")

    if not clean:
        bot.send_message(message.chat.id, t["empty_input"])
        return

    state = user.get("state")

    if state == "waiting_payment_proof":
        core.set_state(user_key, None)
        bot.send_message(message.chat.id, t["proof_received"], reply_markup=build_main_keyboard(t))
        notify_admin(
            f"إثبات دفع جديد (باقة 5$ / 30 يوماً)\n"
            f"المستخدم: {user_key}\n"
            f"التفاصيل: {clean}\n"
            f"للتفعيل: /approve {user_key}"
        )
        return

    if state == "waiting_links":
        if not core.is_active(user):
            core.set_state(user_key, None)
            bot.send_message(message.chat.id, t["expired_block"], reply_markup=build_main_keyboard(t))
            return

        raw_items = clean.replace(",", "\n").splitlines()
        valid_urls = []
        for item in raw_items:
            norm = core.normalize_url(item)
            if norm and norm not in valid_urls:
                valid_urls.append(norm)

        if not valid_urls:
            bot.send_message(message.chat.id, t["no_valid_links"])
            return

        core.save_links(user_key, valid_urls)
        core.set_state(user_key, None)

        results = [check_single_url(u) for u in valid_urls[:MAX_STORED_LINKS]]
        ok_count = sum(1 for r in results if r.startswith("[OK "))
        issue_count = len(results) - ok_count

        report = (
            f"{t['check_header']}\n"
            + "\n".join(results)
            + f"\n\n{t['check_summary'].format(ok=ok_count, issues=issue_count)}"
        )
        bot.send_message(message.chat.id, report, reply_markup=build_main_keyboard(t))
        return

    if state == "waiting_support":
        core.set_state(user_key, None)
        bot.send_message(message.chat.id, t["support_received"], reply_markup=build_main_keyboard(t))
        notify_admin(
            f"رسالة دعم / رأي جديدة\n"
            f"المستخدم: {user_key}\n"
            f"المحتوى: {clean}"
        )
        return

    send_welcome_and_menu(message.chat.id, user_key)

# ==============================================================================
# 8. تشغيل البوت باستمرار
# ==============================================================================
if __name__ == "__main__":
    print("E-Commerce Assistant Bot is running...")
    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=25, skip_pending=True)
        except Exception as err:
            print(f"Polling error: {err}")
            time.sleep(5)
