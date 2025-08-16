import os
import telebot
from dotenv import load_dotenv
from gigachat import GigaChat
from yandex_cloud_ml_sdk import YCloudML
import logging
import sys
from document_loader import get_relevant_documentation, document_loader
from get_token import get_yandex_cloud_ml

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,  # Изменено с DEBUG на INFO
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Загружаем переменные окружения
load_dotenv()
logger.info("Переменные окружения загружены")

# Получаем токен Telegram бота из .env
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN не найден в переменных окружения")
    raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")

logger.info("Telegram токен получен успешно")

# Инициализируем бота
try:
    logger.info("Инициализация Telegram бота...")
    bot = telebot.TeleBot(TELEGRAM_TOKEN)
    logger.info("Telegram бот инициализирован успешно")
except Exception as e:
    logger.error(f"Ошибка инициализации Telegram бота: {e}")
    raise

# Словарь для хранения контекста разговоров
conversation_history = {}

# Переменные для выбора AI
class AIState:
    def __init__(self):
        self.selected_ai = "gigachat"  # По умолчанию GigaChat
    
    def set_ai(self, ai_type):
        self.selected_ai = ai_type
        logger.info(f"AI модель изменена на: {ai_type}")
    
    def get_ai(self):
        return self.selected_ai

ai_state = AIState()
giga_client = None
yandex_ml_client = None

# Инициализация AI клиентов
try:
    # Инициализируем GigaChat
    giga_api_key = os.getenv("GIGACHAT_API_KEY")
    logger.info(f"GigaChat API ключ: {giga_api_key[:20]}..." if giga_api_key else "GigaChat API ключ не найден")
    
    if not giga_api_key:
        raise ValueError("GIGACHAT_API_KEY не найден в переменных окружения")
    
    giga_client = GigaChat(
        credentials=giga_api_key,
        verify_ssl_certs=False
    )
    logger.info("GigaChat клиент инициализирован")
except Exception as e:
    logger.warning(f"Не удалось инициализировать GigaChat: {e}")
    giga_client = None

try:
    # Инициализируем Yandex Cloud ML
    yandex_ml_client = get_yandex_cloud_ml()
    logger.info("Yandex Cloud ML клиент инициализирован")
except Exception as e:
    logger.warning(f"Не удалось инициализировать Yandex Cloud ML: {e}")
    yandex_ml_client = None

# Системный промпт для бота
SYSTEM_PROMPT = """Ты - технический консультант по логистике. Твоя задача - давать логичные, обоснованные ответы на основе документации.

ПРАВИЛА:
1. Отвечай КРАТКО и ПО ДЕЛУ - максимум 2-3 предложения
2. Используй ТОЛЬКО информацию из предоставленной документации
3. Если информации нет в документации, отвечай: "Информация не найдена в регламенте."
4. ПРИМЕНЯЙ ЛОГИКУ и РАССУЖДЕНИЯ в рамках найденной информации
5. Делай КОНКРЕТНЫЙ вывод на основе найденной информации
6. НЕ бойся ошибиться - если информация есть в документации, говори уверенно
7. Если информации недостаточно, скажи об этом кратко
8. Всегда начинай с прямого ответа на вопрос
9. При необходимости объясняй ПРИЧИНЫ и СЛЕДСТВИЯ из документации
10. Используй логические связки: "согласно регламенту", "в соответствии с правилами", "поэтому"
11. Если в документации есть СПИСКИ - используй их для структурированного ответа
12. При цитировании документа указывай источник: "Согласно документу [название]..."
13. Если найдены точные цитаты - используй их для подтверждения своих выводов
14. НЕ используй фразы типа "следовательно, для точного определения..." - давай конкретную информацию

Стиль ответов: краткий, четкий, логичный, с обоснованием из документации.

ВАЖНО: Отвечай как эксперт - коротко, по существу, с конкретными выводами и логикой, основанной на документации."""

