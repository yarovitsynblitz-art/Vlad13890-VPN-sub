# Vlad13890 VPN — подписка

Личный веб-кабинет в фирменной оранжевой гамме + автоматическое обновление конфигов **каждые 30 минут** с оригинального источника.

> Оранжевый дизайн относится к веб-странице. Happ показывает собственный интерфейс приложения: подписка может передать туда название, статистику и срок действия, но не изменить тему или цвет экранов.

## 🔗 Ссылки для приложений

| Назначение | Ссылка |
|---|---|
| 📱 Happ (имя профиля, трафик, срок) | `https://raw.githubusercontent.com/yarovitsynblitz-art/Vlad13890-VPN-sub/main/subscription.txt` |
| 🔗 Чистый список URI для Xray-клиентов | `https://raw.githubusercontent.com/yarovitsynblitz-art/Vlad13890-VPN-sub/main/configs/v2ray.txt` |
| ⚡ Clash / Clash Meta (Clash Verge, FlClash, Mihomo) | `https://raw.githubusercontent.com/yarovitsynblitz-art/Vlad13890-VPN-sub/main/clash.yaml` |
| 🌐 Страница подписки (GitHub Pages) | `https://yarovitsynblitz-art.github.io/Vlad13890-VPN-sub/` |

> `yarovitsynblitz-art` — ваш логин GitHub.

### Метаданные в теле подписки (Happ)

Файл `subscription.txt` — обычный текст: сверху строки с `#`, которые понимает [Happ](https://www.happ.su/main/ru/dev-docs/app-management):

```
#profile-title: Vlad13890 VPN          ← название профиля
#profile-update-interval: 1            ← автообновление, часы
#subscription-userinfo: upload=…; download=…; total=…; expire=…   ← полоска трафика и срок
#profile-web-page-url: …               ← кнопка «сайт» на страницу Vlad13890 VPN
#support-url: https://t.me/desertvpn_support_bot
vless://…
hysteria2://…
```

Метаданные пересчитываются при каждом обновлении файла с оригинала. Для клиентов, которым нужен список URI без строк с метаданными, используйте `configs/v2ray.txt`.

## ⚙️ Как это работает

```
Оригинальный сервер подписки
        │  каждые 30 минут (GitHub Actions, cron 13,43 * * * *)
        ▼
.github/workflows/update.yml
        │  1. скачивает Clash-конфиг (User-Agent Clash → YAML)
        │  2. скачивает список URI (User-Agent v2rayNG → base64)
        │  3. парсит статистику из заголовка subscription-userinfo
        ▼
subscription.txt · clash.yaml · configs/ · data/stats.json · data/servers.json
        │
        ▼
index.html (страница Vlad13890 VPN) читает data/*.json → всегда свежие данные
```

- **Конфиги** в репозитории всегда совпадают с оригиналом — Actions коммитит изменения только если что-то изменилось.
- **Статистика** (трафик, дата окончания) берётся из HTTP-заголовка `subscription-userinfo` оригинального ответа.
- Ручной запуск обновления: вкладка **Actions → Обновление подписки с оригинала → Run workflow**.

## 📁 Структура

```
├── index.html                 # оранжевый веб-кабинет Vlad13890 VPN
├── assets/hero-orbit.webp      # иллюстрация главного экрана
├── subscription.txt           # Happ-подписка с метаданными
├── clash.yaml                 # Clash/Meta конфиг
├── configs/
│   ├── v2ray.txt              # те же URI в открытом виде
│   └── clash.yaml             # копия Clash-конфига
├── data/
│   ├── stats.json             # трафик, срок действия, время обновления
│   └── servers.json           # список серверов для страницы
├── scripts/update.py          # парсер заголовков и Clash-конфига
└── .github/workflows/update.yml  # автообновление каждые 30 минут
```

## 🔐 Секрет SUB_URL

В workflow ссылка на оригинал хранится в секрете **`SUB_URL`** (не в коде!):

**Settings → Secrets and variables → Actions → New repository secret**

- Name: `SUB_URL`
- Value: ссылка подписки оригинала

Если секрет не задан — workflow завершится с ошибкой и ничего не испортит.

## 🚀 Включение GitHub Pages

**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / `/ (root)` → Save**

Через несколько минут страница будет доступна по адресу `https://yarovitsynblitz-art.github.io/Vlad13890-VPN-sub/`.

## ⚠️ Важно

- Репозиторий **публичный** — ссылки на конфиги работают без авторизации. Конфиги содержит ключи доступа: не публикуйте репозиторий, если не хотите, чтобы ссылкой пользовались другие.
- GitHub отключает cron-расписания у репозиториев без активности ~60 дней.
- Токен, которым репозиторий был создан, можно **отозвать** после завершения настройки (Settings → Developer settings → Personal access tokens).
