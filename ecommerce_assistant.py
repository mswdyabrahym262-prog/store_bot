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
STORE_DATA_FILE = os.getenv("STORE_DATA_FILE", os.path.join(BASE_DIR, "store_catalog_delivery.json"))

TRIAL_DAYS = 30
PLAN_DAYS = 30
MAX_STORED_LINKS = 15
MAX_PRODUCTS = 50
MAX_ORDERS = 200
LINK_TIMEOUT_SECONDS = 8
RATE_LIMIT_SECONDS = 2.0
MAX_INPUT_LENGTH = 1000

CURRENCIES = [
    ("USD ($)", "$"),
    ("EUR (€)", "€"),
    ("SAR (ر.س)", "ر.س"),
    ("DZD (د.ج)", "د.ج"),
    ("TND (د.ت)", "د.ت"),
    ("LYD (د.ل)", "د.ل"),
    ("EGP (ج.م)", "ج.م"),
]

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
            "• ميزات المتاجر: الأسعار والعملات لكل الدول، التوصيل، المنتجات، الطلبات، وفحص الروابط.\n"
            "• واتساب الإدارة المباشر: {wa_num} ({wa_link})"
        ),
        "btn_status": "حالة الاشتراك",
        "btn_renew": "اشتراك / تجديد 5$ (30 يوماً)",
        "btn_check_links": "فحص روابط المتجر",
        "btn_delivery_prices": "الأسعار والتوصيل",
        "btn_products": "إدارة المنتجات",
        "btn_orders": "استقبال الطلبات",
        "btn_support": "خدمة العملاء والدعم / الآراء",
        "btn_lang": "تغيير اللغة",
        "status_msg": (
            "حالة الاشتراك: {status}\n"
            "تاريخ الانتهاء: {exp}\n"
            "الروابط المحفوظة: {links_count}\n"
            "المنتجات المحفوظة: {products_count}\n"
            "الطلبات المسجلة: {orders_count}"
        ),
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
        "delivery_menu_title": "إعدادات الأسعار والتوصيل (لكل الدول):",
        "delivery_card_header": "بطاقة الأسعار والتوصيل الجاهزة للمشاركة:",
        "not_set": "غير محدد بعد",
        "ask_currency_custom": "أرسل رمز العملة أو اسمها لبلدك (مثال: AED، MAD، KWD، QAR، أو اسم العملة):",
        "ask_delivery_price": "أرسل سعر التوصيل الافتراضي كرقم (مثال: 500 أو 5 أو 0 للتوصيل المجاني):",
        "ask_delivery_regions": "أرسل المناطق أو الولايات أو الدول المتاح التوصيل إليها (مثال: جميع الولايات، أو الجزائر والوادي، أو دول الخليج):",
        "ask_delivery_time": "أرسل مدة التوصيل المتوقعة (مثال: 24–48 ساعة أو 2–5 أيام عمل):",
        "saved_ok": "تم الحفظ بنجاح!",
        "products_menu_title": "إدارة المنتجات والأسعار:",
        "ask_add_product": (
            "أرسل اسم المنتج وسعره بأي شكل بسيط، مثلاً:\n"
            "حلوة 2.5\n"
            "أو: باب خشب - 1255\n"
            "أو اكتب اسم المنتج في سطر وسعره في السطر الذي بعده."
        ),
        "bad_product_format": "لم أتمكن من معرفة الاسم والسعر. جرّب كتابتها مثل: حلوة 2.5 أو باب خشب - 1255",
        "products_empty": "لا توجد منتجات مضافة حالياً.",
        "ask_edit_price": "أرسل رقم المنتج والسعر الجديد (مثال: 1 3000):",
        "ask_delete_product": "أرسل رقم المنتج الذي تريد حذفه (مثال: 1):",
        "ask_toggle_stock": "أرسل رقم المنتج لتبديل حالته بين (متوفر / نفد المخزون) (مثال: 1):",
        "invalid_product_num": "رقم المنتج غير صحيح.",
        "in_stock": "متوفر",
        "out_of_stock": "نفد المخزون",
        "orders_menu_title": "نظام استقبال الطلبات وحساب الفاتورة:",
        "ask_order_product": "الخطوة 1/3: اختر المنتج بإرسال رقمه أو اسمه (مثال: 2 أو باب خشب):",
        "ask_order_qty": "الخطوة 2/3: كم الكمية المطلوبة؟ أرسل الرقم فقط (مثال: 1 أو 3):",
        "ask_order_buyer": "الخطوة 3/3: أرسل اسم المشتري ورقم الهاتف والمنطقة في رسالة واحدة (مثال: إبراهيم 0563995096 نيويورك):",
        "invalid_order_product": "لم أجد هذا المنتج. أرسل رقمه الصحيح أو اسمه الواضح من القائمة.",
        "invalid_order_qty": "يرجى إدخال كمية صحيحة أكبر من صفر (مثال: 1 أو 2).",
        "orders_empty": "لا توجد طلبات محفوظة حالياً.",
        "order_created_ok": "تم تسجيل الطلب وحساب الفاتورة بنجاح!",
    },
    "en": {
        "choose_lang": "Choose language / اختر لغتك / 选择语言 / Elegir idioma / Choisir la langue:",
        "welcome": (
            "Welcome to the E-Commerce Assistant & Smart Subscription Bot!\n"
            "• Free trial: 30 full days.\n"
            "• Monthly plan after trial: $5/month.\n"
            "• Payment options: PayPal (Primary), Binance (Secondary), AirTM (Third).\n"
            "• Store features: Global currencies & pricing, delivery info, products, orders & link checks.\n"
            "• Direct WhatsApp: {wa_num} ({wa_link})"
        ),
        "btn_status": "Subscription Status",
        "btn_renew": "Subscribe / Renew $5 (30 Days)",
        "btn_check_links": "Check Store Links",
        "btn_delivery_prices": "Prices & Delivery",
        "btn_products": "Manage Products",
        "btn_orders": "Orders & Invoices",
        "btn_support": "Customer Support & Feedback",
        "btn_lang": "Change Language",
        "status_msg": (
            "Status: {status}\n"
            "Expires on: {exp}\n"
            "Saved links: {links_count}\n"
            "Saved products: {products_count}\n"
            "Recorded orders: {orders_count}"
        ),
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
        "delivery_menu_title": "Global Prices & Delivery Settings:",
        "delivery_card_header": "Ready-to-share Prices & Delivery Card:",
        "not_set": "Not set yet",
        "ask_currency_custom": "Send your currency symbol or code (e.g., AED, MAD, GBP, CAD):",
        "ask_delivery_price": "Send the default delivery fee as a number (e.g., 5, 10, or 0 for free delivery):",
        "ask_delivery_regions": "Send available regions, states/provinces, or countries (e.g., All regions, US & Canada):",
        "ask_delivery_time": "Send estimated delivery time (e.g., 24-48 hours or 2-5 business days):",
        "saved_ok": "Saved successfully!",
        "products_menu_title": "Product & Price Management:",
        "ask_add_product": (
            "Send the product name and price simply, e.g.:\n"
            "Coffee 2.5\n"
            "or: Wooden Door - 1255\n"
            "or write the name on one line and the price on the next."
        ),
        "bad_product_format": "Could not read name and price. Try: Coffee 2.5 or Wooden Door - 1255",
        "products_empty": "No products added yet.",
        "ask_edit_price": "Send product number and new price (e.g., 1 34.99):",
        "ask_delete_product": "Send product number to delete (e.g., 1):",
        "ask_toggle_stock": "Send product number to toggle stock status (In Stock / Out of Stock):",
        "invalid_product_num": "Invalid product number.",
        "in_stock": "In Stock",
        "out_of_stock": "Out of Stock",
        "orders_menu_title": "Orders & Auto-Invoice System:",
        "ask_order_product": "Step 1/3: Choose the product by sending its number or name (e.g., 2 or Wooden Door):",
        "ask_order_qty": "Step 2/3: What quantity do you want? Send a number (e.g., 1 or 3):",
        "ask_order_buyer": "Step 3/3: Send buyer name, phone, and location in one message (e.g., John +15550199 New York):",
        "invalid_order_product": "Product not found. Send a valid number or name from the list.",
        "invalid_order_qty": "Please enter a valid quantity greater than 0 (e.g., 1 or 2).",
        "orders_empty": "No orders recorded yet.",
        "order_created_ok": "Order recorded and invoice calculated!",
    },
    "zh": {
        "choose_lang": "选择语言 / Choose language / اختر لغتك / Elegir idioma / Choisir la langue:",
        "welcome": (
            "欢迎使用电子商务助手与智能订阅机器人！\n"
            "• 免费试用：完整30天。\n"
            "• 试用后月费：每月 $5。\n"
            "• 支付方式：PayPal（首选）、Binance（备选）、AirTM（第三选项）。\n"
            "• 店铺功能：全球货币与定价、配送说明、商品管理、订单核算、链接检测。\n"
            "• 管理员 WhatsApp：{wa_num} ({wa_link})"
        ),
        "btn_status": "订阅状态",
        "btn_renew": "订阅 / 续费 $5（30天）",
        "btn_check_links": "检测店铺链接",
        "btn_delivery_prices": "价格与配送",
        "btn_products": "商品管理",
        "btn_orders": "订单与账单",
        "btn_support": "客服支持与意见反馈",
        "btn_lang": "切换语言",
        "status_msg": (
            "状态：{status}\n"
            "到期日期：{exp}\n"
            "已保存链接：{links_count}\n"
            "已保存商品：{products_count}\n"
            "已记录订单：{orders_count}"
        ),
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
        "delivery_menu_title": "全球价格与配送设置：",
        "delivery_card_header": "可一键分享的价格与配送信息：",
        "not_set": "暂未设置",
        "ask_currency_custom": "请输入您的货币符号或代码（例如：CNY、¥、HKD、SGD）：",
        "ask_delivery_price": "请输入默认配送费数字（例如：10 或 0 表示包邮）：",
        "ask_delivery_regions": "请输入可配送地区、省份或国家：",
        "ask_delivery_time": "请输入预计送达时间（例如：24-48小时 或 2-5个工作日）：",
        "saved_ok": "保存成功！",
        "products_menu_title": "商品与价格管理：",
        "ask_add_product": "请用简单方式发送商品名称和价格，例如：\n甜点 2.5\n或：木门 - 1255",
        "bad_product_format": "无法识别名称和价格，请尝试：甜点 2.5 或 木门 - 1255",
        "products_empty": "暂无商品。",
        "ask_edit_price": "请输入商品编号和新价格（例如：1 35.00）：",
        "ask_delete_product": "请输入要删除的商品编号（例如：1）：",
        "ask_toggle_stock": "请输入商品编号以切换库存状态（有货 / 缺货）：",
        "invalid_product_num": "商品编号无效。",
        "in_stock": "有货",
        "out_of_stock": "缺货",
        "orders_menu_title": "订单接收与自动算账：",
        "ask_order_product": "第 1/3 步：发送商品编号或名称选择商品（例如：2）：",
        "ask_order_qty": "第 2/3 步：请输入数量数字（例如：1 或 3）：",
        "ask_order_buyer": "第 3/3 步：请在一句话中发送买家姓名、电话和地区：",
        "invalid_order_product": "未找到该商品，请发送正确的编号或名称。",
        "invalid_order_qty": "请输入大于 0 的有效数量（例如：1 或 2）。",
        "orders_empty": "暂无已记录订单。",
        "order_created_ok": "订单已记录并自动计算总金额！",
    },
    "es": {
        "choose_lang": "Elegir idioma / Choose language / اختر لغتك / 选择语言 / Choisir la langue:",
        "welcome": (
            "¡Bienvenido al Asistente de Comercio Electrónico y Bot de Suscripciones!\n"
            "• Prueba gratuita: 30 días completos.\n"
            "• Plan mensual tras la prueba: $5/mes.\n"
            "• Métodos de pago: PayPal (Principal), Binance (Secundario), AirTM (Tercero).\n"
            "• Funciones: Precios y monedas globales, envíos, productos, pedidos y enlaces.\n"
            "• WhatsApp directo: {wa_num} ({wa_link})"
        ),
        "btn_status": "Estado de Suscripción",
        "btn_renew": "Suscribirse / Renovar $5 (30 días)",
        "btn_check_links": "Revisar Enlaces de Tienda",
        "btn_delivery_prices": "Precios y Envíos",
        "btn_products": "Gestionar Productos",
        "btn_orders": "Pedidos y Totales",
        "btn_support": "Soporte al Cliente y Opiniones",
        "btn_lang": "Cambiar Idioma",
        "status_msg": (
            "Estado: {status}\n"
            "Vence el: {exp}\n"
            "Enlaces guardados: {links_count}\n"
            "Productos guardados: {products_count}\n"
            "Pedidos registrados: {orders_count}"
        ),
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
        "delivery_menu_title": "Configuración de Precios y Envíos:",
        "delivery_card_header": "Tarjeta de Precios y Envíos lista para compartir:",
        "not_set": "Sin configurar",
        "ask_currency_custom": "Envía el símbolo o código de tu moneda (ej.: MXN, ARS, COP, CLP):",
        "ask_delivery_price": "Envía el costo de envío predeterminado como número (ej.: 5 o 0 para envío gratis):",
        "ask_delivery_regions": "Envía las zonas, provincias o países disponibles para envío:",
        "ask_delivery_time": "Envía el tiempo estimado de entrega (ej.: 24-48 horas o 2-5 días hábiles):",
        "saved_ok": "¡Guardado correctamente!",
        "products_menu_title": "Gestión de Productos y Precios:",
        "ask_add_product": "Envía nombre y precio de forma sencilla, ej.:\nDulce 2.5\no: Puerta madera - 1255",
        "bad_product_format": "No pude leer nombre y precio. Prueba: Dulce 2.5 o Puerta madera - 1255",
        "products_empty": "No hay productos guardados.",
        "ask_edit_price": "Envía el número de producto y el nuevo precio (ej.: 1 24.99):",
        "ask_delete_product": "Envía el número de producto a eliminar (ej.: 1):",
        "ask_toggle_stock": "Envía el número de producto para cambiar disponibilidad:",
        "invalid_product_num": "Número de producto no válido.",
        "in_stock": "Disponible",
        "out_of_stock": "Agotado",
        "orders_menu_title": "Recepción de Pedidos y Cálculo:",
        "ask_order_product": "Paso 1/3: Envía el número o nombre del producto (ej.: 2):",
        "ask_order_qty": "Paso 2/3: ¿Qué cantidad deseas? Envía un número (ej.: 1 o 3):",
        "ask_order_buyer": "Paso 3/3: Envía nombre, teléfono y zona en un mensaje:",
        "invalid_order_product": "Producto no encontrado. Envía su número o nombre de la lista.",
        "invalid_order_qty": "Escribe una cantidad válida mayor que 0 (ej.: 1 o 2).",
        "orders_empty": "No hay pedidos registrados.",
        "order_created_ok": "¡Pedido registrado y total calculado!",
    },
    "fr": {
        "choose_lang": "Choisir la langue / Choose language / اختر لغتك / 选择语言 / Elegir idioma :",
        "welcome": (
            "Bienvenue sur l'Assistant E-Commerce et Bot d'Abonnements !\n"
            "• Essai gratuit : 30 jours complets.\n"
            "• Offre mensuelle après essai : 5$/mois.\n"
            "• Paiement : PayPal (Principal), Binance (Secondaire), AirTM (Troisième).\n"
            "• Fonctions : Prix et devises mondiales, livraison, produits, commandes et liens.\n"
            "• WhatsApp direct : {wa_num} ({wa_link})"
        ),
        "btn_status": "Statut de l'Abonnement",
        "btn_renew": "S'abonner / Renouveler 5$ (30 jours)",
        "btn_check_links": "Vérifier les Liens Boutique",
        "btn_delivery_prices": "Prix & Livraison",
        "btn_products": "Gérer les Produits",
        "btn_orders": "Commandes & Totaux",
        "btn_support": "Support Client et Avis",
        "btn_lang": "Changer de Langue",
        "status_msg": (
            "Statut : {status}\n"
            "Expire le : {exp}\n"
            "Liens enregistrés : {links_count}\n"
            "Produits enregistrés : {products_count}\n"
            "Commandes enregistrées : {orders_count}"
        ),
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
        "delivery_menu_title": "Paramètres Prix & Livraison :",
        "delivery_card_header": "Fiche Prix & Livraison prête à partager :",
        "not_set": "Non défini",
        "ask_currency_custom": "Envoyez le symbole ou code de votre devise (ex. : MAD, CHF, CAD) :",
        "ask_delivery_price": "Envoyez les frais de livraison par défaut en chiffre (ex. : 5 ou 0 pour gratuit) :",
        "ask_delivery_regions": "Envoyez les zones, wilayas/régions ou pays de livraison :",
        "ask_delivery_time": "Envoyez le délai de livraison estimé (ex. : 24-48h ou 2-5 jours ouvrés) :",
        "saved_ok": "Enregistré avec succès !",
        "products_menu_title": "Gestion des Produits & Prix :",
        "ask_add_product": "Envoyez le nom et le prix simplement, ex. :\nGâteau 2.5\nou : Porte bois - 1255",
        "bad_product_format": "Format non reconnu. Essayez : Gâteau 2.5 ou Porte bois - 1255",
        "products_empty": "Aucun produit enregistré.",
        "ask_edit_price": "Envoyez le numéro du produit et le nouveau prix (ex. : 1 3000) :",
        "ask_delete_product": "Envoyez le numéro du produit à supprimer (ex. : 1) :",
        "ask_toggle_stock": "Envoyez le numéro du produit pour changer la disponibilité :",
        "invalid_product_num": "Numéro de produit invalide.",
        "in_stock": "En stock",
        "out_of_stock": "Rupture",
        "orders_menu_title": "Commandes & Calcul Automatique :",
        "ask_order_product": "Étape 1/3 : Envoyez le numéro ou le nom du produit (ex. : 2) :",
        "ask_order_qty": "Étape 2/3 : Quelle quantité ? Envoyez un chiffre (ex. : 1 ou 3) :",
        "ask_order_buyer": "Étape 3/3 : Envoyez nom, téléphone et zone en un seul message :",
        "invalid_order_product": "Produit introuvable. Envoyez son numéro ou nom de la liste.",
        "invalid_order_qty": "Veuillez saisir une quantité valide supérieure à 0 (ex. : 1 ou 2).",
        "orders_empty": "Aucune commande enregistrée.",
        "order_created_ok": "Commande enregistrée et total calculé !",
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
                    "draft_order": {},
                    "links": [],
                }
                self._save(data)
            else:
                if "draft_order" not in data[user_key] or not isinstance(data[user_key]["draft_order"], dict):
                    data[user_key]["draft_order"] = {}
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

    def set_state(self, user_key: str, state: str | None, draft_order: dict | None = None) -> None:
        with self._lock:
            user = self.get_or_create_user(user_key)
            data = self._load()
            user["state"] = state
            if draft_order is not None:
                user["draft_order"] = draft_order
            elif state is None:
                user["draft_order"] = {}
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
            user["draft_order"] = {}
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