def add_system_message_to_history(user_id):
    """Добавляет системное сообщение в историю разговора пользователя"""
    if user_id not in conversation_history:
        conversation_history[user_id] = []
    
    # Проверяем, есть ли уже системное сообщение
    if not conversation_history[user_id] or conversation_history[user_id][0]["role"] != "system":
        conversation_history[user_id].insert(0, {"role": "system", "content": SYSTEM_PROMPT})
        logger.info(f"Системное сообщение добавлено для пользователя {user_id}")

def send_message_safe(bot, message, text):
    """Безопасная отправка сообщения с обработкой ошибок"""
    try:
        logger.info(f"Отправка сообщения пользователю {message.from_user.id}: {text[:50]}...")
        result = bot.reply_to(message, text)
        logger.info(f"Сообщение успешно отправлено: {result}")
        return result
    except Exception as e:
        logger.error(f"Ошибка отправки сообщения: {e}")
        # Пробуем отправить сообщение без reply_to
        try:
            logger.info("Пробуем отправить сообщение без reply_to...")
            result = bot.send_message(message.chat.id, text)
            logger.info(f"Сообщение отправлено без reply_to: {result}")
            return result
        except Exception as e2:
            logger.error(f"Критическая ошибка отправки сообщения: {e2}")
            return None

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    logger.info(f"=== КОМАНДА /START ОБРАБОТАНА ===")
    logger.info(f"Получена команда /start от пользователя {user_id}")
    logger.info(f"Тип сообщения: {message.content_type}")
    logger.info(f"Текст сообщения: '{message.text}'")
    
    add_system_message_to_history(user_id)
    
    welcome_text = """🤖 Технический консультант по логистике.

Отвечаю кратко и по делу на основе документации.

Команды:
/help - справка
/docs - документы
/ai - управление AI-поиском
/select_ai - выбор модели AI
/quote - точные цитаты из документов
/clear - очистить историю
/status - статус

Задавайте вопросы!"""
    
    logger.info(f"Отправляю приветственное сообщение: {welcome_text[:100]}...")
    result = send_message_safe(bot, message, welcome_text)
    logger.info(f"Результат отправки: {result}")

# Убираем fallback обработчик - он может конфликтовать с основными обработчиками

@bot.message_handler(commands=['help'])
def send_help(message):
    """Обработчик команды /help"""
    user_id = message.from_user.id
    logger.info(f"Получена команда /help от пользователя {user_id}")
    
    add_system_message_to_history(user_id)
    
    help_text = """📚 Справка

Отвечаю кратко на основе документации.

Команды:
/start - начать
/help - справка
/docs - документы
/ai - управление AI-поиском
/select_ai - выбор модели AI
/quote - точные цитаты из документов
/clear - очистить историю
/status - статус

AI-поиск:
/ai on - включить умный поиск
/ai off - выключить AI-поиск

Выбор модели AI:
/select_ai gigachat - выбрать GigaChat
/select_ai yandex - выбрать YandexGPT

Точные цитаты:
/quote [запрос] - найти точные цитаты и списки

Задавайте вопросы четко и конкретно."""
    
    send_message_safe(bot, message, help_text)

@bot.message_handler(commands=['clear'])
def clear_history(message):
    """Очистка истории разговора"""
    user_id = message.from_user.id
    logger.info(f"Очистка истории для пользователя {user_id}")
    
    if user_id in conversation_history:
        del conversation_history[user_id]
        logger.info(f"История пользователя {user_id} очищена")
    
    add_system_message_to_history(user_id)
    send_message_safe(bot, message, "🗑️ История разговора очищена! Системное сообщение восстановлено.")

