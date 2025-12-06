"""
Скрипт для рассылки сообщений в Telegram
ВАЖНО: Используйте только для легальных целей и с согласия получателей!
"""

import asyncio
import time
import random
from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError, 
    UserPrivacyRestrictedError, 
    PeerFloodError,
    UsernameNotOccupiedError,
    UsernameInvalidError,
    InputUserDeactivatedError,
    ChatWriteForbiddenError,
    ApiIdInvalidError
)
from telethon.tl.types import Channel, Chat, User
from telethon.tl.functions.messages import SetTypingRequest, GetBotCallbackAnswerRequest
from telethon.tl.types import SendMessageTypingAction
import json
import os
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла
load_dotenv()

# Конфигурация (для обратной совместимости)
API_ID = os.getenv('TELEGRAM_API_ID', '')
API_HASH = os.getenv('TELEGRAM_API_HASH', '')
PHONE_NUMBER = os.getenv('TELEGRAM_PHONE', '')

# Настройки рассылки
MESSAGES_PER_USER = 2  # Количество сообщений для каждого пользователя
DELAY_BETWEEN_MESSAGES = 3  # Задержка между сообщениями для одного пользователя (секунды)
DELAY_BETWEEN_USERS_MIN = 10  # Минимальная задержка между разными пользователями (секунды)
DELAY_BETWEEN_USERS_MAX = 45  # Максимальная задержка между разными пользователями (секунды)
DELAY_AFTER_EVERY_N_USERS = 10  # Количество пользователей, после которых делается пауза
DELAY_AFTER_N_USERS = 90  # Задержка после каждых N пользователей (секунды)
TYPING_DURATION = 1.5  # Длительность эффекта печатания перед отправкой сообщения (секунды)

# Максимальное количество сообщений в день (для безопасности)
MAX_MESSAGES_PER_DAY = 200