# ==============================================================================
# 6. مخزن بيانات المتجر: العملات والتوصيل والمنتجات والطلبات
# ==============================================================================
class StoreCatalogCore:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.RLock()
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

    def get_store(self, user_key: str) -> dict:
        with self._lock:
            data = self._load()
            if user_key not in data:
                data[user_key] = {
                    "currency": "$",
                    "delivery_price": None,
                    "delivery_regions": None,
                    "delivery_time": None,
                    "products": [],
                    "orders": [],
                }
                self._save(data)
            else:
                changed = False
                for k, default_val in [
                    ("currency", "$"),
                    ("delivery_price", None),
                    ("delivery_regions", None),
                    ("delivery_time", None),
                    ("products", []),
                    ("orders", []),
                ]:
                    if k not in data[user_key]:
                        data[user_key][k] = default_val
                        changed = True
                if changed:
                    self._save(data)
            return data[user_key]

    def update_field(self, user_key: str, field: str, value) -> dict:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            store[field] = value
            data[user_key] = store
            self._save(data)
            return store

    def add_products(self, user_key: str, new_items: list[dict]) -> list[dict]:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            products = list(store.get("products", []))
            for item in new_items:
                if len(products) >= MAX_PRODUCTS:
                    break
                item.setdefault("in_stock", True)
                products.append(item)
            store["products"] = products
            data[user_key] = store
            self._save(data)
            return products

    def edit_product_price(self, user_key: str, idx_1_based: int, new_price: str) -> bool:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            products = list(store.get("products", []))
            if idx_1_based < 1 or idx_1_based > len(products):
                return False
            products[idx_1_based - 1]["price"] = new_price
            store["products"] = products
            data[user_key] = store
            self._save(data)
            return True

    def toggle_product_stock(self, user_key: str, idx_1_based: int) -> bool:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            products = list(store.get("products", []))
            if idx_1_based < 1 or idx_1_based > len(products):
                return False
            current = bool(products[idx_1_based - 1].get("in_stock", True))
            products[idx_1_based - 1]["in_stock"] = not current
            store["products"] = products
            data[user_key] = store
            self._save(data)
            return True

    def delete_product(self, user_key: str, idx_1_based: int) -> bool:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            products = list(store.get("products", []))
            if idx_1_based < 1 or idx_1_based > len(products):
                return False
            products.pop(idx_1_based - 1)
            store["products"] = products
            data[user_key] = store
            self._save(data)
            return True

    def add_order(self, user_key: str, order_obj: dict) -> list[dict]:
        with self._lock:
            store = self.get_store(user_key)
            data = self._load()
            orders = list(store.get("orders", []))
            orders.append(order_obj)
            orders = orders[-MAX_ORDERS:]
            store["orders"] = orders
            data[user_key] = store
            self._save(data)
            return orders