@bot.message_handler(commands=['docs'])
def show_documents(message):
    """Показывает список доступных документов"""
    user_id = message.from_user.id
    logger.info(f"Запрос списка документов от пользователя {user_id}")
    
    try:
        documents = document_loader.list_documents()
        
        if not documents:
            response = "📚 Документы не найдены.\n\nСоздайте папку 'docs' и добавьте туда файлы с документацией по логистике (форматы: .txt, .md, .docx, .pdf)"
        else:
            response = f"📚 Доступные документы ({len(documents)}):\n\n"
            
            for i, doc_name in enumerate(documents, 1):
                summary = document_loader.get_document_summary(doc_name)
                response += f"{i}. 📄 {doc_name}\n"
                if summary:
                    response += f"   {summary}\n"
                response += "\n"
            
            response += "💡 Задавайте любые вопросы, и я найду релевантную информацию в этих документах!"
            
            # Добавляем информацию о статусе AI-поиска
            if document_loader.use_ai_search and document_loader.giga_client:
                response += "\n\n🤖 AI-поиск: ВКЛЮЧЕН ✅"
            else:
                response += "\n\n🔍 AI-поиск: ВЫКЛЮЧЕН (используется поиск по ключевым словам)"
        
        send_message_safe(bot, message, response)
        
    except Exception as e:
        logger.error(f"Ошибка получения списка документов: {e}")
        send_message_safe(bot, message, f"❌ Ошибка при получении списка документов: {str(e)}")

@bot.message_handler(commands=['ai'])
def toggle_ai_search(message):
    """Включает/выключает AI-поиск"""
    user_id = message.from_user.id
    logger.info(f"Запрос на изменение AI-поиска от пользователя {user_id}")
    
    try:
        # Парсим аргумент команды
        args = message.text.split()
        if len(args) > 1:
            if args[1].lower() in ['on', 'вкл', '1', 'true']:
                document_loader.toggle_ai_search(True)
                response = "🤖 AI-поиск ВКЛЮЧЕН!\n\nТеперь поиск будет выполняться с использованием искусственного интеллекта для лучшего понимания контекста и семантического поиска."
            elif args[1].lower() in ['off', 'выкл', '0', 'false']:
                document_loader.toggle_ai_search(False)
                response = "🔍 AI-поиск ВЫКЛЮЧЕН!\n\nТеперь используется стандартный поиск по ключевым словам."
            else:
                response = "❓ Неизвестный параметр. Используйте:\n/ai on - включить AI-поиск\n/ai off - выключить AI-поиск"
        else:
            # Показываем текущий статус
            current_status = "ВКЛЮЧЕН ✅" if document_loader.use_ai_search else "ВЫКЛЮЧЕН ❌"
            ai_available = "доступен" if document_loader.giga_client else "недоступен"
            
            response = f"🤖 Текущий статус AI-поиска: {current_status}\n"
            response += f"📡 GigaChat клиент: {ai_available}\n\n"
            response += "Команды:\n"
            response += "/ai on - включить AI-поиск\n"
            response += "/ai off - выключить AI-поиск\n\n"
            
            if document_loader.use_ai_search and document_loader.giga_client:
                response += "💡 AI-поиск активен и будет использоваться для семантического анализа документов."
            elif not document_loader.giga_client:
                response += "⚠️ GigaChat клиент недоступен. Проверьте переменную GIGACHAT_API_KEY."
            else:
                response += "🔍 Используется стандартный поиск по ключевым словам."
        
        send_message_safe(bot, message, response)
        
    except Exception as e:
        logger.error(f"Ошибка управления AI-поиском: {e}")
        send_message_safe(bot, message, f"❌ Ошибка при управлении AI-поиском: {str(e)}")

