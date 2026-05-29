from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

TOKEN = "8779823689:AAFfu36qAKjvGGBnX84bt_pQRH4LHS9IiUk"
ADMIN_ID = 7578610271
CARD_NUMBER = "6219861818302316"
BOT_USERNAME = "theSIMchin_bot"

# ───── کیبورد پایین (همیشه فعال) ─────
main_keyboard = ReplyKeyboardMarkup(
    [
        ["🛒 خرید", "💬 پشتیبانی"],
        ["🎁 دعوت از دوستان", "🧾 خریدهای قبلی"],
        ["🏠 خانه", "❌ کنسل"]
    ],
    resize_keyboard=True
)

# ───── START ─────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [InlineKeyboardButton("🛒 خرید", callback_data="buy")],
        [InlineKeyboardButton("💬 پشتیبانی", callback_data="support")],
        [InlineKeyboardButton("🎁 دعوت از دوستان", callback_data="invite")],
        [InlineKeyboardButton("🧾 خریدهای قبلی", callback_data="history")]
    ]

    await update.message.reply_text(
        "خوش اومدی به ربات سیم‌چین 🫶",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    # کیبورد پایین هم فعال میشه
    await update.message.reply_text(
        "منو آماده است 👇",
        reply_markup=main_keyboard
    )

# ───── CALLBACK ─────
async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    data = query.data

    # ─ خرید ─
    if data == "buy":

        keyboard = [
            [InlineKeyboardButton("🇺🇸 آمریکا - 150k", callback_data="us")],
            [InlineKeyboardButton("🇨🇦 کانادا - 150k", callback_data="ca")],
            [InlineKeyboardButton("🇩🇪 آلمان - 400k", callback_data="de")]
        ]

        await query.edit_message_text(
            "کشور رو انتخاب کن:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ─ دعوت ─
    elif data == "invite":
        link = f"https://t.me/{BOT_USERNAME}?start={query.from_user.id}"
        await query.edit_message_text(f"🎁 لینک دعوت:\n{link}")

    # ─ تاریخچه ─
    elif data == "history":
        data = context.bot_data.get(f"history_{query.from_user.id}", [])
        await query.edit_message_text(
            f"🧾 تعداد خرید: {len(data)}\n💰 مجموع: {sum(data):,}"
        )

    # ─ انتخاب کشور ─
    elif data in ["us", "ca", "de"]:

        prices = {"us": 150000, "ca": 150000, "de": 400000}
        price = prices[data]

        context.user_data["price"] = price
        context.user_data["step"] = "waiting_receipt"

        await query.edit_message_text(
            f"💳 مبلغ: {price:,}\n"
            f"🏦 کارت: {CARD_NUMBER}\n\n"
            "📤 لطفاً رسید پرداخت رو ارسال کن"
        )

# ───── MESSAGE HANDLER (اصلی‌ترین بخش) ─────
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    text = update.message.text

    # ─ خانه ─
    if text == "🏠 خانه":
        await start(update, context)
        return

    # ─ کنسل ─
    if text == "❌ کنسل":
        context.user_data.clear()
        await update.message.reply_text("❌ لغو شد", reply_markup=main_keyboard)
        return

    # ─ پشتیبانی ─
    if text == "💬 پشتیبانی":
        context.user_data["support"] = True
        await update.message.reply_text("پیام خودت رو بنویس:")
        return

    # ─ دعوت ─
    if text == "🎁 دعوت از دوستان":
        link = f"https://t.me/{BOT_USERNAME}?start={user.id}"
        await update.message.reply_text(f"🎁 لینک دعوت:\n{link}")
        return

    # ─ خریدهای قبلی ─
    if text == "🧾 خریدهای قبلی":
        data = context.bot_data.get(f"history_{user.id}", [])
        await update.message.reply_text(
            f"🧾 تعداد خرید: {len(data)}\n💰 مجموع: {sum(data):,}"
        )
        return

    # ─ پشتیبانی پیام ─
    if context.user_data.get("support"):
        await update.message.reply_text("📩 پیام شما ارسال شد")
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"💬 پشتیبانی جدید\n👤 {user.id}\n{text}"
        )
        context.user_data["support"] = False
        return

    # ─ رسید خرید (خیلی مهم) ─
    if context.user_data.get("step") == "waiting_receipt":

        price = context.user_data.get("price")

        # ذخیره تاریخچه
        history = context.bot_data.get(f"history_{user.id}", [])
        history.append(price)
        context.bot_data[f"history_{user.id}"] = history

        # پیام به کاربر
        await update.message.reply_text(
            "📩 رسید شما ارسال شد\nلطفا منتظر تایید ادمین باشید ✅",
            reply_markup=main_keyboard
        )

        # ارسال به ادمین
        keyboard = [
            [
                InlineKeyboardButton("✅ تایید", callback_data=f"approve:{user.id}"),
                InlineKeyboardButton("❌ لغو", callback_data=f"reject:{user.id}")
            ]
        ]

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"📥 سفارش جدید\n👤 {user.id}\n💰 {price:,}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        context.user_data["step"] = None
        return

    # ─ پیام عادی → چت با ادمین ─
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"👤 {user.id}:\n{text}"
    )

# ───── CALLBACK ادمین ─────
async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    data = query.data.split(":")

    action = data[0]
    user_id = int(data[1])

    if action == "approve":

        await context.bot.send_message(
            chat_id=user_id,
            text="✅ پرداخت شما تایید شد"
        )

        await query.edit_message_text("✔ تایید شد")

    elif action == "reject":

        await context.bot.send_message(
            chat_id=user_id,
            text="❌ پرداخت شما رد شد"
        )

        await query.edit_message_text("❌ لغو شد")

# ───── RUN ─────
app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(admin_callback, pattern="^(approve|reject)"))
app.add_handler(CallbackQueryHandler(callback))
app.add_handler(MessageHandler(filters.ALL, handle_message))

print("🤖 ربات روشن شد")
app.run_polling()
