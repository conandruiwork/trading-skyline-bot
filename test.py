import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

# ВАШ ТОКЕН ЗДЕСЬ
BOT_TOKEN = "8003026838:AAEM9dQ8L6XQ5DFtR4pv799fnzBnNYf5QaE"

# --- 1. АДМИНИСТРАТОРСКИЙ ID ---
# !!! ЗАМЕНИТЕ ЭТО ЧИСЛО НА ВАШ Telegram ID !!!
# Чтобы узнать свой ID, используйте бота @userinfobot или @getmyid_bot
ADMIN_TG_ID = 8477603116  # <--- ВАШ ID ЗДЕСЬ

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- ВРЕМЕННОЕ ХРАНИЛИЩЕ ДАННЫХ ---
user_data_storage = {}

# --- МАРКЕРЫ СОСТОЯНИЙ (Для ручного ввода) ---
USER_STATE = {} 
AWAITING_COUNTRY = "awaiting_country"
# НОВОЕ СОСТОЯНИЕ для режима "Задать вопрос"
AWAITING_QUESTION = "awaiting_question"


# --- ВСЕ КЛАВИАТУРЫ ОПРОСА И КОМАНД ---

# НОВАЯ ГЛАВНАЯ КЛАВИАТУРА
main_menu_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Начать опрос ✅")],
        [KeyboardButton(text="Задать вопрос 💬")]
    ],
    resize_keyboard=True, one_time_keyboard=False
)

# Клавиатура для отмены вопроса
cancel_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="/cancel")]
    ],
    resize_keyboard=True, one_time_keyboard=True
)

# Переопределяем start_survey_keyboard на main_menu_keyboard,
# так как теперь она является основным меню после /start и после опроса.
# В коде ниже заменим все start_survey_keyboard на main_menu_keyboard.

experience_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Начинающий"), KeyboardButton(text="Продвинутый"), KeyboardButton(text="Профессионал")]], resize_keyboard=True, one_time_keyboard=False)
risk_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Консервативный (низкий)"), KeyboardButton(text="Умеренный (средний)"), KeyboardButton(text="Агрессивный (высокий)")]], resize_keyboard=True, one_time_keyboard=False)
devices_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="В основном с телефона")], [KeyboardButton(text="В основном с компьютера")], [KeyboardButton(text="И там, и там одинаково")]], resize_keyboard=True, one_time_keyboard=False)
commissions_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Критически важны")], [KeyboardButton(text="Важны, но не главное")], [KeyboardButton(text="Готов платить больше за сервис")]], resize_keyboard=True, one_time_keyboard=False)
frequency_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Несколько раз в день")], [KeyboardButton(text="Несколько раз в неделю")], [KeyboardButton(text="Несколько раз в месяц")]], resize_keyboard=True, one_time_keyboard=False)
broker_type_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Криптовалютный")], [KeyboardButton(text="Форекс-брокер")], [KeyboardButton(text="Фондовый (акции, облигации)")]], resize_keyboard=True, one_time_keyboard=False)
withdrawal_speed_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Да, очень"), KeyboardButton(text="Не принципиально")]], resize_keyboard=True, one_time_keyboard=False)
platform_type_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Простая и интуитивная")], [KeyboardButton(text="Профессиональная с графиками")]], resize_keyboard=True, one_time_keyboard=False)
support_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Поддержка: Да"), KeyboardButton(text="Поддержка: Нет")]], resize_keyboard=True, one_time_keyboard=False)
regulation_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Очень важно"), KeyboardButton(text="Не главный критерий")]], resize_keyboard=True, one_time_keyboard=False)
foreign_stocks_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Акции: Да"), KeyboardButton(text="Акции: Нет"), KeyboardButton(text="Акции: Возможно")]], resize_keyboard=True, one_time_keyboard=False)
importance_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Надёжность и репутация")], [KeyboardButton(text="Низкие комиссии")], [KeyboardButton(text="Удобство платформы")], [KeyboardButton(text="Всего понемногу")]], resize_keyboard=True, one_time_keyboard=False)
leverage_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Плечо: Да"), KeyboardButton(text="Плечо: Нет"), KeyboardButton(text="Плечо: Позже")]], resize_keyboard=True, one_time_keyboard=False)


