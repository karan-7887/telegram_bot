import logging
logging.basicConfig(level=logging.INFO)

import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

TOKEN = "8692961928:AAHsNyogc2xRd7-UdtUy-mQtZIr8WA7xODo"

words = [
"apple","banana","tiger","lion","elephant","computer","keyboard","monitor",
"phone","table","chair","bottle","window","door","school","teacher",
"student","football","cricket","hockey","car","bus","train","aeroplane"
]

# 👇 yaha sirf ye hona chahiye
def make_hint():
    return "".join([current_word[i] if i in revealed else "_" for i in range(len(current_word))])

game_data = {}
war_mode = {}

# ---------- START ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("START TRIGGERED")
    await update.message.reply_text("Bot working!")

# ---------- SOLO ----------

current_word = None
revealed = []
scores = {}

async def game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global current_word, revealed

    chat_id = update.effective_chat.id

    if war_mode.get(chat_id):
        await update.message.reply_text("⚔️ War mode active! Use /stopwar")
        return

    current_word = random.choice(words)
    revealed = [0]

    await update.message.reply_text(f"🎮 Solo Game Started!\nHint: {make_hint()}")

async def skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global current_word, revealed

    if not current_word:
        return

    await update.message.reply_text(f"⏭ Skipped! Word was: {current_word}")

    current_word = random.choice(words)
    revealed = [0]

    await update.message.reply_text(f"🔁 New Word!\nHint: {make_hint()}")

async def score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not scores:
        await update.message.reply_text("No scores yet")
        return

    text = "\n".join([f"{u}: {s}" for u, s in scores.items()])
    await update.message.reply_text(f"🏆 Score:\n{text}")

# ---------- WAR ----------

async def war(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    war_mode[chat_id] = True
    game_data[chat_id] = {
        "players": [],
        "word": None,
        "turn": 0,
        "scores": {}
    }

    await update.message.reply_text("⚔️ War Started! Use /join")

async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.message.from_user

    if not war_mode.get(chat_id):
        await update.message.reply_text("Start war first using /war")
        return

    if user.id not in game_data[chat_id]["players"]:
        game_data[chat_id]["players"].append(user.id)
        game_data[chat_id]["scores"][user.first_name] = 0

        await update.message.reply_text(f"✅ {user.first_name} joined!")

async def startwar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    players = game_data[chat_id]["players"]

    if len(players) < 2:
        await update.message.reply_text("⚠️ Need 2 players")
        return

    turn = game_data[chat_id]["turn"]
    player_id = players[turn]
    player = await context.bot.get_chat(player_id)

    word = random.choice(words)
    game_data[chat_id]["word"] = word

    keyboard = [
        [InlineKeyboardButton("👀 See Word", callback_data="see_word")],
        [InlineKeyboardButton("🔄 Next Word", callback_data="next_word")],
        [InlineKeyboardButton("⏭ Pass", callback_data="pass_turn")]
    ]

    await update.message.reply_text(
        f"🎭 {player.first_name} is explaining\n💬 Guess!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ---------- CALLBACK START ----------

async def startwar_from_callback(query, context):
    chat_id = query.message.chat.id
    players = game_data[chat_id]["players"]

    if not players:
        return

    turn = game_data[chat_id]["turn"]
    player_id = players[turn]
    player = await context.bot.get_chat(player_id)

    word = random.choice(words)
    game_data[chat_id]["word"] = word

    keyboard = [
        [InlineKeyboardButton("👀 See Word", callback_data="see_word")],
        [InlineKeyboardButton("🔄 Next Word", callback_data="next_word")],
        [InlineKeyboardButton("⏭ Pass", callback_data="pass_turn")]
    ]

    await query.message.reply_text(
        f"🎭 {player.first_name} is explaining\n💬 Guess!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ---------- BUTTON ----------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    chat_id = query.message.chat.id
    user = query.from_user

    if chat_id not in game_data:
        return

    players = game_data[chat_id]["players"]
    if not players:
        return

    turn = game_data[chat_id]["turn"]
    current_player_id = players[turn]

    if user.id != current_player_id:
        await query.answer("❌ Not your turn!", show_alert=True)
        return

    # 👇 IMPORTANT
    if query.data == "see_word":
        await query.answer()
        await query.answer(f"Word: {game_data[chat_id]['word']}", show_alert=True)

    elif query.data == "next_word":
        new_word = random.choice(words)
        game_data[chat_id]["word"] = new_word

        await query.answer()
        await query.answer(f"🔄 New Word: {new_word}", show_alert=True)

    elif query.data == "pass_turn":
        game_data[chat_id]["turn"] = (turn + 1) % len(players)

        next_player = await context.bot.get_chat(players[game_data[chat_id]["turn"]])

        await query.answer()

        await query.message.reply_text(
            f"⏭ Turn passed!\n👉 {next_player.first_name}'s turn"
        )

        await startwar_from_callback(query, context)

# ---------- KICK ----------

async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat_id not in game_data:
        return

    if not update.message.reply_to_message:
        await update.message.reply_text("Reply to player")
        return

    user = update.message.reply_to_message.from_user
    user_id = user.id
    name = user.first_name

    players = game_data[chat_id]["players"]

    if user_id not in players:
        await update.message.reply_text("❌ Not in game")
        return

    index = players.index(user_id)
    players.remove(user_id)

    if name in game_data[chat_id]["scores"]:
        del game_data[chat_id]["scores"][name]

    turn = game_data[chat_id]["turn"]

    if index < turn:
        game_data[chat_id]["turn"] -= 1
    elif index == turn:
        game_data[chat_id]["turn"] = turn % len(players) if players else 0

    await update.message.reply_text(f"❌ {name} kicked from current game!")

    if len(players) >= 2:
        await startwar(update, context)

# ---------- GUESS ----------

async def guess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global current_word, revealed, scores

    chat_id = update.effective_chat.id
    text = update.message.text.lower()
    user = update.message.from_user.first_name

    # ---------- WAR ----------
    if war_mode.get(chat_id):
        word = game_data[chat_id].get("word")

        if word and text == word:
            if user not in game_data[chat_id]["scores"]:
                game_data[chat_id]["scores"][user] = 0

            game_data[chat_id]["scores"][user] += 1

            await update.message.reply_text(f"🎉 {user} guessed! +1")

            players = game_data[chat_id]["players"]
            game_data[chat_id]["turn"] = (game_data[chat_id]["turn"] + 1) % len(players)

            await startwar(update, context)
        return

    # ---------- SOLO ----------
    if not current_word:
        return

    if text == "hint":
        hidden = [i for i in range(len(current_word)) if i not in revealed]
        if hidden:
            revealed.append(random.choice(hidden))

        await update.message.reply_text(f"💡 Hint: {make_hint()}")
        return

    if text == current_word:
        if user not in scores:
            scores[user] = 0

        scores[user] += 1

        await update.message.reply_text(f"🎉 {user} guessed!\nWord: {current_word}")

        current_word = random.choice(words)
        revealed = [0]

        await update.message.reply_text(f"🔁 Next Word!\nHint: {make_hint()}")

# ---------- RUN ----------

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("game", game))
app.add_handler(CommandHandler("skip", skip))
app.add_handler(CommandHandler("score", score))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("war", war))
app.add_handler(CommandHandler("join", join))
app.add_handler(CommandHandler("startwar", startwar))
app.add_handler(CommandHandler("kick", kick))

app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, guess))

print("BOT RUNNING...")
app.run_polling()