class TelegramSender:
    def __init__(self, api_id, api_hash, phone_number, account_name=None, proxy=None):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone_number = phone_number
        self.account_name = account_name or phone_number
        self.proxy = proxy  # Прокси для этого аккаунта
        self.client = None
        
    async def connect(self):
        """Подключение к Telegram с использованием сохраненной сессии или создание новой"""
        # Используем уникальное имя сессии для каждого аккаунта
        session_name = f'session_{self.account_name.replace("+", "").replace("-", "_")}'
        session_file = f'{session_name}.session'
        
        # Создаем клиент с прокси, если он указан
        if self.proxy:
            print(f"   🔒 Использую прокси для аккаунта {self.account_name}")
            self.client = TelegramClient(session_name, self.api_id, self.api_hash, proxy=self.proxy)
        else:
            self.client = TelegramClient(session_name, self.api_id, self.api_hash)
        
        # Проверяем, существует ли файл сессии
        if os.path.exists(session_file):
            print(f"   📁 Найдена существующая сессия: {session_file}")
            try:
                # Пытаемся подключиться используя существующую сессию (без указания телефона)
                await self.client.start()
                # Проверяем, что подключение действительно установлено
                if await self.client.is_user_authorized():
                    print(f"   ✓ Подключено используя сохраненную сессию (аккаунт: {self.account_name})")
                    return
                else:
                    print(f"   ⚠ Сессия существует, но не авторизована. Требуется повторная авторизация...")
            except ApiIdInvalidError:
                print(f"\n{'='*60}")
                print(f"✗ ОШИБКА: Неверные API_ID/API_HASH для аккаунта {self.account_name}")
                print(f"{'='*60}")
                print(f"Файл сессии существует, но API_ID/API_HASH неверные.")
                print(f"Проверьте правильность API_ID и API_HASH в файле .env")
                print(f"Аккаунт: {self.account_name} ({self.phone_number})")
                print(f"{'='*60}")
                raise
            except Exception as e:
                error_msg = str(e).lower()
                # Проверяем, не является ли ошибка связанной с неверными API_ID/API_HASH
                if 'api_id' in error_msg and 'invalid' in error_msg:
                    print(f"\n{'='*60}")
                    print(f"✗ ОШИБКА: Неверные API_ID/API_HASH для аккаунта {self.account_name}")
                    print(f"{'='*60}")
                    print(f"Ошибка: {str(e)}")
                    print(f"Проверьте правильность API_ID и API_HASH в файле .env")
                    print(f"Аккаунт: {self.account_name} ({self.phone_number})")
                    print(f"{'='*60}")
                    raise
                else:
                    print(f"   ⚠ Ошибка при подключении с существующей сессией: {str(e)}")
                    print(f"   Выполняю повторную авторизацию...")
        else:
            print(f"   📝 Сессия не найдена. Создаю новую сессию для аккаунта {self.account_name}...")
        
        # Если сессии нет или она невалидна - выполняем авторизацию с телефоном
        try:
            print(f"   🔐 Выполняю авторизацию для аккаунта {self.account_name}...")
            await self.client.start(phone=self.phone_number)
            print(f"   ✓ Успешно авторизован и подключен к Telegram (аккаунт: {self.account_name})")
            print(f"   💾 Сессия сохранена в файл: {session_file}")
        except ApiIdInvalidError:
            print(f"\n{'='*60}")
            print(f"✗ ОШИБКА: Неверные API_ID/API_HASH для аккаунта {self.account_name}")
            print(f"{'='*60}")
            print(f"Не удалось авторизоваться из-за неверных API_ID/API_HASH.")
            print(f"Проверьте правильность API_ID и API_HASH в файле .env")
            print(f"Аккаунт: {self.account_name} ({self.phone_number})")
            print(f"{'='*60}")
            raise
        except Exception as e:
            error_msg = str(e).lower()
            if 'api_id' in error_msg and 'invalid' in error_msg:
                print(f"\n{'='*60}")
                print(f"✗ ОШИБКА: Неверные API_ID/API_HASH для аккаунта {self.account_name}")
                print(f"{'='*60}")
                print(f"Ошибка: {str(e)}")
                print(f"Проверьте правильность API_ID и API_HASH в файле .env")
                print(f"Аккаунт: {self.account_name} ({self.phone_number})")
                print(f"{'='*60}")
                raise
            else:
                raise
        
    async def check_if_user(self, username):
        """Проверка, является ли сущность пользователем (не каналом/чатом)"""
        try:
            entity = await self.client.get_entity(username)
            # Если это канал или чат, а не пользователь - возвращаем False
            if isinstance(entity, (Channel, Chat)):
                return False
            # Если это пользователь - возвращаем True
            if isinstance(entity, User):
                return True
            return False
        except Exception:
            # Если не удалось получить сущность, попробуем отправить сообщение
            # и обработаем ошибку там
            return None
    
    async def handle_temporary_restriction(self):
        """Автоматическая обработка временного ограничения Telegram через бота @SpamBot"""
        print("\n" + "="*60)
        print("⚠ ВРЕМЕННОЕ ОГРАНИЧЕНИЕ TELEGRAM")
        print("="*60)
        print("Обнаружено временное ограничение. Автоматически обрабатываю через @SpamBot...")
        print("="*60)
        
        # Ждем 3 минуты (180 секунд) с обратным отсчетом
        wait_time = 180
        print(f"\n⏳ Ожидание {wait_time} секунд (3 минуты)...")
        for remaining in range(wait_time, 0, -10):
            print(f"   Осталось: {remaining} секунд", end='\r')
            await asyncio.sleep(10)
        print(f"   Осталось: 0 секунд")
        
        try:
            # Открываем чат с ботом @SpamBot
            print("\n📱 Открываю чат с ботом @SpamBot...")
            spam_bot_username = 'SpamBot'
            
            # Получаем сущность бота
            bot_entity = await self.client.get_entity(spam_bot_username)
            print(f"✓ Бот @SpamBot найден")
            
            # Отправляем команду /start для активации бота
            print("📤 Отправляю команду /start боту...")
            await self.client.send_message(bot_entity, '/start')
            await asyncio.sleep(3)
            
            # Получаем последнее сообщение от бота
            print("📥 Читаю ответ бота...")
            messages = await self.client.get_messages(bot_entity, limit=1)
            
            if messages and messages[0].message:
                bot_message = messages[0].message
                print(f"📄 Сообщение от бота: {bot_message[:100]}...")
                
                # Проверяем начало сообщения (может быть 'Здравствуйте' или 'Dear')
                if bot_message.startswith('Здравствуйте') or bot_message.startswith('Dear'):
                    greeting = 'Здравствуйте' if bot_message.startswith('Здравствуйте') else 'Dear'
                    print(f"✓ Сообщение начинается с '{greeting}' - нажимаю кнопку OK")
                    
                    # Ищем кнопку OK в сообщении
                    button_clicked = False
                    if hasattr(messages[0], 'reply_markup') and messages[0].reply_markup:
                        if hasattr(messages[0].reply_markup, 'rows'):
                            for row in messages[0].reply_markup.rows:
                                if hasattr(row, 'buttons'):
                                    for button in row.buttons:
                                        button_text = getattr(button, 'text', '').strip()
                                        # Ищем кнопку OK (может быть на разных языках и регистрах)
                                        button_text_upper = button_text.upper()
                                        if button_text_upper in ['OK', 'ОК', 'ОКЕЙ', 'OKAY', 'ОКЕЙ'] or button_text_upper.startswith('OK'):
                                            try:
                                                # Пробуем нажать через callback
                                                if hasattr(button, 'data') and button.data:
                                                    await self.client(GetBotCallbackAnswerRequest(
                                                        peer=bot_entity,
                                                        msg_id=messages[0].id,
                                                        data=button.data
                                                    ))
                                                    button_clicked = True
                                                    print(f"✓ Кнопка '{button_text}' нажата успешно")
                                                    await asyncio.sleep(2)
                                                    break
                                            except Exception as callback_e:
                                                # Альтернативный способ - отправляем текст кнопки
                                                try:
                                                    await self.client.send_message(bot_entity, button_text)
                                                    button_clicked = True
                                                    print(f"✓ Кнопка '{button_text}' нажата успешно (альтернативный способ)")
                                                    await asyncio.sleep(2)
                                                    break
                                                except Exception as alt_e:
                                                    print(f"⚠ Ошибка при нажатии кнопки: {str(alt_e)}")
                                        
                                        if button_clicked:
                                            break
                                if button_clicked:
                                    break
                    
                    if button_clicked:
                        print("✓ Продолжаю рассылку...\n")
                        return 'continue'
                    else:
                        print("⚠ Не найдена кнопка OK, но продолжаю рассылку...\n")
                        return 'continue'
                
                elif bot_message.startswith('Ваш аккаунт') or bot_message.startswith('Good news'):
                    message_type = 'Ваш аккаунт' if bot_message.startswith('Ваш аккаунт') else 'Good news'
                    print("\n" + "="*60)
                    print("⚠ АККАУНТ ЗАБЛОКИРОВАН")
                    print("="*60)
                    print(f"Бот Telegram сообщил, что аккаунт заблокирован (сообщение начинается с '{message_type}').")
                    print("Рассылка завершается.")
                    print("="*60)
                    return 'account_free'
                else:
                    print(f"⚠ Неизвестный формат сообщения от бота. Продолжаю рассылку...\n")
                    return 'continue'
            else:
                print("⚠ Не удалось получить сообщение от бота. Продолжаю рассылку...\n")
                return 'continue'
                
        except Exception as e:
            print(f"\n⚠ Ошибка при работе с ботом @SpamBot: {str(e)}")
            print("✓ Продолжаю рассылку...\n")
            return 'continue'
    
    async def send_message_to_user(self, username, message):
        """Отправка сообщения конкретному пользователю
        Возвращает: True - успешно, False - ошибка, 'not_exists' - аккаунт не существует, 
                   'is_channel' - это канал/чат, 'requires_stars' - требуется оплата через Telegram Stars,
                   'temp_restriction' - временное ограничение, 'account_free' - аккаунт свободен от ограничений,
                   'flood_limit' - превышен лимит сообщений для этого пользователя
        """
        # Сначала проверяем, не является ли это каналом/чатом
        is_user = await self.check_if_user(username)
        if is_user is False:
            print(f"⚠ {username} является каналом или чатом, а не пользователем - пропускаю")
            return 'is_channel'
        
        try:
            # Показываем эффект печатания
            try:
                await self.client(SetTypingRequest(
                    peer=username,
                    action=SendMessageTypingAction()
                ))
                # Ждем немного, чтобы эффект был заметен
                await asyncio.sleep(TYPING_DURATION)
            except Exception:
                # Игнорируем ошибки при показе эффекта печатания
                pass
            
            # Отправляем сообщение с параметрами, чтобы оно не удалялось автоматически
            sent_message = await self.client.send_message(
                username, 
                message,
                # Параметры для предотвращения автоматического удаления
                silent=False,  # Не отправлять как тихое сообщение
                background=False,  # Не отправлять в фоновом режиме
                clear_draft=False  # Не очищать черновик
            )
            print(f"✓ Сообщение отправлено: {username} (ID: {sent_message.id})")
            return True
        except FloodWaitError as e:
            # Если FloodWait больше или равен 3 минутам, возможно это то самое ограничение
            if e.seconds >= 180:
                print(f"⚠ Обнаружено временное ограничение Telegram ({e.seconds} секунд)")
                restriction_result = await self.handle_temporary_restriction()
                # Если аккаунт свободен от ограничений, завершаем работу
                if restriction_result == 'account_free':
                    return 'account_free'
                # Пытаемся отправить снова после ожидания
                try:
                    sent_message = await self.client.send_message(
                        username, 
                        message,
                        silent=False,
                        background=False,
                        clear_draft=False
                    )
                    print(f"✓ Сообщение отправлено: {username} (ID: {sent_message.id})")
                    return True
                except Exception as retry_e:
                    print(f"✗ Не удалось отправить после ожидания: {str(retry_e)}")
                    return False
            else:
                print(f"⚠ Ожидание {e.seconds} секунд из-за ограничения Telegram...")
                await asyncio.sleep(e.seconds)
                return await self.send_message_to_user(username, message)
        except (UsernameNotOccupiedError, UsernameInvalidError, InputUserDeactivatedError) as e:
            print(f"⚠ Аккаунт {username} не существует или был удален - пропускаю")
            return 'not_exists'
        except ChatWriteForbiddenError:
            print(f"⚠ {username} является каналом или чатом, куда нельзя отправлять сообщения - пропускаю")
            return 'is_channel'
        except UserPrivacyRestrictedError:
            print(f"✗ Не удалось отправить {username}: пользователь ограничил получение сообщений")
            return False
        except PeerFloodError:
            print(f"⚠ Превышен лимит сообщений для {username}")
            print(f"⚠ Обрабатываю ограничение через @SpamBot...")
            # Вызываем обработку временного ограничения через SpamBot
            restriction_result = await self.handle_temporary_restriction()
            # Если аккаунт свободен от ограничений, завершаем работу
            if restriction_result == 'account_free':
                return 'account_free'
            # После обработки пробуем отправить сообщение снова
            try:
                sent_message = await self.client.send_message(
                    username, 
                    message,
                    silent=False,
                    background=False,
                    clear_draft=False
                )
                print(f"✓ Сообщение отправлено: {username} (ID: {sent_message.id})")
                return True
            except Exception as retry_e:
                print(f"⚠ Не удалось отправить после обработки ограничения: {str(retry_e)}")
                return 'flood_limit'
        except Exception as e:
            # Проверяем, не является ли ошибка связанной с временным ограничением
            error_msg = str(e).lower()
            error_type = type(e).__name__.lower()
            
            # Проверяем на признаки временного ограничения, требующего ручного подтверждения
            restriction_keywords = [
                'temporary restriction', 'temp restriction', 'wait', 
                'flood', 'too many', 'slow mode', 'rate limit',
                'please wait', 'подождите', 'ограничение', 'restriction',
                'verify', 'verification', 'confirm', 'подтверждение'
            ]
            
            # Проверяем, есть ли в сообщении об ошибке указание на необходимость ручного подтверждения
            if any(keyword in error_msg for keyword in restriction_keywords) or 'flood' in error_type:
                # Проверяем, не является ли это обычным FloodWait (обработан выше)
                # Если это другая ошибка с похожими ключевыми словами, обрабатываем как временное ограничение
                print(f"⚠ Обнаружено временное ограничение Telegram")
                restriction_result = await self.handle_temporary_restriction()
                # Если аккаунт свободен от ограничений, завершаем работу
                if restriction_result == 'account_free':
                    return 'account_free'
                # Пытаемся отправить снова после ожидания
                try:
                    sent_message = await self.client.send_message(
                        username, 
                        message,
                        silent=False,
                        background=False,
                        clear_draft=False
                    )
                    print(f"✓ Сообщение отправлено: {username} (ID: {sent_message.id})")
                    return True
                except Exception as retry_e:
                    print(f"✗ Не удалось отправить после ожидания: {str(retry_e)}")
                    return False
            
            # Проверяем, не является ли ошибка связанной с Telegram Stars (требуется оплата)
            stars_keywords = [
                'stars', 'star', 'payment required', 'payment', 'pay', 
                'premium', 'monetization', 'monetize', 'paid message',
                'requires payment', 'нужна оплата', 'звезды', 'звезд'
            ]
            if any(keyword in error_msg for keyword in stars_keywords) or 'payment' in error_type:
                print(f"⚠ {username} требует оплату через Telegram Stars - пропускаю")
                return 'requires_stars'
            
            # Проверяем, не является ли ошибка связанной с несуществующим аккаунтом
            if any(keyword in error_msg for keyword in ['not found', 'does not exist', 'invalid', 'deactivated', 'username not occupied']):
                print(f"⚠ Аккаунт {username} не существует или недоступен - пропускаю")
                return 'not_exists'
            # Проверяем, не является ли ошибка связанной с каналом/чатом
            if any(keyword in error_msg for keyword in ['chat', 'channel', 'write forbidden', 'can\'t write']):
                print(f"⚠ {username} является каналом или чатом - пропускаю")
                return 'is_channel'
            print(f"✗ Ошибка при отправке {username}: {str(e)}")
            return False
    
    def check_stop_flag(self):
        """Проверка флага остановки рассылки"""
        stop_flag_file = 'stop_sending.txt'
        if os.path.exists(stop_flag_file):
            return True
        return False
    
    async def send_bulk_messages(self, users_list, messages_list, users_file=None):
        """Массовая рассылка сообщений
        messages_list - список сообщений для отправки (по порядку)
        users_file - путь к файлу с пользователями (для автоматического удаления после рассылки)
        """
        # Проверяем, что клиент создан и подключен
        if not self.client:
            await self.connect()
        elif not self.client.is_connected():
            # Переподключаемся, если соединение потеряно
            await self.client.connect()
            if not await self.client.is_user_authorized():
                await self.connect()
            
        total_users = len(users_list)
        total_messages = total_users * MESSAGES_PER_USER
        successful_messages = 0
        failed_messages = 0
        successful_users = 0
        failed_users = 0
        not_existing_accounts = 0
        channels_skipped = 0
        stars_required = 0
        flood_limited = 0  # Количество пользователей с превышенным лимитом
        successful_usernames = []  # Список успешно обработанных пользователей
        flood_limited_usernames = []  # Список пользователей с превышенным лимитом (для удаления из файла)
        
        print(f"\nНачинаю рассылку...")
        print(f"Пользователей: {total_users}")
        print(f"Сообщений на пользователя: {MESSAGES_PER_USER}")
        print(f"Всего сообщений: {total_messages}")
        print(f"Задержка между сообщениями для одного пользователя: {DELAY_BETWEEN_MESSAGES} сек")
        print(f"Задержка между пользователями: случайная от {DELAY_BETWEEN_USERS_MIN} до {DELAY_BETWEEN_USERS_MAX} сек")
        print(f"Пауза после каждых {DELAY_AFTER_EVERY_N_USERS} пользователей: {DELAY_AFTER_N_USERS} сек")
        print(f"\n💡 Для остановки рассылки:")
        print(f"   - Нажмите Ctrl+C в этом окне")
        print(f"   - Или создайте файл 'stop_sending.txt' в папке со скриптом\n")
        
        for i, username in enumerate(users_list, 1):
            # Убираем @ если есть
            username = username.strip().lstrip('@')
            
            print(f"\n[{i}/{total_users}] Обработка пользователя: {username}")
            
            user_success = True
            account_not_exists = False
            is_channel = False
            requires_stars = False
            flood_limited_user = False
            
            # Отправка нескольких сообщений одному пользователю
            for msg_num in range(1, MESSAGES_PER_USER + 1):
                # Проверяем флаг остановки перед каждым сообщением
                if self.check_stop_flag():
                    print(f"\n{'='*50}")
                    print(f"⚠ РАССЫЛКА ОСТАНОВЛЕНА ПОЛЬЗОВАТЕЛЕМ")
                    print(f"{'='*50}")
                    print(f"Обнаружен файл stop_sending.txt - рассылка прервана")
                    print(f"Обработано пользователей до остановки: {i-1}/{total_users}")
                    print(f"Текущий пользователь: {username} (сообщение {msg_num}/{MESSAGES_PER_USER})")
                    print(f"Успешно отправлено сообщений: {successful_messages}")
                    print(f"{'='*50}")
                    # Удаляем пользователя из файла перед остановкой
                    if users_file:
                        remove_user_from_file(users_file, username)
                    # Удаляем флаг остановки
                    try:
                        os.remove('stop_sending.txt')
                        print(f"✓ Файл stop_sending.txt удален")
                    except:
                        pass
                    return
                
                print(f"  → Сообщение {msg_num}/{MESSAGES_PER_USER} для {username}")
                
                # Выбираем сообщение по номеру (msg_num - 1, так как индексация с 0)
                message_index = (msg_num - 1) % len(messages_list)
                message_to_send = messages_list[message_index]
                
                result = await self.send_message_to_user(username, message_to_send)
                
                if result == True:
                    successful_messages += 1
                elif result == 'account_free':
                    # Аккаунт свободен от ограничений - завершаем рассылку
                    print(f"\n{'='*50}")
                    print(f"Рассылка прервана: аккаунт свободен от ограничений")
                    print(f"Обработано пользователей до прерывания: {i-1}/{total_users}")
                    print(f"Успешно отправлено сообщений: {successful_messages}")
                    print(f"{'='*50}")
                    
                    # Пользователи уже удаляются сразу после обработки, поэтому здесь только статистика
                    if users_file:
                        print(f"\n📊 Статистика удаления пользователей из файла {users_file}:")
                        print(f"   - Успешно обработано и удалено: {len(successful_usernames)}")
                        if flood_limited_usernames:
                            print(f"   - С превышенным лимитом и удалено: {len(flood_limited_usernames)}")
                        print(f"   - Все пользователи удалены сразу после обработки")
                    
                    return
                elif result == 'not_exists':
                    # Аккаунт не существует - пропускаем остальные сообщения для этого пользователя
                    failed_messages += 1
                    user_success = False
                    account_not_exists = True
                    not_existing_accounts += 1
                    print(f"  ⚠ Пропускаю остальные сообщения для {username} (аккаунт не существует)")
                    break
                elif result == 'is_channel':
                    # Это канал/чат - пропускаем остальные сообщения для этого пользователя
                    failed_messages += 1
                    user_success = False
                    is_channel = True
                    channels_skipped += 1
                    print(f"  ⚠ Пропускаю остальные сообщения для {username} (это канал/чат)")
                    break
                elif result == 'requires_stars':
                    # Требуется оплата через Telegram Stars - пропускаем остальные сообщения для этого пользователя
                    failed_messages += 1
                    user_success = False
                    requires_stars = True
                    stars_required += 1
                    print(f"  ⚠ Пропускаю остальные сообщения для {username} (требуется оплата через Telegram Stars)")
                    break
                elif result == 'flood_limit':
                    # Превышен лимит сообщений для этого пользователя - пропускаем остальные сообщения
                    failed_messages += 1
                    user_success = False
                    flood_limited_user = True
                    flood_limited += 1
                    flood_limited_usernames.append(username)
                    print(f"  ⚠ Пропускаю остальные сообщения для {username} (превышен лимит сообщений)")
                    break
                else:
                    failed_messages += 1
                    user_success = False
                
                # Задержка между сообщениями для одного пользователя (кроме последнего сообщения)
                if msg_num < MESSAGES_PER_USER and not account_not_exists and not is_channel and not requires_stars and not flood_limited_user:
                    # Проверяем флаг остановки перед задержкой
                    if self.check_stop_flag():
                        print(f"\n{'='*50}")
                        print(f"⚠ РАССЫЛКА ОСТАНОВЛЕНА ПОЛЬЗОВАТЕЛЕМ")
                        print(f"{'='*50}")
                        print(f"Обнаружен файл stop_sending.txt - рассылка прервана")
                        print(f"Обработано пользователей до остановки: {i-1}/{total_users}")
                        print(f"Текущий пользователь: {username} (сообщение {msg_num}/{MESSAGES_PER_USER})")
                        print(f"Успешно отправлено сообщений: {successful_messages}")
                        print(f"{'='*50}")
                        # Удаляем пользователя из файла перед остановкой
                        if users_file:
                            remove_user_from_file(users_file, username)
                        # Удаляем флаг остановки
                        try:
                            os.remove('stop_sending.txt')
                            print(f"✓ Файл stop_sending.txt удален")
                        except:
                            pass
                        return
                    
                    await asyncio.sleep(DELAY_BETWEEN_MESSAGES)
            
            # Удаляем пользователя из файла сразу после обработки (независимо от результата)
            if users_file:
                if remove_user_from_file(users_file, username):
                    if user_success:
                        print(f"  ✓ Пользователь {username} удален из файла (успешно обработан)")
                    else:
                        print(f"  ✓ Пользователь {username} удален из файла (пропущен)")
                else:
                    print(f"  ⚠ Не удалось удалить пользователя {username} из файла")
            
            if user_success:
                successful_users += 1
                # Сохраняем username успешно обработанного пользователя
                successful_usernames.append(username)
            else:
                failed_users += 1
            
            # Задержка между пользователями (кроме последнего)
            if i < total_users:
                # Проверяем флаг остановки перед задержкой
                if self.check_stop_flag():
                    print(f"\n{'='*50}")
                    print(f"⚠ РАССЫЛКА ОСТАНОВЛЕНА ПОЛЬЗОВАТЕЛЕМ")
                    print(f"{'='*50}")
                    print(f"Обнаружен файл stop_sending.txt - рассылка прервана")
                    print(f"Обработано пользователей до остановки: {i}/{total_users}")
                    print(f"Успешно отправлено сообщений: {successful_messages}")
                    print(f"{'='*50}")
                    # Удаляем флаг остановки
                    try:
                        os.remove('stop_sending.txt')
                        print(f"✓ Файл stop_sending.txt удален")
                    except:
                        pass
                    return
                
                # Случайная задержка между пользователями от 10 до 45 секунд
                delay = random.randint(DELAY_BETWEEN_USERS_MIN, DELAY_BETWEEN_USERS_MAX)
                print(f"  ⏳ Задержка {delay} секунд перед следующим пользователем...")
                await asyncio.sleep(delay)
                
                # Пауза после каждых N пользователей
                if i % DELAY_AFTER_EVERY_N_USERS == 0:
                    # Проверяем флаг остановки перед паузой
                    if self.check_stop_flag():
                        print(f"\n{'='*50}")
                        print(f"⚠ РАССЫЛКА ОСТАНОВЛЕНА ПОЛЬЗОВАТЕЛЕМ")
                        print(f"{'='*50}")
                        print(f"Обнаружен файл stop_sending.txt - рассылка прервана")
                        print(f"Обработано пользователей до остановки: {i}/{total_users}")
                        print(f"Успешно отправлено сообщений: {successful_messages}")
                        print(f"{'='*50}")
                        # Удаляем флаг остановки
                        try:
                            os.remove('stop_sending.txt')
                            print(f"✓ Файл stop_sending.txt удален")
                        except:
                            pass
                        return
                    
                    print(f"\n⏸ Пауза {DELAY_AFTER_N_USERS} секунд после {i} пользователей...")
                    await asyncio.sleep(DELAY_AFTER_N_USERS)
        
        print(f"\n{'='*50}")
        print(f"Рассылка завершена!")
        print(f"Успешно обработано пользователей: {successful_users}/{total_users}")
        print(f"Ошибок при обработке пользователей: {failed_users}")
        if not_existing_accounts > 0:
            print(f"Несуществующих аккаунтов: {not_existing_accounts}")
        if channels_skipped > 0:
            print(f"Пропущено каналов/чатов: {channels_skipped}")
        if stars_required > 0:
            print(f"Требуют оплату через Telegram Stars: {stars_required}")
        if flood_limited > 0:
            print(f"Пользователей с превышенным лимитом: {flood_limited}")
        print(f"Успешно отправлено сообщений: {successful_messages}/{total_messages}")
        print(f"Ошибок при отправке сообщений: {failed_messages}")
        print(f"{'='*50}")
        
        # Пользователи уже удаляются сразу после обработки, поэтому здесь только статистика
        if users_file:
            print(f"\n📊 Статистика удаления пользователей из файла {users_file}:")
            print(f"   - Успешно обработано и удалено: {len(successful_usernames)}")
            if flood_limited_usernames:
                print(f"   - С превышенным лимитом и удалено: {len(flood_limited_usernames)}")
            print(f"   - Все пользователи удалены сразу после обработки")
        
    async def disconnect(self):
        """Отключение от Telegram"""
        if self.client:
            await self.client.disconnect()
            print(f"✓ Отключено от Telegram (аккаунт: {self.account_name})")


