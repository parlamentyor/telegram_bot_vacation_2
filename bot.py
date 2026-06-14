import os
import re
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, filters,
    ConversationHandler, ContextTypes
)
from telegram.request import HTTPXRequest
from docx import Document
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Загрузка переменных окружения
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_SMTP = os.getenv("EMAIL_SMTP")
EMAIL_SMTP_PORT = int(os.getenv("EMAIL_SMTP_PORT"))

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния диалога
START_DATE, DAYS_COUNT, FULL_NAME, POSITION, USER_EMAIL = range(5)

# Имя файла шаблона
TEMPLATE_PATH = "vacation_template.docx"

def check_and_create_template():
    """Проверяет наличие шаблона и создаёт его при отсутствии"""
    if not os.path.exists(TEMPLATE_PATH):
        doc = Document()
        doc.add_heading('Заявление на отпуск', 0)
        doc.add_paragraph('\nГенеральному директору\nООО "Ромашка"\nИванову И.И.')
        doc.add_paragraph('от [ФИО]\nдолжность: [ДОЛЖНОСТЬ]\n')
        doc.add_paragraph('Заявление\n')
        doc.add_paragraph('Прошу предоставить мне ежегодный оплачиваемый отпуск '
                         'с [ДАТА_НАЧАЛА] на [КОЛИЧЕСТВО_ДНЕЙ] календарных дней.\n')
        doc.add_paragraph('[ДАТА_ЗАЯВЛЕНИЯ]                              [ПОДПИСЬ]')
        doc.save(TEMPLATE_PATH)
        logger.info("Создан новый файл шаблона: %s", TEMPLATE_PATH)

def fill_vacation_application(start_date, days, full_name, position):
    """Заполняет шаблон и возвращает путь к созданному файлу"""
    doc = Document(TEMPLATE_PATH)
    
    today = datetime.now().strftime("%d.%m.%Y")
    start_date_obj = datetime.strptime(start_date, "%d.%m.%Y")
    end_date_obj = start_date_obj + timedelta(days=int(days)-1)
    end_date = end_date_obj.strftime("%d.%m.%Y")
    
    # Рассчитываем дату окончания для отображения в заявлении
    period = f"{start_date} по {end_date}"
    
    replacements = {
        "[ФИО]": full_name,
        "[ДОЛЖНОСТЬ]": position,
        "[ДАТА_НАЧАЛА]": period,
        "[КОЛИЧЕСТВО_ДНЕЙ]": days,
        "[ДАТА_ЗАЯВЛЕНИЯ]": today
    }
    
    for paragraph in doc.paragraphs:
        for key, value in replacements.items():
            if key in paragraph.text:
                paragraph.text = paragraph.text.replace(key, value)
    
    output_path = f"vacation_{full_name.replace(' ', '_')}_{start_date}.docx"
    doc.save(output_path)
    return output_path

