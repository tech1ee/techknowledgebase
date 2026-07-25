---
title: "HTTPS на практике: конфигурация сервера, HSTS, certificate pinning"
created: 2025-12-22
modified: 2026-07-25
type: guide
status: published
confidence: high
tags:
  - topic/security
  - tls
  - "https"
  - certificates
  - type/guide
  - level/intermediate
related:
  - "[[security-overview]]"
  - "[[security-cryptography-fundamentals]]"
  - "[[cloud-networking-security]]"
prerequisites:
  - "[[network-dns-tls]]"
  - "[[security-cryptography-fundamentals]]"
reading_time: 5
difficulty: 5
---

# HTTPS на практике: конфигурация сервера, HSTS, certificate pinning

> Прикладной слой поверх [[network-dns-tls]]. Там — как устроены TLS-handshake, X.509, цепочка доверия, DNSSEC, OCSP. Здесь — что с этим делать: как настроить сервер, какие заголовки выставить и как защитить мобильное приложение от скомпрометированного CA.

**Теория живёт в [[network-dns-tls]]** — Diffie-Hellman и forward secrecy, TLS 1.2 vs 1.3 handshake, X.509 и chain of trust, DoH/DoT, Certificate Transparency, CAA, OCSP stapling, 0-RTT replay. Эта заметка на них опирается и не повторяет.

---

## TL;DR

- **TLS 1.3** — используй его (TLS 1.2 минимум)
- **Let's Encrypt** — бесплатные сертификаты, auto-renewal через certbot
- **HSTS + preload** — принудительный HTTPS, закрывает проблему первого визита
- **Certificate Pinning** — защита от скомпрометированного CA, только для mobile/desktop
- **Никогда:** TLS 1.0/1.1, самоподписанные сертификаты в production, pin по leaf без backup

---

## Терминология

| Термин | Значение |
|--------|----------|
| **HSTS** | HTTP Strict Transport Security — заголовок «только HTTPS» |
| **Preload** | hardcoded-список HSTS-доменов в браузерах |
| **Pinning** | привязка клиента к конкретному сертификату/public key |
| **Backup pin** | второй закреплённый ключ на случай ротации |
| **Mixed content** | HTTPS-страница, тянущая ресурсы по HTTP |

---

## Выпуск сертификата: Let's Encrypt

```bash
# Certbot — автоматическое получение и обновление
sudo apt install certbot python3-certbot-nginx

# Получить сертификат
sudo certbot --nginx -d example.com -d www.example.com

# Автоматическое обновление (cron/systemd timer)
sudo certbot renew --dry-run

# Сертификаты в /etc/letsencrypt/live/example.com/
# - fullchain.pem (cert + intermediate)  ← отдавать нужно именно его
# - privkey.pem (private key)
```

Типичная ошибка — отдать `cert.pem` вместо `fullchain.pem`: десктопные браузеры часто кэшируют intermediate и не заметят обрыва цепочки, а мобильные клиенты сломаются. Разбор механики — в [[network-dns-tls]], раздел про цепочку доверия.

---

## Конфигурация Nginx

```nginx
server {
    listen 443 ssl;
    http2 on;
    server_name example.com;

    # Сертификаты
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

    # TLS версии (только 1.2 и 1.3)
    ssl_protocols TLSv1.2 TLSv1.3;

    # Cipher suites (TLS 1.3 фиксирует свой набор сам)
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
    ssl_prefer_server_ciphers off;

    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # OCSP Stapling (механика — в network-dns-tls)
    ssl_stapling on;
    ssl_stapling_verify on;
    resolver 8.8.8.8 8.8.4.4 valid=300s;
}

# Redirect HTTP → HTTPS
server {
    listen 80;
    server_name example.com;
    return 301 https://$server_name$request_uri;
}
```

Генератор конфигов под конкретную версию nginx/OpenSSL — [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/); руками cipher-строки лучше не собирать.

---

## Security Headers

```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self'" always;
add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
```

`X-XSS-Protection` намеренно отсутствует: встроенные XSS-фильтры удалены из Chrome и Edge, а в отдельных случаях сам фильтр становился вектором атаки. Его роль полностью закрывает CSP.

### HSTS

