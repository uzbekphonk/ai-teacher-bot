import asyncio
import os
import pandas as pd
from openai import OpenAI
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ.get("8972719101:AAGpZ336a4Iu3-PYJ1aufL49OulXbheBhyQ")
GROQ_API_KEY = os.environ.get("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")

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

df = pd.read_excel("uzbek_teachers_dataset_1000_rebalanced.xlsx")

# MAIN MENU
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔍 Teacher topish")],
        [KeyboardButton(text="🤖 AI Maslahatchi")],
        [KeyboardButton(text="ℹ️ Bot haqida")]
    ],
    resize_keyboard=True
)

# COURSE MENU
course_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1️⃣ General English")],
        [KeyboardButton(text="2️⃣ CEFR")],
        [KeyboardButton(text="3️⃣ IELTS")],
        [KeyboardButton(text="4️⃣ Grammar")],
        [KeyboardButton(text="5️⃣ Speaking")],
        [KeyboardButton(text="🔙 Orqaga")]
    ],
    resize_keyboard=True
)

# START
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🎓 AI English Teacher Finder botiga xush kelibsiz!",
        reply_markup=menu
    )

# TEACHER TOPISH
@dp.message(lambda m: m.text == "🔍 Teacher topish")
async def teacher_menu(message: Message):
    await message.answer(
        "📚 Yo'nalishni tanlang:",
        reply_markup=course_menu
    )

# ORQAGA
@dp.message(lambda m: m.text == "🔙 Orqaga")
async def back(message: Message):
    await message.answer(
        "🏠 Asosiy menu",
        reply_markup=menu
    )

# BOT HAQIDA
@dp.message(lambda m: m.text == "ℹ️ Bot haqida")
async def about(message: Message):
    await message.answer(
        "🤖 AI English Teacher Finder\n\nIngliz tili o'qituvchilarini topish uchun aqlli Telegram bot."
    )

# UNIVERSAL TEACHER FUNCTION
async def show_teachers(message: Message, course_name):
    teachers = df[df["course"] == course_name]

    top_teachers = teachers.sort_values(
        by=["rating", "ielts_score", "experience_years"],
        ascending=False
    ).head(3)

    if top_teachers.empty:
        await message.answer("❌ Teacher topilmadi.")
        return

    for _, teacher in top_teachers.iterrows():
        text = f"""
👨‍🏫 {teacher['full_name']}

📚 {teacher['course']}
🎓 IELTS: {teacher['ielts_score']}
📅 Tajriba: {teacher['experience_years']} yil
💰 Narx: {teacher['lesson_price']} so'm
📍 Hudud: {teacher['district']}

⭐ Rating: {teacher['rating']}

📞 {teacher['telegram_username']}
        """
        await message.answer(text)

# COURSES
@dp.message(lambda m: m.text == "1️⃣ General English")
async def general(message: Message):
    await show_teachers(message, "General English")

@dp.message(lambda m: m.text == "2️⃣ CEFR")
async def cefr(message: Message):
    await show_teachers(message, "CEFR")

@dp.message(lambda m: m.text == "3️⃣ IELTS")
async def ielts(message: Message):
    await show_teachers(message, "IELTS")

@dp.message(lambda m: m.text == "4️⃣ Grammar")
async def grammar(message: Message):
    await show_teachers(message, "Grammar")

@dp.message(lambda m: m.text == "5️⃣ Speaking")
async def speaking(message: Message):
    await show_teachers(message, "Speaking")

# AI
ai_users = set()

@dp.message(lambda m: m.text == "🤖 AI Maslahatchi")
async def ai_start(message: Message):
    ai_users.add(message.from_user.id)
    await message.answer(
        "🎯 Maqsadingizni yozing.\n\nMasalan:\nIELTS ustoz kerak\nSpeaking ustoz kerak\nArzon IELTS ustoz kerak"
    )


@dp.message()
async def ai_chat(message: Message):
    if message.from_user.id not in ai_users:
        return

    try:
        user_text = message.text.lower()

        if "ielts" in user_text:
            filtered = df[df["course"] == "IELTS"]
        elif "speaking" in user_text:
            filtered = df[df["course"] == "Speaking"]
        elif "grammar" in user_text:
            filtered = df[df["course"] == "Grammar"]
        elif "cefr" in user_text:
            filtered = df[df["course"] == "CEFR"]
        else:
            filtered = df[df["course"] == "General English"]

        filtered = filtered.sort_values(
            by=["rating", "ielts_score", "experience_years"],
            ascending=False
        )

        top_teachers = filtered.head(5)

        teachers_data = ""

        for _, teacher in top_teachers.iterrows():
            teachers_data += f"""
Ism: {teacher['full_name']}
Yo'nalish: {teacher['course']}
IELTS: {teacher['ielts_score']}
Reyting: {teacher['rating']}
Tajriba: {teacher['experience_years']} yil
Narx: {teacher['lesson_price']} so'm
Hudud: {teacher['district']}
Telegram: {teacher['telegram_username']}
"""

        prompt = f"""
Foydalanuvchiga faqat o'zbek tilida javob ber.

Faqat quyidagi ustozlardan foydalan.

Kamida 5 ta ustoz tavsiya qil.

USTOZLAR:

{teachers_data}

FOYDALANUVCHI:

{message.text}
"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        answer = response.choices[0].message.content
        answer = answer.replace("**", "")
        answer = answer.replace("##", "")
        answer = answer.replace("*", "")
        answer = answer.replace("---", "")

        await message.answer(answer)

    except Exception as e:
        print("FULL ERROR:", e)
        await message.answer(
            f"⚠️ AI xatoligi:\n{e}"
        )


async def main():
    print("BOT ISHGA TUSHDI")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())