def parse_proxy(proxy_string):
    """Парсинг строки прокси в формат для Telethon
    Поддерживаемые форматы:
    - socks5://user:pass@host:port
    - http://user:pass@host:port
    - socks5://host:port
    - http://host:port
    """
    if not proxy_string or not proxy_string.strip():
        return None
    
    proxy_string = proxy_string.strip()
    
    try:
        # Парсим URL прокси
        if proxy_string.startswith('socks5://'):
            proxy_string = proxy_string.replace('socks5://', '')
            proxy_type = 'socks5'
        elif proxy_string.startswith('http://'):
            proxy_string = proxy_string.replace('http://', '')
            proxy_type = 'http'
        elif proxy_string.startswith('https://'):
            proxy_string = proxy_string.replace('https://', '')
            proxy_type = 'http'  # HTTPS прокси обрабатываем как HTTP
        else:
            # Если формат не указан, пробуем определить по порту или используем SOCKS5 по умолчанию
            proxy_type = 'socks5'
        
        # Проверяем наличие авторизации
        if '@' in proxy_string:
            auth_part, host_port = proxy_string.rsplit('@', 1)
            if ':' in auth_part:
                username, password = auth_part.split(':', 1)
            else:
                username, password = auth_part, None
        else:
            username, password = None, None
            host_port = proxy_string
        
        # Парсим host и port
        if ':' in host_port:
            host, port = host_port.rsplit(':', 1)
            port = int(port)
        else:
            host = host_port
            port = 1080 if proxy_type == 'socks5' else 8080  # Порты по умолчанию
        
        # Возвращаем кортеж для Telethon
        if username and password:
            return (proxy_type, host, port, username, password)
        else:
            return (proxy_type, host, port)
    except Exception as e:
        print(f"⚠ Ошибка при парсинге прокси '{proxy_string}': {str(e)}")
        return None