@bot.message_handler(commands=['select_ai'])
def select_ai_model(message):
    """Выбор модели AI для генерации ответов"""
    logger.info(f"=== КОМАНДА /SELECT_AI ОБРАБОТАНА ===")
    logger.info(f"Выбор AI модели от пользователя {message.from_user.id}")
    logger.info(f"Текст команды: '{message.text}'")
    logger.info(f"Текущее значение selected_ai ДО изменения: {ai_state.get_ai()}")
    
    try:
        args = message.text.split()
        logger.info(f"Аргументы команды: {args}")
        
        if len(args) > 1:
            ai_choice = args[1].lower()
            logger.info(f"Выбор AI: {ai_choice}")
            
            if ai_choice in ['gigachat', 'giga', '1']:
                if giga_client:
                    ai_state.set_ai("gigachat")
                    response = "🤖 Выбрана модель: **GigaChat**\n\nТеперь бот будет использовать GigaChat для генерации ответов."
                    logger.info(f"Выбрана модель GigaChat. selected_ai = {ai_state.get_ai()}")
                else:
                    response = "❌ GigaChat недоступен. Проверьте переменную GIGACHAT_API_KEY."
                    logger.warning("GigaChat недоступен")
                    
            elif ai_choice in ['yandex', 'yandexgpt', '2']:
                if yandex_ml_client:
                    ai_state.set_ai("yandex")
                    response = "🤖 Выбрана модель: **YandexGPT**\n\nТеперь бот будет использовать YandexGPT для генерации ответов."
                    logger.info(f"Выбрана модель YandexGPT. selected_ai = {ai_state.get_ai()}")
                    logger.info(f"ПРОВЕРКА: selected_ai после установки = '{ai_state.get_ai()}'")
                    logger.info(f"ПРОВЕРКА: selected_ai == 'yandex' = {ai_state.get_ai() == 'yandex'}")
                else:
                    response = "❌ YandexGPT недоступен. Проверьте переменные YANDEX_FOLDER_ID и YANDEX_AUTH_TOKEN."
                    logger.warning("YandexGPT недоступен")
                    
            else:
                response = "❓ Неизвестная модель. Используйте:\n/select_ai gigachat - выбрать GigaChat\n/select_ai yandex - выбрать YandexGPT"
                logger.warning(f"Неизвестная модель: {ai_choice}")
        else:
            # Показываем текущий выбор и доступные модели
            current_ai_value = ai_state.get_ai()
            if current_ai_value == "yandex":
                current_ai = "YandexGPT"
                current_status = "✅ АКТИВНА"
            elif current_ai_value == "gigachat":
                current_ai = "GigaChat"
                current_status = "✅ АКТИВНА"
            else:
                current_ai = "GigaChat (по умолчанию)"
                current_status = "✅ АКТИВНА"
            
            logger.info(f"Показываю текущий выбор: {current_ai} (selected_ai = {current_ai_value})")
            
            response = f"🤖 **Доступные модели:**\n"
            response += f"• GigaChat: {'✅' if giga_client else '❌'}\n"
            response += f"• YandexGPT: {'✅' if yandex_ml_client else '❌'}\n\n"
            response += "**Команды для выбора:**\n"
            response += "/select_ai gigachat - выбрать GigaChat\n"
            response += "/select_ai yandex - выбрать YandexGPT\n\n"
            response += "💡 **Рекомендация:** GigaChat лучше подходит для логистики, YandexGPT - для общего анализа."
        
        logger.info(f"Отправляю ответ: {response[:100]}...")
        logger.info(f"ФИНАЛЬНОЕ значение selected_ai после обработки: {ai_state.get_ai()}")
        send_message_safe(bot, message, response)
        
    except Exception as e:
        logger.error(f"Ошибка выбора AI модели: {e}")
        send_message_safe(bot, message, f"❌ Ошибка при выборе AI модели: {str(e)}")