core = SubscriptionCore(DATA_FILE)
store_core = StoreCatalogCore(STORE_DATA_FILE)

# ==============================================================================
# 7. دوال المساعدة والواجهات والرسائل الإدارية
# ==============================================================================
def _normalize_digits(text: str) -> str:
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    persian_digits = "۰۱۲۳۴۵۶۷۸۹"
    out = []
    for ch in text:
        if ch in arabic_digits:
            out.append(str(arabic_digits.index(ch)))
        elif ch in persian_digits:
            out.append(str(persian_digits.index(ch)))
        else:
            out.append(ch)
    return "".join(out)


def _parse_number(val) -> float | None:
    if val is None:
        return None
    s = _normalize_digits(str(val)).strip().replace(",", ".")
    cleaned = "".join(ch for ch in s if ch.isdigit() or ch == ".")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except Exception:
        return None


def _fmt_num(num: float) -> str:
    if abs(num - round(num)) < 1e-9:
        return str(int(round(num)))
    return f"{num:.2f}".rstrip("0").rstrip(".")


def _parse_product_line(line: str) -> tuple[str, str] | None:
    s = _normalize_digits(line or "").strip()
    if not s:
        return None

    # 1) إذا احتوى السطر على فاصل مثل - أو – أو — أو | أو / أو :
    for sep in (" - ", " – ", " — ", " | ", " / ", " : ", "-", "–", "—", "|", "/", ":"):
        if sep in s:
            left, right = s.rsplit(sep, 1)
            name = left.strip(" _\t")[:100]
            price_num = _parse_number(right)
            if name and price_num is not None:
                return name, _fmt_num(price_num)

    # 2) صيغة بسيطة بدون فاصل: "حلوة 2.5" أو "باب خشب 1255"
    tokens = s.split()
    if len(tokens) >= 2:
        last_num = _parse_number(tokens[-1])
        if last_num is not None:
            name = " ".join(tokens[:-1]).strip(" _\t")[:100]
            if name:
                return name, _fmt_num(last_num)

    return None