# --- ФУНКЦИЯ ОТПРАВКИ РЕЗУЛЬТАТОВ АДМИНИСТРАТОРУ ---
async def send_results_to_admin(user_id, message, user_data):
    user_info = message.from_user
    username = f"@{user_info.username}" if user_info.username else "Нет username"
    full_name = user_info.full_name
    
    results_text = (
        f"✅ *НОВЫЙ ОПРОС ЗАВЕРШЕН* ✅\n\n"
        f"👤 *Пользователь:* {full_name}\n"
        f"🔗 *Username:* {username}\n"
        f"🆔 *ID:* `{user_id}`\n\n"
        f"--- ОТВЕТЫ ---\n"
    )
    
    for question, answer in user_data.items():
        results_text += f"• *{question}:* {answer}\n"
        
    try:
        await bot.send_message(
            ADMIN_TG_ID, 
            results_text, 
            parse_mode="Markdown" 
        )
    except Exception as e:
        print(f"Ошибка при отправке результатов администратору: {e}")
        

@dp.message()
async def bot_messages_handler(message: types.Message):
    user_id = message.from_user.id
    user_answer = message.text
    
    if user_id not in user_data_storage:
        user_data_storage[user_id] = {}


    # --- 1. ПЕРЕХВАТ КОМАНД /START, /ASK, /CANCEL ---

    # Обработчик команды /cancel
    if user_answer == "/cancel":
        if USER_STATE.get(user_id) in [AWAITING_QUESTION, AWAITING_COUNTRY]:
            USER_STATE[user_id] = None # Сброс режима
            # Очищаем временные данные опроса, если он был начат
            user_data_storage[user_id] = {}
            await message.answer("Действие отменено. Вы вернулись в главное меню.", reply_markup=main_menu_keyboard)
        else:
            await message.answer("Отменять нечего. Вы в главном меню.", reply_markup=main_menu_keyboard)
        return

    # НОВЫЙ: Обработчик команды /ask или кнопки "Задать вопрос"
    if user_answer.lower() in ["/ask", "задать вопрос 💬"]:
        # Очищаем состояние от опроса, если оно было
        USER_STATE[user_id] = AWAITING_QUESTION
        await message.answer(
            "Напишите свой вопрос или обращение. Администратор получит его и ответит вам в личные сообщения.\n\n"
            "Чтобы отменить, введите /cancel",
            reply_markup=cancel_keyboard
        )
        return

    # ОБНОВЛЕННЫЙ: Обработчик /start
    if user_answer == "/start":
        # Очищаем данные для нового опроса
        user_data_storage[user_id] = {}
        USER_STATE[user_id] = None

        await message.answer(
"""
*Добро пожаловать в TradingSkyline!* 👋

Я — ваш персональный помощник в мире инвестиций. Моя задача — найти для вас идеального брокера, исходя из вашего стиля и целей.

**⚙️ Возможности:**
1.  **Начать опрос:** Пройдите 14 вопросов, чтобы точно определить ваш профиль.
2.  **Задать вопрос:** Отправьте прямое сообщение нашей команде, если у вас есть срочный вопрос или предложение.

Выберите действие ниже, чтобы начать:
""",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard # Используем новую клавиатуру
        )
        return
        
    # --- 2. ЛОГИКА ОБРАБОТКИ РУЧНОГО ВВОДА ВОПРОСА АДМИНУ ---
    if USER_STATE.get(user_id) == AWAITING_QUESTION:
        user_info = message.from_user
        username = f"@{user_info.username}" if user_info.username else "Нет username"
        full_name = user_info.full_name
        
        admin_message = (
            f"❗️ *НОВОЕ СООБЩЕНИЕ ОТ ПОЛЬЗОВАТЕЛЯ* ❗️\n\n"
            f"👤 *Отправитель:* {full_name}\n"
            f"🔗 *Username:* {username}\n"
            f"🆔 *ID:* `{user_id}`\n\n"
            f"--- СООБЩЕНИЕ ---\n"
            f"{user_answer}"
        )
        
        # Отправляем сообщение администратору
        try:
            await bot.send_message(ADMIN_TG_ID, admin_message, parse_mode="Markdown")
            await message.answer("Ваш вопрос отправлен администратору! Мы свяжемся с вами в ближайшее время.", reply_markup=main_menu_keyboard)
        except Exception as e:
            await message.answer("К сожалению, произошла ошибка при отправке сообщения.", reply_markup=main_menu_keyboard)
            print(f"Ошибка при отправке вопроса администратору: {e}")
            
        USER_STATE[user_id] = None # Сброс состояния
        return


    # --- 3. ЛОГИКА ОБРАБОТКИ РУЧНОГО ВВОДА (Q12: Страна проживания) ---
    if USER_STATE.get(user_id) == AWAITING_COUNTRY:
        # 1. Сохраняем ответ
        user_data_storage[user_id]["Страна проживания"] = user_answer
        
        # 2. Сбрасываем маркер состояния
        USER_STATE[user_id] = None
        
        # 3. Переходим к следующему вопросу (Q13)
        await message.answer(
            "Что для вас важнее всего при выборе брокера?",
            reply_markup=importance_keyboard
        )
        return
    
    # --- 4. ОСНОВНАЯ ЦЕПОЧКА ВОПРОСОВ ---
    
    # Q1: Начать опрос -> Опыт (Добавлено, чтобы ловить кнопку из main_menu)
    if user_answer == "Начать опрос ✅":
        # Очищаем данные для нового опроса, если он был запущен из главного меню
        user_data_storage[user_id] = {}
        await message.answer("Как бы вы описали свой опыт на финансовых рынках?", reply_markup=experience_keyboard)
    
    # Q2: Опыт -> Риск (Сохраняем ответ Q1)
    elif user_answer in ["Начинающий", "Продвинутый", "Профессионал"]:
        user_data_storage[user_id]["Опыт на рынках"] = user_answer
        await message.answer("Какой вид риска вы предпочитаете?", reply_markup=risk_keyboard)

    # Q3: Риск -> Устройства (Сохраняем ответ Q2)
    elif user_answer in ["Консервативный (низкий)", "Умеренный (средний)", "Агрессивный (высокий)"]:
        user_data_storage[user_id]["Вид риска"] = user_answer
        await message.answer("С каких устройств вы планируете торговать?", reply_markup=devices_keyboard)
    
    # Q4: Устройства -> Комиссии (Сохраняем ответ Q3)
    elif user_answer in ["В основном с телефона", "В основном с компьютера", "И там, и там одинаково"]:
        user_data_storage[user_id]["Устройства для торговли"] = user_answer
        await message.answer("Насколько для вас важны низкие комиссии за сделки?", reply_markup=commissions_keyboard)

    # Q5: Комиссии -> Частота сделок (Сохраняем ответ Q4)
    elif user_answer in ["Критически важны", "Важны, но не главное", "Готов платить больше за сервис"]:
        user_data_storage[user_id]["Низкие комиссии"] = user_answer
        await message.answer("Как часто вы планируете совершать сделки?", reply_markup=frequency_keyboard)

    # Q6: Частота сделок -> Тип брокера (Сохраняем ответ Q5)
    elif user_answer in ["Несколько раз в день", "Несколько раз в неделю", "Несколько раз в месяц"]:
        user_data_storage[user_id]["Частота сделок"] = user_answer
        await message.answer("Какой тип брокера вас интересует?", reply_markup=broker_type_keyboard)

    # Q7: Тип брокера -> Скорость вывода (Сохраняем ответ Q6)
    elif user_answer in ["Криптовалютный", "Форекс-брокер", "Фондовый (акции, облигации)"]:
        user_data_storage[user_id]["Тип брокера"] = user_answer
        await message.answer("Для вас важна скорость вывода денег?", reply_markup=withdrawal_speed_keyboard)

    # Q8: Скорость вывода -> Тип платформы (Сохраняем ответ Q7)
    elif user_answer in ["Да, очень", "Не принципиально"]:
        user_data_storage[user_id]["Скорость вывода"] = user_answer
        await message.answer("Какой тип торговой платформы вам привычнее?", reply_markup=platform_type_keyboard)

    # Q9: Тип платформы -> Поддержка (Сохраняем ответ Q8)
    elif user_answer in ["Простая и интуитивная", "Профессиональная с графиками"]:
        user_data_storage[user_id]["Тип платформы"] = user_answer
        await message.answer("Вам важно наличие русскоязычной поддержки?", reply_markup=support_keyboard)

    # Q10: Поддержка -> Регулирование (Сохраняем ответ Q9)
    elif user_answer in ["Поддержка: Да", "Поддержка: Нет"]: 
        user_data_storage[user_id]["Русскоязычная поддержка"] = user_answer
        await message.answer("Насколько для вас важно регулирование брокера?", reply_markup=regulation_keyboard)

    # Q11: Регулирование -> Зарубежные акции (Сохраняем ответ Q10)
    elif user_answer in ["Очень важно", "Не главный критерий"]:
        user_data_storage[user_id]["Регулирование брокера"] = user_answer
        await message.answer("Планируете ли вы торговать зарубежными акциями (США и др.)?", reply_markup=foreign_stocks_keyboard)

    # Q12: Зарубежные акции -> Страна проживания (Ручной ввод) (Сохраняем ответ Q11)
    elif user_answer in ["Акции: Да", "Акции: Нет", "Акции: Возможно"]: 
        user_data_storage[user_id]["Зарубежные акции"] = user_answer
        await message.answer(
            "Напишите, пожалуйста, вашу страну проживания.",
            reply_markup=ReplyKeyboardRemove()
        )
        USER_STATE[user_id] = AWAITING_COUNTRY 

    # Q13: Важность при выборе -> Кредитное плечо (Сохраняем ответ Q12 - см. выше, в блоке AWAITING_COUNTRY)
    elif user_answer in ["Надёжность и репутация", "Низкие комиссии", "Удобство платформы", "Всего понемногу"]:
        # Ответ на Q12 (Страна проживания) был сохранен в блоке AWAITING_COUNTRY
        user_data_storage[user_id]["Главный критерий выбора"] = user_answer
        await message.answer(
            "Планируете ли вы использовать кредитное плечо (маржинальную торговлю)?",
            reply_markup=leverage_keyboard
        )

    # Q14: Кредитное плечо -> Конец опроса (Сохраняем ответ Q14 И ОТПРАВЛЯЕМ РЕЗУЛЬТАТЫ)
    elif user_answer in ["Плечо: Да", "Плечо: Нет", "Плечо: Позже"]:
        user_data_storage[user_id]["Кредитное плечо"] = user_answer
        
        # --- КЛЮЧЕВОЙ МОМЕНТ: ОТПРАВКА РЕЗУЛЬТАТОВ ---
        await send_results_to_admin(user_id, message, user_data_storage[user_id])
        
        await message.answer(
            "Спасибо за ответы! Наша команда проанализирует ваши предпочтения и в скором времени свяжется с вами, чтобы предложить наиболее подходящего брокера.",
            reply_markup=main_menu_keyboard # Возвращаемся в главное меню
        )
        # Очищаем данные пользователя после отправки
        del user_data_storage[user_id]


if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))