```
┌─────────────────────────────────────────────────────────────────┐
│                        HSTS                                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Без HSTS:                                                     │
│  User ──▶ http://example.com ──▶ 301 Redirect ──▶ https://     │
│                 ↑                                               │
│           MITM attack возможен здесь!                          │
│                                                                 │
│  С HSTS:                                                       │
│  User ──▶ Браузер сразу идёт на https://                      │
│                                                                 │
│  Header: Strict-Transport-Security: max-age=31536000           │
│                                                                 │
│  Браузер запоминает: "example.com — только HTTPS на год"       │
│                                                                 │
│  HSTS Preload:                                                 │
│  • Добавить домен в hstspreload.org                            │
│  • Браузеры уже знают про HTTPS до первого визита              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

Порядок выката, чтобы не выстрелить себе в ногу: сначала `max-age=300` без `includeSubDomains`, убедиться, что все поддомены живут по HTTPS, потом поднять до года и только потом добавлять `preload`. Выйти из preload-списка — процедура на недели.

---

## Certificate Pinning

```
┌─────────────────────────────────────────────────────────────────┐
│               CERTIFICATE PINNING                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Проблема: CA может быть скомпрометирован                      │
│            → выдать сертификат атакующему                      │
│            → MITM даже с валидным сертификатом                 │
│                                                                 │
│  Решение: Pin конкретный сертификат или public key             │
│                                                                 │
│  В mobile app:                                                 │
│  • Зашить ожидаемый public key/hash                           │
│  • Проверять при подключении                                   │
│  • Reject если не совпадает                                   │
│                                                                 │
│  ⚠️ Осторожно:                                                 │
│  • При ротации сертификата — app перестаёт работать           │
│  • Pin intermediate или backup pins                           │
│  • Только для mobile/desktop apps (не для браузеров)          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

В браузерах эта техника мертва: HPKP (`Public-Key-Pins`) удалён из Chrome в версии 72 (2019) — слишком легко было забетонировать домен ошибочным pin'ом. Браузерную задачу решают Certificate Transparency и CAA (см. [[network-dns-tls]]), а pinning остаётся инструментом приложений, которые контролируют и клиент, и сервер.

### Android

```kotlin
// OkHttp Certificate Pinner
val certificatePinner = CertificatePinner.Builder()
    .add("api.example.com",
        "sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=") // current
    .add("api.example.com",
        "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=") // backup
    .build()

val client = OkHttpClient.Builder()
    .certificatePinner(certificatePinner)
    .build()
```

Альтернатива без кода — декларативный `network_security_config.xml` с `<pin-set expiration="...">`: по истечении даты пины перестают применяться, и приложение не «окирпичивается» намертво.

### iOS

```swift
// TrustKit configuration
let trustKitConfig: [String: Any] = [
    kTSKPinnedDomains: [
        "api.example.com": [
            kTSKPublicKeyHashes: [
                "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
                "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB="
            ],
            kTSKEnforcePinning: true
        ]
    ]
]
TrustKit.initSharedInstance(withConfiguration: trustKitConfig)
```

---

## Проверка конфигурации

```bash
# Полный аудит конфигурации сервера
./testssl.sh example.com

# SSL Labs (онлайн, оценка A+ / A / B)
# https://www.ssllabs.com/ssltest/

# Проверить, что HSTS реально отдаётся
curl -sI https://example.com | grep -i strict-transport

# Вычислить pin-хеш публичного ключа (то, что вшивается в приложение)
openssl s_client -connect api.example.com:443 -servername api.example.com < /dev/null 2>/dev/null \
  | openssl x509 -pubkey -noout \
  | openssl pkey -pubin -outform der \
  | openssl dgst -sha256 -binary | base64
```

Отладка самого handshake и цепочки (`s_client -showcerts`, разбор расширений) — в [[network-dns-tls]], раздел «Практические инструменты проверки».

---

## Связи

- [[network-dns-tls]] — теория: handshake, PKI, DNSSEC, CT, OCSP, 0-RTT
- [[security-overview]] — карта раздела
- [[security-cryptography-fundamentals]] — криптографические примитивы
- [[cloud-networking-security]] — TLS termination и mTLS в облаке
- [[web-security-owasp]] — HTTPS в контексте веб-безопасности

---

## Источники