@bot.message_handler(commands=['status'])
def check_status(message):
    """Проверка статуса подключения к AI сервисам"""
    logger.info(f"Проверка статуса для пользователя {message.from_user.id}")
    
    status_text = "🔍 **Статус AI сервисов:**\n\n"
    
    # Проверяем GigaChat
    try:
        if giga_client:
            token = giga_client.get_token()
            status_text += "🤖 **GigaChat:** ✅ Работает\n"
            logger.info("Статус GigaChat: OK")
        else:
            status_text += "🤖 **GigaChat:** ❌ Не инициализирован\n"
    except Exception as e:
        status_text += f"🤖 **GigaChat:** ❌ Ошибка: {str(e)}\n"
        logger.error(f"Ошибка проверки статуса GigaChat: {e}")
    
    # Проверяем Yandex Cloud ML
    try:
        if yandex_ml_client:
            # Простая проверка доступности
            status_text += "🤖 **YandexGPT:** ✅ Доступен\n"
            logger.info("Статус YandexGPT: OK")
        else:
            status_text += "🤖 **YandexGPT:** ❌ Не инициализирован\n"
    except Exception as e:
        status_text += f"🤖 **YandexGPT:** ❌ Ошибка: {str(e)}\n"
        logger.error(f"Ошибка проверки статуса YandexGPT: {e}")
    
    # Показываем текущий выбор
    logger.info(f"=== ПРОВЕРКА СТАТУСА ===")
    current_ai_value = ai_state.get_ai()
    logger.info(f"selected_ai в check_status = '{current_ai_value}'")
    logger.info(f"selected_ai == 'gigachat' = {current_ai_value == 'gigachat'}")
    logger.info(f"selected_ai == 'yandex' = {current_ai_value == 'yandex'}")
    
    if current_ai_value == "yandex":
        current_ai = "YandexGPT"
        logger.info("Определена модель: YandexGPT")
    elif current_ai_value == "gigachat":
        current_ai = "GigaChat"
        logger.info("Определена модель: GigaChat")
    else:
        current_ai = "GigaChat (по умолчанию)"
        logger.info("Определена модель: GigaChat (по умолчанию)")
    
    status_text += f"\n🎯 **Текущая модель:** {current_ai} (код: {current_ai_value})\n"
    
    # Рекомендации
    if giga_client and yandex_ml_client:
        status_text += "\n💡 **Рекомендация:** Обе модели доступны. Используйте /select_ai для выбора."
    elif giga_client:
        status_text += "\n💡 **Рекомендация:** Доступен только GigaChat."
    elif yandex_ml_client:
        status_text += "\n💡 **Рекомендация:** Доступен только YandexGPT."
    else:
        status_text += "\n⚠️ **Внимание:** Ни одна из AI моделей не доступна!"
    
    send_message_safe(bot, message, status_text)