def load_accounts():
    """Загрузка аккаунтов из переменных окружения"""
    accounts = []
    
    # Сначала проверяем новый формат (несколько аккаунтов)
    # Формат: TELEGRAM_ACCOUNT_1_API_ID, TELEGRAM_ACCOUNT_1_API_HASH, TELEGRAM_ACCOUNT_1_PHONE
    # Проверяем до 100 аккаунтов, чтобы найти все, даже если есть пропуски
    new_format_found = False
    max_accounts = 100  # Максимальное количество аккаунтов для проверки
    empty_count = 0  # Счетчик пустых аккаунтов подряд
    max_empty = 10  # Увеличено до 10 пустых подряд перед остановкой (для большей надежности)
    
    print(f"\n🔍 Поиск аккаунтов в .env файле...")
    print(f"   Проверяю до {max_accounts} аккаунтов...")
    print(f"   Остановка после {max_empty} пустых аккаунтов подряд\n")
    
    for account_num in range(1, max_accounts + 1):
        api_id = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_API_ID', '').strip()
        api_hash = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_API_HASH', '').strip()
        phone = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_PHONE', '').strip()
        name = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_NAME', f'Account_{account_num}').strip()
        
        # Файл со списком пользователей для этого аккаунта
        users_file_env = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_USERS_FILE', '').strip()
        if users_file_env:
            users_file = users_file_env
        else:
            users_file = f'users{account_num}.txt'
        
        # Детальная проверка всех полей
        missing_fields = []
        if not api_id:
            missing_fields.append('API_ID')
        if not api_hash:
            missing_fields.append('API_HASH')
        if not phone:
            missing_fields.append('PHONE')
        
        # Проверяем, есть ли все необходимые данные для аккаунта
        if api_id and api_hash and phone:
            new_format_found = True
            empty_count = 0  # Сбрасываем счетчик пустых
            # Загружаем прокси для этого аккаунта (опционально)
            proxy_string = os.getenv(f'TELEGRAM_ACCOUNT_{account_num}_PROXY', '').strip()
            proxy = parse_proxy(proxy_string) if proxy_string else None
            
            proxy_info = f" - прокси: {'✓' if proxy else '✗'}"
            print(f"   ✓ Аккаунт {account_num}: {name} ({phone}) - файл: {users_file}{proxy_info}")
            accounts.append({
                'api_id': api_id,
                'api_hash': api_hash,
                'phone': phone,
                'name': name,
                'users_file': users_file,
                'proxy': proxy
            })
        else:
            # Проверяем, есть ли хотя бы одно поле заполнено (частично заполненный аккаунт)
            has_partial_data = api_id or api_hash or phone
            if has_partial_data:
                # Если есть частичные данные, выводим предупреждение
                print(f"   ⚠ Аккаунт {account_num}: неполные данные - отсутствует: {', '.join(missing_fields)}")
                empty_count = 0  # Не считаем как пустой, если есть хотя бы часть данных
            else:
                # Если аккаунт полностью пустой, увеличиваем счетчик пустых
                empty_count += 1
                # Если нашли несколько аккаунтов и потом много пустых подряд, останавливаемся
                if new_format_found and empty_count >= max_empty:
                    print(f"\n   ⏹ Остановка поиска: найдено {len(accounts)} аккаунтов, затем {max_empty} пустых подряд")
                    break
    
    # Если новый формат не найден, проверяем старый формат (один аккаунт)
    if not new_format_found and API_ID and API_HASH and PHONE_NUMBER:
        users_file = os.getenv('TELEGRAM_USERS_FILE', 'users.txt')
        # Загружаем прокси для старого формата (опционально)
        proxy_string = os.getenv('TELEGRAM_PROXY', '').strip()
        proxy = parse_proxy(proxy_string) if proxy_string else None
        accounts.append({
            'api_id': API_ID,
            'api_hash': API_HASH,
            'phone': PHONE_NUMBER,
            'name': PHONE_NUMBER,
            'users_file': users_file,
            'proxy': proxy
        })
    
    return accounts