- [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/) — генератор конфигов nginx/Apache/HAProxy.
- [SSL and TLS Deployment Best Practices](https://github.com/ssllabs/research/wiki/SSL-and-TLS-Deployment-Best-Practices) — SSL Labs.
- [Let's Encrypt Documentation](https://letsencrypt.org/docs/) — ACME, rate limits, типы challenge.
- [OWASP Certificate Pinning Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Pinning_Cheat_Sheet.html) — когда пиннинг оправдан и как не сломать приложение.
- [Android Network Security Configuration](https://developer.android.com/privacy-and-security/security-config) — декларативный пиннинг с expiration.

---

*Проверено: 2026-07-25*

---

## Проверь себя

> [!question]- Мобильное приложение банка использует certificate pinning по leaf-сертификату. Через 3 месяца сертификат ротируется. Что произойдёт и как архитектурно решить эту проблему?
> Приложение перестанет подключаться к серверу — TLS handshake будет отклонён, потому что hash нового сертификата не совпадёт с захардкоженным. Решение: (1) пинить не leaf, а intermediate CA — он ротируется реже; (2) всегда добавлять backup pin с hash будущего сертификата; (3) реализовать механизм обновления pins через защищённый канал (например, через app update или конфиг с сервера, подписанный отдельным ключом) либо задать `expiration` в `network_security_config.xml`. Это пересекается с архитектурой мобильных приложений — нужен graceful degradation и force-update механизм.

> [!question]- Сервер отдаёт HSTS-заголовок с max-age=31536000. Пользователь впервые заходит на сайт через HTTP по ссылке из письма. Защитит ли HSTS от MITM при этом первом заходе?
> Нет — браузер ещё не получал заголовок и не знает, что домен требует HTTPS. Это классическая проблема "first visit". Решение — HSTS Preload: домен добавляется в hardcoded-список браузеров (hstspreload.org), и браузер знает о требовании HTTPS ещё до первого соединения. На уровне сети (см. [[network-dns-tls]]) параллельно помогает DNS-over-HTTPS/TLS, исключая перехват DNS-запросов.

> [!question]- Почему certificate pinning жив в мобильных приложениях, но мёртв в браузерах?
> Браузерный HPKP давал сайту возможность одним неверным заголовком заблокировать себя для всех посетителей на срок max-age, откатить это было нельзя — Chrome удалил механизм в версии 72. У приложения же и клиент, и сервер под контролем одной команды: пины обновляются вместе с релизом, а риск ограничен собственными пользователями. Для браузеров ту же задачу — «CA выдал сертификат, которого не должно быть» — закрывают Certificate Transparency и CAA-записи.

> [!question]- У тебя есть два сервиса: публичный API (api.example.com) и внутренний микросервис (internal.example.com в Kubernetes). Нужен ли TLS для внутреннего трафика? Проанализируй trade-offs.
> Да, TLS для внутреннего трафика (mTLS) рекомендуется даже внутри кластера. Аргументы за: (1) zero-trust модель — сеть внутри кластера не считается безопасной; (2) compliance-требования (PCI DSS, SOC 2); (3) mutual authentication — сервисы проверяют друг друга. Trade-offs: (1) overhead на handshake и шифрование (обычно <1ms latency); (2) сложность управления сертификатами — решается service mesh (Istio, Linkerd) с автоматической ротацией; (3) усложнение отладки трафика. В большинстве production-сред mTLS оправдан.

---

## Ключевые карточки

Что отдавать nginx в `ssl_certificate` — `cert.pem` или `fullchain.pem`, и почему?
?
`fullchain.pem` — сертификат вместе с intermediate. Если отдать только leaf, часть клиентов (особенно мобильных, без кэша промежуточных сертификатов) не сможет достроить цепочку до Root CA и отвергнет соединение, тогда как десктопный браузер может открыть сайт без ошибок.

В каком порядке безопасно выкатывать HSTS?
?
Сначала `max-age=300` без `includeSubDomains`, затем проверка, что все поддомены доступны по HTTPS, затем `max-age=31536000; includeSubDomains`, и только потом `preload` с заявкой на hstspreload.org. Выход из preload-списка занимает недели, поэтому он ставится последним.

В чём разница между certificate pinning по leaf-сертификату и по intermediate CA?
?
Pin по leaf — максимальная точность, но при любой ротации сертификата приложение ломается. Pin по intermediate — менее строгий, но intermediate ротируется значительно реже (годы, не месяцы). На практике рекомендуют пинить intermediate + добавлять backup pin.

Почему `X-XSS-Protection` больше не входит в набор рекомендованных заголовков?
?
Встроенные XSS-фильтры удалены из Chrome и Edge, а в отдельных случаях сам фильтр становился вектором атаки. Задачу закрывает Content-Security-Policy, которая контролирует источники загрузки скриптов явно.

Что такое HSTS Preload и какую проблему он решает?
?
HSTS Preload — hardcoded-список доменов в браузерах, требующих HTTPS. Решает проблему первого визита: обычный HSTS-заголовок работает только после первого посещения, а Preload защищает даже до него. Добавляется через hstspreload.org.

---

## Куда дальше

| Направление | Файл | Зачем |
|-------------|------|-------|
| Теория TLS и DNS | [[network-dns-tls]] | Handshake, PKI, DNSSEC, Certificate Transparency, OCSP, 0-RTT — всё, на что опирается эта заметка |
| Криптографическая база | [[security-cryptography-fundamentals]] | Symmetric/asymmetric encryption и хеширование, на которых строится TLS |
| Безопасность веб-приложений | [[web-security-owasp]] | HTTPS — лишь транспорт; OWASP Top 10 покрывает уязвимости уровня приложения |
| Сетевые протоколы | [[network-http-evolution]] | Как HTTP/2 и HTTP/3 (QUIC) работают поверх TLS и меняют модель соединений |
| Безопасность мобильных приложений | [[mobile-security-owasp]] | OWASP Mobile Top 10 — certificate pinning в контексте полного спектра мобильных угроз |
| Защита мобильных приложений | [[mobile-app-protection]] | Obfuscation, tamper detection, root/jailbreak detection вместе с pinning |
| Облачная сетевая безопасность | [[cloud-networking-security]] | TLS termination, load balancers, mTLS в облачной инфраструктуре |
