# BazaX

C2-платформа с GUI-маскировкой под премиальный инжектор для Roblox.
Сервер — FastAPI + Postgres + WebSockets. Клиент — PyQt5 + qasync + asyncio.

## Быстрый старт (локально)

```bash
docker compose up --build
```

· API: http://localhost:8000/docs
· Панель: admin / bazax
· Клиент: cd client && pip install -r requirements.txt && python main.py

Протокол агента

Агент подключается к /ws/agent?agent_key=<key>. Первый коннект без ключа — сервер выдает ключ в hello_ack и клиент сохраняет его.

Входящие задачи: {"type":"task","task_id":..,"kind":..,"payload":{..}}
Виды задач: shell, powershell, ls, cat, ps, kill, sysinfo, screenshot, exec, upload, script, steal, autostart.

Панель

WS /ws/panel?token=<JWT> — JWT из POST /api/auth/login.
События: task, broadcast, subscribe, ping.

Деплой

1. Форк → Render → New Blueprint → render.yaml.
2. Render Deploy Hook → GitHub Secrets RENDER_DEPLOY_HOOK_URL.
3. Пуш в main → авто-деплой сервера и сборка .exe.

Стейдж-файлы на Render Free эфемерны (сбрасываются при деплое). Для персистентности нужно S3/Render Disk.
