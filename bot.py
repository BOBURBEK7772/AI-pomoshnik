import asyncio
import os
from collections import defaultdict, deque
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from google import genai
from google.genai import types as genai_types

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
    raise RuntimeError("TELEGRAM_TOKEN va GEMINI_API_KEY muhit o'zgaruvchilari kiritilmagan.")

SYSTEM_INSTRUCTION = """
Sen foydalanuvchilarga yordam beruvchi aqlli Telegram yordamchisan.
Faqat o'zbek tilida, muloyim, aniq va tushunarli javob ber.
Oldingi xabarlarni hisobga olib, suhbatni mantiqiy davom ettir.
"""

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
ai_client = genai.Client(api_key=GEMINI_API_KEY)

user_history: dict[int, deque[genai_types.Content]] = defaultdict(lambda: deque(maxlen=10))


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user_history[message.from_user.id].clear()
    await message.answer(
        "Assalomu alaykum! Suhbatni eslab qoluvchi yordamchi botga xush kelibsiz. "
        "Savolingizni yozing. Yangi suhbat boshlash uchun /clear buyrug'ini bering."
    )


@dp.message(Command("clear"))
async def cmd_clear(message: types.Message):
    user_history[message.from_user.id].clear()
    await message.answer("Suhbat xotirasi tozalandi.")


@dp.message(F.text)
async def ai_reply(message: types.Message):
    user_id = message.from_user.id
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")

    user_history[user_id].append(
        genai_types.Content(
            role="user",
            parts=[genai_types.Part.from_text(text=message.text)],
        )
    )

    try:
        response = await ai_client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=list(user_history[user_id]),
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.7,
            ),
        )

        reply_text = response.text or "Javob shakllantirishda xatolik yuz berdi."

        user_history[user_id].append(
            genai_types.Content(
                role="model",
                parts=[genai_types.Part.from_text(text=reply_text)],
            )
        )

        await message.answer(reply_text)
    except Exception:
        if user_history[user_id]:
            user_history[user_id].pop()
        await message.answer("Vaqtinchalik xatolik yuz berdi. Qayta urinib ko'ring.")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
