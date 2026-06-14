На Windows из GitBash:

1. Создаём виртуальное окружение с Python 3.10.4
py -3.10 -m venv venv

2. Активируем его
source venv/Scripts/activate

2.1 Активация в cmd:
- переход на друной диск:
E:
- активация:
venv\Scripts\activate

3. Создаем файл requirements.txt и записываем в него:
python-telegram-bot==20.7
python-docx==1.1.0
python-dotenv==1.0.0

4. Установлтваем зависимости:
pip install -r requirements.txt

--------если не встают---------
5. добавляем в исключения в антивирь
6. запускаем cmd от имени администратора:
- Win + S
- вводим командная строка
- запускаем от админа
7. переходим в папку проекта
- E:
- cd program\.........
- активация:
venv\Scripts\activate
8. Обновляем pip:
- pip install --upgrade pip
-----------если не обновляется и жалуется на in <module> ModuleNotFoundError: No module named 'pip'----------
9. Там же в cmd от админа переустанавливаем pip:
- python -m ensurepip --upgrade
10. потом здесь же обновляем pip:
- pip install --upgrade pip
--------------------------------------------------------

4. Установлтваем зависимости:
pip install -r requirements.txt

5. Запиливаем код

6. Создаём .env.example
touch .env.example

7.Запиливаем код в .env.example

8. Создаём .env файл (скопировав из .env.example)
cp .env.example .env

9. Инициализируем Git и создаём файл .gitignore:
git init
echo ".env" >> .gitignore
echo "__pycache__/" >> .gitignore
echo "*.pyc" >> .gitignore
echo "venv/" >> .gitignore
echo "*.docx" >> .gitignore
echo ".DS_Store" >> .gitignore
echo "*.log" >> .gitignore

или на прямую записать в .gitignore

.env
__pycache__/
*.pyc
venv/
*.docx
.DS_Store
*.log

9. Делаем бота в Telegram с помощью BotFather
- Открываем Telegram и находим @BotFather
- Отправляем команду /newbot
- Придумываем имя боту (например, Vacation Request Bot)
- Придумываем username, заканчивающийся на bot (например, pon_vacation_bot)
- Сохраните полученный токен в .env

10. Получаем пароль почты Yandex
- Заходим в настройки Яндекс.Почты → «Все настройки» (в низу слева) → «Почтовые программы»
- Включаем «Доступ по протоколу IMAP»
- Нажимаем «Создать пароль приложения» (выберите приложение «Почта», устройство «Другой»)
- Сохраняем сгенерированный пароль в .env

11. Фиксируем состояние проекта
- переходим в папку которую хотим контролировать
- git add .
- git commit -m “текст коммита”

12.
- Cоздаем на GitHub репозиторий

13. Осуществляем слияние локальной и удалённой репы
- git remote add origin git@github.com:parlamentyor/<ИМЯ_РЕПЫ>.git — связываем локальный и серверные репозитории
- git remote -v – проверить что ветки связались
- git push -u origin master — отправить изменения на удалённый репозиторий

