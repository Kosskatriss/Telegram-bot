import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from TOKENNN import TOKEN, admin
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import json
import random
from aiohttp import web
import os

bot = Bot(token=TOKEN)
dp = Dispatcher()

main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Карта дня")],
        [KeyboardButton(text="Помощь")]],resize_keyboard=True)

card_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Другая карта", callback_data="new_card"),
         InlineKeyboardButton(text="Выполнено", callback_data="done")]])

admin_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Посмотреть все активности")],
        [KeyboardButton(text="Добавить Активность")],
        [KeyboardButton(text="Сделать рассылку")],
        [KeyboardButton(text="Карта дня")]
        ])

def read_JSON():
    try:
        with open("activities.json", "r", encoding="utf-8") as file:
            activities = json.load(file)
            return activities
    except FileNotFoundError:
        return {}

def write_JSON(activities):
    with open("activities.json", "w", encoding="utf-8") as file:
        json.dump(activities, file, ensure_ascii=False, indent=4)


class AddActivity(StatesGroup):
    photo = State()
    caption = State()

class SendMessage(StatesGroup):
    photo = State()
    caption = State()

@dp.message(F.text == "Добавить Активность",F.from_user.id == admin)
async def add_activity(message: Message, state: FSMContext):
    await state.set_state(AddActivity.photo)
    await message.answer("Быстро пришли совю никчемную мусоную картинку а иначе я удалю твой телеграмм аккаунт к чертям и тебе не жить")

@dp.message(F.text == "Сделать рассылку",F.from_user.id == admin)
async def send_everyone_photo(message: Message, state: FSMContext):
    await state.set_state(SendMessage.photo)
    await message.answer("Пришли фотографию для рассылки ну пожжалуйста")

@dp.message(SendMessage.photo, F.photo)
async def send_everyone_photo1(message: Message, state: FSMContext):
    await state.update_data(photo=message.photo[-1].file_id)
    await state.set_state(SendMessage.caption)
    await message.answer("жду подписи")

@dp.message(SendMessage.caption, F.text)
async def send_everyone_message(message: Message, state: FSMContext):
    data = await state.get_data()
    with open("users.txt", "r", encoding="utf-8") as file:
        users = file.read().splitlines()
    people_fail = 0
    people_success = 0
    for user in users:
        try:
            await bot.send_photo(chat_id=int(user), photo=data["photo"], caption=message.text)
            people_success += 1
            await asyncio.sleep(0.05)
        except Exception:
            people_fail += 1
    await state.clear()
    await message.answer(f"Рассылка завершена, успешные и неуспешные соответственно {people_success, people_fail}")

@dp.message(F.text == "Посмотреть все активности",F.from_user.id == admin)
async def look_act(message: Message):
    read = read_JSON()
    text = ""
    for number, activity in enumerate(read, start=1):
        text += f"{number}. {activity}|"
    await message.answer(text.replace("|", "\n"))

@dp.message(AddActivity.photo, F.photo)
async def add_photo(message: Message, state: FSMContext):
    await state.update_data(photo=message.photo[-1].file_id)
    await state.set_state(AddActivity.caption)
    await message.answer("Ну а подпись ты отправлять не собираешься, бесполезный кусок мяса? Лучше ты отправишь ее прямо сейчас, а иначе тебе лучше не знать что будет")

@dp.message(AddActivity.caption, F.text)
async def add_caption(message: Message, state: FSMContext):
    data = await state.get_data()  #словарь с caption:photo
    #берем словарь из JSON файла
    activity = read_JSON()
    print(data)
    activity[message.text] = data["photo"]
    write_JSON(activity)
    await state.clear()
    await message.answer("Активность добавлена")

@dp.message(F.text == "Карта дня")
async def card(message: Message):
    caption, photo_id = random.choice(list(read_JSON().items()))
    await message.answer_photo(photo_id, caption=caption, reply_markup=card_kb)

@dp.callback_query(F.data == "new_card")
async def new_card(callback: CallbackQuery):
    await callback.message.delete()
    caption, photo_id = random.choice(list(read_JSON().items()))
    await callback.message.answer_photo(photo_id, caption=caption, reply_markup=card_kb)
    await callback.answer()

@dp.callback_query(F.data == "done")
async def done(callback: CallbackQuery):
    await callback.message.delete()
    list_answers = ["Ты молодец! Хочешь другую карту?", "Еще одна карта сделана, поздравляю! Если хочешь еще, то приходи!", "Супер! Так держать!"]
    ran=random.choice(list_answers)
    await callback.message.answer(ran)
    await callback.answer()

def save_user(user_id: int):
    try:
        with open("users.txt", "r", encoding="utf-8") as f:
            users = f.read().splitlines()
    except FileNotFoundError:
        users = []

    if str(user_id) not in users:
        with open("users.txt", "a", encoding="utf-8") as f:
            f.write(str(user_id) + "\n")

@dp.message(F.text == "Помощь")
async def very_good(message: Message):
    await message.answer("Сейчас не могу, попозже")

@dp.message(Command("start"))
async def start(message: Message):
    save_user(message.from_user.id)
    user_id = int(message.from_user.id)
    name = message.from_user.first_name
    if user_id != admin:
        await message.answer(
            f"Привет, {name}!\n"
            "Я бот «Активность дня». Каждый день я выдаю\n"
            "случайное задание, которое делает день необычным.\n"
            "Напиши мне «активность» или «карта дня» чтобы \n"
            "я выдал новое интересное задание для тебя!.", reply_markup=main_kb)
    else:
        await message.answer("Привет.", reply_markup=admin_kb)

async def handle(request):
    return web.Response(text="Bot is running")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

async def main():
    print("Бот запущен!")
    asyncio.create_task(start_web_server())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

asyncio.run(main())
