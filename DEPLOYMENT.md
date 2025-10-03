# Инструкция по размещению проекта на GitHub

## Шаги для создания репозитория:

1. **Перейдите на GitHub.com** и войдите в свой аккаунт

2. **Создайте новый репозиторий:**
   - Нажмите кнопку "New" или "+" → "New repository"
   - Название: `weather-app-openweather`
   - Описание: `Консольное приложение для получения погоды через OpenWeather API`
   - Выберите "Public" или "Private" по желанию
   - НЕ добавляйте README, .gitignore или лицензию (они уже есть)
   - Нажмите "Create repository"

3. **Подключите локальный репозиторий к GitHub:**
   ```bash
   git remote add origin https://github.com/ВАШ_USERNAME/weather-app-openweather.git
   git branch -M main
   git push -u origin main
   ```

## Альтернативный способ (через веб-интерфейс):

1. Создайте репозиторий на GitHub (без README)
2. Загрузите файлы через веб-интерфейс:
   - `.gitignore`
   - `README.md` 
   - `requirements.txt`
   - `weather_app.py`

## Структура проекта для сдачи:

```
weather-app-openweather/
├── .gitignore          # Исключения для Git
├── README.md           # Документация проекта
├── requirements.txt    # Зависимости Python
└── weather_app.py      # Основной модуль приложения
```

## Важно:
- Файл `.env` НЕ загружается в репозиторий (защищен .gitignore)
- Пользователи должны создать свой `.env` с API ключом
- Все инструкции есть в README.md