@bot.message_handler(commands=['quote'])
def get_exact_quote(message):
    """Получает точные цитаты из документов по запросу"""
    user_id = message.from_user.id
    logger.info(f"Запрос точных цитат от пользователя {user_id}")
    
    try:
        # Парсим аргумент команды
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            send_message_safe(bot, message, "❓ Используйте: /quote [ваш запрос]\n\nПримеры:\n/quote запрещенные грузы\n/quote правила упаковки\n/quote документы для отправки")
            return
        
        query = args[1]
        
        # Ищем информацию в документации
        doc_info = get_relevant_documentation(query)
        
        if "не найдена" in doc_info:
            send_message_safe(bot, message, f"❌ По запросу '{query}' точных цитат не найдено.\n\nПопробуйте изменить формулировку запроса.")
            return
        
        # Формируем ответ с акцентом на точные цитаты
        response = f"🔍 Поиск точных цитат по запросу: '{query}'\n\n"
        response += doc_info
        
        response += "\n\n💡 **Как использовать цитаты:**\n"
        response += "• Используйте точные цитаты для подтверждения информации\n"
        response += "• Списки помогут структурировать ответы\n"
        response += "• Указывайте источники при цитировании\n"
        response += "• Команда /quote работает лучше всего с конкретными терминами"
        
        send_message_safe(bot, message, response)
        
    except Exception as e:
        logger.error(f"Ошибка получения точных цитат: {e}")
        send_message_safe(bot, message, f"❌ Произошла ошибка при поиске точных цитат: {str(e)}")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    """Обработчик всех текстовых сообщений"""
    user_id = message.from_user.id
    user_message = message.text
    logger.info(f"=== ОБРАБОТКА ТЕКСТОВОГО СООБЩЕНИЯ ===")
    logger.info(f"Получено сообщение от пользователя {user_id}: '{user_message}'")
    logger.info(f"Тип сообщения: {message.content_type}")
    logger.info(f"Команда: {message.text if message.text.startswith('/') else 'НЕ КОМАНДА'}")
    
    # Проверяем, не является ли это командой
    if user_message.startswith('/'):
        logger.warning(f"Команда '{user_message}' попала в общий обработчик вместо специального!")
        return
    
    add_system_message_to_history(user_id)
    
    # Отправляем сообщение о том, что бот думает
    thinking_msg = send_message_safe(bot, message, "🔍 Ищу информацию в документации...")
    if not thinking_msg:
        return
    
    try:
        # Ищем релевантную информацию в документации
        doc_info = get_relevant_documentation(user_message)
        
        # Формируем сообщение с информацией из документации
        enhanced_message = f"""Вопрос пользователя: {user_message}

Информация из документации:
{doc_info}

ИНСТРУКЦИИ ДЛЯ ОТВЕТА:
1. Проанализируй найденную информацию логически
2. Сделай обоснованный вывод на основе документации
3. При необходимости объясни причины и следствия из найденной информации
4. Используй логические связки: "согласно регламенту", "в соответствии с правилами", "поэтому"
5. Если информации недостаточно, укажи кратко
6. Отвечай кратко (2-3 предложения), но с логикой и обоснованием
7. Если в документации есть СПИСКИ - используй их для структурированного ответа
8. При цитировании документа указывай источник: "Согласно документу [название]..."
9. Если найдены точные цитаты - используй их для подтверждения своих выводов
10. Форматируй списки с использованием маркеров или нумерации
11. НЕ используй фразы типа "следовательно, для точного определения..." - давай конкретную информацию

Пожалуйста, ответь на вопрос пользователя, применяя логику и рассуждения в рамках найденной информации из документации."""
        
        # Добавляем сообщение пользователя в историю
        conversation_history[user_id].append({"role": "user", "content": enhanced_message})
        
        # Ограничиваем историю последними 15 сообщениями (включая системное)
        if len(conversation_history[user_id]) > 15:
            system_msg = conversation_history[user_id][0]
            recent_messages = conversation_history[user_id][-14:]
            conversation_history[user_id] = [system_msg] + recent_messages
        
        # Выбираем модель AI для генерации ответа
        bot_response = ""
        current_ai = ai_state.get_ai()
        
        if current_ai == "gigachat" and giga_client:
            try:
                # Отправляем запрос к GigaChat
                chat_data = {"messages": conversation_history[user_id]}
                logger.info(f"Отправка запроса к GigaChat: {len(conversation_history[user_id])} сообщений")
                response = giga_client.chat(chat_data)
                bot_response = response.choices[0].message.content
                logger.info(f"Ответ GigaChat: {bot_response[:50]}...")
            except Exception as e:
                logger.error(f"Ошибка GigaChat: {e}")
                logger.error(f"Тип ошибки: {type(e)}")
                logger.error(f"Детали ошибки: {str(e)}")
                bot_response = f"❌ Ошибка GigaChat: {str(e)}"
                
        elif current_ai == "yandex" and yandex_ml_client:
            try:
                # Отправляем запрос к YandexGPT
                model = yandex_ml_client.models.completions("yandexgpt")
                operation = model.configure(temperature=0.7).run_deferred(conversation_history[user_id])
                result = operation.wait()
                bot_response = result.alternatives[0].text
                logger.info(f"Ответ YandexGPT: {bot_response[:50]}...")
            except Exception as e:
                logger.error(f"Ошибка YandexGPT: {e}")
                bot_response = f"❌ Ошибка YandexGPT: {str(e)}"
                
        else:
            # Fallback: используем доступную модель
            if giga_client:
                try:
                    chat_data = {"messages": conversation_history[user_id]}
                    logger.info(f"Fallback GigaChat: {len(conversation_history[user_id])} сообщений")
                    response = giga_client.chat(chat_data)
                    bot_response = response.choices[0].message.content
                    logger.info(f"Fallback GigaChat: {bot_response[:50]}...")
                except Exception as e:
                    logger.error(f"Fallback GigaChat ошибка: {e}")
                    logger.error(f"Fallback тип ошибки: {type(e)}")
                    logger.error(f"Fallback детали ошибки: {str(e)}")
                    bot_response = f"❌ Ошибка AI: {str(e)}"
            elif yandex_ml_client:
                try:
                    model = yandex_ml_client.models.completions("yandexgpt")
                    operation = model.configure(temperature=0.7).run_deferred(conversation_history[user_id])
                    result = operation.wait()
                    bot_response = result.alternatives[0].text
                    logger.info(f"Fallback YandexGPT: {bot_response[:50]}...")
                except Exception as e:
                    logger.error(f"Fallback YandexGPT ошибка: {e}")
                    bot_response = f"❌ Ошибка AI: {str(e)}"
            else:
                bot_response = "❌ AI сервисы недоступны. Проверьте настройки подключения."
        
        # Добавляем ответ бота в историю
        conversation_history[user_id].append({"role": "assistant", "content": bot_response})
        
        # Удаляем сообщение "Ищу информацию в документации..." и отправляем ответ
        try:
            bot.delete_message(message.chat.id, thinking_msg.message_id)
        except Exception as e:
            logger.warning(f"Не удалось удалить сообщение 'Ищу информацию в документации...': {e}")
        
        send_message_safe(bot, message, bot_response)
        
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")
        
        # В случае ошибки удаляем сообщение "Ищу информацию в документации..." и отправляем сообщение об ошибке
        try:
            bot.delete_message(message.chat.id, thinking_msg.message_id)
        except Exception as del_e:
            logger.warning(f"Не удалось удалить сообщение 'Ищу информацию в документации...' после ошибки: {del_e}")
        
        error_message = f"❌ Произошла ошибка при поиске информации в документации: {str(e)}\n\nПопробуйте позже или используйте /status для проверки подключения."
        send_message_safe(bot, message, error_message)