def load_users_from_file(filename):
    """Загрузка списка пользователей из файла"""
    if not os.path.exists(filename):
        return None
    
    with open(filename, 'r', encoding='utf-8') as f:
        users = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]
    
    return users if users else None


def remove_user_from_file(filename, username):
    """Удаление одного пользователя из файла сразу после обработки"""
    if not os.path.exists(filename):
        return False
    
    # Нормализуем username для удаления (убираем @ и пробелы)
    username_normalized = username.strip().lstrip('@').lower()
    
    # Читаем все строки из файла
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Фильтруем строки: оставляем только те, которые не нужно удалять
    remaining_lines = []
    removed = False
    
    for line in lines:
        line_stripped = line.strip()
        # Сохраняем комментарии и пустые строки
        if not line_stripped or line_stripped.startswith('#'):
            remaining_lines.append(line)
        else:
            # Нормализуем username для сравнения
            line_username_normalized = line_stripped.lstrip('@').lower()
            if line_username_normalized != username_normalized:
                remaining_lines.append(line)
            else:
                removed = True
    
    # Записываем обновленный список обратно в файл
    if removed:
        with open(filename, 'w', encoding='utf-8') as f:
            f.writelines(remaining_lines)
    
    return removed


def remove_users_from_file(filename, users_to_remove):
    """Удаление нескольких пользователей из файла после успешной рассылки"""
    if not os.path.exists(filename):
        return False
    
    # Нормализуем список пользователей для удаления (убираем @ и пробелы)
    users_to_remove_normalized = {user.strip().lstrip('@').lower() for user in users_to_remove}
    
    # Читаем все строки из файла
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Фильтруем строки: оставляем только те, которые не нужно удалять
    remaining_lines = []
    removed_count = 0
    
    for line in lines:
        line_stripped = line.strip()
        # Сохраняем комментарии и пустые строки
        if not line_stripped or line_stripped.startswith('#'):
            remaining_lines.append(line)
        else:
            # Нормализуем username для сравнения
            username_normalized = line_stripped.lstrip('@').lower()
            if username_normalized not in users_to_remove_normalized:
                remaining_lines.append(line)
            else:
                removed_count += 1
    
    # Записываем обновленный список обратно в файл
    with open(filename, 'w', encoding='utf-8') as f:
        f.writelines(remaining_lines)
    
    return removed_count > 0