def _parse_products_input(text: str) -> list[dict]:
    items = []
    lines = [_normalize_digits(ln).strip() for ln in (text or "").splitlines() if ln.strip()]
    i = 0
    while i < len(lines):
        parsed = _parse_product_line(lines[i])
        if parsed:
            items.append({"name": parsed[0], "price": parsed[1], "in_stock": True})
            i += 1
            continue

        # دعم كتابة الاسم في سطر والسعر في السطر التالي
        if i + 1 < len(lines):
            price_num = _parse_number(lines[i + 1])
            name = lines[i].strip(" _\t")[:100]
            if name and price_num is not None and _parse_number(name) is None:
                items.append({"name": name, "price": _fmt_num(price_num), "in_stock": True})
                i += 2
                continue

        i += 1
    return items


def _find_product_by_query(products: list[dict], query: str) -> tuple[int, dict] | None:
    q_norm = _normalize_digits(query or "").strip().lower()
    if not q_norm:
        return None

    # البحث بالرقم إذا أدخل المستخدم رقماً صحيحاً
    if q_norm.isdigit():
        idx = int(q_norm)
        if 1 <= idx <= len(products):
            return idx - 1, products[idx - 1]

    # البحث بالاسم (مطابقة تامة أولاً ثم جزئية)
    for i, p in enumerate(products):
        p_name = str(p.get("name", "")).strip().lower()
        if p_name == q_norm:
            return i, p

    for i, p in enumerate(products):
        p_name = str(p.get("name", "")).strip().lower()
        if q_norm in p_name or p_name in q_norm:
            return i, p

    return None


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
        types.InlineKeyboardButton(t["btn_delivery_prices"], callback_data="act_delivery_prices"),
        types.InlineKeyboardButton(t["btn_products"], callback_data="act_products"),
        types.InlineKeyboardButton(t["btn_orders"], callback_data="act_orders"),
        types.InlineKeyboardButton(t["btn_check_links"], callback_data="act_check_links"),
        types.InlineKeyboardButton(t["btn_status"], callback_data="act_status"),
        types.InlineKeyboardButton(t["btn_renew"], callback_data="act_renew"),
        types.InlineKeyboardButton(t["btn_support"], callback_data="act_support"),
        types.InlineKeyboardButton(t["btn_lang"], callback_data="act_lang"),
    )
    return kb