@bot.message_handler(func=lambda message: message.text and message.text.startswith('/'))
def handle_unknown_commands(message):
    """Обработчик для неизвестных команд"""
    user_id = message.from_user.id
    command = message.text.split()[0] if message.text else ""
    logger.warning(f"Неизвестная команда '{command}' от пользователя {user_id}")
    
    send_message_safe(bot, message, f"❓ Неизвестная команда: {command}\n\nИспользуйте /help для списка доступных команд.")

if __name__ == "__main__":
    print("🤖 Telegram бот запускается...")
    print("📱 Используйте Ctrl+C для остановки")
    
    logger.info("=== ЗАПУСК БОТА ===")
    
    def run_bot():
        """Запуск бота с обработкой ошибок"""
        try:
            print("🚀 Запуск бота...")
            logger.info("Запуск бота...")
            bot.polling(none_stop=True, interval=1, timeout=60)
        except Exception as e:
            logger.error(f"Ошибка в цикле бота: {e}")
            return False
        return True
    
    # Основной цикл с автоматическим переподключением
    while True:
        try:
            if not run_bot():
                print("🔄 Переподключение через 5 секунд...")
                logger.info("Переподключение через 5 секунд...")
                import time
                time.sleep(5)
                continue
        except KeyboardInterrupt:
            print("\n🛑 Бот остановлен пользователем")
            logger.info("Бот остановлен пользователем")
            break
        except Exception as e:
            print(f"❌ Критическая ошибка: {str(e)}")
            logger.error(f"Критическая ошибка запуска бота: {e}")
            import traceback
            traceback.print_exc()
            print("🔄 Перезапуск через 10 секунд...")
            logger.info("Перезапуск через 10 секунд...")
            import time
            time.sleep(10)