async def main():
    """Основная функция"""
    print("="*50)
    print("Telegram Message Sender")
    print("="*50)
    
    # Загрузка аккаунтов
    accounts = load_accounts()
    
    if not accounts:
        print("\n⚠ ОШИБКА: Необходимо указать хотя бы один аккаунт")
        print("\nСпособы настройки:")
        print("1. Один аккаунт (старый формат):")
        print("   TELEGRAM_API_ID=ваш_api_id")
        print("   TELEGRAM_API_HASH=ваш_api_hash")
        print("   TELEGRAM_PHONE=+1234567890")
        print("\n2. Несколько аккаунтов (новый формат):")
        print("   TELEGRAM_ACCOUNT_1_API_ID=api_id_1")
        print("   TELEGRAM_ACCOUNT_1_API_HASH=api_hash_1")
        print("   TELEGRAM_ACCOUNT_1_PHONE=+1234567890")
        print("   TELEGRAM_ACCOUNT_1_NAME=Account1 (опционально)")
        print("   TELEGRAM_ACCOUNT_2_API_ID=api_id_2")
        print("   TELEGRAM_ACCOUNT_2_API_HASH=api_hash_2")
        print("   TELEGRAM_ACCOUNT_2_PHONE=+0987654321")
        print("   TELEGRAM_ACCOUNT_2_NAME=Account2 (опционально)")
        print("\nКак получить API_ID и API_HASH:")
        print("1. Перейдите на https://my.telegram.org/apps")
        print("2. Войдите в свой аккаунт")
        print("3. Создайте приложение и получите API_ID и API_HASH")
        return
    
    print(f"\n{'='*60}")
    print(f"📋 ЗАГРУЗКА АККАУНТОВ ИЗ .ENV")
    print(f"{'='*60}")
    print(f"✓ Загружено аккаунтов из .env: {len(accounts)}")
    if len(accounts) == 0:
        print(f"⚠ ВНИМАНИЕ: Не найдено ни одного аккаунта в .env файле!")
        print(f"   Проверьте, что переменные окружения указаны правильно.")
    for i, acc in enumerate(accounts, 1):
        print(f"\n   Аккаунт {i}: {acc['name']} ({acc['phone']})")
        print(f"      Файл пользователей: {acc['users_file']}")
        # Проверяем, существует ли файл
        if os.path.exists(acc['users_file']):
            print(f"      ✓ Файл существует")
        else:
            print(f"      ⚠ Файл НЕ существует!")
    
    # Загрузка списков пользователей для каждого аккаунта
    accounts_with_users = []
    print(f"\n📋 Загрузка пользователей для каждого аккаунта...")
    for acc in accounts:
        print(f"   Проверяю аккаунт {acc['name']} - файл: {acc['users_file']}")
        users = load_users_from_file(acc['users_file'])
        if users is None:
            # Если файл не существует, создаем пример
            print(f"\n⚠ Файл {acc['users_file']} не найден для аккаунта {acc['name']}!")
            print(f"Создаю пример файла {acc['users_file']}...")
            with open(acc['users_file'], 'w', encoding='utf-8') as f:
                f.write("# Список пользователей (по одному на строку)\n")
                f.write("# Можно использовать @username или просто username\n")
                f.write("# Строки, начинающиеся с #, игнорируются\n")
                f.write("@username1\n")
                f.write("username2\n")
            print(f"✓ Файл создан. Отредактируйте его и добавьте список пользователей.")
            return
        
        if not users:
            print(f"   ⚠ Файл {acc['users_file']} для аккаунта {acc['name']} пуст или содержит только комментарии - пропускаю")
            continue
        
        print(f"   ✓ Аккаунт {acc['name']}: загружено {len(users)} пользователей")
        accounts_with_users.append({
            'account': acc,
            'users': users
        })
    
    if not accounts_with_users:
        print("\n⚠ Нет аккаунтов с пользователями для рассылки!")
        return
    
    # Загрузка сообщений
    message1_file = 'message1.txt'
    message2_file = 'message2.txt'
    
    messages = []
    
    # Проверка и загрузка первого сообщения
    if not os.path.exists(message1_file):
        print(f"\n⚠ Файл {message1_file} не найден!")
        print(f"Создаю пример файла {message1_file}...")
        with open(message1_file, 'w', encoding='utf-8') as f:
            f.write("Первое сообщение")
        print(f"✓ Файл создан. Отредактируйте его и добавьте текст первого сообщения.")
        return
    
    # Проверка и загрузка второго сообщения
    if not os.path.exists(message2_file):
        print(f"\n⚠ Файл {message2_file} не найден!")
        print(f"Создаю пример файла {message2_file}...")
        with open(message2_file, 'w', encoding='utf-8') as f:
            f.write("Второе сообщение")
        print(f"✓ Файл создан. Отредактируйте его и добавьте текст второго сообщения.")
        return
    
    # Показываем статистику по пользователям для каждого аккаунта
    total_users = sum(len(acc['users']) for acc in accounts_with_users)
    print(f"\n✓ Всего пользователей для рассылки: {total_users}")
    for acc_data in accounts_with_users:
        print(f"   {acc_data['account']['name']}: {len(acc_data['users'])} пользователей")
    
    # Чтение сообщений
    with open(message1_file, 'r', encoding='utf-8') as f:
        message1 = f.read().strip()
    
    with open(message2_file, 'r', encoding='utf-8') as f:
        message2 = f.read().strip()
    
    if not message1:
        print(f"\n⚠ Файл {message1_file} пуст!")
        return
    
    if not message2:
        print(f"\n⚠ Файл {message2_file} пуст!")
        return
    
    messages = [message1, message2]
    
    print(f"\nКоличество сообщений: {len(messages)}")
    print(f"\nПредварительный просмотр сообщений:")
    print("-" * 50)
    for i, msg in enumerate(messages, 1):
        print(f"Сообщение {i}:")
        print(msg[:200] + ("..." if len(msg) > 200 else ""))
        print()
    print("-" * 50)
    
    # Инициализация и параллельное подключение всех аккаунтов
    print(f"\n{'='*60}")
    print(f"Подключение к аккаунтам (параллельно)...")
    print(f"{'='*60}")
    print(f"Количество аккаунтов для подключения: {len(accounts_with_users)}")
    
    async def connect_account(acc_data):
        """Подключение одного аккаунта"""
        acc = acc_data['account']
        print(f"\n🔌 Подключение к аккаунту: {acc['name']} ({acc['phone']})")
        proxy = acc.get('proxy', None)
        sender = TelegramSender(acc['api_id'], acc['api_hash'], acc['phone'], acc['name'], proxy=proxy)
        
        try:
            await sender.connect()
            print(f"   ✓ Аккаунт {acc['name']} успешно подключен")
            return {
                'success': True,
                'sender': sender,
                'users': acc_data['users'],
                'users_file': acc_data['account']['users_file'],
                'account_name': acc['name']
            }
        except ApiIdInvalidError:
            print(f"   ✗ Пропускаю аккаунт {acc['name']} из-за неверных API_ID/API_HASH")
            return {
                'success': False,
                'account_name': acc['name'],
                'error': 'invalid_api'
            }
        except Exception as e:
            error_msg = str(e).lower()
            if 'api_id' in error_msg and 'invalid' in error_msg:
                print(f"   ✗ Пропускаю аккаунт {acc['name']} из-за неверных API_ID/API_HASH")
                return {
                    'success': False,
                    'account_name': acc['name'],
                    'error': 'invalid_api'
                }
            else:
                print(f"   ✗ Ошибка при подключении аккаунта {acc['name']}: {str(e)}")
                return {
                    'success': False,
                    'account_name': acc['name'],
                    'error': str(e)
                }
    
    # Подключаем все аккаунты параллельно
    print(f"\n🚀 Запускаю параллельное подключение всех аккаунтов...")
    connection_tasks = [connect_account(acc_data) for acc_data in accounts_with_users]
    connection_results = await asyncio.gather(*connection_tasks, return_exceptions=True)
    
    # Обрабатываем результаты подключения
    senders = []
    for result in connection_results:
        if isinstance(result, Exception):
            print(f"\n✗ Критическая ошибка при подключении: {str(result)}")
            continue
        
        if result.get('success', False):
            senders.append({
                'sender': result['sender'],
                'users': result['users'],
                'users_file': result['users_file']
            })
        else:
            account_name = result.get('account_name', 'Unknown')
            error = result.get('error', 'unknown')
            print(f"   ⚠ Аккаунт {account_name} пропущен (ошибка: {error})")
    
    if not senders:
        print(f"\n{'='*60}")
        print(f"✗ ОШИБКА: Не удалось подключиться ни к одному аккаунту!")
        print(f"{'='*60}")
        print(f"Проверьте правильность API_ID и API_HASH в файле .env")
        return
    
    print(f"\n{'='*60}")
    print(f"✓ Успешно подключено аккаунтов: {len(senders)}")
    if len(senders) < len(accounts_with_users):
        print(f"⚠ Пропущено аккаунтов: {len(accounts_with_users) - len(senders)}")
    print(f"{'='*60}")
    print(f"\n📊 Статус подключенных аккаунтов:")
    for i, sender_data in enumerate(senders):
        # Находим имя аккаунта из исходного списка
        account_name = None
        for acc_data in accounts_with_users:
            if acc_data['account']['api_id'] == sender_data['sender'].api_id:
                account_name = acc_data['account']['name']
                break
        if not account_name:
            account_name = f"Account_{i+1}"
        users_count = len(sender_data['users'])
        session_name = f'session_{account_name.replace("+", "").replace("-", "_")}.session'
        session_exists = "✓ Сессия существует" if os.path.exists(session_name) else "⚠ Новая сессия"
        print(f"   Аккаунт {i+1}: {account_name}")
        print(f"      - Пользователей: {users_count}")
        print(f"      - Сессия: {session_exists}")
    
    # Подтверждение после подключения
    print(f"\n{'='*60}")
    confirm = input("Все аккаунты подключены. Начать рассылку? (yes/no): ").strip().lower()
    if confirm not in ['yes', 'y', 'да', 'д']:
        print("Отменено пользователем. Отключаю аккаунты...")
        # Отключаем все аккаунты при отмене
        for sender_data in senders:
            await sender_data['sender'].disconnect()
        return
    
    async def process_account(sender_data):
        """Обработка рассылки для одного аккаунта"""
        sender = sender_data['sender']
        account_users = sender_data['users']
        users_file = sender_data['users_file']
        # Получаем имя аккаунта из sender
        account_name = sender.account_name
        
        if account_users:
            print(f"\n{'='*60}")
            print(f"Рассылка с аккаунта: {account_name}")
            print(f"Пользователей в этом аккаунте: {len(account_users)}")
            print(f"{'='*60}")
            await sender.send_bulk_messages(account_users, messages, users_file)
            return len(account_users)
        return 0
    
    try:
        # Запускаем рассылку для всех аккаунтов параллельно
        print(f"\n{'='*60}")
        print(f"Запуск параллельной рассылки для {len(senders)} аккаунтов")
        print(f"{'='*60}")
        
        # Создаем задачи для каждого аккаунта
        tasks = []
        for i, sender_data in enumerate(senders):
            account_name = sender_data['sender'].account_name
            users_count = len(sender_data['users'])
            print(f"   Создаю задачу для аккаунта {i+1}: {account_name} ({users_count} пользователей)")
            task = process_account(sender_data)
            tasks.append(task)
        
        print(f"\n🚀 Запускаю рассылку для {len(tasks)} аккаунтов параллельно...")
        # Запускаем все задачи параллельно
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Подсчитываем результаты
        total_processed = 0
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                account_name = senders[i]['sender'].account_name if i < len(senders) else f"Account_{i+1}"
                print(f"\n✗ Ошибка при обработке аккаунта {account_name}: {str(result)}")
                import traceback
                print(f"   Детали ошибки:")
                traceback.print_exc()
            else:
                total_processed += result
        
        # Общая статистика
        print(f"\n{'='*60}")
        print(f"ОБЩАЯ СТАТИСТИКА ПО ВСЕМ АККАУНТАМ")
        print(f"{'='*60}")
        print(f"Всего аккаунтов использовано: {len(senders)}")
        print(f"Всего пользователей обработано: {total_processed}")
        print(f"{'='*60}")
        
    except KeyboardInterrupt:
        print(f"\n\n{'='*60}")
        print("⚠ РАССЫЛКА ПРЕРВАНА ПОЛЬЗОВАТЕЛЕМ (Ctrl+C)")
        print(f"{'='*60}")
        print("Рассылка остановлена по запросу пользователя")
        print("Все обработанные пользователи уже удалены из файлов")
        print(f"{'='*60}\n")
    except Exception as e:
        print(f"\n✗ Критическая ошибка: {str(e)}")
    finally:
        # Отключаем все аккаунты
        for sender_data in senders:
            await sender_data['sender'].disconnect()


if __name__ == "__main__":
    asyncio.run(main())