def send_email_with_attachment(recipient_email, file_path, full_name, start_date, days):
    """Отправляет email с вложением через Яндекс.Почту"""
    msg = MIMEMultipart()
    msg['From'] = EMAIL_SENDER
    msg['To'] = recipient_email
    msg['Subject'] = f"Заявление на отпуск для {full_name}"
    
    body = f"""
Уважаемый(ая) {full_name},

Ваше заявление на отпуск с {start_date} на {days} дней готово.
Файл прикреплён к этому письму.

С уважением,
Бот по оформлению отпусков
    """
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    with open(file_path, "rb") as attachment:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(attachment.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename={os.path.basename(file_path)}')
        msg.attach(part)
    
    try:
        with smtplib.SMTP_SSL(EMAIL_SMTP, EMAIL_SMTP_PORT) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(msg)
        logger.info("Email отправлен на %s", recipient_email)
        return True
    except Exception as e:
        logger.error("Ошибка отправки email: %s", e)
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start - начало диалога"""
    check_and_create_template()
    await update.message.reply_text(
        "Привет! Я помогу оформить заявление на отпуск.\n"
        "Напиши **хочу в отпуск**, чтобы начать.",
        parse_mode='Markdown'
    )

async def ask_start_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Пользователь написал 'хочу в отпуск' - запрашиваем дату начала"""
    if update.message.text.lower() == "хочу в отпуск":
        await update.message.reply_text(
            "Введи дату начала отпуска в формате **ДД.ММ.ГГГГ**\n"
            "(например, 15.08.2026)",
            parse_mode='Markdown'
        )
        return START_DATE
    else:
        await update.message.reply_text("Напиши **хочу в отпуск**, чтобы начать.")
        return ConversationHandler.END

async def get_start_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем дату начала и запрашиваем количество дней"""
    date_pattern = r'^\d{2}\.\d{2}\.\d{4}$'
    if not re.match(date_pattern, update.message.text):
        await update.message.reply_text("Неверный формат. Попробуй ещё раз: **ДД.ММ.ГГГГ**")
        return START_DATE
    
    context.user_data['start_date'] = update.message.text
    await update.message.reply_text("На сколько дней хочешь уйти в отпуск? (только число)")
    return DAYS_COUNT

async def get_days_count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем количество дней и запрашиваем ФИО"""
    try:
        days = int(update.message.text)
        if days <= 0:
            raise ValueError
        context.user_data['days'] = str(days)
        await update.message.reply_text("Введи свои **ФИО полностью** (например, Иванов Иван Иванович)")
        return FULL_NAME
    except ValueError:
        await update.message.reply_text("Пожалуйста, введи положительное число (например, 14)")
        return DAYS_COUNT

async def get_full_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем ФИО и запрашиваем должность"""
    context.user_data['full_name'] = update.message.text.strip()
    await update.message.reply_text("Введи свою **должность** (например, Инженер-программист)")
    return POSITION

async def get_position(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем должность и запрашиваем email"""
    context.user_data['position'] = update.message.text.strip()
    await update.message.reply_text("Введи **email**, на который отправить готовое заявление")
    return USER_EMAIL

async def get_email_and_finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получаем email, генерируем заявление и отправляем"""
    email = update.message.text.strip()
    email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    
    if not re.match(email_pattern, email):
        await update.message.reply_text("Неверный email. Попробуй ещё раз (пример: name@domain.com)")
        return USER_EMAIL
    
    # Генерируем заявление
    start_date = context.user_data['start_date']
    days = context.user_data['days']
    full_name = context.user_data['full_name']
    position = context.user_data['position']
    
    await update.message.reply_text("Формирую заявление... ⏳")
    
    file_path = fill_vacation_application(start_date, days, full_name, position)
    
    # Отправляем на email
    success = send_email_with_attachment(email, file_path, full_name, start_date, days)
    
    if success:
        await update.message.reply_text(
            f"✅ Готово! Заявление отправлено на {email}\n"
            f"Проверь папку 'Входящие' или 'Спам'."
        )
    else:
        await update.message.reply_text(
            "❌ Ошибка при отправке письма. Попробуй позже или обратись к администратору."
        )
    
    # Удаляем временный файл
    if os.path.exists(file_path):
        os.remove(file_path)
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена диалога"""
    await update.message.reply_text("Операция отменена. Если захочешь оформить отпуск, напиши /start")
    return ConversationHandler.END

def main():
    """Запуск бота"""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не найден в .env файле")
        return
    
    # Создаём кастомный request с увеличенными таймаутами
    request = HTTPXRequest(
        connect_timeout=30.0,    # Таймаут подключения (секунды)
        read_timeout=30.0,       # Таймаут чтения данных
        write_timeout=30.0,      # Таймаут записи
        pool_timeout=10.0,       # Таймаут ожидания соединения из пула
    )
    
    # Используем только request, без отдельных connect_timeout и read_timeout
    application = ApplicationBuilder()\
        .token(BOT_TOKEN)\
        .request(request)\
        .build()
    
    conv_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.TEXT & ~filters.COMMAND, ask_start_date)],
        states={
            START_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_start_date)],
            DAYS_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_days_count)],
            FULL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_full_name)],
            POSITION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_position)],
            USER_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_email_and_finish)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(conv_handler)
    
    logger.info("Бот запущен")
    application.run_polling()

if __name__ == "__main__":
    main()