def build_currency_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton(label, callback_data=f"cur_{sym}")
        for label, sym in CURRENCIES
    ]
    kb.add(*buttons)
    kb.add(types.InlineKeyboardButton("🌍 عملة أخرى / Other", callback_data="cur_custom"))
    return kb


def build_delivery_keyboard(lang: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    if lang == "en":
        kb.add(
            types.InlineKeyboardButton("💱 Currency", callback_data="del_cur"),
            types.InlineKeyboardButton("🚚 Delivery Fee", callback_data="del_price"),
            types.InlineKeyboardButton("📍 Regions/States", callback_data="del_regions"),
            types.InlineKeyboardButton("⏱ Delivery Time", callback_data="del_time"),
        )
        kb.add(types.InlineKeyboardButton("📋 Ready Card", callback_data="del_card"))
        kb.add(types.InlineKeyboardButton("⬅️ Main Menu", callback_data="back_main"))
    else:
        kb.add(
            types.InlineKeyboardButton("💱 العملة", callback_data="del_cur"),
            types.InlineKeyboardButton("🚚 سعر التوصيل", callback_data="del_price"),
            types.InlineKeyboardButton("📍 المناطق/الولايات", callback_data="del_regions"),
            types.InlineKeyboardButton("⏱ مدة التوصيل", callback_data="del_time"),
        )
        kb.add(types.InlineKeyboardButton("📋 بطاقة الأسعار والتوصيل", callback_data="del_card"))
        kb.add(types.InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back_main"))
    return kb


def build_products_keyboard(lang: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    if lang == "en":
        kb.add(
            types.InlineKeyboardButton("➕ Add Product", callback_data="prd_add"),
            types.InlineKeyboardButton("📦 List Products", callback_data="prd_list"),
            types.InlineKeyboardButton("💲 Edit Price", callback_data="prd_edit"),
            types.InlineKeyboardButton("🔄 Stock Status", callback_data="prd_stock"),
        )
        kb.add(types.InlineKeyboardButton("🗑 Delete Product", callback_data="prd_del"))
        kb.add(types.InlineKeyboardButton("⬅️ Main Menu", callback_data="back_main"))
    else:
        kb.add(
            types.InlineKeyboardButton("➕ إضافة منتج", callback_data="prd_add"),
            types.InlineKeyboardButton("📦 عرض المنتجات", callback_data="prd_list"),
            types.InlineKeyboardButton("💲 تعديل سعر", callback_data="prd_edit"),
            types.InlineKeyboardButton("🔄 حالة التوفر", callback_data="prd_stock"),
        )
        kb.add(types.InlineKeyboardButton("🗑 حذف منتج", callback_data="prd_del"))
        kb.add(types.InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back_main"))
    return kb


def build_orders_keyboard(lang: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    if lang == "en":
        kb.add(
            types.InlineKeyboardButton("🧾 New Order", callback_data="ord_new"),
            types.InlineKeyboardButton("📑 Recent Orders", callback_data="ord_list"),
        )
        kb.add(types.InlineKeyboardButton("⬅️ Main Menu", callback_data="back_main"))
    else:
        kb.add(
            types.InlineKeyboardButton("🧾 تسجيل طلب جديد", callback_data="ord_new"),
            types.InlineKeyboardButton("📑 سجل الطلبات", callback_data="ord_list"),
        )
        kb.add(types.InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back_main"))
    return kb


def format_delivery_card(store: dict, t: dict) -> str:
    cur = store.get("currency") or "$"
    fee = store.get("delivery_price")
    regions = store.get("delivery_regions") or t["not_set"]
    eta = store.get("delivery_time") or t["not_set"]
    fee_str = f"{fee} {cur}" if fee is not None and str(fee).strip() != "" else t["not_set"]

    return (
        f"{t['delivery_card_header']}\n"
        f"• العملة / Currency: {cur}\n"
        f"• سعر التوصيل / Delivery: {fee_str}\n"
        f"• المناطق / Regions: {regions}\n"
        f"• المدة / ETA: {eta}"
    )


def format_products_list(store: dict, t: dict) -> str:
    products = store.get("products", [])
    if not products:
        return t["products_empty"]
    cur = store.get("currency") or "$"
    lines = [f"{t['products_menu_title']}"]
    for idx, p in enumerate(products, start=1):
        stock_label = t["in_stock"] if p.get("in_stock", True) else t["out_of_stock"]
        lines.append(f"{idx}. {p.get('name', '-')} — {p.get('price', '-')} {cur} [{stock_label}]")
    return "\n".join(lines)


def format_orders_list(store: dict, t: dict) -> str:
    orders = store.get("orders", [])
    if not orders:
        return t["orders_empty"]
    cur = store.get("currency") or "$"
    lines = [f"{t['orders_menu_title']}"]
    for idx, o in enumerate(orders[-10:], start=1):
        lines.append(
            f"{idx}. {o.get('product_name', '-')} ×{o.get('qty', 1)} | "
            f"{o.get('buyer_info', '-')} | Total: {o.get('total_str', '-')} {cur}"
        )
    return "\n".join(lines)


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
# 8. معالجات الأوامر والأزرار والرسائل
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
    lang = user.get("lang", "ar")
    t = TEXTS.get(lang, TEXTS["ar"])
    store = store_core.get_store(user_key)

    if data == "back_main":
        bot.answer_callback_query(call.id)
        send_welcome_and_menu(call.message.chat.id, user_key)
        return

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
            products_count=len(store.get("products", [])),
            orders_count=len(store.get("orders", [])),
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

    if data == "act_delivery_prices":
        if not core.is_active(user):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["expired_block"], reply_markup=build_main_keyboard(t))
            return
        core.set_state(user_key, None)
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{t['delivery_menu_title']}\n\n{format_delivery_card(store, t)}",
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if data == "del_cur":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "💱 اختر العملة / Choose currency:", reply_markup=build_currency_keyboard())
        return

    if data.startswith("cur_"):
        chosen = data.split("_", 1)[1]
        bot.answer_callback_query(call.id)
        if chosen == "custom":
            core.set_state(user_key, "waiting_custom_currency")
            bot.send_message(call.message.chat.id, t["ask_currency_custom"])
        else:
            store_core.update_field(user_key, "currency", chosen)
            updated = store_core.get_store(user_key)
            bot.send_message(
                call.message.chat.id,
                f"{t['saved_ok']}\n\n{format_delivery_card(updated, t)}",
                reply_markup=build_delivery_keyboard(lang),
            )
        return

    if data == "del_price":
        core.set_state(user_key, "waiting_delivery_price")
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, t["ask_delivery_price"])
        return

    if data == "del_regions":
        core.set_state(user_key, "waiting_delivery_regions")
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, t["ask_delivery_regions"])
        return

    if data == "del_time":
        core.set_state(user_key, "waiting_delivery_time")
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, t["ask_delivery_time"])
        return

    if data == "del_card":
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            format_delivery_card(store, t),
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if data == "act_products":
        if not core.is_active(user):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["expired_block"], reply_markup=build_main_keyboard(t))
            return
        core.set_state(user_key, None)
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            format_products_list(store, t),
            reply_markup=build_products_keyboard(lang),
        )
        return

    if data == "prd_add":
        core.set_state(user_key, "waiting_add_product")
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, t["ask_add_product"])
        return

    if data == "prd_list":
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            format_products_list(store, t),
            reply_markup=build_products_keyboard(lang),
        )
        return

    if data == "prd_edit":
        if not store.get("products"):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["products_empty"], reply_markup=build_products_keyboard(lang))
            return
        core.set_state(user_key, "waiting_edit_price")
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{format_products_list(store, t)}\n\n{t['ask_edit_price']}",
        )
        return

    if data == "prd_stock":
        if not store.get("products"):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["products_empty"], reply_markup=build_products_keyboard(lang))
            return
        core.set_state(user_key, "waiting_toggle_stock")
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{format_products_list(store, t)}\n\n{t['ask_toggle_stock']}",
        )
        return

    if data == "prd_del":
        if not store.get("products"):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["products_empty"], reply_markup=build_products_keyboard(lang))
            return
        core.set_state(user_key, "waiting_delete_product")
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{format_products_list(store, t)}\n\n{t['ask_delete_product']}",
        )
        return

    if data == "act_orders":
        if not core.is_active(user):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["expired_block"], reply_markup=build_main_keyboard(t))
            return
        core.set_state(user_key, None)
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{format_orders_list(store, t)}",
            reply_markup=build_orders_keyboard(lang),
        )
        return

    if data == "ord_new":
        if not store.get("products"):
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, t["products_empty"], reply_markup=build_products_keyboard(lang))
            return
        core.set_state(user_key, "waiting_order_product", draft_order={})
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"{format_products_list(store, t)}\n\n{t['ask_order_product']}",
        )
        return

    if data == "ord_list":
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            format_orders_list(store, t),
            reply_markup=build_orders_keyboard(lang),
        )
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
    lang = user.get("lang", "ar")
    t = TEXTS.get(lang, TEXTS["ar"])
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

    if state == "waiting_custom_currency":
        core.set_state(user_key, None)
        store = store_core.update_field(user_key, "currency", clean[:20])
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_delivery_card(store, t)}",
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if state == "waiting_delivery_price":
        core.set_state(user_key, None)
        num_val = _parse_number(clean)
        val_to_save = _fmt_num(num_val) if num_val is not None else clean[:30]
        store = store_core.update_field(user_key, "delivery_price", val_to_save)
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_delivery_card(store, t)}",
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if state == "waiting_delivery_regions":
        core.set_state(user_key, None)
        store = store_core.update_field(user_key, "delivery_regions", clean[:300])
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_delivery_card(store, t)}",
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if state == "waiting_delivery_time":
        core.set_state(user_key, None)
        store = store_core.update_field(user_key, "delivery_time", clean[:120])
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_delivery_card(store, t)}",
            reply_markup=build_delivery_keyboard(lang),
        )
        return

    if state == "waiting_add_product":
        parsed_items = _parse_products_input(clean)
        if not parsed_items:
            bot.send_message(message.chat.id, t["bad_product_format"])
            return

        core.set_state(user_key, None)
        store_core.add_products(user_key, parsed_items)
        updated_store = store_core.get_store(user_key)
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_products_list(updated_store, t)}",
            reply_markup=build_products_keyboard(lang),
        )
        return

    if state == "waiting_edit_price":
        normalized = _normalize_digits(clean).replace("-", " ").split()
        price_num = _parse_number(" ".join(normalized[1:])) if len(normalized) >= 2 else None
        if len(normalized) < 2 or not normalized[0].isdigit() or price_num is None:
            bot.send_message(message.chat.id, t["bad_product_format"])
            return
        idx = int(normalized[0])
        new_price = _fmt_num(price_num)
        if not store_core.edit_product_price(user_key, idx, new_price):
            bot.send_message(message.chat.id, t["invalid_product_num"])
            return
        core.set_state(user_key, None)
        updated_store = store_core.get_store(user_key)
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_products_list(updated_store, t)}",
            reply_markup=build_products_keyboard(lang),
        )
        return

    if state == "waiting_toggle_stock":
        num_str = _normalize_digits(clean).strip()
        if not num_str.isdigit():
            bot.send_message(message.chat.id, t["invalid_product_num"])
            return
        idx = int(num_str)
        if not store_core.toggle_product_stock(user_key, idx):
            bot.send_message(message.chat.id, t["invalid_product_num"])
            return
        core.set_state(user_key, None)
        updated_store = store_core.get_store(user_key)
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_products_list(updated_store, t)}",
            reply_markup=build_products_keyboard(lang),
        )
        return

    if state == "waiting_delete_product":
        num_str = _normalize_digits(clean).strip()
        if not num_str.isdigit():
            bot.send_message(message.chat.id, t["invalid_product_num"])
            return
        idx = int(num_str)
        if not store_core.delete_product(user_key, idx):
            bot.send_message(message.chat.id, t["invalid_product_num"])
            return
        core.set_state(user_key, None)
        updated_store = store_core.get_store(user_key)
        bot.send_message(
            message.chat.id,
            f"{t['saved_ok']}\n\n{format_products_list(updated_store, t)}",
            reply_markup=build_products_keyboard(lang),
        )
        return

    if state == "waiting_order_product":
        store = store_core.get_store(user_key)
        products = store.get("products", [])
        found = _find_product_by_query(products, clean)
        if not found:
            bot.send_message(message.chat.id, t["invalid_order_product"])
            return
        prod_idx, _ = found
        core.set_state(user_key, "waiting_order_qty", draft_order={"product_idx": prod_idx})
        bot.send_message(message.chat.id, t["ask_order_qty"])
        return

    if state == "waiting_order_qty":
        qty_num = _parse_number(clean)
        if qty_num is None or qty_num < 1 or abs(qty_num - round(qty_num)) > 1e-9:
            bot.send_message(message.chat.id, t["invalid_order_qty"])
            return
        draft = dict(user.get("draft_order") or {})
        draft["qty"] = int(round(qty_num))
        core.set_state(user_key, "waiting_order_buyer", draft_order=draft)
        bot.send_message(message.chat.id, t["ask_order_buyer"])
        return

    if state == "waiting_order_buyer":
        store = store_core.get_store(user_key)
        products = store.get("products", [])
        draft = dict(user.get("draft_order") or {})
        p_idx = draft.get("product_idx")
        qty = draft.get("qty")

        if p_idx is None or p_idx < 0 or p_idx >= len(products) or not qty or qty < 1:
            core.set_state(user_key, "waiting_order_product", draft_order={})
            bot.send_message(message.chat.id, t["ask_order_product"])
            return

        chosen_prod = products[p_idx]
        buyer_info = clean[:250]
        unit_num = _parse_number(chosen_prod.get("price"))
        del_num = _parse_number(store.get("delivery_price")) or 0.0
        cur = store.get("currency") or "$"

        if unit_num is not None:
            subtotal = unit_num * qty
            grand_total = subtotal + del_num
            total_str = _fmt_num(grand_total)
            invoice_text = (
                f"🧾 الفاتورة / Invoice:\n"
                f"• المنتج / Product: {chosen_prod.get('name', '-')} ({chosen_prod.get('price', '-')} {cur})\n"
                f"• الكمية / Qty: {qty}\n"
                f"• التوصيل / Delivery: {_fmt_num(del_num)} {cur}\n"
                f"• الإجمالي / Total: {total_str} {cur}\n"
                f"• بيانات المشتري / Buyer: {buyer_info}"
            )
        else:
            total_str = f"{chosen_prod.get('price', '-')} ×{qty} + {store.get('delivery_price') or 0}"
            invoice_text = (
                f"🧾 الطلب / Order:\n"
                f"• المنتج / Product: {chosen_prod.get('name', '-')} ({chosen_prod.get('price', '-')} {cur})\n"
                f"• الكمية / Qty: {qty}\n"
                f"• التوصيل / Delivery: {store.get('delivery_price') or 0} {cur}\n"
                f"• بيانات المشتري / Buyer: {buyer_info}"
            )

        order_obj = {
            "product_name": chosen_prod.get("name", "-"),
            "qty": qty,
            "buyer_info": buyer_info,
            "total_str": total_str,
        }
        store_core.add_order(user_key, order_obj)
        core.set_state(user_key, None)

        bot.send_message(
            message.chat.id,
            f"{t['order_created_ok']}\n\n{invoice_text}",
            reply_markup=build_orders_keyboard(lang),
        )
        notify_admin(f"طلب جديد مسجل من المستخدم {user_key}:\n{invoice_text}")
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
# 9. تشغيل البوت باستمرار
# ==============================================================================
if __name__ == "__main__":
    print("E-Commerce Assistant Bot is running...")
    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=25, skip_pending=True)
        except Exception as err:
            print(f"Polling error: {err}")
            time.sleep(5)
